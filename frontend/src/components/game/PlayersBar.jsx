import { Crown, X } from "lucide-react";

export const PlayerRoster = ({ players, turn, playerId, hostId, isHost, send }) => (
  <aside
    className="w-32 sm:w-40 md:w-48 shrink-0 flex flex-col gap-1.5 overflow-y-auto pr-1"
    data-testid="player-roster"
  >
    {players.map((p) => {
      const active = p.id === turn;
      const isFinished = p.finished;
      const isEliminated = p.eliminated;
      const isHostRow = p.id === hostId;
      const isSelf = p.id === playerId;
      const canKick = isHost && !isHostRow && !isSelf && !isEliminated;

      const stateClasses = isEliminated
        ? "border-zinc-800 bg-surface opacity-40"
        : isFinished
        ? "border-cyber bg-cyber/10"
        : active
        ? "border-neon bg-neon/10 turn-active turn-glow"
        : "border-zinc-800 bg-surface";

      const nameColor = isEliminated
        ? "text-zinc-500 line-through"
        : isFinished
        ? "text-cyber"
        : active
        ? "text-neon"
        : "text-white";

      return (
        <div
          key={p.id}
          data-testid={`player-row-${p.id}`}
          className={`flex items-center gap-1.5 px-2 py-1.5 border-2 transition-all duration-200 ${stateClasses}`}
        >
          <div className="flex-1 min-w-0">
            <div className={`font-heading font-bold text-xs truncate ${nameColor}`}>
              {p.nickname}
              {isSelf ? " (you)" : ""}
            </div>
            <div className="flex items-center gap-1 mt-0.5">
              {isHostRow && <Crown className="w-3 h-3 text-cyber shrink-0" fill="#EAB308" />}
              {isFinished ? (
                <span
                  data-testid={`player-status-${p.id}`}
                  className="text-[9px] font-black uppercase tracking-wider text-cyber"
                >
                  #{p.rank} · Done
                </span>
              ) : isEliminated ? (
                <span
                  data-testid={`player-status-${p.id}`}
                  className="text-[9px] font-black uppercase tracking-wider text-zinc-500"
                >
                  Out
                </span>
              ) : (
                <span className="text-[10px] font-black text-zinc-500 bg-black px-1 py-0.5">
                  {p.cards}
                </span>
              )}
            </div>
          </div>
          {canKick && (
            <button
              data-testid={`kick-btn-${p.id}`}
              onClick={() => send({ type: "kick", player_id: p.id })}
              className="text-zinc-500 hover:text-red-500 border-2 border-zinc-800 hover:border-red-500 p-0.5 transition-colors shrink-0"
              title={`Remove ${p.nickname}`}
              aria-label={`Kick ${p.nickname}`}
            >
              <X className="w-3 h-3" />
            </button>
          )}
        </div>
      );
    })}
  </aside>
);

export const GameHeader = ({ title, code, isHost, send, children }) => (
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
