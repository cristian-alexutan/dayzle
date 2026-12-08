"""Write operations and business rules for the stats app."""

from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from apps.common.time import ROMANIA_TZ
from apps.results.models import GameResult

from .models import PLATFORM, Streak


def counts_for_streaks(result: GameResult) -> bool:
    """Whether a finished game extends streaks: a daily game finished on its own puzzle day.

    Archive games, and a game finished after its day ended, don't count.
    """
    if result.status != GameResult.Status.COMPLETED or result.completed_at is None:
        return False
    finished_on = timezone.localtime(result.completed_at, ROMANIA_TZ).date()
    return not result.is_archive and finished_on == result.daily_puzzle.date


def _signed_in_player(result: GameResult):
    """The account the result was played with, or None for a guest.

    A signed-in player plays as their account's ``player_id`` (see ``get_guest_id``), so the
    result is found by that id even before it is linked to the user.
    """
    if result.user_id is not None:
        return result.user
    return get_user_model().objects.filter(player_id=result.guest_id).first()


def _extend(user, game: str, day: date) -> Streak:
    """Count ``day`` in one streak: one more after the day before, else a new streak of 1.

    A day already counted changes nothing, so finishing a second game the same day doesn't
    lengthen the platform streak. ``best`` follows ``current`` up and never goes down.
    """
    streak, _ = Streak.objects.get_or_create(user=user, game=game)
    streak = Streak.objects.select_for_update().get(pk=streak.pk)
    if streak.last_day is not None and streak.last_day >= day:
        return streak
    streak.current = streak.current + 1 if streak.last_day == day - timedelta(days=1) else 1
    streak.best = max(streak.best, streak.current)
    streak.last_day = day
    streak.save(update_fields=["current", "best", "last_day", "updated_at"])
    return streak


@transaction.atomic
def record_finished_game(result: GameResult) -> None:
    """Update the player's platform streak and the game's streak after a finished game.

    Only signed-in players have streaks, and only a game finished on its own puzzle day counts
    (``counts_for_streaks``). Solved, failed and given-up games all count as finished.
    """
    if not counts_for_streaks(result):
        return
    user = _signed_in_player(result)
    if user is None:
        return
    day = result.daily_puzzle.date
    _extend(user, result.daily_puzzle.game, day)
    _extend(user, PLATFORM, day)


def on_game_finished(sender, result: GameResult, **kwargs) -> None:
    """Receiver of ``results.signals.game_finished``."""
    record_finished_game(result)
