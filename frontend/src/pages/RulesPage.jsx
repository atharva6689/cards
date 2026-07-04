import { Link } from "react-router-dom";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { RULES, GAMES_META } from "@/data/rules";
import { RulesContent } from "@/components/game/RulesModal";
import { ArrowLeft } from "lucide-react";

export default function RulesPage() {
  return (
    <div className="max-w-2xl mx-auto px-6 py-8">
      <Link to="/" data-testid="rules-back-link" className="neo-label flex items-center gap-1.5 mb-8 hover:text-neon transition-colors">
        <ArrowLeft className="w-4 h-4" /> Back
      </Link>
      <h1 className="font-heading text-4xl sm:text-5xl font-black tracking-tighter mb-8">
        HOW TO <span className="text-neon">PLAY</span>
      </h1>
      <Tabs defaultValue="sevens">
        <TabsList className="w-full bg-surface border-2 border-zinc-800 rounded-none h-auto p-1 grid grid-cols-3">
          {Object.keys(RULES).map((g) => (
            <TabsTrigger
              key={g}
              value={g}
              data-testid={`rules-tab-${g}`}
              className="rounded-none font-heading font-bold uppercase text-xs sm:text-sm data-[state=active]:bg-neon data-[state=active]:text-black py-2.5"
            >
              {GAMES_META[g].label}
            </TabsTrigger>
          ))}
        </TabsList>
        {Object.keys(RULES).map((g) => (
          <TabsContent key={g} value={g} className="mt-6">
            <RulesContent game={g} />
          </TabsContent>
        ))}
      </Tabs>
    </div>
  );
}
