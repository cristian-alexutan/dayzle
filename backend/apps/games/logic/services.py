"""Write operations and business rules for the Logic game app.

The player's progress lives in ``GameResult.details``:

- ``suns``: the suns on the board, as ``[row, col]`` pairs. Only suns that break no rule are kept.
- ``marks``: the X marks, as ``[row, col]`` pairs. They are the player's notes and are never
  checked.
- ``mistakes``: how many suns were rejected for breaking a rule.
- ``hints``: the cells shown by hints, as ``[row, col]`` pairs: where a sun of the solution goes.
  A hint places nothing; the player puts the sun there (and removes the suns that clash with
  it). Each hint lowers the final score by ``rules.HINT_PENALTY``.

Nothing is checked against the solution while playing, so the game never tells the player where
a sun belongs, unless they pay for a hint. Every puzzle has exactly one solution, so a full board
with no rule broken is that solution and finishes the game.

Nobody has to schedule the puzzles: the first time a day's game is opened, its grid is generated
(``ensure_daily_puzzle``) and every player gets that same grid. An admin can still add a grid
by hand for a day before anyone opens it.
"""

import logging
import random
import uuid
from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from django.db import IntegrityError, transaction

from apps.common.time import today_in_romania
from apps.puzzles.models import DailyPuzzle, Game
from apps.puzzles.selectors import get_playable_puzzle
from apps.results.exceptions import AlreadyPlayedError
from apps.results.models import GameResult
from apps.results.services import complete, save_progress, start_or_resume
from apps.results.services import give_up as give_up_result

from . import rules
from .exceptions import InvalidCellError, NothingToHintError
from .models import LogicPuzzle
from .selectors import get_logic_puzzle

logger = logging.getLogger(__name__)


class CellContent(StrEnum):
    EMPTY = "empty"
    MARK = "mark"
    SUN = "sun"


@dataclass(frozen=True)
class LogicGame:
    """A player's daily game: their result and the day's grid (its solution stays secret)."""

    result: GameResult
    puzzle: LogicPuzzle


@dataclass(frozen=True)
class CellOutcome:
    """The game after changing a cell, and whether a new sun was rejected."""

    game: LogicGame
    rejected: bool
    # The suns a rejected sun broke a rule with, so the frontend can show why.
    conflicts: list[rules.Cell]


def generate_puzzle(size: int, rng: random.Random | None = None) -> rules.GeneratedPuzzle:
    """A random grid with exactly one solution, or the demo level if the generator fails, so a
    day is never left without a puzzle."""
    try:
        return rules.generate(size, rng)
    except rules.GenerationFailedError as error:
        logger.warning(
            "Logic: generating a %s × %s grid failed (%s); using the demo level.", size, size, error
        )
        return rules.GeneratedPuzzle(
            rules.DEMO_SIZE, [row[:] for row in rules.DEMO_REGIONS], rules.DEMO_SOLUTION[:]
        )


def ensure_daily_puzzle(daily_puzzle: DailyPuzzle, rng: random.Random | None = None) -> LogicPuzzle:
    """The day's grid, generated the first time it's needed, in the size of its weekday.

    A grid an admin added for the day is used as it is. Safe when several requests make it at
    once: one wins and the others load its grid.
    """
    puzzle = get_logic_puzzle(daily_puzzle)
    if puzzle is not None:
        return puzzle
    generated = generate_puzzle(rules.size_for(daily_puzzle.date), rng)
    try:
        with transaction.atomic():
            LogicPuzzle.objects.create(
                daily_puzzle=daily_puzzle,
                size=generated.size,
                regions=generated.regions,
                solution=generated.solution,
            )
    except IntegrityError:
        pass  # another request made it first
    return get_logic_puzzle(daily_puzzle)


def get_playable_day(day: date) -> DailyPuzzle:
    """The Logic calendar entry for a playable day, made for today if it doesn't exist yet.

    Other days follow the shared rules (``archive_unavailable``, ``no_puzzle``).
    """
    if day == today_in_romania():
        DailyPuzzle.objects.get_or_create(game=Game.LOGIC, date=day)
    return get_playable_puzzle(Game.LOGIC, day)


def open_game(guest_id: uuid.UUID, day: date) -> LogicGame:
    """Return the player's game for the day, starting it (and its clock) on first open."""
    puzzle = ensure_daily_puzzle(get_playable_day(day))
    return LogicGame(start_or_resume(guest_id, puzzle.daily_puzzle), puzzle)


def _cells(details: dict, key: str) -> list[rules.Cell]:
    return [(row, col) for row, col in details.get(key, [])]


