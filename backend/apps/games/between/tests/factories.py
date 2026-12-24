import factory

from apps.games.between.models import BetweenPuzzle, DictionaryWord
from apps.puzzles.models import Game
from apps.puzzles.tests.factories import DailyPuzzleFactory


class BetweenPuzzleFactory(factory.django.DjangoModelFactory):
    """A day whose secret is a word of the test dictionary (see ``conftest.py``)."""

    class Meta:
        model = BetweenPuzzle

    class Params:
        word = "floare"

    daily_puzzle = factory.SubFactory(DailyPuzzleFactory, game=Game.BETWEEN)
    answer = factory.LazyAttribute(lambda o: DictionaryWord.objects.get(text=o.word))
