export const SUIT_SYMBOLS = { H: "♥", D: "♦", C: "♣", S: "♠" };
export const SUIT_RED = { H: true, D: true, C: false, S: false };
export const RANK_NAMES = { 1: "A", 11: "J", 12: "Q", 13: "K" };
export const rankName = (r) => RANK_NAMES[r] || String(r);

export const PlayingCard = ({ card, size = "md", onClick, playable, selected, dim, testId }) => {
  const red = SUIT_RED[card.suit];
  const sizes = {
    xs: "w-6 h-9 text-[9px] rounded",
    sm: "w-9 h-12 text-xs rounded",
    md: "w-12 h-[68px] sm:w-14 sm:h-20 text-sm sm:text-base rounded-md",
  };
  return (
    <button
      data-testid={testId}
      onClick={onClick}
      disabled={!onClick}
      className={`${sizes[size]} bg-white shrink-0 border flex flex-col items-center justify-center font-heading font-black select-none transition-all duration-150
        ${red ? "text-red-600" : "text-zinc-900"}
        ${playable ? "border-2 border-[#22C55E] -translate-y-2 shadow-[0_0_10px_rgba(34,197,94,0.6)]" : "border-zinc-300"}
        ${selected ? "!border-[#EC4899] border-2 -translate-y-3 shadow-[0_0_10px_rgba(236,72,153,0.7)]" : ""}
        ${dim ? "opacity-40" : ""}
        ${onClick ? "cursor-pointer active:scale-95" : ""}`}
    >
      <span className="leading-none">{rankName(card.rank)}</span>
      <span className="leading-none mt-0.5">{SUIT_SYMBOLS[card.suit]}</span>
    </button>
  );
};

export const CardBack = ({ size = "md" }) => {
  const sizes = { xs: "w-6 h-9 rounded", sm: "w-9 h-12 rounded", md: "w-12 h-[68px] sm:w-14 sm:h-20 rounded-md" };
  return (
    <div className={`${sizes[size]} shrink-0 bg-surface border-2 border-neon bg-[repeating-linear-gradient(45deg,transparent,transparent_6px,rgba(34,197,94,0.35)_6px,rgba(34,197,94,0.35)_8px)]`} />
  );
};
