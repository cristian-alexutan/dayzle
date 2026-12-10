"""Reactions to events from other apps: a finished game may earn badges."""

from django.dispatch import receiver

from apps.results.signals import game_completed

from .services import award_badges


@receiver(game_completed)
def award_badges_for_finished_game(sender, result, **kwargs) -> None:
    award_badges(result)
