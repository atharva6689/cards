class GameError(Exception):
    pass


SUITS = ["H", "D", "C", "S"]
SUIT_SYMBOLS = {"H": "♥", "D": "♦", "C": "♣", "S": "♠"}
RANK_NAMES = {1: "A", 2: "2", 3: "3", 4: "4", 5: "5", 6: "6", 7: "7",
              8: "8", 9: "9", 10: "10", 11: "J", 12: "Q", 13: "K"}


def card_label(card):
    return f"{RANK_NAMES[card['rank']]}{SUIT_SYMBOLS[card['suit']]}"


def full_deck():
    return [{"suit": s, "rank": r} for s in SUITS for r in range(1, 14)]
