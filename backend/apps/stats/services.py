"""Write operations and business rules for the stats app (badges)."""

import logging
from dataclasses import dataclass

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from apps.puzzles.models import Game
from apps.results.models import GameResult
from apps.results.selectors import user_results

from . import rules
from .definitions import BADGES, BADGES_BY_KEY
from .models import BadgeDefinition, UserBadge

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class AwardedBadge:
    key: str
    level: int
    is_new: bool  # False when an existing badge went up a level


def sync_definitions(**_kwargs) -> None:
    """Make the database's badge definitions match ``definitions.BADGES``."""
    for spec in BADGES:
        BadgeDefinition.objects.update_or_create(
            key=spec.key,
            defaults={"name": spec.name, "rule": spec.rule, "levels": list(spec.levels)},
        )


def _player(result: GameResult):
    """The account that played a result, or ``None`` for an anonymous guest."""
    if result.user_id is not None:
        return result.user
    return get_user_model().objects.filter(player_id=result.guest_id).first()


def _earned_levels(result: GameResult, user) -> dict[str, int]:
    """The level of every badge this finished game reaches for its player."""
    game = result.daily_puzzle.game
    earned: dict[str, int] = {}

    badge = rules.per_game_badge(game, result.solved, result.details)
    if badge:
        earned[badge] = 1

    # Every finished game counts towards Regular, archive included.
    finished = user_results(user).filter(status=GameResult.Status.COMPLETED)
    if level := rules.level_for("regular", finished.count()):
        earned["regular"] = level

    # Streak and Completionist are about the daily puzzle played on its own day.
    if not result.is_archive:
        day = result.daily_puzzle.date
        daily = user_results(user).filter(is_archive=False, status=GameResult.Status.COMPLETED)
        days = daily.values_list("daily_puzzle__date", flat=True).distinct()
        if level := rules.level_for("streak", rules.streak_length(days, day)):
            earned["streak"] = level
        games_that_day = daily.filter(daily_puzzle__date=day).values_list(
            "daily_puzzle__game", flat=True
        )
        if set(Game.values) <= set(games_that_day):
            earned["completionist"] = 1
    return earned


@transaction.atomic
def award_badges(result: GameResult) -> list[AwardedBadge]:
    """Award the badges and levels a finished game earns. A badge is never taken back.

    Only signed-in players earn badges. Returns what was awarded or went up a level.
    """
    user = _player(result)
    if user is None or result.status != GameResult.Status.COMPLETED:
        return []
    definitions = {badge.key: badge for badge in BadgeDefinition.objects.all()}
    owned = {item.badge.key: item for item in UserBadge.objects.filter(user=user)}
    awarded = []
    for key, level in _earned_levels(result, user).items():
        if key not in definitions or key not in BADGES_BY_KEY:
            continue
        current = owned.get(key)
        if current is not None and current.level >= level:
            continue
        now = timezone.now()
        if current is None:
            UserBadge.objects.create(
                user=user,
                badge=definitions[key],
                level=level,
                awarded_at=now,
                result=result,
            )
        else:
            current.level, current.awarded_at, current.result = level, now, result
            current.save(update_fields=["level", "awarded_at", "result", "updated_at"])
        awarded.append(AwardedBadge(key, level, is_new=current is None))
    return awarded
