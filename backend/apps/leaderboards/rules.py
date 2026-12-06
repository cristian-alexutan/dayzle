"""How each game ranks its players. Pure code: no database, so it's easy to test.

Every game ranks its completed results by its own rule, and the earlier finish breaks a tie
only for the order of the rows: players tied on the rule share a rank ("1, 2, 2, 4").

- Word: solved games first, then fewer guesses, then less time.
- Logic: less time (every completed Logic game is solved).
- Math, Trivia, Geo: higher score, then less time.
"""

import uuid
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from datetime import datetime

from apps.puzzles.models import Game


@dataclass(frozen=True)
class Row:
    """One player's completed result, as the leaderboard needs it."""

    player_id: uuid.UUID
    name: str
    solved: bool
    score: int
    # Guesses used; only Word ranks by it.
    attempts: int
    duration_ms: int
    completed_at: datetime
    rank: int = 0


SortKey = Callable[[Row], tuple]


def _by_guesses(row: Row) -> tuple:
    return (not row.solved, row.attempts, row.duration_ms)


def _by_time(row: Row) -> tuple:
    return (row.duration_ms,)


def _by_score(row: Row) -> tuple:
    return (-row.score, row.duration_ms)


SORT_KEYS: dict[str, SortKey] = {
    Game.WORD: _by_guesses,
    Game.LOGIC: _by_time,
    Game.MATH: _by_score,
    Game.TRIVIA: _by_score,
    Game.GEO: _by_score,
}


def rank(game: str, rows: Iterable[Row]) -> list[Row]:
    """The rows in leaderboard order, each with its rank. Tied players share a rank."""
    key = SORT_KEYS[game]
    ordered = sorted(rows, key=lambda row: (key(row), row.completed_at))
    ranked: list[Row] = []
    for position, row in enumerate(ordered, start=1):
        tied = ranked and key(ranked[-1]) == key(row)
        ranked.append(replace(row, rank=ranked[-1].rank if tied else position))
    return ranked
