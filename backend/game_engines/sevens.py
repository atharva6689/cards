import random
from .common import GameError, SUITS, card_label, full_deck


class SevensGame:
    name = "sevens"

    def __init__(self, players):
        self.players = [p["id"] for p in players]
        self.nick = {p["id"]: p["nickname"] for p in players}
        deck = full_deck()
        random.shuffle(deck)
        self.hands = {pid: [] for pid in self.players}
        for i, c in enumerate(deck):
            self.hands[self.players[i % len(self.players)]].append(c)
        for h in self.hands.values():
            h.sort(key=lambda c: (SUITS.index(c["suit"]), c["rank"]))
        self.layout = {s: None for s in SUITS}
        self.turn = next(i for i, pid in enumerate(self.players)
                         if {"suit": "H", "rank": 7} in self.hands[pid])
        self.finished = []
        self.eliminated = []
        self.winner = None

    def _is_active(self, pid):
        return pid not in self.finished and pid not in self.eliminated

    def _active_count(self):
        return sum(1 for pid in self.players if self._is_active(pid))

    def playable(self, card):
        lay = self.layout[card["suit"]]
        if lay is None:
            return card["rank"] == 7
        return card["rank"] == lay[0] - 1 or card["rank"] == lay[1] + 1

    def has_move(self, pid):
        return any(self.playable(c) for c in self.hands[pid])

    def _next(self):
        n = len(self.players)
        i = self.turn
        for _ in range(n):
            i = (i + 1) % n
            if self._is_active(self.players[i]):
                self.turn = i
                return

    def _check_game_over(self):
        if self._active_count() <= 1:
            if self.finished:
                self.winner = self.finished[0]
            else:
                remaining = [p for p in self.players if self._is_active(p)]
                if remaining:
                    self.winner = remaining[0]
            return True
        return False

    def act(self, pid, action):
        if self.winner:
            raise GameError("Game is over")
        if self.players[self.turn] != pid:
            raise GameError("Not your turn")
        t = action.get("type")
        if t == "play":
            return self._play(pid, action.get("card") or {})
        if t == "pass":
            return self._pass(pid)
        raise GameError("Unknown action")

    def _play(self, pid, c):
        card = {"suit": c.get("suit"), "rank": int(c.get("rank", 0))}
        if card not in self.hands[pid]:
            raise GameError("Card not in your hand")
        if not self.playable(card):
            raise GameError("Invalid move — card must extend a sequence")
        self.hands[pid].remove(card)
        self._place(card)
        events = [f"{self.nick[pid]} played {card_label(card)}"]
        if not self.hands[pid]:
            self.finished.append(pid)
            events.append(f"{self.nick[pid]} finished #{len(self.finished)}!")
            if self._check_game_over():
                events.append(f"Game over — {self.nick[self.winner]} wins!")
                return events
        self._next()
        return events

    def _place(self, card):
        lay = self.layout[card["suit"]]
        if lay is None:
            self.layout[card["suit"]] = [7, 7]
        elif card["rank"] < lay[0]:
            lay[0] = card["rank"]
        else:
            lay[1] = card["rank"]

    def _pass(self, pid):
        if self.has_move(pid):
            raise GameError("You have a playable card — you can't pass")
        self._next()
        return [f"{self.nick[pid]} passed"]

    def eliminate(self, pid):
        if pid not in self.players or not self._is_active(pid):
            return []
        self.eliminated.append(pid)
        self.hands[pid] = []
        events = [f"{self.nick[pid]} was removed from the game"]
        was_their_turn = self.players[self.turn] == pid
        if self._check_game_over():
            events.append(f"Game over — {self.nick[self.winner]} wins!")
            return events
        if was_their_turn:
            self._next()
        return events

    def scores(self):
        pts = {pid: 0 for pid in self.players}
        if self.winner:
            pts[self.winner] = sum(
                c["rank"] for pid in self.players
                if pid != self.winner and pid not in self.eliminated
                for c in self.hands[pid]
            )
        return pts

    def view(self, pid):
        my_turn = (not self.winner and self.players[self.turn] == pid
                   and self._is_active(pid))
        return {
            "game": "sevens",
            "hand": self.hands.get(pid, []),
            "turn": None if self.winner else self.players[self.turn],
            "players": [{"id": p, "nickname": self.nick[p], "cards": len(self.hands[p]),
                         "finished": p in self.finished, "eliminated": p in self.eliminated,
                         "rank": (self.finished.index(p) + 1) if p in self.finished else None}
                        for p in self.players],
            "layout": self.layout,
            "can_pass": my_turn and not self.has_move(pid),
        }
