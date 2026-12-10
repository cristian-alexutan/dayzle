"""Write operations and business rules for the Logic game app.

The player's progress lives in ``GameResult.details``:

- ``suns``: the suns on the board, as ``[row, col]`` pairs. Only suns that break no rule are kept.
- ``marks``: the X marks, as ``[row, col]`` pairs. They are the player's notes and are never
  checked.
- ``mistakes``: how many suns were rejected for breaking a rule.
- ``hints``: the cells shown by hints, as ``[row, col]`` pairs: where a sun of the solution goes.
  A hint places nothing; the player puts the sun there (and removes the suns that clash with
  it). Each hint lowers the final score by ``rules.HINT_PENALTY``.

A subscriber's practice keeps the same progress in ``PracticeGame.details``, on a grid generated
for it (``rules.generate``), and is timed and scored the same way.

Nothing is checked against the solution while playing, so the game never tells the player where
a sun belongs, unless they pay for a hint. Every puzzle has exactly one solution, so a full board
with no rule broken is that solution and finishes the game.
"""

import random
import uuid
from dataclasses import dataclass, replace
from datetime import date
from enum import StrEnum

from django.db import transaction

from apps.puzzles.exceptions import NoPuzzleError
from apps.puzzles.models import DailyPuzzle, Game
from apps.results.exceptions import AlreadyPlayedError
from apps.results.models import GameResult, PracticeGame
from apps.results.services import (
    complete,
    complete_practice,
    give_up_practice,
    lock_practice_in_progress,
    save_practice_progress,
    save_progress,
    start_or_resume,
    start_practice,
)
from apps.results.services import give_up as give_up_result
from apps.results.services import open_practice as open_current_practice

from . import rules
from .exceptions import InvalidCellError, NothingToHintError
from .models import LogicPuzzle
from .selectors import get_playable_logic_puzzle, upcoming_grids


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
class PracticePuzzle:
    """A practice grid, read from ``PracticeGame.content``: the same fields as a
    ``LogicPuzzle``, so practice plays through the daily game's code."""

    size: int
    regions: rules.Regions
    solution: list[int]


@dataclass(frozen=True)
class LogicPractice:
    """A subscriber's practice game: the practice and its generated grid."""

    result: PracticeGame
    puzzle: PracticePuzzle


Board = LogicGame | LogicPractice


@dataclass(frozen=True)
class CellOutcome:
    """The game after changing a cell, and whether a new sun was rejected."""

    game: Board
    rejected: bool
    # The suns a rejected sun broke a rule with, so the frontend can show why.
    conflicts: list[rules.Cell]


def open_game(guest_id: uuid.UUID, day: date) -> LogicGame:
    """Return the player's game for the day, starting it (and its clock) on first open."""
    puzzle = get_playable_logic_puzzle(day)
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


def _lock(game: Board) -> GameResult | PracticeGame:
    """Lock the result so two requests at the same time can't both change it."""
    if isinstance(game.result, PracticeGame):
        return lock_practice_in_progress(game.result)
    locked = GameResult.objects.select_for_update().get(pk=game.result.pk)
    if locked.status == GameResult.Status.COMPLETED:
        raise AlreadyPlayedError()
    return locked


def _save(result: GameResult | PracticeGame, details: dict) -> GameResult | PracticeGame:
    if isinstance(result, PracticeGame):
        return save_practice_progress(result, details)
    return save_progress(result, details)


def _complete(result: GameResult | PracticeGame, **outcome) -> GameResult | PracticeGame:
    if isinstance(result, PracticeGame):
        return complete_practice(result, **outcome)
    return complete(result, **outcome)


def set_cell(
    guest_id: uuid.UUID, day: date, row: int, col: int, content: CellContent
) -> CellOutcome:
    """Make a cell empty, put an X on it, or place a sun.

    A new sun that breaks a rule with a sun already on the board is rejected: it isn't kept,
    the cell stays as it was, and it counts as a mistake, also on a hinted cell. A sun that breaks
    no rule replaces the cell's X. Placing the last sun finishes the game, scored with
    ``rules.score`` (hints taken lower it).
    """
    return _set_cell(open_game(guest_id, day), row, col, content)


def _set_cell(game: Board, row: int, col: int, content: CellContent) -> CellOutcome:
    puzzle = game.puzzle
    cell = (row, col)
    if not rules.is_in_grid(cell, puzzle.size):
        raise InvalidCellError()

    with transaction.atomic():
        result = _lock(game)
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
            # Finishing measures the duration, and the score needs it, so the score is set
            # right after, in the same transaction: nobody can see the result in between.
            result = _complete(result, solved=True, score=0, details=details)
            result.score = rules.score(puzzle.size, result.duration_ms, mistakes, len(hints))
            result.save(update_fields=["score", "updated_at"])
        else:
            result = _save(result, details)

    return CellOutcome(replace(game, result=result), rejected=bool(conflicts), conflicts=conflicts)


