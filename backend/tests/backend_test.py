"""
Backend tests for invite-only multiplayer card games app.
Covers REST endpoints and WebSocket-driven game engines (Sevens, Bluff, UNO).
"""
import asyncio
import json
import os
import pytest
import requests
import websockets

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://cardroom.preview.emergentagent.com").rstrip("/")
WS_URL = BASE_URL.replace("https://", "wss://").replace("http://", "ws://")


# ----------------------------- REST TESTS -----------------------------

class TestRestBasics:
    def test_root(self):
        r = requests.get(f"{BASE_URL}/api/")
        assert r.status_code == 200
        assert "message" in r.json()

    def test_games(self):
        r = requests.get(f"{BASE_URL}/api/games")
        assert r.status_code == 200
        data = r.json()
        assert set(data.keys()) == {"sevens", "bluff", "uno"}

    def test_create_room_success(self):
        r = requests.post(f"{BASE_URL}/api/rooms", json={"nickname": "TEST_Host"})
        assert r.status_code == 200, r.text
        data = r.json()
        assert "code" in data and len(data["code"]) == 6
        assert "player_id" in data

        info = requests.get(f"{BASE_URL}/api/rooms/{data['code']}")
        assert info.status_code == 200
        room = info.json()
        assert room["code"] == data["code"]
        assert room["host_id"] == data["player_id"]
        assert room["status"] == "lobby"
        assert len(room["players"]) == 1

    def test_create_room_empty_nickname(self):
        r = requests.post(f"{BASE_URL}/api/rooms", json={"nickname": "   "})
        assert r.status_code == 400

    def test_join_room_success(self):
        c = requests.post(f"{BASE_URL}/api/rooms", json={"nickname": "TEST_H"}).json()
        r = requests.post(f"{BASE_URL}/api/rooms/{c['code']}/join", json={"nickname": "TEST_G"})
        assert r.status_code == 200
        assert r.json()["code"] == c["code"]
        info = requests.get(f"{BASE_URL}/api/rooms/{c['code']}").json()
        assert len(info["players"]) == 2

    def test_join_bad_code(self):
        r = requests.post(f"{BASE_URL}/api/rooms/ZZZZZZ/join", json={"nickname": "X"})
        assert r.status_code == 404

    def test_room_info_not_found(self):
        r = requests.get(f"{BASE_URL}/api/rooms/QQQQQQ")
        assert r.status_code == 404

    def test_leaderboard_endpoint(self):
        c = requests.post(f"{BASE_URL}/api/rooms", json={"nickname": "TEST_H"}).json()
        r = requests.get(f"{BASE_URL}/api/rooms/{c['code']}/leaderboard")
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_history_endpoint(self):
        c = requests.post(f"{BASE_URL}/api/rooms", json={"nickname": "TEST_H"}).json()
        r = requests.get(f"{BASE_URL}/api/rooms/{c['code']}/history")
        assert r.status_code == 200
        assert isinstance(r.json(), list)


# ----------------------------- WS HELPERS -----------------------------

async def _recv_until(ws, predicate, timeout=5.0):
    """Receive messages until predicate(msg) is True. Returns that message."""
    async def _loop():
        while True:
            raw = await ws.recv()
            m = json.loads(raw)
            if predicate(m):
                return m
    return await asyncio.wait_for(_loop(), timeout=timeout)


async def _drain(ws, seconds=0.4):
    """Drain any pending messages."""
    msgs = []
    try:
        while True:
            raw = await asyncio.wait_for(ws.recv(), timeout=seconds)
            msgs.append(json.loads(raw))
    except asyncio.TimeoutError:
        pass
    return msgs


async def _connect(code, pid):
    return await websockets.connect(f"{WS_URL}/api/ws/{code}/{pid}", open_timeout=10, close_timeout=5)


async def _setup_two_players(nick_a="TEST_A", nick_b="TEST_B"):
    a = requests.post(f"{BASE_URL}/api/rooms", json={"nickname": nick_a}).json()
    b = requests.post(f"{BASE_URL}/api/rooms/{a['code']}/join", json={"nickname": nick_b}).json()
    ws_a = await _connect(a["code"], a["player_id"])
    ws_b = await _connect(a["code"], b["player_id"])
    # Wait until both are connected in room payload
    await _drain(ws_a, 0.5)
    await _drain(ws_b, 0.5)
    return a["code"], a["player_id"], b["player_id"], ws_a, ws_b


