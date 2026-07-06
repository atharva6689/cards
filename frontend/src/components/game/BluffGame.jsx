import { useState } from "react";
import { BookOpen, AlertTriangle } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import { PlayingCard, CardBack, rankName } from "@/components/game/PlayingCard";
import { PlayerRoster, GameHeader } from "@/components/game/PlayersBar";
import { RulesModal } from "@/components/game/RulesModal";

const RankPicker = ({ rank, setRank }) => (
  <div>
    <div className="neo-label mb-1.5">Claim rank</div>
    <div className="flex gap-1.5 overflow-x-auto pb-1">
      {Array.from({ length: 13 }, (_, i) => i + 1).map((r) => (
        <button
          key={r}
          data-testid={`rank-chip-${r}`}
          onClick={() => setRank(r)}
          className={`shrink-0 w-9 h-9 border-2 font-heading font-black text-sm transition-colors
            ${rank === r ? "bg-neon text-black border-neon" : "border-zinc-700 text-zinc-300 hover:border-white"}`}
        >
          {rankName(r)}
        </button>
      ))}
    </div>
  </div>
);

const BluffCenter = ({ state }) => (
  <div className="flex-1 min-h-0 flex flex-col items-center justify-center gap-4">
    <div className="relative flex items-center justify-center">
      {state.pile_count > 0 ? (
        <>
          <motion.div
            key={state.pile_count}
            initial={{ scale: 0.8, y: -10, opacity: 0.4 }}
            animate={{ scale: 1, y: 0, opacity: 1 }}
            transition={{ type: "spring", stiffness: 320, damping: 22 }}
            className="flex -space-x-10"
          >
            {Array.from({ length: Math.min(state.pile_count, 5) }).map((_, i) => <CardBack key={`back-${i}`} />)}
          </motion.div>
          <span className="absolute -bottom-3 bg-black border border-zinc-700 px-2 py-0.5 text-xs font-black" data-testid="pile-count">
            {state.pile_count} cards
          </span>
        </>
      ) : (
        <div className="border-2 border-dashed border-zinc-800 w-16 h-24 flex items-center justify-center text-zinc-700 text-xs font-bold uppercase text-center px-1">
          Empty pile
        </div>
      )}
    </div>
    {state.last_claim && (
      <div className="text-center" data-testid="last-claim">
        <span className="font-heading font-bold text-pink">{state.last_claim.nickname}</span>
        <span className="text-zinc-300 font-bold"> claims {state.last_claim.count} × {rankName(state.last_claim.rank)}</span>
      </div>
    )}
    {state.pending_winner && (
      <div className="flex items-center gap-2 border-2 border-pink bg-pink/10 px-3 py-2 text-sm font-bold text-pink" data-testid="pending-winner-banner">
        <AlertTriangle className="w-4 h-4" />
        {state.players.find((p) => p.id === state.pending_winner)?.nickname} is out — challenge now or they finish!
      </div>
    )}
  </div>
);

export default function BluffGame({ state, playerId, isHost, hostId, send, code }) {
  const [selected, setSelected] = useState([]);
  const [rank, setRank] = useState(null);
  const myTurn = state.turn === playerId;
  const claimRank = state.current_rank || rank;
  const lastByMe = state.last_claim?.pid === playerId;

  const toggleCard = (card) => {
    const key = `${card.suit}${card.rank}`;
    setSelected((prev) => {
      const exists = prev.find((c) => `${c.suit}${c.rank}` === key);
      if (exists) return prev.filter((c) => `${c.suit}${c.rank}` !== key);
      if (prev.length >= 4) return prev;
      return [...prev, card];
    });
  };

  const play = () => {
    send({ type: "action", action: { type: "play", cards: selected, rank: claimRank } });
    setSelected([]);
    setRank(null);
  };

  return (
    <div className="h-[100dvh] flex flex-col max-w-5xl mx-auto px-3 sm:px-4 py-4 gap-3" data-testid="bluff-game">
      <GameHeader title="Bluff Master" code={code} isHost={isHost} send={send}>
        <RulesModal game="bluff" trigger={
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
          <BluffCenter state={state} />

          {myTurn && !state.current_rank && selected.length > 0 && (
            <RankPicker rank={rank} setRank={setRank} />
          )}

          <div className="flex items-center gap-2">
            <span className={`font-heading font-bold text-xs uppercase flex-1 ${myTurn ? "text-neon" : "text-zinc-500"}`} data-testid="turn-indicator">
              {myTurn
                ? state.current_rank
                  ? `Your turn — play ${rankName(state.current_rank)}s, challenge or pass`
                  : "Your turn — select cards & claim a rank"
                : `${state.players.find((p) => p.id === state.turn)?.nickname || ""}'s turn`}
            </span>
            <button
              data-testid="bluff-challenge-btn"
              onClick={() => send({ type: "action", action: { type: "challenge" } })}
              disabled={!myTurn || !state.last_claim || lastByMe}
              className="neo-btn-pink !px-3 !py-2 text-xs"
            >
              Challenge
            </button>
            <button
              data-testid="bluff-pass-btn"
              onClick={() => send({ type: "action", action: { type: "pass" } })}
              disabled={!myTurn || state.pile_count === 0}
              className="neo-btn-ghost !px-3 !py-2 text-xs"
            >
              Pass
            </button>
            <button
              data-testid="bluff-play-btn"
              onClick={play}
              disabled={!myTurn || selected.length === 0 || !claimRank}
              className="neo-btn !px-3 !py-2 text-xs"
            >
              Play {selected.length || ""}
            </button>
          </div>

          <div className="flex gap-1 overflow-x-auto pt-3 pb-2 px-1" data-testid="bluff-hand">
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
                    onClick={myTurn ? () => toggleCard(c) : undefined}
                    selected={!!selected.find((s) => s.suit === c.suit && s.rank === c.rank)}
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
