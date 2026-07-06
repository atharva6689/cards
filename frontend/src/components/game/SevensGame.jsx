import { BookOpen } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import { PlayingCard, SUIT_SYMBOLS, SUIT_RED, rankName } from "@/components/game/PlayingCard";
import { PlayerRoster, GameHeader } from "@/components/game/PlayersBar";
import { RulesModal } from "@/components/game/RulesModal";

const SUITS = ["H", "D", "C", "S"];

const BoardCard = ({ suit, rank, z }) => (
  <motion.div
    initial={{ scale: 0.4, y: -16, opacity: 0 }}
    animate={{ scale: 1, y: 0, opacity: 1 }}
    transition={{ type: "spring", stiffness: 420, damping: 26 }}
    data-testid={`board-card-${suit}${rank}`}
    style={{ zIndex: z }}
    className={`relative w-9 h-12 sm:w-10 sm:h-14 bg-white rounded border shrink-0 flex justify-center pt-1 font-heading font-black text-xs sm:text-sm leading-none select-none
      ${SUIT_RED[suit] ? "text-red-600" : "text-zinc-900"}
      ${rank === 7 ? "border-2 border-[#22C55E]" : "border-zinc-300"}`}
  >
    {rankName(rank)}{SUIT_SYMBOLS[suit]}
  </motion.div>
);

export default function SevensGame({ state, playerId, isHost, hostId, send, code }) {
  const myTurn = state.turn === playerId;
  const playable = (card) => {
    const lay = state.layout[card.suit];
    if (!lay) return card.rank === 7;
    return card.rank === lay[0] - 1 || card.rank === lay[1] + 1;
  };
  const playCard = (card) => {
    if (!myTurn || !playable(card)) return;
    send({ type: "action", action: { type: "play", card } });
  };

  return (
    <div className="h-[100dvh] flex flex-col max-w-5xl mx-auto px-3 sm:px-4 py-4 gap-3" data-testid="sevens-game">
      <GameHeader title="Sevens" code={code} isHost={isHost} send={send}>
        <RulesModal game="sevens" trigger={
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
          <div className="flex-1 min-h-0 grid grid-cols-4 gap-2 overflow-y-auto py-2">
            {SUITS.map((s) => {
              const lay = state.layout[s];
              return (
                <div key={s} className="flex flex-col items-center gap-1.5" data-testid={`sevens-row-${s}`}>
                  <span className={`font-heading font-black text-xl ${SUIT_RED[s] ? "text-red-500" : "text-zinc-300"}`}>
                    {SUIT_SYMBOLS[s]}
                  </span>
                  {lay ? (
                    <div className="flex flex-col -space-y-7 sm:-space-y-8 items-center pb-2">
                      {Array.from({ length: lay[1] - lay[0] + 1 }, (_, i) => lay[0] + i).map((r, i) => (
                        <BoardCard key={r} suit={s} rank={r} z={i + 1} />
                      ))}
                    </div>
                  ) : (
                    <div className="w-9 h-12 sm:w-10 sm:h-14 rounded border-2 border-dashed border-zinc-800 flex items-center justify-center text-zinc-700 font-heading font-black text-sm">
                      7
                    </div>
                  )}
                </div>
              );
            })}
          </div>

          <div className="flex items-center justify-between">
            <span className={`font-heading font-bold text-sm uppercase ${myTurn ? "text-neon" : "text-zinc-500"}`} data-testid="turn-indicator">
              {myTurn ? "Your turn — play or pass" : `${state.players.find((p) => p.id === state.turn)?.nickname || ""}'s turn`}
            </span>
            <button
              data-testid="sevens-pass-btn"
              onClick={() => send({ type: "action", action: { type: "pass" } })}
              disabled={!state.can_pass}
              className="neo-btn-pink !px-4 !py-2 text-sm"
            >
              Pass
            </button>
          </div>

          <div className="flex gap-1 overflow-x-auto pt-3 pb-2 px-1" data-testid="sevens-hand">
            <AnimatePresence initial={false}>
              {state.hand.map((c, i) => (
                <motion.div
                  key={`${c.suit}${c.rank}`}
                  layout
                  initial={{ y: 24, opacity: 0 }}
                  animate={{ y: 0, opacity: 1 }}
                  exit={{ y: -48, opacity: 0, scale: 0.5 }}
                  transition={{ duration: 0.2 }}
                >
                  <PlayingCard
                    card={c}
                    testId={`hand-card-${i}`}
                    onClick={myTurn && playable(c) ? () => playCard(c) : undefined}
                    playable={myTurn && playable(c)}
                    dim={myTurn && !playable(c)}
                  />
                </motion.div>
              ))}
            </AnimatePresence>
          </div>
        </div>
      </div>
    </div>
  );
}