def clear_board(guest_id: uuid.UUID, day: date) -> LogicGame:
    """Remove every sun and X, to start the grid again. Mistakes, hints and time are kept."""
    return _clear(open_game(guest_id, day))


def _clear(game: Board) -> Board:
    with transaction.atomic():
        result = _lock(game)
        mistakes = result.details.get("mistakes", 0)
        hints = _cells(result.details, "hints")
        result = _save(result, _details([], [], mistakes, hints))
    return replace(game, result=result)


def hint(guest_id: uuid.UUID, day: date) -> LogicGame:
    """Show the cell of a sun of the solution, on a random row that doesn't have it yet.

    Nothing is placed: the board stays as it is, and the player puts the sun there. Each hint
    costs ``rules.HINT_PENALTY`` points at the end. ``NothingToHintError`` when every row
    already has its sun on the board or a hint.
    """
    return _hint(open_game(guest_id, day))


def _hint(game: Board) -> Board:
    with transaction.atomic():
        result = _lock(game)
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
        result = _save(result, details)
    return replace(game, result=result)


def give_up(guest_id: uuid.UUID, day: date) -> LogicGame:
    """End the game unsolved; the board then shows the solution.

    The score comes from the solve time, and there is none, so the score is 0 and no duration
    is recorded: a given-up game never counts towards solve times.
    """
    return _give_up(open_game(guest_id, day))


def _give_up(game: Board) -> Board:
    with transaction.atomic():
        result = _lock(game)
        if isinstance(result, PracticeGame):
            result = give_up_practice(result, score=0, record_duration=False)
        else:
            result = give_up_result(result, score=0, record_duration=False)
    return replace(game, result=result)


# Practice

# Grids drawn again when one matches a daily grid from today on, so practice can't spoil a day.
PRACTICE_DRAWS = 5


def _practice_content(size: int | None, rng: random.Random):
    """Makes a practice's content: a generated grid of ``size``, or of the previous practice's
    size (the daily's size for a first one), that isn't a daily grid from today on."""

    def make(previous: PracticeGame | None) -> dict:
        chosen = size or (previous.content["size"] if previous else rules.DEFAULT_PRACTICE_SIZE)
        upcoming = upcoming_grids()
        try:
            for _ in range(PRACTICE_DRAWS):
                regions, solution = rules.generate(chosen, rng)
                if regions not in upcoming:
                    return {"size": chosen, "regions": regions, "solution": solution}
        except rules.GenerationFailedError:
            pass
        raise NoPuzzleError()

    return make


def _as_practice(practice: PracticeGame) -> LogicPractice:
    return LogicPractice(practice, PracticePuzzle(**practice.content))


def new_practice(
    player_id: uuid.UUID, size: int | None = None, rng: random.Random | None = None
) -> LogicPractice:
    """Start a practice on a new grid of this size; without one, the last practice's size."""
    content = _practice_content(size, rng or random.Random())
    return _as_practice(start_practice(player_id, Game.LOGIC, content))


def open_practice(player_id: uuid.UUID) -> LogicPractice:
    """The player's current practice, finished or not, or a new 6 × 6 one if they have none."""
    content = _practice_content(None, random.Random())
    return _as_practice(open_current_practice(player_id, Game.LOGIC, content))


def practice_set_cell(
    player_id: uuid.UUID, row: int, col: int, content: CellContent
) -> CellOutcome:
    return _set_cell(open_practice(player_id), row, col, content)


def practice_clear(player_id: uuid.UUID) -> LogicPractice:
    return _clear(open_practice(player_id))


def practice_hint(player_id: uuid.UUID) -> LogicPractice:
    return _hint(open_practice(player_id))


def practice_give_up(player_id: uuid.UUID) -> LogicPractice:
    """End the practice unsolved, with score 0 and no time; the board shows the solution."""
    return _give_up(open_practice(player_id))


def seed_puzzle(daily_puzzle: DailyPuzzle) -> None:
    """``seed_dev`` hook: give a new day the demo level, until the generator exists."""
    LogicPuzzle.objects.create(
        daily_puzzle=daily_puzzle,
        size=rules.DEMO_SIZE,
        regions=[row[:] for row in rules.DEMO_REGIONS],
        solution=rules.DEMO_SOLUTION[:],
    )
