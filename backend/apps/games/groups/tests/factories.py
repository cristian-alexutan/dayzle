import factory

from apps.games.groups.models import GroupsPuzzle
from apps.games.groups.services import create_puzzle
from apps.puzzles.models import Game
from apps.puzzles.tests.factories import DailyPuzzleFactory

BOARD = [
    ("Râuri", ["OLT", "MUREȘ", "SIRET", "PRUT"]),
    ("Instrumente", ["NAI", "CIMPOI", "ȚAMBAL", "CAVAL"]),
    ("Mâncăruri", ["SARMALE", "MICI", "COZONAC", "MĂMĂLIGĂ"]),
    ("___ de mare", ["CAL", "STEA", "ARICI", "LUP"]),
]


def words_of(level: int) -> list[str]:
    return list(BOARD[level - 1][1])


class GroupsPuzzleFactory(factory.django.DjangoModelFactory):
    """A board with the groups of ``BOARD``."""

    class Meta:
        model = GroupsPuzzle

    daily_puzzle = factory.SubFactory(DailyPuzzleFactory, game=Game.GROUPS)

    @classmethod
    def _create(cls, model_class, daily_puzzle, **kwargs):
        return create_puzzle(daily_puzzle, BOARD)
