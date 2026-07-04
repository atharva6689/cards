import { Crown } from "lucide-react";

export const PlayersBar = ({ players, turn, playerId, hostId }) => (
  <div className="flex gap-2 overflow-x-auto pb-1" data-testid="players-bar">
    {players.map((p) => {
      const active = p.id === turn;
      return (
        <div
          key={p.id}
          data-testid={`player-chip-${p.id}`}
          className={`flex items-center gap-2 px-3 py-1.5 border-2 shrink-0 transition-all duration-200
            ${active ? "border-neon bg-neon/10 turn-active turn-glow" : "border-zinc-800 bg-surface"}`}
        >
          <span className={`font-heading font-bold text-sm ${active ? "text-neon" : "text-white"}`}>
            {p.nickname}{p.id === playerId ? " (you)" : ""}
          </span>
          {p.id === hostId && <Crown className="w-3.5 h-3.5 text-cyber" fill="#EAB308" />}
          <span className="text-xs font-black text-zinc-500 bg-black px-1.5 py-0.5">{p.cards}</span>
        </div>
      );
    })}
  </div>
);

export const GameHeader = ({ title, code, isHost, send, game, children }) => (
  <div className="flex items-center justify-between gap-3">
    <div className="flex items-baseline gap-2 min-w-0">
      <h2 className="font-heading font-black text-lg uppercase tracking-tight truncate">{title}</h2>
      <span className="neo-label hidden sm:inline">#{code}</span>
    </div>
    <div className="flex items-center gap-2 shrink-0">
      {children}
      {isHost && (
        <button
          data-testid="end-game-btn"
          onClick={() => send({ type: "end_game" })}
          className="text-xs font-bold uppercase tracking-wider text-zinc-500 border-2 border-zinc-800 px-2.5 py-1.5 hover:text-red-400 hover:border-red-400 transition-colors"
        >
          End
        </button>
      )}
    </div>
  </div>
);
