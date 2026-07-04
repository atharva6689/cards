from .common import GameError
from .sevens import SevensGame
from .bluff import BluffGame
from .uno import UnoGame

GAMES = {
    "sevens": {"label": "Sevens / Badam Satti", "min_players": 2, "max_players": 8},
    "bluff": {"label": "Bluff Master", "min_players": 2, "max_players": 10},
    "uno": {"label": "UNO", "min_players": 2, "max_players": 10},
}

_ENGINES = {"sevens": SevensGame, "bluff": BluffGame, "uno": UnoGame}


def create_engine(game, players):
    return _ENGINES[game](players)
