const COLOR_HEX = { red: "#EF4444", yellow: "#EAB308", green: "#22C55E", blue: "#3B82F6", wild: "#18181B" };
const VALUE_LABEL = { skip: "⦸", reverse: "⇄", draw2: "+2", wild: "★", wild4: "+4" };

export const unoColorHex = (c) => COLOR_HEX[c] || "#18181B";

export const UnoCard = ({ card, size = "md", onClick, playable, dim, testId }) => {
  const sizes = {
    sm: "w-10 h-14 text-sm rounded",
    md: "w-12 h-[68px] sm:w-14 sm:h-20 text-lg rounded-md",
    lg: "w-20 h-28 text-3xl rounded-lg",
  };
  const label = VALUE_LABEL[card.value] || card.value;
  const isWild = card.color === "wild";
  return (
    <button
      data-testid={testId}
      onClick={onClick}
      disabled={!onClick}
      className={`${sizes[size]} shrink-0 border-2 flex items-center justify-center font-heading font-black text-white select-none transition-all duration-150 relative overflow-hidden
        ${playable ? "border-white -translate-y-2 shadow-[0_0_12px_rgba(255,255,255,0.5)]" : "border-black/40"}
        ${dim ? "opacity-40" : ""}
        ${onClick ? "cursor-pointer active:scale-95" : ""}`}
      style={{ backgroundColor: COLOR_HEX[card.color] }}
    >
      {isWild && (
        <div className="absolute inset-0 grid grid-cols-2 grid-rows-2 opacity-70">
          <div style={{ background: COLOR_HEX.red }} />
          <div style={{ background: COLOR_HEX.blue }} />
          <div style={{ background: COLOR_HEX.yellow }} />
          <div style={{ background: COLOR_HEX.green }} />
        </div>
      )}
      <span className="relative z-10 drop-shadow-[1px_1px_0_rgba(0,0,0,0.8)]">{label}</span>
    </button>
  );
};