async def _start_game(code, host_id, guest_id, ws_a, ws_b, game):
    await ws_a.send(json.dumps({"type": "select_game", "game": game}))
    await ws_a.send(json.dumps({"type": "start_game"}))
    # Collect states
    state_a = await _recv_until(ws_a, lambda m: m.get("type") == "state", timeout=5)
    state_b = await _recv_until(ws_b, lambda m: m.get("type") == "state", timeout=5)
    await _drain(ws_a, 0.2)
    await _drain(ws_b, 0.2)
    return state_a["state"], state_b["state"]


# ----------------------------- WS TESTS -----------------------------

class TestWebSocket:
    def test_ws_connect_and_room(self):
        async def run():
            code, hid, gid, wa, wb = await _setup_two_players()
            # Room payloads should be received on connect
            # send a benign select_game as host
            await wa.send(json.dumps({"type": "select_game", "game": "sevens"}))
            m = await _recv_until(wa, lambda x: x.get("type") == "room" and x["room"].get("game") == "sevens")
            assert m["room"]["host_id"] == hid
            assert len(m["room"]["players"]) == 2
            await wa.close(); await wb.close()
        asyncio.run(run())

    def test_non_host_select_game_error(self):
        async def run():
            code, hid, gid, wa, wb = await _setup_two_players()
            await wb.send(json.dumps({"type": "select_game", "game": "sevens"}))
            err = await _recv_until(wb, lambda m: m.get("type") == "error")
            assert "host" in err["message"].lower()
            await wa.close(); await wb.close()
        asyncio.run(run())

    def test_non_host_start_game_error(self):
        async def run():
            code, hid, gid, wa, wb = await _setup_two_players()
            await wa.send(json.dumps({"type": "select_game", "game": "sevens"}))
            await _drain(wa, 0.3); await _drain(wb, 0.3)
            await wb.send(json.dumps({"type": "start_game"}))
            err = await _recv_until(wb, lambda m: m.get("type") == "error")
            assert "host" in err["message"].lower()
            await wa.close(); await wb.close()
        asyncio.run(run())

    def test_kick_player(self):
        async def run():
            code, hid, gid, wa, wb = await _setup_two_players()
            await wa.send(json.dumps({"type": "kick", "player_id": gid}))
            kicked = await _recv_until(wb, lambda m: m.get("type") == "kicked", timeout=5)
            assert kicked["type"] == "kicked"
            await wa.close()
            try:
                await wb.close()
            except Exception:
                pass
        asyncio.run(run())


# ----------------------------- SEVENS -----------------------------

class TestSevens:
    def test_sevens_flow_and_invalid_move(self):
        async def run():
            code, hid, gid, wa, wb = await _setup_two_players()
            sa, sb = await _start_game(code, hid, gid, wa, wb, "sevens")
            # Whose turn?
            turn_pid = sa["turn"]
            active_ws = wa if turn_pid == hid else wb
            other_ws = wb if turn_pid == hid else wa
            active_state = sa if turn_pid == hid else sb

            # First player MUST have 7H
            assert {"suit": "H", "rank": 7} in active_state["hand"]

            # Try an invalid move first: play a non-7H card
            bad_card = next((c for c in active_state["hand"] if not (c["suit"] == "H" and c["rank"] == 7)), None)
            if bad_card:
                await active_ws.send(json.dumps({"type": "action", "action": {"type": "play", "card": bad_card}}))
                err = await _recv_until(active_ws, lambda m: m.get("type") == "error", timeout=3)
                assert "invalid" in err["message"].lower() or "extend" in err["message"].lower() or "7" in err["message"]

            # Now play the valid 7H
            await active_ws.send(json.dumps({"type": "action", "action": {"type": "play", "card": {"suit": "H", "rank": 7}}}))
            new_state = await _recv_until(active_ws, lambda m: m.get("type") == "state", timeout=3)
            assert new_state["state"]["layout"]["H"] == [7, 7]

            # Non-turn player attempting play should error
            await other_ws.send(json.dumps({"type": "action", "action": {"type": "pass"}}))
            err2 = await _recv_until(other_ws, lambda m: m.get("type") == "error", timeout=3)
            assert err2["type"] == "error"

            await wa.close(); await wb.close()
        asyncio.run(run())


