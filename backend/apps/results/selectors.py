"""Read queries for the results app."""

import uuid

from django.db.models import QuerySet

from apps.puzzles.models import DailyPuzzle

from .models import GameResult


def get_result(guest_id: uuid.UUID, puzzle: DailyPuzzle) -> GameResult | None:
    return GameResult.objects.filter(guest_id=guest_id, daily_puzzle=puzzle).first()


def daily_results() -> QuerySet[GameResult]:
    """Results of the daily puzzle, played on its own day.

    Streaks and the daily leaderboards read from this, so archive games never count towards
    them. Stats use ``GameResult.objects`` as is: archive games count there.
    """
    return GameResult.objects.filter(is_archive=False)
