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


def serialize_engine(engine):
    return {"game": engine.name, "state": dict(engine.__dict__)}


def restore_engine(data):
    cls = _ENGINES[data["game"]]
    obj = cls.__new__(cls)
    obj.__dict__.update(data["state"])
    return obj
