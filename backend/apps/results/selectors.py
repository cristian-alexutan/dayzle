"""Read queries for the results app."""

import uuid
from dataclasses import dataclass
from datetime import date, datetime

from django.db.models import Q, QuerySet

from apps.common.time import next_game_day_start, today_in_romania
from apps.puzzles.exceptions import NoPuzzleError
from apps.puzzles.models import DailyPuzzle, Game
from apps.puzzles.selectors import get_playable_puzzle

from .models import GameResult, PracticeGame


def get_result(guest_id: uuid.UUID, puzzle: DailyPuzzle) -> GameResult | None:
    return GameResult.objects.filter(guest_id=guest_id, daily_puzzle=puzzle).first()


@dataclass(frozen=True)
class DailyStatus:
    """Where a player is with one game's daily puzzle, read without starting it."""

    # ``not_started``, or a ``GameResult.Status`` value.
    status: str
    next_puzzle_at: datetime
    result: GameResult | None = None


NOT_STARTED = "not_started"


def get_daily_status(guest_id: uuid.UUID, game: str, day: date) -> DailyStatus:
    """The player's status for a game's puzzle, for its landing page.

    Unlike opening the game, this never starts the clock or creates the day's puzzle (the
    GeoGuesser makes its day on first open), so a day with no puzzle yet is ``not_started``:
    the game itself says when there is nothing to play. A past day is an archive puzzle, open
    only to subscribers like playing it (``puzzles.permissions.ArchiveAccess``, applied to
    every view); a future day is missing.
    """
    if game not in Game.values:
        raise NoPuzzleError()
    if day != today_in_romania():
        get_playable_puzzle(game, day)  # A future or missing day: the same 404 as playing it.
    puzzle = DailyPuzzle.objects.filter(game=game, date=day).first()
    result = get_result(guest_id, puzzle) if puzzle is not None else None
    return DailyStatus(
        status=result.status if result is not None else NOT_STARTED,
        next_puzzle_at=next_game_day_start(),
        result=result,
    )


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
