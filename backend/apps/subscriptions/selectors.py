"""Read queries for the subscriptions app."""

import uuid
from dataclasses import dataclass
from datetime import date

from apps.common.permissions import Tier, get_tier
from apps.common.time import today_in_romania
from apps.puzzles.models import DailyPuzzle
from apps.puzzles.registry import get_games
from apps.puzzles.selectors import has_content
from apps.results.models import GameResult

from .exceptions import UnknownGameError


def has_archive_access(user) -> bool:
    """Subscribers and admins can play past puzzles."""
    return get_tier(user) >= Tier.SUBSCRIBER


@dataclass(frozen=True)
class ArchiveEntry:
    """One past puzzle and the player's ``status`` on it: not_played, in_progress or completed."""

    game: str
    date: date
    status: str


def _entry_status(result: GameResult | None) -> str:
    return result.status if result is not None else "not_played"


def list_archive(guest_id: uuid.UUID, game: str | None = None) -> list[ArchiveEntry]:
    """Past puzzles, newest first (all games, or one), each with the player's own status."""
    definitions = {definition.key: definition for definition in get_games()}
    if game is not None and game not in definitions:
        raise UnknownGameError()
    puzzles = DailyPuzzle.objects.filter(date__lt=today_in_romania())
    if game is not None:
        puzzles = puzzles.filter(game=game)
    puzzles = [
        puzzle
        for puzzle in puzzles
        if puzzle.game in definitions and has_content(definitions[puzzle.game], puzzle)
    ]
    results = {
        result.daily_puzzle_id: result
        for result in GameResult.objects.filter(
            guest_id=guest_id, daily_puzzle__in=[puzzle.pk for puzzle in puzzles]
        )
    }
    return [
        ArchiveEntry(puzzle.game, puzzle.date, _entry_status(results.get(puzzle.pk)))
        for puzzle in puzzles
    ]
