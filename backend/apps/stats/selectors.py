"""Read queries for the stats app."""

from dataclasses import dataclass
from datetime import date, timedelta

from apps.common.time import today_in_romania
from apps.puzzles.models import Game

from .models import PLATFORM, Streak


@dataclass(frozen=True)
class StreakValue:
    current: int = 0
    best: int = 0


@dataclass(frozen=True)
class UserStreaks:
    """The platform streak and one streak per game, keyed by game (``puzzles.models.Game``)."""

    platform: StreakValue
    games: dict[str, StreakValue]


def current_value(streak: Streak, today: date) -> int:
    """The streak's current value on ``today``.

    Today isn't over, so a streak whose last day was yesterday still runs: it only breaks once
    a whole day goes by without a counted game.
    """
    if streak.last_day is None or streak.last_day < today - timedelta(days=1):
        return 0
    return streak.current


def get_user_streaks(user) -> UserStreaks:
    """The user's platform streak and per-game streaks; 0 and 0 for any never started."""
    today = today_in_romania()
    values = {
        streak.game: StreakValue(current=current_value(streak, today), best=streak.best)
        for streak in Streak.objects.filter(user=user)
    }
    return UserStreaks(
        platform=values.get(PLATFORM, StreakValue()),
        games={game: values.get(game, StreakValue()) for game in Game.values},
    )
