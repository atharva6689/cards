import { useState } from "react";
import { BookOpen, RotateCw, RotateCcw } from "lucide-react";
import { motion } from "framer-motion";
import { UnoCard, unoColorHex } from "@/components/game/UnoCard";
import { PlayerRoster, GameHeader } from "@/components/game/PlayersBar";
import { RulesModal } from "@/components/game/RulesModal";

const COLORS = ["red", "yellow", "green", "blue"];

const WildColorPicker = ({ onPick, onCancel }) => (
  <div className="fixed inset-0 z-50 bg-black/80 flex items-center justify-center p-6" data-testid="wild-color-picker">
    <div className="neo-panel !border-white w-full max-w-xs text-center">
      <div className="font-heading font-black text-xl uppercase mb-4">Pick a color</div>
      <div className="grid grid-cols-2 gap-3">
        {COLORS.map((c) => (
          <button
            key={c}
            data-testid={`uno-color-${c}`}
            onClick={() => onPick(c)}
            className="h-16 border-2 border-white font-heading font-black uppercase text-black active:scale-95 transition-transform"
            style={{ backgroundColor: unoColorHex(c) }}
          >
            {c}
          </button>
        ))}
      </div>
      <button onClick={onCancel} className="neo-label mt-4 hover:text-white" data-testid="wild-cancel-btn">Cancel</button>
    </div>
  </div>
);

export default function UnoGame({ state, playerId, isHost, hostId, send, code }) {
  const [wildCard, setWildCard] = useState(null);
  const myTurn = state.turn === playerId;
  const playable = (c) => c.color === "wild" || c.color === state.color || c.value === state.top_card.value;

  const playCard = (card) => {
    if (!myTurn || !playable(card)) return;
    if (card.color === "wild") {
      setWildCard(card);
    } else {
      send({ type: "action", action: { type: "play", card } });
    }
  };

  const playWild = (color) => {
    send({ type: "action", action: { type: "play", card: wildCard, color } });
    setWildCard(null);
  };

  return (
    <div className="h-[100dvh] flex flex-col max-w-5xl mx-auto px-3 sm:px-4 py-4 gap-3" data-testid="uno-game">
      <GameHeader title="UNO" code={code} isHost={isHost} send={send}>
        <RulesModal game="uno" trigger={
          <button data-testid="ingame-rules-btn" className="text-zinc-500 hover:text-white border-2 border-zinc-800 p-1.5 transition-colors"><BookOpen className="w-4 h-4" /></button>
        } />
      </GameHeader>

      <div className="flex-1 min-h-0 flex gap-3">
        <PlayerRoster
          players={state.players}
          turn={state.turn}
          playerId={playerId}
          hostId={hostId}
          isHost={isHost}
          send={send}
        />

        <div className="flex-1 min-w-0 flex flex-col gap-3">
          <div className="flex-1 min-h-0 flex flex-col items-center justify-center gap-4">
            <div className="flex items-center gap-2 text-zinc-400">
              {state.direction === 1 ? <RotateCw className="w-4 h-4" /> : <RotateCcw className="w-4 h-4" />}
              <span className="neo-label">Color:</span>
              <span
                data-testid="uno-current-color"
                className="w-5 h-5 border-2 border-white inline-block"
                style={{ backgroundColor: unoColorHex(state.color) }}
              />
            </div>
            <div className="flex items-center gap-6">
              <motion.div
                key={`top-${state.discard_count}`}
                initial={{ scale: 0.4, rotate: -14, y: -24, opacity: 0 }}
                animate={{ scale: 1, rotate: 0, y: 0, opacity: 1 }}
                transition={{ type: "spring", stiffness: 380, damping: 24 }}
              >
                <UnoCard card={state.top_card} size="lg" testId="uno-top-card" />
              </motion.div>
              <button
                data-testid="uno-draw-btn"
                onClick={() => send({ type: "action", action: { type: "draw" } })}
                disabled={!myTurn || state.pending}
                className="w-20 h-28 rounded-lg border-2 border-neon bg-surface bg-[repeating-linear-gradient(45deg,transparent,transparent_8px,rgba(34,197,94,0.3)_8px,rgba(34,197,94,0.3)_10px)] flex flex-col items-center justify-center font-heading font-black text-neon disabled:opacity-40 active:scale-95 transition-transform"
              >
                <span className="text-xs uppercase">Draw</span>
                <span className="text-lg">{state.draw_count}</span>
              </button>
            </div>
          </div>

          <div className="flex items-center justify-between">
            <span className={`font-heading font-bold text-sm uppercase ${myTurn ? "text-neon" : "text-zinc-500"}`} data-testid="turn-indicator">
              {myTurn
                ? state.pending ? "Play the drawn card or keep it" : "Your turn"
                : `${state.players.find((p) => p.id === state.turn)?.nickname || ""}'s turn`}
            </span>
            {state.pending && (
              <button
                data-testid="uno-pass-btn"
                onClick={() => send({ type: "action", action: { type: "pass" } })}
                className="neo-btn-pink !px-4 !py-2 text-sm"
              >
                Keep it
              </button>
            )}
          </div>

          <div className="flex gap-1 overflow-x-auto pt-3 pb-2 px-1" data-testid="uno-hand">
            {state.hand.map((c, i) => (
              <motion.div
                key={`${c.color}-${c.value}-${i}`}
                layout
                initial={{ y: 24, opacity: 0 }}
                animate={{ y: 0, opacity: 1 }}
                transition={{ duration: 0.2 }}
              >
                <UnoCard
                  card={c}
                  testId={`hand-card-${i}`}
                  onClick={myTurn && playable(c) ? () => playCard(c) : undefined}
                  playable={myTurn && playable(c)}
                  dim={myTurn && !playable(c)}
                />
              </motion.div>
            ))}
          </div>
        </div>
      </div>

      {wildCard && <WildColorPicker onPick={playWild} onCancel={() => setWildCard(null)} />}
    </div>
  );
}
