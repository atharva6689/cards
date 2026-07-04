import random
from .common import GameError, RANK_NAMES, card_label, full_deck


class BluffGame:
    name = "bluff"

    def __init__(self, players):
        self.players = [p["id"] for p in players]
        self.nick = {p["id"]: p["nickname"] for p in players}
        deck = full_deck()
        random.shuffle(deck)
        self.hands = {pid: [] for pid in self.players}
        for i, c in enumerate(deck):
            self.hands[self.players[i % len(self.players)]].append(c)
        for h in self.hands.values():
            h.sort(key=lambda c: (c["rank"], c["suit"]))
        self.pile = []
        self.current_rank = None
        self.turn = 0
        self.pending_winner = None
        self.winner = None

    def _advance(self):
        i = self.turn
        for _ in range(len(self.players)):
            i = (i + 1) % len(self.players)
            if self.hands[self.players[i]]:
                self.turn = i
                return

    def act(self, pid, action):
        if self.winner:
            raise GameError("Game is over")
        if self.players[self.turn] != pid:
            raise GameError("Not your turn")
        t = action.get("type")
        if t == "play":
            return self._play(pid, action)
        if t == "challenge":
            return self._challenge(pid)
        if t == "pass":
            return self._pass(pid)
        raise GameError("Unknown action")

    def _validate_play(self, pid, action):
        cards = [{"suit": c.get("suit"), "rank": int(c.get("rank", 0))}
                 for c in (action.get("cards") or [])]
        rank = int(action.get("rank") or 0)
        if not 1 <= len(cards) <= 4:
            raise GameError("Play 1 to 4 cards")
        if self.current_rank is not None and rank != self.current_rank:
            raise GameError(f"You must claim {RANK_NAMES[self.current_rank]}s this round")
        if not 1 <= rank <= 13:
            raise GameError("Pick a rank to claim")
        temp = list(self.hands[pid])
        for c in cards:
            if c not in temp:
                raise GameError("Card not in your hand")
            temp.remove(c)
        return cards, rank, temp

    def _play(self, pid, action):
        cards, rank, remaining = self._validate_play(pid, action)
        self.hands[pid] = remaining
        if self.pending_winner and self.pending_winner != pid:
            self.winner = self.pending_winner
            return [f"{self.nick[pid]} played over the claim — {self.nick[self.winner]} wins!"]
        self.pile.append({"pid": pid, "rank": rank, "cards": cards})
        self.current_rank = rank
        events = [f"{self.nick[pid]} claims {len(cards)} × {RANK_NAMES[rank]}"]
        if not self.hands[pid]:
            self.pending_winner = pid
            events.append(f"{self.nick[pid]} is out of cards! Challenge now or they win!")
        self._advance()
        return events

    def _challenge(self, pid):
        if not self.pile:
            raise GameError("Nothing to challenge")
        last = self.pile[-1]
        if last["pid"] == pid:
            raise GameError("You can't challenge yourself")
        truth = all(c["rank"] == last["rank"] for c in last["cards"])
        pile_cards = [c for play in self.pile for c in play["cards"]]
        revealed = ", ".join(card_label(c) for c in last["cards"])
        if truth:
            if last["pid"] == self.pending_winner:
                self.winner = self.pending_winner
                return [f"Challenge FAILED — cards were real ({revealed}). {self.nick[self.winner]} wins!"]
            self.hands[pid].extend(pile_cards)
            self.hands[pid].sort(key=lambda c: (c["rank"], c["suit"]))
            next_leader = last["pid"]
            events = [f"{self.nick[pid]} challenged — cards were REAL ({revealed})! "
                      f"{self.nick[pid]} picks up {len(pile_cards)} cards"]
        else:
            self.hands[last["pid"]].extend(pile_cards)
            self.hands[last["pid"]].sort(key=lambda c: (c["rank"], c["suit"]))
            self.pending_winner = None
            next_leader = pid
            events = [f"{self.nick[pid]} challenged — it was a BLUFF ({revealed})! "
                      f"{self.nick[last['pid']]} picks up {len(pile_cards)} cards"]
        self.pile = []
        self.current_rank = None
        self.turn = self.players.index(next_leader)
        return events

    def _pass(self, pid):
        if not self.pile:
            raise GameError("Pile is empty — you must play and claim a rank")
        events = [f"{self.nick[pid]} passed"]
        last_pid = self.pile[-1]["pid"]
        i = self.turn
        while True:
            i = (i + 1) % len(self.players)
            p = self.players[i]
            if p == last_pid:
                if p == self.pending_winner:
                    self.winner = p
                    events.append(f"Everyone passed — {self.nick[p]} wins!")
                    return events
                self.pile = []
                self.current_rank = None
                self.turn = i
                events.append(f"Everyone passed — pile discarded. {self.nick[p]} starts a new round")
                return events
            if self.hands[p]:
                self.turn = i
                return events

    def scores(self):
        pts = {pid: 0 for pid in self.players}
        pts[self.winner] = sum(len(self.hands[pid]) for pid in self.players if pid != self.winner)
        return pts

    def view(self, pid):
        last = self.pile[-1] if self.pile else None
        return {
            "game": "bluff",
            "hand": self.hands.get(pid, []),
            "turn": None if self.winner else self.players[self.turn],
            "players": [{"id": p, "nickname": self.nick[p], "cards": len(self.hands[p])}
                        for p in self.players],
            "pile_count": sum(len(pl["cards"]) for pl in self.pile),
            "current_rank": self.current_rank,
            "last_claim": ({"pid": last["pid"], "nickname": self.nick[last["pid"]],
                            "rank": last["rank"], "count": len(last["cards"])} if last else None),
            "pending_winner": self.pending_winner,
        }
