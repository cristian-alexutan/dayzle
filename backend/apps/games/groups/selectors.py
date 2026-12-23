"""Read queries for the Grupuri game app."""

from datetime import date

from apps.puzzles.exceptions import NoPuzzleError
from apps.puzzles.models import Game
from apps.puzzles.selectors import get_playable_puzzle
from apps.results.models import GameResult

from . import rules
from .models import GroupsPuzzle


def has_players(puzzle: GroupsPuzzle) -> bool:
    """Whether anyone has opened this board. From then on its groups must not change."""
    return GameResult.objects.filter(daily_puzzle_id=puzzle.daily_puzzle_id).exists()


def get_playable_groups_puzzle(day: date) -> GroupsPuzzle:
    """The day's board, or ``NoPuzzleError`` if the calendar entry has no complete board yet."""
    daily = get_playable_puzzle(Game.GROUPS, day)
    try:
        puzzle = (
            GroupsPuzzle.objects.select_related("daily_puzzle")
            .prefetch_related("groups")
            .get(daily_puzzle=daily)
        )
    except GroupsPuzzle.DoesNotExist:
        raise NoPuzzleError() from None
    if sorted(group.level for group in puzzle.groups.all()) != list(rules.LEVELS):
        raise NoPuzzleError()
    return puzzle
