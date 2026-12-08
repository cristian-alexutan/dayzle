"""Write operations and business rules for the subscriptions app.

A subscription is only a flag on the user: there is no payment. Activating it unlocks the
archive right away and cancelling locks it again. Archive results the player already has stay
saved and still count towards stats, because they live in ``results`` and are never touched here.
"""

import uuid
from datetime import date

from apps.accounts.models import User
from apps.common.time import today_in_romania
from apps.puzzles.exceptions import NoPuzzleError
from apps.puzzles.registry import get_games
from apps.puzzles.selectors import get_playable_puzzle, has_content
from apps.results.exceptions import AlreadyPlayedError
from apps.results.models import GameResult
from apps.results.selectors import get_result

from . import selectors
from .exceptions import UnknownGameError
from .selectors import ArchiveEntry


def activate(user: User) -> User:
    """Turn the user's subscription on. Activating twice changes nothing."""
    if not user.is_subscriber:
        user.is_subscriber = True
        user.save(update_fields=["is_subscriber"])
    return user


def cancel(user: User) -> User:
    """Turn the user's subscription off. Cancelling twice changes nothing."""
    if user.is_subscriber:
        user.is_subscriber = False
        user.save(update_fields=["is_subscriber"])
    return user


def load_archive_puzzle(guest_id: uuid.UUID, game: str, day: date) -> ArchiveEntry:
    """Check that a past puzzle can be played by this player, and report where they are in it.

    Each archive puzzle is played once: when the player already finished it, a new attempt is
    rejected with ``AlreadyPlayedError`` (409). One they started but didn't finish can be
    resumed. The game itself is then opened through its normal endpoints with this ``day``.
    """
    if game not in {definition.key for definition in get_games()}:
        raise UnknownGameError()
    if day >= today_in_romania():
        raise NoPuzzleError()  # today's puzzle is the daily game, not the archive
    puzzle = get_playable_puzzle(game, day)
    definition = next(item for item in get_games() if item.key == game)
    if not has_content(definition, puzzle):
        raise NoPuzzleError()
    result = get_result(guest_id, puzzle)
    if result is not None and result.status == GameResult.Status.COMPLETED:
        raise AlreadyPlayedError()
    return ArchiveEntry(game, day, selectors._entry_status(result))
