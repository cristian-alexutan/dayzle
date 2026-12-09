"""Read queries for the stats app (badges)."""

from dataclasses import dataclass
from datetime import datetime

from apps.results.selectors import user_results

from .models import BadgeDefinition, UserBadge


@dataclass(frozen=True)
class BadgeStatus:
    """A badge as one player sees it: its rule, and whether and how far they have earned it."""

    key: str
    name: str
    rule: str
    levels: list[int]
    earned: bool
    level: int
    awarded_at: datetime | None


def list_badges(user) -> list[BadgeStatus]:
    """Every badge, with the user's progress on it (not earned ones have level 0)."""
    owned = {item.badge_id: item for item in UserBadge.objects.filter(user=user)}
    statuses = []
    for badge in BadgeDefinition.objects.all():
        item = owned.get(badge.pk)
        statuses.append(
            BadgeStatus(
                key=badge.key,
                name=badge.name,
                rule=badge.rule,
                levels=badge.levels,
                earned=item is not None,
                level=item.level if item else 0,
                awarded_at=item.awarded_at if item else None,
            )
        )
    return statuses


def badges_earned_in(user, game: str, day) -> list[UserBadge]:
    """The badges (and level-ups) earned by the user's finished game of this puzzle."""
    result = user_results(user).filter(daily_puzzle__game=game, daily_puzzle__date=day)
    return list(UserBadge.objects.filter(user=user, result__in=result).select_related("badge"))
