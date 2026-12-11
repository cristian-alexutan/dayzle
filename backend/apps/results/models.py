"""Database models for the results app."""

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.common.models import TimeStampedModel
from apps.puzzles.models import DailyPuzzle, Game


class GameResult(TimeStampedModel):
    """One player's attempt at one daily puzzle, from start to finish.

    Shared by all games. Ranking uses ``score`` (higher is better) and then ``duration_ms``;
    anything game-specific goes in ``details``. ``duration_ms`` is active play time, not the
    wall-clock time since ``started_at``: see ``services.ACTIVITY_GAP_CAP``.

    A game the player gave up is ``completed`` too (it was played and can't be played again),
    with ``given_up`` set and ``solved`` false: see ``services.give_up``.
    """

    class Status(models.TextChoices):
        IN_PROGRESS = "in_progress", "In progress"
        COMPLETED = "completed", "Completed"

    daily_puzzle = models.ForeignKey(DailyPuzzle, on_delete=models.PROTECT, related_name="results")
    guest_id = models.UUIDField(null=True, blank=True)
    # Unused until login exists; results then belong to a user instead of a guest.
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE
    )
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.IN_PROGRESS)
    started_at = models.DateTimeField(default=timezone.now)
    completed_at = models.DateTimeField(null=True, blank=True)
    solved = models.BooleanField(default=False)
    given_up = models.BooleanField(default=False)
    score = models.IntegerField(default=0)
    duration_ms = models.PositiveIntegerField(null=True, blank=True)
    # Active play time so far, and when the player was last active (heartbeat, move or finish).
    active_ms = models.PositiveIntegerField(default=0)
    last_active_at = models.DateTimeField(default=timezone.now)
    is_archive = models.BooleanField(default=False)
    details = models.JSONField(default=dict, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(guest_id__isnull=False) | Q(user__isnull=False),
                name="result_has_player",
            ),
            models.UniqueConstraint(
                fields=["guest_id", "daily_puzzle"],
                condition=Q(guest_id__isnull=False),
                name="one_result_per_guest_per_puzzle",
            ),
            models.UniqueConstraint(
                fields=["user", "daily_puzzle"],
                condition=Q(user__isnull=False),
                name="one_result_per_user_per_puzzle",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.daily_puzzle} ({self.get_status_display()})"


class PracticeGame(TimeStampedModel):
    """One practice round of a game, for a subscriber. Apart from ``GameResult`` on purpose:
    practice never counts for play-once, leaderboards, stats or streaks.

    ``content`` is what the server picked to play (e.g. the answer) and is never sent;
    ``details`` is the player's progress, shaped like a daily result's.
    """

    Status = GameResult.Status

    game = models.CharField(max_length=16, choices=Game.choices)
    player_id = models.UUIDField()
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.IN_PROGRESS)
    content = models.JSONField(default=dict)
    details = models.JSONField(default=dict, blank=True)
    solved = models.BooleanField(default=False)
    score = models.IntegerField(default=0)
    given_up = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    # Active play time, measured like a daily result's (see ``services.ACTIVITY_GAP_CAP``).
    active_ms = models.PositiveIntegerField(default=0)
    last_active_at = models.DateTimeField(default=timezone.now)
    duration_ms = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["player_id", "game", "-created_at"], name="practice_latest"),
        ]

    def __str__(self) -> str:
        return f"{self.get_game_display()} practice ({self.get_status_display()})"
