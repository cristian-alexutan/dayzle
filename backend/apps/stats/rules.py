"""Which badges and levels a finished game earns. Pure functions: no database access."""

from collections.abc import Iterable
from datetime import date, timedelta

from apps.puzzles.models import Game

from .definitions import BADGES_BY_KEY


def level_for(key: str, value: int) -> int:
    """How many of a badge's levels ``value`` reaches (0 if none)."""
    return sum(1 for threshold in BADGES_BY_KEY[key].levels if value >= threshold)


def streak_length(days: Iterable[date], today: date) -> int:
    """The run of consecutive days ending at ``today``, among the days a game was finished."""
    finished = set(days)
    length = 0
    while today - timedelta(days=length) in finished:
        length += 1
    return length


def current_streak(days: Iterable[date], today: date) -> int:
    """The streak still running on ``today``.

    Today isn't over, so a run that ended yesterday still counts: it only breaks once a whole
    day goes by without a finished game.
    """
    finished = set(days)
    return streak_length(finished, today) or streak_length(finished, today - timedelta(days=1))


def best_streak(days: Iterable[date]) -> int:
    """The longest run of consecutive days among the days a game was finished."""
    best = length = 0
    previous = None
    for day in sorted(set(days)):
        length = length + 1 if previous == day - timedelta(days=1) else 1
        best = max(best, length)
        previous = day
    return best


def _had_hints(details: dict) -> bool:
    hints = details.get("hints")
    return bool(hints)  # a count (Math) or a list (the other games)


def per_game_badge(game: str, solved: bool, details: dict) -> str | None:
    """The perfect-play badge this game earns, if any.

    A hint rules every one of them out. A badge on its own: ``first_try`` (Word), ``flawless``
    (Logic), ``on_target`` (Math), ``perfect_quiz`` (Trivia), ``bullseye`` (Geo),
    ``clean_sweep`` (Grupuri).
    """
    if _had_hints(details):
        return None
    if game == Game.WORD:
        return "first_try" if solved and len(details.get("guesses", [])) == 1 else None
    if game == Game.LOGIC:
        return "flawless" if solved and details.get("mistakes", 0) == 0 else None
    if game == Game.MATH:
        return "on_target" if solved and details.get("distance") == 0 else None
    if game == Game.TRIVIA:
        answers = details.get("answers", [])
        return "perfect_quiz" if solved and all(a["is_correct"] for a in answers) else None
    if game == Game.GEO:
        full = any(guess.get("score") == 1000 for guess in details.get("guesses", []))
        return "bullseye" if full else None
    if game == Game.GROUPS:
        return "clean_sweep" if solved and details.get("mistakes", 0) == 0 else None
    return None