# ----------------------------- UNO -----------------------------

class TestUno:
    def test_uno_start_and_draw(self):
        async def run():
            code, hid, gid, wa, wb = await _setup_two_players()
            sa, sb = await _start_game(code, hid, gid, wa, wb, "uno")
            assert sa["game"] == "uno"
            assert len(sa["hand"]) == 7
            assert len(sb["hand"]) == 7
            assert sa["top_card"] is not None

            turn_pid = sa["turn"]
            active_ws = wa if turn_pid == hid else wb
            active_state = sa if turn_pid == hid else sb

            # Try to find a playable card
            top_color = active_state["color"]
            top_val = active_state["top_card"]["value"]
            playable = next(
                (c for c in active_state["hand"]
                 if c["color"] == "wild" or c["color"] == top_color or c["value"] == top_val),
                None,
            )
            if playable:
                action = {"type": "play", "card": playable}
                if playable["color"] == "wild":
                    action["color"] = "red"
                await active_ws.send(json.dumps({"type": "action", "action": action}))
                m = await _recv_until(active_ws, lambda x: x.get("type") == "state", timeout=3)
                assert m["state"]["game"] == "uno"
            else:
                # Draw a card
                await active_ws.send(json.dumps({"type": "action", "action": {"type": "draw"}}))
                m = await _recv_until(active_ws, lambda x: x.get("type") == "state", timeout=3)
                assert len(m["state"]["hand"]) == 8

            await wa.close(); await wb.close()
        asyncio.run(run())


# ----------------------------- BLUFF -----------------------------

class TestBluff:
    def test_bluff_play_and_challenge(self):
        async def run():
            code, hid, gid, wa, wb = await _setup_two_players()
            sa, sb = await _start_game(code, hid, gid, wa, wb, "bluff")
            assert sa["game"] == "bluff"

            turn_pid = sa["turn"]
            active_ws = wa if turn_pid == hid else wb
            other_ws = wb if turn_pid == hid else wa
            active_state = sa if turn_pid == hid else sb

            # Play any card, claim rank of that card (truthful)
            card = active_state["hand"][0]
            await active_ws.send(json.dumps({
                "type": "action",
                "action": {"type": "play", "cards": [card], "rank": card["rank"]},
            }))
            # Wait for state on other side
            other_state = await _recv_until(other_ws, lambda m: m.get("type") == "state", timeout=3)
            assert other_state["state"]["last_claim"]["rank"] == card["rank"]

            # Other player challenges - was truthful, so challenger picks up
            await other_ws.send(json.dumps({"type": "action", "action": {"type": "challenge"}}))
            state_after = await _recv_until(other_ws, lambda m: m.get("type") == "state", timeout=3)
            assert state_after["state"]["last_claim"] is None

            await wa.close(); await wb.close()
        asyncio.run(run())


# ----------------------------- GAME END + HISTORY -----------------------------

class TestGameEnd:
    """Force a short game by making one player hold all cards emptied fast is hard;
    instead we verify game_over/history via a scripted UNO where players draw & pass rapidly is impractical.
    We at least verify back_to_lobby and rematch host controls without a full game."""

    def test_back_to_lobby_host_only(self):
        async def run():
            code, hid, gid, wa, wb = await _setup_two_players()
            # start sevens
            await _start_game(code, hid, gid, wa, wb, "sevens")
            # non-host cannot back_to_lobby
            await wb.send(json.dumps({"type": "back_to_lobby"}))
            err = await _recv_until(wb, lambda m: m.get("type") == "error", timeout=3)
            assert err["type"] == "error"
            # host can
            await wa.send(json.dumps({"type": "back_to_lobby"}))
            m = await _recv_until(wa, lambda x: x.get("type") == "room" and x["room"]["status"] == "lobby", timeout=3)
            assert m["room"]["status"] == "lobby"
            await wa.close(); await wb.close()
        asyncio.run(run())


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
