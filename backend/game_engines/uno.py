import random
from .common import GameError

COLORS = ["red", "yellow", "green", "blue"]
NUMBERS = [str(n) for n in range(10)]
ACTIONS = ["skip", "reverse", "draw2"]


def build_deck():
    deck = []
    for c in COLORS:
        deck.append({"color": c, "value": "0"})
        for v in NUMBERS[1:] + ACTIONS:
            deck.append({"color": c, "value": v})
            deck.append({"color": c, "value": v})
    for _ in range(4):
        deck.append({"color": "wild", "value": "wild"})
        deck.append({"color": "wild", "value": "wild4"})
    return deck


def card_points(card):
    if card["value"] in NUMBERS:
        return int(card["value"])
    if card["value"] in ACTIONS:
        return 20
    return 50


def uno_label(card):
    if card["color"] == "wild":
        return "Wild +4" if card["value"] == "wild4" else "Wild"
    names = {"skip": "Skip", "reverse": "Reverse", "draw2": "+2"}
    return f"{card['color'].capitalize()} {names.get(card['value'], card['value'])}"


class UnoGame:
    name = "uno"

    def __init__(self, players):
        self.players = [p["id"] for p in players]
        self.nick = {p["id"]: p["nickname"] for p in players}
        deck = build_deck()
        random.shuffle(deck)
        self.hands = {pid: [deck.pop() for _ in range(7)] for pid in self.players}
        first = deck.pop()
        while first["color"] == "wild" or first["value"] in ACTIONS:
            deck.insert(0, first)
            first = deck.pop()
        self.discard = [first]
        self.draw_pile = deck
        self.color = first["color"]
        self.value = first["value"]
        self.direction = 1
        self.turn = 0
        self.pending = False
        self.finished = []
        self.eliminated = []
        self.winner = None

    def _is_active(self, pid):
        return pid not in self.finished and pid not in self.eliminated

    def _active_count(self):
        return sum(1 for pid in self.players if self._is_active(pid))

    def playable(self, card):
        return card["color"] == "wild" or card["color"] == self.color or card["value"] == self.value

    def _step(self, k=1):
        n = len(self.players)
        i = self.turn
        steps = 0
        for _ in range(n * 2):
            i = (i + self.direction) % n
            if self._is_active(self.players[i]):
                steps += 1
                if steps >= k:
                    self.turn = i
                    return
        self.turn = i

    def _next_pid(self):
        n = len(self.players)
        i = self.turn
        for _ in range(n):
            i = (i + self.direction) % n
            if self._is_active(self.players[i]):
                return self.players[i]
        return self.players[self.turn]

    def _draw_cards(self, pid, n):
        drawn = []
        for _ in range(n):
            if not self.draw_pile:
                if len(self.discard) <= 1:
                    break
                top = self.discard.pop()
                self.draw_pile = self.discard
                random.shuffle(self.draw_pile)
                self.discard = [top]
            drawn.append(self.draw_pile.pop())
        self.hands[pid].extend(drawn)
        return drawn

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
        if t == "draw":
            if self.pending:
                raise GameError("You already drew — play it or pass")
            card = self._draw_cards(pid, 1)
            events = [f"{self.nick[pid]} drew a card"]
            if card and self.playable(card[0]):
                self.pending = True
            else:
                self._step(1)
            return events
        if t == "pass":
            if not self.pending:
                raise GameError("You must draw a card first")
            self.pending = False
            self._step(1)
            return [f"{self.nick[pid]} kept the drawn card"]
        raise GameError("Unknown action")

    def _play(self, pid, action):
        c = action.get("card") or {}
        card = {"color": c.get("color"), "value": str(c.get("value"))}
        if card not in self.hands[pid]:
            raise GameError("Card not in your hand")
        if not self.playable(card):
            raise GameError("Card doesn't match color or value")
        chosen = None
        if card["color"] == "wild":
            chosen = action.get("color")
            if chosen not in COLORS:
                raise GameError("Choose a color for the wild card")
        self.pending = False
        self.hands[pid].remove(card)
        self.discard.append(card)
        self.value = card["value"]
        self.color = chosen or card["color"]
        events = [f"{self.nick[pid]} played {uno_label(card)}"
                  + (f" → {chosen}" if chosen else "")]
        if not self.hands[pid]:
            self.finished.append(pid)
            events.append(f"{self.nick[pid]} finished #{len(self.finished)}!")
            if self._check_game_over(events):
                return events
            self._apply_effect(card["value"], events)
            return events
        if len(self.hands[pid]) == 1:
            events.append(f"UNO! {self.nick[pid]} has one card left!")
        self._apply_effect(card["value"], events)
        return events

    def _apply_effect(self, v, events):
        active_n = self._active_count()
        if v == "skip":
            events.append(f"{self.nick[self._next_pid()]} was skipped")
            self._step(2)
        elif v == "reverse":
            self.direction *= -1
            events.append("Direction reversed")
            if active_n > 2:
                self._step(1)
        elif v == "draw2":
            target = self._next_pid()
            self._draw_cards(target, 2)
            events.append(f"{self.nick[target]} draws 2 and is skipped")
            self._step(2)
        elif v == "wild4":
            target = self._next_pid()
            self._draw_cards(target, 4)
            events.append(f"{self.nick[target]} draws 4 and is skipped")
            self._step(2)
        else:
            self._step(1)

    def eliminate(self, pid):
        if pid not in self.players or not self._is_active(pid):
            return []
        self.eliminated.append(pid)
        self.hands[pid] = []
        events = [f"{self.nick[pid]} was removed from the game"]
        was_their_turn = self.players[self.turn] == pid
        if was_their_turn:
            self.pending = False
        if self._check_game_over(events):
            return events
        if was_their_turn:
            self._step(1)
        return events

    def scores(self):
        pts = {pid: 0 for pid in self.players}
        if self.winner:
            pts[self.winner] = sum(
                card_points(c) for pid in self.players
                if pid != self.winner and pid not in self.eliminated
                for c in self.hands[pid]
            )
        return pts

    def view(self, pid):
        return {
            "game": "uno",
            "hand": self.hands.get(pid, []),
            "turn": None if self.winner else self.players[self.turn],
            "players": [{"id": p, "nickname": self.nick[p], "cards": len(self.hands[p]),
                         "finished": p in self.finished, "eliminated": p in self.eliminated,
                         "rank": (self.finished.index(p) + 1) if p in self.finished else None}
                        for p in self.players],
            "top_card": self.discard[-1],
            "color": self.color,
            "direction": self.direction,
            "draw_count": len(self.draw_pile),
            "discard_count": len(self.discard),
            "pending": self.pending and self.players[self.turn] == pid,
        }
