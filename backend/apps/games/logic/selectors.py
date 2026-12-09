"""Read queries for the Logic game app."""

from apps.common.time import today_in_romania
from apps.puzzles.models import DailyPuzzle

from .models import LogicPuzzle


def get_logic_puzzle(daily_puzzle: DailyPuzzle) -> LogicPuzzle | None:
    """The grid of this calendar entry, or None if it has none yet."""
    return (
        LogicPuzzle.objects.select_related("daily_puzzle").filter(daily_puzzle=daily_puzzle).first()
    )


def upcoming_grids() -> list[list[list[int]]]:
    """The regions of the daily grids from today on, which practice must not give away."""
    return list(
        LogicPuzzle.objects.filter(daily_puzzle__date__gte=today_in_romania()).values_list(
            "regions", flat=True
        )
    )
