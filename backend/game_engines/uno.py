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
        self.winner = None

    def playable(self, card):
        return card["color"] == "wild" or card["color"] == self.color or card["value"] == self.value

    def _step(self, k=1):
        self.turn = (self.turn + self.direction * k) % len(self.players)

    def _next_pid(self):
        return self.players[(self.turn + self.direction) % len(self.players)]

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
            self.winner = pid
            events.append(f"{self.nick[pid]} wins the round!")
            return events
        if len(self.hands[pid]) == 1:
            events.append(f"UNO! {self.nick[pid]} has one card left!")
        self._apply_effect(card["value"], events)
        return events

    def _apply_effect(self, v, events):
        n = len(self.players)
        if v == "skip":
            events.append(f"{self.nick[self._next_pid()]} was skipped")
            self._step(2)
        elif v == "reverse":
            self.direction *= -1
            events.append("Direction reversed")
            if n > 2:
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

    def scores(self):
        pts = {pid: 0 for pid in self.players}
        pts[self.winner] = sum(card_points(c) for pid in self.players if pid != self.winner
                               for c in self.hands[pid])
        return pts

    def view(self, pid):
        return {
            "game": "uno",
            "hand": self.hands.get(pid, []),
            "turn": None if self.winner else self.players[self.turn],
            "players": [{"id": p, "nickname": self.nick[p], "cards": len(self.hands[p])}
                        for p in self.players],
            "top_card": self.discard[-1],
            "color": self.color,
            "direction": self.direction,
            "draw_count": len(self.draw_pile),
            "discard_count": len(self.discard),
            "pending": self.pending and self.players[self.turn] == pid,
        }
