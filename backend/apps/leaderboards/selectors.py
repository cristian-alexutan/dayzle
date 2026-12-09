"""Read queries for the leaderboards app. Leaderboards only read results; they store nothing."""

import uuid
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date

from apps.accounts.models import User
from apps.common.time import today_in_romania
from apps.puzzles.exceptions import ArchiveUnavailableError
from apps.puzzles.models import Game
from apps.results.models import GameResult

from . import rules
from .exceptions import UnknownGameError

DEFAULT_LIMIT = 10
MAX_LIMIT = 100


@dataclass(frozen=True)
class Leaderboard:
    game: str
    date: date
    # Everyone ranked, before ``limit`` cuts the list.
    total: int
    # The top of the board.
    entries: list[rules.Row]
    # The viewer's own row, even when it's below the top; None if they aren't on the board.
    me: rules.Row | None


def display_name(user: User) -> str:
    """A signed-in player's public name: first name and last initial, else their username.

    Never the email, which other players shouldn't see.
    """
    first, last = user.first_name.strip(), user.last_name.strip()
    if first:
        return f"{first} {last[0]}." if last else first
    return user.username


def _rows(game: str, day: date, among: Iterable[uuid.UUID] | None) -> list[rules.Row]:
    """The day's completed results of signed-in players, ``among`` these players if given.

    Signed-in players play as their account's ``player_id``, so that is what links a result to
    an account. Guests have no account and don't appear. Archive results never count. Only the
    accounts that finished today are loaded, so the cost follows today's players, not every
    account.
    """
    results = GameResult.objects.filter(
        daily_puzzle__game=game,
        daily_puzzle__date=day,
        status=GameResult.Status.COMPLETED,
        is_archive=False,
    )
    if among is not None:
        results = results.filter(guest_id__in=list(among))
    users = User.objects.filter(is_active=True, player_id__in=results.values("guest_id"))
    names = {user.player_id: display_name(user) for user in users}
    if not names:
        return []
    results = results.filter(guest_id__in=list(names)).only(
        "guest_id", "solved", "given_up", "score", "duration_ms", "completed_at"
    )
    return [
        rules.Row(
            player_id=result.guest_id,
            name=names[result.guest_id],
            solved=result.solved,
            score=result.score,
            duration_ms=result.duration_ms,
            completed_at=result.completed_at,
            given_up=result.given_up,
        )
        for result in results
    ]


def get_leaderboard(
    game: str,
    day: date,
    viewer: uuid.UUID | None,
    *,
    limit: int = DEFAULT_LIMIT,
    among: Iterable[uuid.UUID] | None = None,
) -> Leaderboard:
    """A game's leaderboard for today: the top ``limit`` players and the viewer's own row.

    Only today's board exists: it starts empty with each day's puzzle, and other days raise
    ``ArchiveUnavailableError``. ``viewer`` is the player id of the signed-in user looking at
    it (None for a guest). ``among`` limits the board to these players, for a friends
    leaderboard.
    """
    if game not in Game.values:
        raise UnknownGameError()
    if day != today_in_romania():
        raise ArchiveUnavailableError()
    ranked = rules.rank(game, _rows(game, day, among))
    me = next((row for row in ranked if viewer is not None and row.player_id == viewer), None)
    return Leaderboard(game=game, date=day, total=len(ranked), entries=ranked[:limit], me=me)
