from fastapi import FastAPI, APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
import secrets
import uuid
from pathlib import Path
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timezone

from game_engines import create_engine, serialize_engine, restore_engine, GameError, GAMES

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

app = FastAPI()
api_router = APIRouter(prefix="/api")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

CODE_CHARS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
MAX_PLAYERS = 10


class Room:
    def __init__(self, code, host_id):
        self.code = code
        self.host_id = host_id
        self.players = {}
        self.order = []
        self.sockets = {}
        self.status = "lobby"
        self.game = None
        self.engine = None
        self.cumulative = {}
        self.last_result = None

    def add_player(self, pid, nickname):
        self.players[pid] = {"nickname": nickname, "connected": False}
        self.order.append(pid)

    def room_payload(self):
        return {
            "type": "room",
            "room": {
                "code": self.code,
                "host_id": self.host_id,
                "status": self.status,
                "game": self.game,
                "players": [{"id": pid, "nickname": self.players[pid]["nickname"],
                             "connected": self.players[pid]["connected"]}
                            for pid in self.order],
            },
        }

    def leaderboard(self):
        rows = [{"id": pid, **v} for pid, v in self.cumulative.items()]
        rows.sort(key=lambda r: (-r["wins"], -r["points"]))
        return rows

    async def send_to(self, pid, payload):
        ws = self.sockets.get(pid)
        if ws:
            try:
                await ws.send_json(payload)
            except Exception:
                pass

    async def broadcast(self, payload):
        for pid in list(self.sockets):
            await self.send_to(pid, payload)

    async def broadcast_room(self):
        await self.broadcast(self.room_payload())

    async def send_states(self):
        if not self.engine:
            return
        for pid in list(self.sockets):
            await self.send_to(pid, {"type": "state", "you": pid, "state": self.engine.view(pid)})


ROOMS = {}


def gen_code():
    while True:
        code = ''.join(secrets.choice(CODE_CHARS) for _ in range(6))
        if code not in ROOMS:
            return code


