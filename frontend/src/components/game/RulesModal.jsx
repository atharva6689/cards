import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { RULES, GAMES_META } from "@/data/rules";

export const RulesContent = ({ game }) => {
  const r = RULES[game];
  const Section = ({ title, children }) => (
    <div className="mb-5">
      <div className="neo-label mb-2" style={{ color: GAMES_META[game].color }}>{title}</div>
      {children}
    </div>
  );
  return (
    <div className="text-sm text-zinc-300 font-medium leading-relaxed" data-testid={`rules-content-${game}`}>
      <Section title="Objective"><p>{r.objective}</p></Section>
      <Section title="Setup"><p>{r.setup}</p></Section>
      <Section title="On your turn">
        <ul className="list-disc pl-5 space-y-1.5">{r.turns.map((t) => <li key={t}>{t}</li>)}</ul>
      </Section>
      <Section title="Special rules">
        <ul className="list-disc pl-5 space-y-1.5">{r.special.map((t) => <li key={t}>{t}</li>)}</ul>
      </Section>
      <Section title="Winning"><p>{r.win}</p></Section>
      <Section title="Scoring"><p>{r.scoring}</p></Section>
    </div>
  );
};

export const RulesModal = ({ game, trigger }) => (
  <Dialog>
    <DialogTrigger asChild>{trigger}</DialogTrigger>
    <DialogContent className="bg-surface border-2 border-zinc-700 rounded-none text-white max-h-[85dvh] overflow-y-auto max-w-lg">
      <DialogHeader>
        <DialogTitle className="font-heading font-black text-2xl uppercase tracking-tight">
          {GAMES_META[game].label} <span className="text-zinc-500 text-base">rules</span>
        </DialogTitle>
        <DialogDescription className="sr-only">How to play {GAMES_META[game].label}</DialogDescription>
      </DialogHeader>
      <RulesContent game={game} />
    </DialogContent>
  </Dialog>
);
