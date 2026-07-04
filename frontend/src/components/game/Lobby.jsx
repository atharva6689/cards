import { useEffect, useState } from "react";
import axios from "axios";
import { toast } from "sonner";
import { motion } from "framer-motion";
import { Copy, Crown, Play, X, BookOpen, Link2, Trophy, History, Wifi, WifiOff } from "lucide-react";
import { GAMES_META } from "@/data/rules";
import { RulesModal } from "@/components/game/RulesModal";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const InvitePanel = ({ room, copy }) => (
  <div className="neo-panel !border-neon text-center relative overflow-hidden">
    <div className="neo-label mb-1">Invite code</div>
    <div data-testid="room-code-display" className="font-heading font-black text-4xl tracking-[0.35em] text-neon mb-3">
      {room.code}
    </div>
    <div className="flex justify-center gap-3">
      <button data-testid="copy-code-btn" onClick={() => copy(room.code, "Code")} className="neo-btn-ghost !px-3 !py-1.5 text-xs">
        <Copy className="w-3.5 h-3.5" /> Code
      </button>
      <button data-testid="copy-link-btn" onClick={() => copy(`${window.location.origin}/join/${room.code}`, "Invite link")} className="neo-btn-ghost !px-3 !py-1.5 text-xs">
        <Link2 className="w-3.5 h-3.5" /> Link
      </button>
    </div>
  </div>
);

const PlayerList = ({ room, playerId, isHost, send, connectedCount }) => (
  <div>
    <div className="neo-label mb-3">Players — {connectedCount} online</div>
    <div className="space-y-2" data-testid="lobby-player-list">
      {room.players.map((p) => (
        <div key={p.id} className="flex items-center justify-between bg-surface border-2 border-zinc-800 px-4 py-2.5">
          <div className="flex items-center gap-2.5">
            {p.connected
              ? <Wifi className="w-4 h-4 text-neon" data-testid={`player-online-${p.id}`} />
              : <WifiOff className="w-4 h-4 text-zinc-600" />}
            <span className={`font-heading font-bold ${p.connected ? "text-white" : "text-zinc-500"}`}>
              {p.nickname}{p.id === playerId ? " (you)" : ""}
            </span>
            {p.id === room.host_id && <Crown className="w-4 h-4 text-cyber" fill="#EAB308" />}
          </div>
          {isHost && p.id !== playerId && (
            <button
              data-testid={`kick-player-${p.id}`}
              onClick={() => send({ type: "kick", player_id: p.id })}
              className="text-zinc-600 hover:text-red-400 transition-colors"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </div>
      ))}
    </div>
  </div>
);

const GamePicker = ({ room, isHost, send }) => (
  <div>
    <div className="neo-label mb-3">{isHost ? "Pick a game" : "Host is picking a game"}</div>
    <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
      {Object.entries(GAMES_META).map(([key, meta], i) => {
        const selected = room.game === key;
        return (
          <motion.div
            key={key}
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.06 }}
            data-testid={`game-card-${key}`}
            onClick={() => isHost && send({ type: "select_game", game: key })}
            className={`border-2 p-4 transition-all duration-150 ${isHost ? "cursor-pointer" : ""}
              ${selected ? "bg-elevated shadow-[4px_4px_0px]" : "bg-surface border-zinc-800 hover:border-zinc-600"}`}
            style={selected ? { borderColor: meta.color, boxShadow: `4px 4px 0px ${meta.color}` } : {}}
          >
            <div className="font-heading font-black text-lg uppercase" style={{ color: selected ? meta.color : "#fff" }}>
              {meta.label}
            </div>
            <div className="text-xs text-zinc-500 font-bold mb-2">{meta.sub} · {meta.players}</div>
            <RulesModal
              game={key}
              trigger={
                <button
                  data-testid={`rules-btn-${key}`}
                  onClick={(e) => e.stopPropagation()}
                  className="text-xs font-bold uppercase tracking-wider text-zinc-400 hover:text-white flex items-center gap-1 transition-colors"
                >
                  <BookOpen className="w-3.5 h-3.5" /> Rules
                </button>
              }
            />
          </motion.div>
        );
      })}
    </div>
  </div>
);

const StatsPanels = ({ leaderboard, history }) => (
  <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
    <div className="neo-panel" data-testid="lobby-leaderboard">
      <div className="neo-label mb-3 flex items-center gap-1.5 !text-cyber"><Trophy className="w-3.5 h-3.5" /> Leaderboard</div>
      {leaderboard.length === 0 ? (
        <p className="text-xs text-zinc-600 font-bold">No matches yet</p>
      ) : (
        leaderboard.map((row, i) => (
          <div key={row.id} className="flex justify-between text-sm py-1 border-b border-zinc-800/60 last:border-0">
            <span className="font-bold">{i + 1}. {row.nickname}</span>
            <span className="text-zinc-400 font-bold">{row.wins}W · {row.points}pts</span>
          </div>
        ))
      )}
    </div>
    <div className="neo-panel" data-testid="lobby-history">
      <div className="neo-label mb-3 flex items-center gap-1.5 !text-pink"><History className="w-3.5 h-3.5" /> Recent matches</div>
      {history.length === 0 ? (
        <p className="text-xs text-zinc-600 font-bold">Nothing played yet</p>
      ) : (
        history.slice(0, 6).map((m) => (
          <div key={m.id} className="flex justify-between text-sm py-1 border-b border-zinc-800/60 last:border-0">
            <span className="font-bold uppercase text-zinc-400">{GAMES_META[m.game]?.label || m.game}</span>
            <span className="font-bold text-neon">{m.winner.nickname} won</span>
          </div>
        ))
      )}
    </div>
  </div>
);

export default function Lobby({ room, playerId, isHost, send, code }) {
  const [leaderboard, setLeaderboard] = useState([]);
  const [history, setHistory] = useState([]);

  useEffect(() => {
    axios.get(`${API}/rooms/${code}/leaderboard`).then((r) => setLeaderboard(r.data)).catch(() => {});
    axios.get(`${API}/rooms/${code}/history`).then((r) => setHistory(r.data)).catch(() => {});
    // API is a module constant; refetch only when room status changes
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [code, room.status]);

  const copy = (text, label) => {
    navigator.clipboard.writeText(text).then(() => toast(`${label} copied!`)).catch(() => toast.error("Copy failed"));
  };

  const connectedCount = room.players.filter((p) => p.connected).length;

  return (
    <div className="max-w-lg mx-auto px-5 py-6 pb-16 space-y-7" data-testid="lobby-screen">
      <InvitePanel room={room} copy={copy} />
      <PlayerList room={room} playerId={playerId} isHost={isHost} send={send} connectedCount={connectedCount} />
      <GamePicker room={room} isHost={isHost} send={send} />

      {isHost ? (
        <button
          data-testid="start-game-btn"
          onClick={() => send({ type: "start_game" })}
          disabled={!room.game || connectedCount < 2}
          className="neo-btn w-full py-4 text-lg"
        >
          <Play className="w-5 h-5" fill="#000" /> Start game
        </button>
      ) : (
        <div className="text-center neo-label py-3 border-2 border-dashed border-zinc-800" data-testid="waiting-for-host">
          Waiting for host to start…
        </div>
      )}
      {isHost && connectedCount < 2 && (
        <p className="text-center text-xs text-zinc-500 font-bold -mt-4">Need at least 2 players online to start</p>
      )}

      <StatsPanels leaderboard={leaderboard} history={history} />
    </div>
  );
}