async def save_room(room):
    doc = {
        "code": room.code,
        "host_id": room.host_id,
        "players": [{"id": pid, "nickname": room.players[pid]["nickname"]} for pid in room.order],
        "cumulative": room.cumulative,
        "status": room.status,
        "game": room.game,
        "engine": serialize_engine(room.engine) if room.engine else None,
        "last_result": room.last_result,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.rooms.update_one({"code": room.code}, {"$set": doc}, upsert=True)


async def get_room(code):
    code = code.upper()
    if code in ROOMS:
        return ROOMS[code]
    doc = await db.rooms.find_one({"code": code}, {"_id": 0})
    if not doc:
        return None
    room = Room(code, doc["host_id"])
    for p in doc.get("players", []):
        room.add_player(p["id"], p["nickname"])
    room.cumulative = doc.get("cumulative", {})
    room.game = doc.get("game")
    room.last_result = doc.get("last_result")
    status = doc.get("status", "lobby")
    if status == "playing" and doc.get("engine"):
        room.engine = restore_engine(doc["engine"])
        room.status = "playing"
    elif status == "finished" and room.last_result:
        room.status = "finished"
    ROOMS[code] = room
    return room


class CreateRoomReq(BaseModel):
    nickname: str


class JoinReq(BaseModel):
    nickname: str
    player_id: Optional[str] = None


@api_router.get("/")
async def root():
    return {"message": "Card room server running"}


@api_router.get("/games")
async def list_games():
    return GAMES


@api_router.post("/rooms")
async def create_room(req: CreateRoomReq):
    nickname = req.nickname.strip()[:20]
    if not nickname:
        raise HTTPException(400, "Nickname is required")
    code = gen_code()
    player_id = uuid.uuid4().hex
    room = Room(code, player_id)
    room.add_player(player_id, nickname)
    ROOMS[code] = room
    await save_room(room)
    return {"code": code, "player_id": player_id}


@api_router.post("/rooms/{code}/join")
async def join_room(code: str, req: JoinReq):
    room = await get_room(code)
    if not room:
        raise HTTPException(404, "Room not found — check the code")
    nickname = req.nickname.strip()[:20]
    if not nickname:
        raise HTTPException(400, "Nickname is required")
    if req.player_id and req.player_id in room.players:
        return {"code": room.code, "player_id": req.player_id}
    if room.status == "playing":
        raise HTTPException(409, "A game is in progress — wait for it to finish")
    if len(room.players) >= MAX_PLAYERS:
        raise HTTPException(409, "Room is full (max 10 players)")
    player_id = uuid.uuid4().hex
    room.add_player(player_id, nickname)
    await save_room(room)
    await room.broadcast_room()
    return {"code": room.code, "player_id": player_id}


@api_router.get("/rooms/{code}")
async def room_info(code: str):
    room = await get_room(code)
    if not room:
        raise HTTPException(404, "Room not found")
    return room.room_payload()["room"]


@api_router.get("/rooms/{code}/leaderboard")
async def room_leaderboard(code: str):
    room = await get_room(code)
    if not room:
        raise HTTPException(404, "Room not found")
    return room.leaderboard()


@api_router.get("/rooms/{code}/history")
async def room_history(code: str):
    matches = await db.matches.find({"room_code": code.upper()}, {"_id": 0}) \
        .sort("created_at", -1).to_list(20)
    return matches


async def start_match(room):
    participants = [{"id": pid, "nickname": room.players[pid]["nickname"]}
                    for pid in room.order if room.players[pid]["connected"]]
    meta = GAMES[room.game]
    if len(participants) < meta["min_players"]:
        raise GameError(f"Need at least {meta['min_players']} connected players")
    if len(participants) > meta["max_players"]:
        raise GameError(f"{meta['label']} supports max {meta['max_players']} players")
    room.engine = create_engine(room.game, participants)
    room.status = "playing"
    room.last_result = None
    await save_room(room)
    await room.broadcast_room()
    await room.broadcast({"type": "event", "message": f"{meta['label']} started!"})
    await room.send_states()


async def finalize_match(room):
    eng = room.engine
    scores = eng.scores()
    winner = eng.winner
    for p in eng.players:
        c = room.cumulative.setdefault(p, {"nickname": eng.nick[p], "points": 0, "wins": 0})
        c["nickname"] = eng.nick[p]
        c["points"] += scores.get(p, 0)
    room.cumulative[winner]["wins"] += 1
    room.status = "finished"
    room.last_result = {
        "type": "game_over",
        "game": eng.name,
        "winner": {"id": winner, "nickname": eng.nick[winner]},
        "scores": sorted(
            [{"id": p, "nickname": eng.nick[p], "points": scores.get(p, 0),
              "cards_left": len(eng.hands[p])} for p in eng.players],
            key=lambda r: -r["points"]),
        "leaderboard": room.leaderboard(),
    }
    room.engine = None
    await db.matches.insert_one({
        "id": uuid.uuid4().hex,
        "room_code": room.code,
        "game": eng.name,
        "winner": {"id": winner, "nickname": eng.nick[winner]},
        "scores": room.last_result["scores"],
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    await save_room(room)
    await room.broadcast(room.last_result)
    await room.broadcast_room()


def _require_host(room, pid):
    if pid != room.host_id:
        raise GameError("Only the host can do that")


async def _msg_select_game(room, pid, msg):
    _require_host(room, pid)
    if room.status == "playing":
        raise GameError("Game already in progress")
    game = msg.get("game")
    if game not in GAMES:
        raise GameError("Unknown game")
    room.game = game
    await save_room(room)
    await room.broadcast_room()


async def _msg_start_game(room, pid, msg):
    _require_host(room, pid)
    if room.status == "playing":
        raise GameError("Game already in progress")
    if not room.game:
        raise GameError("Select a game first")
    await start_match(room)


async def _msg_back_to_lobby(room, pid, msg):
    _require_host(room, pid)
    room.status = "lobby"
    room.engine = None
    await save_room(room)
    await room.broadcast_room()


async def _msg_end_game(room, pid, msg):
    _require_host(room, pid)
    room.status = "lobby"
    room.engine = None
    await save_room(room)
    await room.broadcast({"type": "event", "message": "Host ended the game"})
    await room.broadcast_room()


async def _msg_kick(room, pid, msg):
    _require_host(room, pid)
    target = msg.get("player_id")
    if target == pid or target not in room.players:
        raise GameError("Invalid player")
    nickname = room.players[target]["nickname"]

    # Mid-game: mark as eliminated in the engine so turn order skips them
    if room.status == "playing" and room.engine:
        for e in room.engine.eliminate(target):
            await room.broadcast({"type": "event", "message": e})

    # Sever connection first so client sees kick banner
    await room.send_to(target, {"type": "kicked"})
    ws = room.sockets.pop(target, None)
    if ws:
        try:
            await ws.close()
        except Exception:
            pass
    del room.players[target]
    room.order.remove(target)

    # If elimination triggered game end, finalize; otherwise just broadcast
    if room.status == "playing" and room.engine and room.engine.winner:
        await finalize_match(room)
        return
    await save_room(room)
    await room.broadcast({"type": "event", "message": f"{nickname} was removed from the room"})
    await room.broadcast_room()
    if room.status == "playing" and room.engine:
        await room.send_states()


async def _msg_action(room, pid, msg):
    if room.status != "playing" or not room.engine:
        raise GameError("No game in progress")
    events = room.engine.act(pid, msg.get("action") or {})
    for e in events:
        await room.broadcast({"type": "event", "message": e})
    if room.engine.winner:
        await finalize_match(room)
    else:
        await save_room(room)
        await room.send_states()


MESSAGE_HANDLERS = {
    "select_game": _msg_select_game,
    "start_game": _msg_start_game,
    "rematch": _msg_start_game,
    "back_to_lobby": _msg_back_to_lobby,
    "end_game": _msg_end_game,
    "kick": _msg_kick,
    "action": _msg_action,
}


async def handle_message(room, pid, msg):
    handler = MESSAGE_HANDLERS.get(msg.get("type"))
    if not handler:
        return
    try:
        await handler(room, pid, msg)
    except GameError as e:
        await room.send_to(pid, {"type": "error", "message": str(e)})


@api_router.websocket("/ws/{code}/{player_id}")
async def ws_endpoint(websocket: WebSocket, code: str, player_id: str):
    await websocket.accept()
    room = await get_room(code)
    if not room or player_id not in room.players:
        await websocket.send_json({"type": "error", "message": "Room not found. Join again.", "fatal": True})
        await websocket.close()
        return
    room.sockets[player_id] = websocket
    room.players[player_id]["connected"] = True
    await room.broadcast_room()
    if room.engine:
        await room.send_to(player_id, {"type": "state", "you": player_id,
                                       "state": room.engine.view(player_id)})
    if room.status == "finished" and room.last_result:
        await room.send_to(player_id, room.last_result)
    try:
        while True:
            msg = await websocket.receive_json()
            await handle_message(room, player_id, msg)
    except WebSocketDisconnect:
        pass
    except Exception as e:
        logger.warning(f"ws error: {e}")
    finally:
        if room.sockets.get(player_id) is websocket:
            room.sockets.pop(player_id, None)
            if player_id in room.players:
                room.players[player_id]["connected"] = False
            await room.broadcast_room()


app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
