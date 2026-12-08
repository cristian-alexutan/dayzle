"""Read queries for the results app."""

import uuid
from dataclasses import dataclass
from datetime import date, datetime

from apps.common.time import next_game_day_start, today_in_romania
from apps.puzzles.exceptions import NoPuzzleError
from apps.puzzles.models import DailyPuzzle, Game
from apps.puzzles.selectors import get_playable_puzzle

from .models import GameResult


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
    the game itself says when there is nothing to play. Only today can be asked about, like
    playing (``get_playable_puzzle``).
    """
    if game not in Game.values:
        raise NoPuzzleError()
    if day != today_in_romania():
        get_playable_puzzle(game, day)  # Raises the same error as playing that day would.
    puzzle = DailyPuzzle.objects.filter(game=game, date=day).first()
    result = get_result(guest_id, puzzle) if puzzle is not None else None
    return DailyStatus(
        status=result.status if result is not None else NOT_STARTED,
        next_puzzle_at=next_game_day_start(),
        result=result,
    )
