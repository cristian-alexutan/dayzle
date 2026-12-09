"""Write operations and business rules for the Math game app."""

import random
import uuid
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass, replace
from datetime import date

from django.db import transaction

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
from .exceptions import (
    GenerationFailedError,
    InvalidNumbersError,
    NoStepsError,
    NothingToHintError,
)
from .models import MathPuzzle
from .selectors import get_playable_math_puzzle, upcoming_puzzles

# seed_dev gives the coming days all three difficulties in turn.
SEED_DIFFICULTIES = (rules.Difficulty.EASY, rules.Difficulty.MEDIUM, rules.Difficulty.HARD)
# Used by seed_dev if the generator fails, so a day is never left without content.
FALLBACK_NUMBERS = (2, 2, 3, 3, 4, 4)
FALLBACK_TARGET = 576


def steps_to_json(steps: Iterable[rules.PlayedStep]) -> list[dict]:
    """Steps as stored and sent by the API: ``{"left", "op", "right", "result"}``."""
    return [
        {
            "left": played.step.left,
            "op": played.step.op.value,
            "right": played.step.right,
            "result": played.result,
        }
        for played in steps
    ]


@dataclass(frozen=True)
class PuzzleContent:
    """A checked puzzle and what the solver found, ready to store on a ``MathPuzzle``."""

    target: int
    numbers: list[int]
    difficulty: rules.Difficulty
    min_operations: int
    solution: list[dict]

    def apply_to(self, puzzle: MathPuzzle) -> None:
        puzzle.target = self.target
        puzzle.numbers = self.numbers
        puzzle.difficulty = self.difficulty
        puzzle.min_operations = self.min_operations
        puzzle.solution = self.solution


def _content(numbers: Sequence[int], target: int, solution: rules.Solution) -> PuzzleContent:
    return PuzzleContent(
        target=target,
        numbers=list(numbers),
        difficulty=rules.difficulty_for(solution.operations),
        min_operations=solution.operations,
        solution=steps_to_json(solution.steps),
    )


def prepare_puzzle(numbers: Sequence[int], target: int) -> PuzzleContent:
    """Check a puzzle an admin entered and solve it. The solver runs here, never during play.

    Raises ``InvalidNumbersError`` when the numbers or target break the rules, or when the
    target can't be reached exactly.
    """
    rules.validate_numbers(numbers)
    rules.validate_target(target)
    solution = rules.solve(numbers, target)
    if solution is None:
        raise InvalidNumbersError("These numbers can't reach the target exactly.")
    return _content(numbers, target, solution)


def generate_puzzle(
    difficulty: rules.Difficulty, rng: random.Random | None = None
) -> PuzzleContent:
    """A random solvable puzzle of the given difficulty."""
    puzzle = rules.generate(difficulty, rng)
    return _content(puzzle.numbers, puzzle.target, puzzle.solution)


def seed_puzzle(daily_puzzle: DailyPuzzle) -> None:
    """``seed_dev`` hook: a random puzzle, cycling through the difficulties by date.

    If the generator fails, the day gets a fixed puzzle instead: ``seed_dev`` skips days it has
    already created, so a failure here would leave the day empty for good.
    """
    difficulty = SEED_DIFFICULTIES[daily_puzzle.date.toordinal() % len(SEED_DIFFICULTIES)]
    try:
        content = generate_puzzle(difficulty)
    except GenerationFailedError:
        content = prepare_puzzle(FALLBACK_NUMBERS, FALLBACK_TARGET)
    puzzle = MathPuzzle(daily_puzzle=daily_puzzle)
    content.apply_to(puzzle)
    puzzle.save()


@dataclass(frozen=True)
class MathGame:
    """A player's daily game: their result and the day's puzzle (solution secret until the end)."""

    result: GameResult
    math_puzzle: MathPuzzle


def open_game(guest_id: uuid.UUID, day: date) -> MathGame:
    """Return the player's game for the day, starting it (and its clock) on first open."""
    math_puzzle = get_playable_math_puzzle(day)
    return MathGame(start_or_resume(guest_id, math_puzzle.daily_puzzle), math_puzzle)


@dataclass(frozen=True)
class PracticePuzzle:
    """A practice puzzle, read from ``PracticeGame.content``: the same fields as a
    ``MathPuzzle``, so practice plays through the daily game's code."""

    target: int
    numbers: list[int]
    difficulty: str
    min_operations: int
    solution: list[dict]


@dataclass(frozen=True)
class MathPractice:
    """A subscriber's practice game: the practice and its puzzle (solution secret until the end)."""

    result: PracticeGame
    math_puzzle: PracticePuzzle


Board = MathGame | MathPractice


def _replay_for(game: Board, steps: Sequence[rules.Step]) -> rules.Replay:
    """Replay the steps from the puzzle's starting numbers; nothing the browser computed counts.

    A finished game is reported as already played before its steps are even looked at.
    """
    if game.result.status == GameResult.Status.COMPLETED:
        raise AlreadyPlayedError()
    return rules.replay(game.math_puzzle.numbers, game.math_puzzle.target, steps)


def _lock(game: Board) -> GameResult | PracticeGame:
    """Lock the result, so a hint and a step at the same time can't lose each other's change."""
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


