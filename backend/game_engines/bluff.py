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
        self.finished = []
        self.eliminated = []
        self.winner = None

    def _is_active(self, pid):
        return pid not in self.finished and pid not in self.eliminated

    def _active_count(self):
        return sum(1 for pid in self.players if self._is_active(pid))

    def _advance(self):
        n = len(self.players)
        i = self.turn
        for _ in range(n):
            i = (i + 1) % n
            pid = self.players[i]
            if self._is_active(pid) and self.hands[pid]:
                self.turn = i
                return

    def _set_turn_to(self, pid):
        self.turn = self.players.index(pid)
        if not (self._is_active(pid) and self.hands[pid]):
            self._advance()

    def _finish(self, pid, events):
        if pid in self.finished or pid in self.eliminated:
            return
        self.finished.append(pid)
        self.pending_winner = None
        events.append(f"{self.nick[pid]} finished #{len(self.finished)}!")

    def _check_game_over(self, events):
        if self._active_count() <= 1:
            if self.finished:
                self.winner = self.finished[0]
            else:
                remaining = [p for p in self.players if self._is_active(p)]
                if remaining:
                    self.winner = remaining[0]
            if self.winner:
                events.append(f"Game over — {self.nick[self.winner]} wins!")
            return True
        return False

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
        events = []
        # Playing over a pending finisher confirms them
        if self.pending_winner and self.pending_winner != pid:
            self._finish(self.pending_winner, events)
        self.pile.append({"pid": pid, "rank": rank, "cards": cards})
        self.current_rank = rank
        events.append(f"{self.nick[pid]} claims {len(cards)} × {RANK_NAMES[rank]}")
        if not self.hands[pid]:
            self.pending_winner = pid
            events.append(f"{self.nick[pid]} is out of cards! Challenge now or they finish!")
        if self._check_game_over(events):
            return events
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
        events = []
        if truth:
            events.append(f"{self.nick[pid]} challenged — cards were REAL ({revealed})!")
            if last["pid"] == self.pending_winner:
                # Finisher's claim was real → they finish
                self._finish(last["pid"], events)
                self.pile = []
                self.current_rank = None
                if self._check_game_over(events):
                    return events
                self._set_turn_to(last["pid"])
                return events
            self.hands[pid].extend(pile_cards)
            self.hands[pid].sort(key=lambda c: (c["rank"], c["suit"]))
            events.append(f"{self.nick[pid]} picks up {len(pile_cards)} cards")
            next_leader = last["pid"]
        else:
            self.hands[last["pid"]].extend(pile_cards)
            self.hands[last["pid"]].sort(key=lambda c: (c["rank"], c["suit"]))
            if self.pending_winner == last["pid"]:
                self.pending_winner = None
            next_leader = pid
            events.append(f"{self.nick[pid]} challenged — it was a BLUFF ({revealed})! "
                          f"{self.nick[last['pid']]} picks up {len(pile_cards)} cards")
        self.pile = []
        self.current_rank = None
        if self._check_game_over(events):
            return events
        self._set_turn_to(next_leader)
        return events

    def _pass(self, pid):
        if not self.pile:
            raise GameError("Pile is empty — you must play and claim a rank")
        events = [f"{self.nick[pid]} passed"]
        last_pid = self.pile[-1]["pid"]
        n = len(self.players)
        i = self.turn
        for _ in range(n):
            i = (i + 1) % n
            p = self.players[i]
            if p == last_pid:
                # Loop back to last claimer → round ends
                if self.pending_winner == p:
                    self._finish(p, events)
                    self.pile = []
                    self.current_rank = None
                    if self._check_game_over(events):
                        return events
                    self._set_turn_to(p)
                    return events
                self.pile = []
                self.current_rank = None
                self.turn = i
                events.append(f"Everyone passed — pile discarded. {self.nick[p]} starts a new round")
                return events
            if self._is_active(p) and self.hands[p]:
                self.turn = i
                return events
        return events

    def eliminate(self, pid):
        if pid not in self.players or not self._is_active(pid):
            return []
        self.eliminated.append(pid)
        # Void their cards (removed from play)
        self.hands[pid] = []
        # If they were the pending finisher, cancel
        if self.pending_winner == pid:
            self.pending_winner = None
        # If they had the last claim, discard pile (nothing to challenge back to them)
        if self.pile and self.pile[-1]["pid"] == pid:
            self.pile = []
            self.current_rank = None
        events = [f"{self.nick[pid]} was removed from the game"]
        was_their_turn = self.players[self.turn] == pid
        if self._check_game_over(events):
            return events
        if was_their_turn:
            self._advance()
        return events

    def scores(self):
        pts = {pid: 0 for pid in self.players}
        if self.winner:
            pts[self.winner] = sum(
                len(self.hands[pid]) for pid in self.players
                if pid != self.winner and pid not in self.eliminated
            )
        return pts

    def view(self, pid):
        last = self.pile[-1] if self.pile else None
        return {
            "game": "bluff",
            "hand": self.hands.get(pid, []),
            "turn": None if self.winner else self.players[self.turn],
            "players": [{"id": p, "nickname": self.nick[p], "cards": len(self.hands[p]),
                         "finished": p in self.finished, "eliminated": p in self.eliminated,
                         "rank": (self.finished.index(p) + 1) if p in self.finished else None}
                        for p in self.players],
            "pile_count": sum(len(pl["cards"]) for pl in self.pile),
            "current_rank": self.current_rank,
            "last_claim": ({"pid": last["pid"], "nickname": self.nick[last["pid"]],
                            "rank": last["rank"], "count": len(last["cards"])} if last else None),
            "pending_winner": self.pending_winner,
        }
