"""Write operations and business rules for the results app."""

import hashlib
import logging
import uuid
from collections.abc import Callable
from datetime import date, datetime, timedelta
from typing import Any

from django.db import connection, transaction
from django.utils import timezone

from apps.common.time import today_in_romania
from apps.puzzles.models import DailyPuzzle
from apps.puzzles.selectors import get_playable_puzzle

from .exceptions import AlreadyPlayedError, NotStartedError
from .models import GameResult, PracticeGame
from .selectors import get_current_practice, get_result
from .signals import game_completed

logger = logging.getLogger(__name__)

# Only active time counts towards a result's duration. While a game is visible, the frontend
# sends a heartbeat every 15 seconds; a longer gap between two activities means the player left
# (closed or hid the page), so at most this much of it counts.
ACTIVITY_GAP_CAP = timedelta(seconds=30)


def start_or_resume(guest_id: uuid.UUID, puzzle: DailyPuzzle) -> GameResult:
    """Return the player's result for this puzzle, creating it when they first open it.

    Opening the game starts the clock. A completed result is returned as is; the game decides
    how to show it.
    """
    result, _ = GameResult.objects.get_or_create(
        guest_id=guest_id,
        daily_puzzle=puzzle,
        defaults={"is_archive": puzzle.date < today_in_romania()},
    )
    return result


def _lock_in_progress(result: GameResult) -> GameResult:
    locked = GameResult.objects.select_for_update().get(pk=result.pk)
    if locked.status == GameResult.Status.COMPLETED:
        raise AlreadyPlayedError()
    return locked


def _add_active_time(result: GameResult | PracticeGame, now: datetime) -> None:
    gap = min(max(now - result.last_active_at, timedelta(0)), ACTIVITY_GAP_CAP)
    result.active_ms += int(gap.total_seconds() * 1000)
    result.last_active_at = now


@transaction.atomic
def record_activity(result: GameResult) -> GameResult:
    """Count the time since the player's last activity (up to the cap) as active time."""
    locked = _lock_in_progress(result)
    _add_active_time(locked, timezone.now())
    locked.save(update_fields=["active_ms", "last_active_at", "updated_at"])
    return locked


def heartbeat(guest_id: uuid.UUID, game: str, day: date) -> GameResult:
    """Called by the frontend while a game is visible, so thinking time counts as active."""
    puzzle = get_playable_puzzle(game, day)
    result = get_result(guest_id, puzzle)
    if result is None:
        raise NotStartedError()
    return record_activity(result)


@transaction.atomic
def save_progress(result: GameResult, details: dict[str, Any]) -> GameResult:
    """Store the game's in-progress state (e.g. guesses so far) so a refresh can restore it."""
    locked = _lock_in_progress(result)
    _add_active_time(locked, timezone.now())
    locked.details = details
    locked.save(update_fields=["details", "active_ms", "last_active_at", "updated_at"])
    return locked


def _finish(
    result: GameResult, *, solved: bool, score: int, details: dict[str, Any] | None
) -> GameResult:
    locked = _lock_in_progress(result)
    now = timezone.now()
    _add_active_time(locked, now)
    locked.status = GameResult.Status.COMPLETED
    locked.completed_at = now
    locked.solved = solved
    locked.score = score
    locked.duration_ms = locked.active_ms
    if details is not None:
        locked.details = details
    return locked


@transaction.atomic
def complete(
    result: GameResult, *, solved: bool, score: int, details: dict[str, Any] | None = None
) -> GameResult:
    """Finish the game. The duration is the active play time measured on the server."""
    locked = _finish(result, solved=solved, score=score, details=details)
    locked.save()
    transaction.on_commit(lambda: _announce_completed(locked))
    return locked


@transaction.atomic
def give_up(
    result: GameResult,
    *,
    score: int,
    details: dict[str, Any] | None = None,
    record_duration: bool = True,
) -> GameResult:
    """End the game because the player gave up. The game then reveals its solution.

    A given-up game is finished like any other (``completed``, so it can't be played again
    that day, and it counts as played), but never solved. ``score`` is what the player had
    earned so far, decided by the game. A game whose score comes from its time (Logic) passes
    ``record_duration=False``, so the result has no solve time.
    """
    locked = _finish(result, solved=False, score=score, details=details)
    locked.given_up = True
    if not record_duration:
        locked.duration_ms = None
    locked.save()
    transaction.on_commit(lambda: _announce_completed(locked))
    return locked


