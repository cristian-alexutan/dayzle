"""Database models for the stats app."""

from django.conf import settings
from django.db import models

from apps.common.models import TimeStampedModel

# The ``Streak.game`` of the platform streak: days with at least one daily game finished.
PLATFORM = "platform"


class Streak(TimeStampedModel):
    """A signed-in user's streak: the platform streak, or one game's streak.

    ``current`` is stored as of ``last_day``, the last day that counted. It is only still running
    while ``last_day`` is today or yesterday (see ``selectors.current_value``); a missed day
    makes it 0 when it's read, and the next counted day starts it again from 1. ``best`` never
    goes down.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="streaks"
    )
    # A game key (``puzzles.models.Game``) or ``PLATFORM``.
    game = models.CharField(max_length=16)
    current = models.PositiveIntegerField(default=0)
    best = models.PositiveIntegerField(default=0)
    last_day = models.DateField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "game"], name="one_streak_per_user_and_game"),
        ]

    def __str__(self) -> str:
        return f"{self.user} {self.game}: {self.current} (best {self.best})"


class GameStats(TimeStampedModel):
    """A signed-in user's running totals for one game, over every finished game.

    Daily and archive games both count, and so do failed and given-up ones. The totals are
    shared by all games; each game reads the ones it needs (``selectors.get_user_game_stats``):

    - ``solved``: games with ``GameResult.solved``: Word wins, Math exact solves, Trivia perfect
      quizzes.
    - ``score_total`` / ``score_best``: sums and best of ``GameResult.score`` (Trivia's in half
      points).
    - ``measure_*``: a number measured on solved games only: the attempts of a won Word game,
      the solve time in ms of a Logic game. ``measure_best`` is the smallest.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="game_stats"
    )
    game = models.CharField(max_length=16)
    played = models.PositiveIntegerField(default=0)
    solved = models.PositiveIntegerField(default=0)
    score_total = models.BigIntegerField(default=0)
    score_best = models.IntegerField(null=True, blank=True)
    measure_total = models.BigIntegerField(default=0)
    measure_count = models.PositiveIntegerField(default=0)
    measure_best = models.BigIntegerField(null=True, blank=True)

    class Meta:
        verbose_name_plural = "game stats"
        constraints = [
            models.UniqueConstraint(fields=["user", "game"], name="one_stats_per_user_and_game"),
        ]

    def __str__(self) -> str:
        return f"{self.user} {self.game}: {self.played} played"
