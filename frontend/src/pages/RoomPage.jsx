import { useNavigate, useParams, Navigate } from "react-router-dom";
import { useRoomSocket } from "@/hooks/useRoomSocket";
import Lobby from "@/components/game/Lobby";
import SevensGame from "@/components/game/SevensGame";
import BluffGame from "@/components/game/BluffGame";
import UnoGame from "@/components/game/UnoGame";
import GameOver from "@/components/game/GameOver";
import { Spade } from "lucide-react";

const GAME_COMPONENTS = { sevens: SevensGame, bluff: BluffGame, uno: UnoGame };

export default function RoomPage() {
  const { code } = useParams();
  const navigate = useNavigate();
  const playerId = localStorage.getItem(`cardz_room_${code?.toUpperCase()}`);

  if (!playerId) return <Navigate to={`/join/${code}`} replace />;
  return <RoomInner code={code.toUpperCase()} playerId={playerId} navigate={navigate} />;
}

function RoomInner({ code, playerId, navigate }) {
  const { room, gameState, result, kicked, fatal, send } = useRoomSocket(code, playerId);

  if (kicked || fatal) {
    return (
      <div className="min-h-[100dvh] flex flex-col items-center justify-center gap-6 px-6 text-center">
        <h2 data-testid="room-exit-message" className="font-heading text-3xl font-black">
          {kicked ? "You were removed from the room" : "Room not found"}
        </h2>
        <button className="neo-btn" data-testid="back-home-btn" onClick={() => navigate("/")}>Back home</button>
      </div>
    );
  }

  if (!room) {
    return (
      <div className="min-h-[100dvh] flex flex-col items-center justify-center gap-4">
        <Spade className="w-10 h-10 text-neon animate-bounce" fill="#22C55E" />
        <p className="neo-label">Connecting to table…</p>
      </div>
    );
  }

  const isHost = room.host_id === playerId;
  const GameComp = gameState ? GAME_COMPONENTS[gameState.game] : null;
  const inGame = room.status !== "lobby" && GameComp;

  return (
    <div className="min-h-[100dvh]">
      {inGame ? (
        <GameComp state={gameState} playerId={playerId} isHost={isHost} hostId={room.host_id} send={send} code={code} />
      ) : (
        <Lobby room={room} playerId={playerId} isHost={isHost} send={send} code={code} />
      )}
      {result && room.status === "finished" && (
        <GameOver result={result} isHost={isHost} send={send} />
      )}
    </div>
  );
}
