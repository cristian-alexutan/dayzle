"""Database models for the stats app."""

from django.conf import settings
from django.db import models

from apps.common.models import TimeStampedModel
from apps.results.models import GameResult


class BadgeDefinition(TimeStampedModel):
    """A badge players can earn. Filled from ``definitions.BADGES`` after every migration."""

    key = models.SlugField(unique=True)
    name = models.CharField(max_length=64)
    rule = models.CharField(max_length=200)
    # Thresholds of a badge with levels, for example [7, 30, 100]; empty for a one-level badge.
    levels = models.JSONField(default=list, blank=True)

    class Meta:
        ordering = ["id"]

    def __str__(self) -> str:
        return self.name


class UserBadge(TimeStampedModel):
    """A badge a user has earned, at its highest level so far. It is theirs for good."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="badges"
    )
    badge = models.ForeignKey(BadgeDefinition, on_delete=models.CASCADE, related_name="earned")
    level = models.PositiveSmallIntegerField(default=1)
    awarded_at = models.DateTimeField()
    # The finished game that earned this badge, or its latest level.
    result = models.ForeignKey(
        GameResult, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )

    class Meta:
        ordering = ["badge_id"]
        constraints = [
            models.UniqueConstraint(fields=["user", "badge"], name="one_badge_per_user"),
        ]

    def __str__(self) -> str:
        return f"{self.user} - {self.badge} (level {self.level})"
