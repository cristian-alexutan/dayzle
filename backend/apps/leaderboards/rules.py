"""How leaderboards rank players and show their scores. Pure code: no database, so it's easy to
test.

Every game ranks the same way: higher ``score`` first, then less time. Each game's score already
holds what matters to it (Word: guesses and hints; Logic: time, mistakes and hints; Math, Trivia
and Geo: points after hints), so the board always agrees with the result card, and taking hints
is never a way up. The earlier finish orders tied rows, and tied players share a rank
("1, 2, 2, 4").

A game the player gave up stays on the board with the score it had, below finished games with
the same score. In Logic, where the score comes from the solve time and a given-up game has
none, given-up games come last.
"""

import math
import uuid
from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import datetime

from apps.puzzles.models import Game

# Games that store ``score`` in fractions of a point, by how many make one point. Trivia stores
# half points (``games.trivia.rules.SCORE_SCALE``): 7 is shown as 3.5. Kept here rather than
# imported, as leaderboards only read results; a test checks the two stay the same.
SCORE_SCALES: dict[str, int] = {Game.TRIVIA: 2}


@dataclass(frozen=True)
class Row:
    """One player's completed result, as the leaderboard needs it."""

    player_id: uuid.UUID
    name: str
    solved: bool
    # As stored on the result; see ``shown_score`` for what players see.
    score: int
    # None for a given-up Logic game, which has no solve time.
    duration_ms: int | None
    completed_at: datetime
    given_up: bool = False
    rank: int = 0


def _key(game: str, row: Row) -> tuple:
    # No time counts as the slowest, never the fastest.
    duration = math.inf if row.duration_ms is None else row.duration_ms
    if game == Game.LOGIC:
        return (row.given_up, -row.score, duration)
    return (-row.score, row.given_up, duration)


def rank(game: str, rows: Iterable[Row]) -> list[Row]:
    """The rows in leaderboard order, each with its rank. Tied players share a rank."""
    ordered = sorted(rows, key=lambda row: (_key(game, row), row.completed_at))
    ranked: list[Row] = []
    for position, row in enumerate(ordered, start=1):
        tied = ranked and _key(game, ranked[-1]) == _key(game, row)
        ranked.append(replace(row, rank=ranked[-1].rank if tied else position))
    return ranked


def shown_score(game: str, score: int) -> float:
    """The score as the game's own result screen shows it (Trivia: 7 → 3.5)."""
    scale = SCORE_SCALES.get(game, 1)
    return score / scale if scale != 1 else score