@transaction.atomic
def _finish(game: Board, replay: rules.Replay) -> Board:
    """Complete the game, scored with ``rules.score`` on the distance to the target and the
    hints taken.

    ``details`` keeps the steps, final result, distance, number of operations and hints.
    """
    result = _lock(game)
    hints = result.details.get("hints", 0)
    details = {
        "steps": steps_to_json(replay.steps),
        "final_result": replay.final_result,
        "distance": replay.distance,
        "operations": len(replay.steps),
        "hints": hints,
    }
    outcome = {"solved": replay.solved, "score": rules.score(replay.distance, hints)}
    if isinstance(result, PracticeGame):
        result = complete_practice(result, details=details, **outcome)
    else:
        result = complete(result, details=details, **outcome)
    return replace(game, result=result)


def save_steps(guest_id: uuid.UUID, day: date, steps: Sequence[rules.Step]) -> MathGame:
    """Save the board after a step, undo or reset, so a refresh restores it.

    The steps replace the saved ones. A step that reaches the target exactly finishes the game
    right away, as Word does on the right guess, so a solved game isn't lost if the page closes
    before a submit. An invalid step raises ``InvalidStepError`` and nothing is saved, so the
    game goes on from the last valid board.
    """
    return _save_steps(open_game(guest_id, day), steps)


def _save_steps(game: Board, steps: Sequence[rules.Step]) -> Board:
    replay = _replay_for(game, steps)
    if replay.solved:
        return _finish(game, replay)
    with transaction.atomic():
        result = _lock(game)
        details = {**result.details, "steps": steps_to_json(replay.steps)}
        result = _save(result, details)
    return replace(game, result=result)


def submit(guest_id: uuid.UUID, day: date, steps: Sequence[rules.Step]) -> MathGame:
    """Finish the game with the player's final steps, e.g. when they can't get any closer.

    The final result is the computed number closest to the target; at least one step is needed.
    """
    return _submit(open_game(guest_id, day), steps)


def _submit(game: Board, steps: Sequence[rules.Step]) -> Board:
    replay = _replay_for(game, steps)
    if not steps:
        raise NoStepsError()
    return _finish(game, replay)


def give_up(guest_id: uuid.UUID, day: date) -> MathGame:
    """End the game unsolved with score 0; the board then shows the example solution.

    The saved steps and hints are kept as they are.
    """
    game = open_game(guest_id, day)
    with transaction.atomic():
        result = give_up_result(_lock(game), score=0)
    return MathGame(result, game.math_puzzle)


def hint(guest_id: uuid.UUID, day: date) -> MathGame:
    """Reveal the next step of the puzzle's solution (a shortest one, found when the puzzle was
    made), whatever the player's board looks like. ``details["hints"]`` counts the steps shown;
    each costs ``rules.HINT_PENALTY`` points at the end. ``NothingToHintError`` once every step
    is shown.
    """
    return _hint(open_game(guest_id, day))


def _hint(game: Board) -> Board:
    with transaction.atomic():
        result = _lock(game)
        shown = result.details.get("hints", 0)
        if shown >= len(game.math_puzzle.solution):
            raise NothingToHintError()
        result = _save(result, {**result.details, "hints": shown + 1})
    return replace(game, result=result)


PRACTICE_DRAWS = 5


def _random_content(rng: random.Random) -> PuzzleContent:
    """A puzzle of a random difficulty, trying the others if the generator finds none."""
    difficulties = list(rules.Difficulty)
    rng.shuffle(difficulties)
    for difficulty in difficulties:
        try:
            return generate_puzzle(difficulty, rng)
        except GenerationFailedError:
            continue
    return prepare_puzzle(FALLBACK_NUMBERS, FALLBACK_TARGET)


def _practice_content(rng: random.Random) -> PuzzleContent:
    """A fresh puzzle that isn't a daily one from today on, so practice can't spoil a day."""
    upcoming = upcoming_puzzles()
    content = _random_content(rng)
    for _ in range(PRACTICE_DRAWS):
        if (content.target, tuple(content.numbers)) not in upcoming:
            break
        content = _random_content(rng)
    return content


def _as_practice(practice: PracticeGame) -> MathPractice:
    return MathPractice(practice, PracticePuzzle(**practice.content))


def _make_content(rng: random.Random | None):
    def make(previous: PracticeGame | None) -> dict:
        content = _practice_content(rng or random.Random())
        return {**asdict(content), "difficulty": str(content.difficulty)}

    return make


def new_practice(player_id: uuid.UUID, rng: random.Random | None = None) -> MathPractice:
    """Start a practice with a freshly generated puzzle of a random difficulty."""
    return _as_practice(start_practice(player_id, Game.MATH, _make_content(rng)))


def open_practice(player_id: uuid.UUID) -> MathPractice:
    """The player's current practice, finished or not, or a new one if they have none."""
    return _as_practice(open_current_practice(player_id, Game.MATH, _make_content(None)))


def practice_save_steps(player_id: uuid.UUID, steps: Sequence[rules.Step]) -> MathPractice:
    return _save_steps(open_practice(player_id), steps)


def practice_submit(player_id: uuid.UUID, steps: Sequence[rules.Step]) -> MathPractice:
    return _submit(open_practice(player_id), steps)


def practice_give_up(player_id: uuid.UUID) -> MathPractice:
    """End the practice unsolved with score 0; the board then shows the example solution."""
    game = open_practice(player_id)
    with transaction.atomic():
        result = give_up_practice(_lock(game))
    return replace(game, result=result)


def practice_hint(player_id: uuid.UUID) -> MathPractice:
    """Reveal the next step of the practice puzzle's solution, like ``hint``."""
    return _hint(open_practice(player_id))