def _details(
    suns: list[rules.Cell], marks: list[rules.Cell], mistakes: int, hints: list[rules.Cell]
) -> dict:
    return {
        "suns": [list(sun) for sun in suns],
        "marks": [list(mark) for mark in marks],
        "mistakes": mistakes,
        "hints": [list(hint) for hint in hints],
    }


def _lock(result: GameResult) -> GameResult:
    """Lock the result so two requests at the same time can't both change it."""
    locked = GameResult.objects.select_for_update().get(pk=result.pk)
    if locked.status == GameResult.Status.COMPLETED:
        raise AlreadyPlayedError()
    return locked


def set_cell(
    guest_id: uuid.UUID, day: date, row: int, col: int, content: CellContent
) -> CellOutcome:
    """Make a cell empty, put an X on it, or place a sun.

    A new sun that breaks a rule with a sun already on the board is rejected: it isn't kept,
    the cell stays as it was, and it counts as a mistake, also on a hinted cell. A sun that breaks
    no rule replaces the cell's X. Placing the last sun finishes the game, scored with
    ``rules.score`` (hints taken lower it).
    """
    game = open_game(guest_id, day)
    puzzle = game.puzzle
    cell = (row, col)
    if not rules.is_in_grid(cell, puzzle.size):
        raise InvalidCellError()

    with transaction.atomic():
        result = _lock(game.result)
        suns = _cells(result.details, "suns")
        marks = _cells(result.details, "marks")
        mistakes = result.details.get("mistakes", 0)
        hints = _cells(result.details, "hints")
        others = [sun for sun in suns if sun != cell]
        conflicts: list[rules.Cell] = []

        if content == CellContent.SUN and cell not in suns:
            conflicts = rules.conflicts(cell, suns, puzzle.regions)
            if conflicts:
                mistakes += 1
            else:
                suns = [*suns, cell]
                marks = [mark for mark in marks if mark != cell]
        elif content == CellContent.MARK:
            suns = others
            if cell not in marks:
                marks = [*marks, cell]
        elif content == CellContent.EMPTY:
            suns = others
            marks = [mark for mark in marks if mark != cell]

        details = _details(suns, marks, mistakes, hints)
        if rules.is_full(suns, puzzle.size):
            # ``complete`` measures the duration, and the score needs it, so the score is set
            # right after, in the same transaction: nobody can see the result in between.
            result = complete(result, solved=True, score=0, details=details)
            result.score = rules.score(puzzle.size, result.duration_ms, mistakes, len(hints))
            result.save(update_fields=["score", "updated_at"])
        else:
            result = save_progress(result, details)

    return CellOutcome(LogicGame(result, puzzle), rejected=bool(conflicts), conflicts=conflicts)


def clear_board(guest_id: uuid.UUID, day: date) -> LogicGame:
    """Remove every sun and X, to start the grid again. Mistakes, hints and time are kept."""
    game = open_game(guest_id, day)
    with transaction.atomic():
        result = _lock(game.result)
        mistakes = result.details.get("mistakes", 0)
        hints = _cells(result.details, "hints")
        result = save_progress(result, _details([], [], mistakes, hints))
    return LogicGame(result, game.puzzle)


def hint(guest_id: uuid.UUID, day: date) -> LogicGame:
    """Show the cell of a sun of the solution, on a random row that doesn't have it yet.

    Nothing is placed: the board stays as it is, and the player puts the sun there. Each hint
    costs ``rules.HINT_PENALTY`` points at the end. ``NothingToHintError`` when every row
    already has its sun on the board or a hint.
    """
    game = open_game(guest_id, day)
    with transaction.atomic():
        result = _lock(game.result)
        suns = _cells(result.details, "suns")
        hints = _cells(result.details, "hints")
        candidates = rules.hint_candidates(game.puzzle.solution, suns, hints)
        if not candidates:
            raise NothingToHintError()
        details = _details(
            suns,
            _cells(result.details, "marks"),
            result.details.get("mistakes", 0),
            [*hints, random.choice(candidates)],
        )
        result = save_progress(result, details)
    return LogicGame(result, game.puzzle)


def give_up(guest_id: uuid.UUID, day: date) -> LogicGame:
    """End the game unsolved; the board then shows the solution.

    The score comes from the solve time, and there is none, so the score is 0 and no duration
    is recorded: a given-up game never counts towards solve times.
    """
    game = open_game(guest_id, day)
    with transaction.atomic():
        result = _lock(game.result)
        result = give_up_result(result, score=0, record_duration=False)
    return LogicGame(result, game.puzzle)


def seed_puzzle(daily_puzzle: DailyPuzzle) -> None:
    """``seed_dev`` hook: generate the day's grid ahead of time."""
    ensure_daily_puzzle(daily_puzzle)
