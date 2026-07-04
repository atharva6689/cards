import { BookOpen } from "lucide-react";
import { PlayingCard, SUIT_SYMBOLS, SUIT_RED } from "@/components/game/PlayingCard";
import { PlayersBar, GameHeader } from "@/components/game/PlayersBar";
import { RulesModal } from "@/components/game/RulesModal";

const SUITS = ["H", "D", "C", "S"];

export default function SevensGame({ state, playerId, isHost, send, code }) {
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
    <div className="h-[100dvh] flex flex-col max-w-2xl mx-auto px-4 py-4 gap-3" data-testid="sevens-game">
      <GameHeader title="Sevens" code={code} isHost={isHost} send={send}>
        <RulesModal game="sevens" trigger={
          <button data-testid="ingame-rules-btn" className="text-zinc-500 hover:text-white border-2 border-zinc-800 p-1.5 transition-colors"><BookOpen className="w-4 h-4" /></button>
        } />
      </GameHeader>
      <PlayersBar players={state.players} turn={state.turn} playerId={playerId} />

      <div className="flex-1 min-h-0 flex flex-col justify-center gap-2 overflow-y-auto">
        {SUITS.map((s) => {
          const lay = state.layout[s];
          return (
            <div key={s} className="flex items-center gap-2 bg-surface/60 border border-zinc-800/70 px-2 py-1.5" data-testid={`sevens-row-${s}`}>
              <span className={`font-heading font-black text-xl w-6 text-center ${SUIT_RED[s] ? "text-red-500" : "text-zinc-300"}`}>
                {SUIT_SYMBOLS[s]}
              </span>
              {lay ? (
                <div className="flex -space-x-2 overflow-x-auto py-1">
                  {Array.from({ length: lay[1] - lay[0] + 1 }, (_, i) => lay[0] + i).map((r) => (
                    <PlayingCard key={r} card={{ suit: s, rank: r }} size="sm" />
                  ))}
                </div>
              ) : (
                <span className="text-xs font-bold text-zinc-600 uppercase tracking-wider">Waiting for the 7…</span>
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
        {state.hand.map((c, i) => (
          <PlayingCard
            key={`${c.suit}${c.rank}`}
            card={c}
            testId={`hand-card-${i}`}
            onClick={myTurn && playable(c) ? () => playCard(c) : undefined}
            playable={myTurn && playable(c)}
            dim={myTurn && !playable(c)}
          />
        ))}
      </div>
    </div>
  );
}
