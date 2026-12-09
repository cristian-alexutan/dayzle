"""Read queries for the results app."""

import uuid

from django.db.models import Q, QuerySet

from apps.puzzles.models import DailyPuzzle

from .models import GameResult, PracticeGame


def get_result(guest_id: uuid.UUID, puzzle: DailyPuzzle) -> GameResult | None:
    return GameResult.objects.filter(guest_id=guest_id, daily_puzzle=puzzle).first()


def daily_results() -> QuerySet[GameResult]:
    """Results of the daily puzzle, played on its own day.

    Streaks and the daily leaderboards read from this, so archive games never count towards
    them. Stats use ``GameResult.objects`` as is: archive games count there.
    """
    return GameResult.objects.filter(is_archive=False)


def user_results(user) -> QuerySet[GameResult]:
    """Every result of a signed-in user.

    A game played while signed in is stored under the account's ``player_id``, and only linked
    to the user later (see ``accounts.services.claim_guest_results``), so both count.
    """
    return GameResult.objects.filter(Q(user=user) | Q(guest_id=user.player_id))


def get_current_practice(player_id: uuid.UUID, game: str) -> PracticeGame | None:
    """The player's latest practice of this game, finished or not."""
    return (
        PracticeGame.objects.filter(player_id=player_id, game=game)
        .order_by("-created_at", "-pk")
        .first()
    )
