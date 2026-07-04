import { motion } from "framer-motion";
import { Trophy, RefreshCw, DoorOpen } from "lucide-react";
import { GAMES_META } from "@/data/rules";

export default function GameOver({ result, isHost, send }) {
  return (
    <div className="fixed inset-0 z-40 bg-black/85 backdrop-blur-sm flex items-center justify-center p-5 overflow-y-auto" data-testid="game-over-screen">
      <motion.div
        initial={{ opacity: 0, scale: 0.92, y: 20 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        className="neo-panel !border-neon w-full max-w-md shadow-[8px_8px_0px_#22C55E] my-auto"
      >
        <div className="text-center mb-6">
          <Trophy className="w-10 h-10 text-cyber mx-auto mb-2" fill="#EAB308" />
          <div className="neo-label mb-1">{GAMES_META[result.game]?.label} — round over</div>
          <h2 data-testid="winner-name" className="font-heading font-black text-3xl text-neon uppercase tracking-tight">
            {result.winner.nickname} wins!
          </h2>
        </div>

        <div className="mb-5">
          <div className="neo-label mb-2">Round scores</div>
          {result.scores.map((s) => (
            <div key={s.id} className="flex justify-between text-sm py-1.5 border-b border-zinc-800/60 last:border-0">
              <span className="font-bold">{s.nickname}</span>
              <span className="font-black text-zinc-300">+{s.points} pts <span className="text-zinc-600">({s.cards_left} left)</span></span>
            </div>
          ))}
        </div>

        <div className="mb-6">
          <div className="neo-label mb-2 !text-cyber">Room leaderboard</div>
          {result.leaderboard.map((row, i) => (
            <div key={row.id} className="flex justify-between text-sm py-1.5 border-b border-zinc-800/60 last:border-0">
              <span className="font-bold">{i + 1}. {row.nickname}</span>
              <span className="font-black text-zinc-300">{row.wins}W · {row.points}pts</span>
            </div>
          ))}
        </div>

        {isHost ? (
          <div className="flex gap-3">
            <button data-testid="rematch-btn" onClick={() => send({ type: "rematch" })} className="neo-btn flex-1 !py-3 text-sm">
              <RefreshCw className="w-4 h-4" /> Rematch
            </button>
            <button data-testid="back-to-lobby-btn" onClick={() => send({ type: "back_to_lobby" })} className="neo-btn-ghost flex-1 !py-3 text-sm">
              <DoorOpen className="w-4 h-4" /> Lobby
            </button>
          </div>
        ) : (
          <div className="text-center neo-label py-3 border-2 border-dashed border-zinc-800" data-testid="waiting-rematch">
            Waiting for host — rematch or lobby…
          </div>
        )}
      </motion.div>
    </div>
  );
}
