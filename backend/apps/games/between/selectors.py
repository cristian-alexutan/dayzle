"""Read queries for the Between game app."""

from dataclasses import dataclass
from datetime import date

from apps.common.time import today_in_romania
from apps.puzzles.exceptions import NoPuzzleError
from apps.puzzles.models import Game
from apps.puzzles.selectors import get_playable_puzzle

from . import rules
from .models import BetweenPuzzle, DictionaryWord


@dataclass(frozen=True)
class Secret:
    """A secret word and the two words the game starts from."""

    answer: DictionaryWord
    start: DictionaryWord
    end: DictionaryWord


def get_playable_between_puzzle(day: date) -> BetweenPuzzle:
    """The day's puzzle, or ``NoPuzzleError`` if the calendar entry has no secret yet."""
    puzzle = get_playable_puzzle(Game.BETWEEN, day)
    try:
        return BetweenPuzzle.objects.select_related("answer", "daily_puzzle").get(
            daily_puzzle=puzzle
        )
    except BetweenPuzzle.DoesNotExist:
        raise NoPuzzleError() from None


def find_word(text: str) -> DictionaryWord | None:
    return DictionaryWord.objects.filter(text=text).first()


def _closest_lemma(rank: int) -> DictionaryWord:
    """The dictionary form nearest to a place in the dictionary: inflected forms such as
    "furunculozele" make poor starting words."""
    lemmas = DictionaryWord.objects.filter(is_lemma=True)
    before = lemmas.filter(rank__lte=rank).order_by("-rank").first()
    after = lemmas.filter(rank__gt=rank).order_by("rank").first()
    candidates = [word for word in (before, after) if word is not None]
    return min(candidates, key=lambda word: abs(word.rank - rank))


def get_secret(answer: DictionaryWord) -> Secret:
    """The secret with its starting words, about ``rules.RANGE_SIDE`` words away on each side."""
    return Secret(
        answer=answer,
        start=_closest_lemma(answer.rank - rules.RANGE_SIDE),
        end=_closest_lemma(answer.rank + rules.RANGE_SIDE),
    )


def pick_unused_answer() -> DictionaryWord | None:
    """A random secret never used for a day, or any secret once all have been used."""
    answers = DictionaryWord.objects.filter(is_answer=True).order_by("?")
    return answers.filter(puzzles__isnull=True).first() or answers.first()


def pick_practice_answer(exclude: str | None = None) -> DictionaryWord:
    """A random secret for practice: never a daily one from today on, so practice can't spoil
    it, nor ``exclude``. Falls back to any secret if there is nothing else."""
    answers = DictionaryWord.objects.filter(is_answer=True).order_by("?")
    upcoming = BetweenPuzzle.objects.filter(daily_puzzle__date__gte=today_in_romania())
    fresh = answers.exclude(pk__in=upcoming.values("answer")).exclude(text=exclude)
    answer = fresh.first() or answers.exclude(text=exclude).first() or answers.first()
    if answer is None:
        raise NoPuzzleError()
    return answer


def other_days_with_answer(puzzle: BetweenPuzzle) -> list[date]:
    """The other days with the same secret."""
    return list(
        BetweenPuzzle.objects.filter(answer=puzzle.answer)
        .exclude(pk=puzzle.pk)
        .order_by("daily_puzzle__date")
        .values_list("daily_puzzle__date", flat=True)
    )