def _announce_completed(result: GameResult) -> None:
    """Tell the other apps the game is finished, once the result is safely saved."""
    for receiver, outcome in game_completed.send_robust(sender=GameResult, result=result):
        if isinstance(outcome, Exception):
            logger.error("%r failed on a finished game", receiver, exc_info=outcome)


def _lock_player_practice(player_id: uuid.UUID, game: str) -> None:
    """Hold a lock on this player's practice of this game until the transaction ends, so two
    requests at once (two tabs, a double click) can't both start a practice."""
    digest = hashlib.blake2b(f"practice:{player_id}:{game}".encode(), digest_size=8).digest()
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(%s)", [int.from_bytes(digest, signed=True)])


ContentMaker = Callable[[PracticeGame | None], dict[str, Any]]


@transaction.atomic
def open_practice(player_id: uuid.UUID, game: str, make_content: ContentMaker) -> PracticeGame:
    """The player's current practice of the game, finished or not, or a new one if they have
    none. ``make_content`` gets the previous practice (here none) and returns what to play."""
    _lock_player_practice(player_id, game)
    current = get_current_practice(player_id, game)
    if current is not None:
        return current
    return PracticeGame.objects.create(player_id=player_id, game=game, content=make_content(None))


@transaction.atomic
def start_practice(player_id: uuid.UUID, game: str, make_content: ContentMaker) -> PracticeGame:
    """Start a new practice of the game; it becomes the current one. ``make_content`` gets the
    previous practice, if any, so the game can play something else."""
    _lock_player_practice(player_id, game)
    previous = get_current_practice(player_id, game)
    content = make_content(previous)
    return PracticeGame.objects.create(player_id=player_id, game=game, content=content)


def lock_practice_in_progress(practice: PracticeGame) -> PracticeGame:
    """Lock the practice for a move, inside a transaction. ``AlreadyPlayedError`` once it's
    finished. The other practice writes below expect a practice locked by this."""
    locked = PracticeGame.objects.select_for_update().get(pk=practice.pk)
    if locked.status == PracticeGame.Status.COMPLETED:
        raise AlreadyPlayedError()
    return locked


def save_practice_progress(practice: PracticeGame, details: dict[str, Any]) -> PracticeGame:
    _add_active_time(practice, timezone.now())
    practice.details = details
    practice.save(update_fields=["details", "active_ms", "last_active_at", "updated_at"])
    return practice


def complete_practice(
    practice: PracticeGame, *, solved: bool, score: int, details: dict[str, Any]
) -> PracticeGame:
    now = timezone.now()
    _add_active_time(practice, now)
    practice.status = PracticeGame.Status.COMPLETED
    practice.completed_at = now
    practice.duration_ms = practice.active_ms
    practice.solved = solved
    practice.score = score
    practice.details = details
    practice.save()
    return practice


def give_up_practice(
    practice: PracticeGame,
    *,
    score: int = 0,
    details: dict[str, Any] | None = None,
    record_duration: bool = True,
) -> PracticeGame:
    """End the practice unsolved because the player gave up; the game then shows its solution.
    ``record_duration=False`` leaves it without a solve time, as for a daily ``give_up``."""
    practice.given_up = True
    practice = complete_practice(
        practice,
        solved=False,
        score=score,
        details=practice.details if details is None else details,
    )
    if not record_duration:
        practice.duration_ms = None
        practice.save(update_fields=["duration_ms", "updated_at"])
    return practice


def practice_heartbeat(player_id: uuid.UUID, game: str) -> PracticeGame:
    """Like ``heartbeat``, for the player's current practice of a game that's timed (Logic)."""
    practice = get_current_practice(player_id, game)
    if practice is None:
        raise NotStartedError()
    with transaction.atomic():
        locked = lock_practice_in_progress(practice)
        _add_active_time(locked, timezone.now())
        locked.save(update_fields=["active_ms", "last_active_at", "updated_at"])
    return locked
