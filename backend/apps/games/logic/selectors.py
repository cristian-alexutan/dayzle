"""Read queries for the Logic game app."""

from apps.puzzles.models import DailyPuzzle

from .models import LogicPuzzle


def get_logic_puzzle(daily_puzzle: DailyPuzzle) -> LogicPuzzle | None:
    """The grid of this calendar entry, or None if it has none yet."""
    return (
        LogicPuzzle.objects.select_related("daily_puzzle").filter(daily_puzzle=daily_puzzle).first()
    )
