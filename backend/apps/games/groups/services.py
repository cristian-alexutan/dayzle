"""Write operations and business rules for the Grupuri game app."""

import json
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from django.db import transaction

from apps.puzzles.models import DailyPuzzle
from apps.results.exceptions import AlreadyPlayedError
from apps.results.models import GameResult
from apps.results.services import complete, save_progress, start_or_resume
from apps.results.services import give_up as give_up_result

from . import rules
from .exceptions import AlreadyGuessedError, InvalidGuessError
from .models import Group, GroupsPuzzle
from .selectors import get_playable_groups_puzzle

PUZZLES_FILE = Path(__file__).resolve().parent / "data" / "puzzles.json"


@dataclass(frozen=True)
class GroupsGame:
    """A player's board for a day: their result and the day's 4 groups, easiest first."""

    result: GameResult
    puzzle: GroupsPuzzle
    groups: list[Group]


def open_game(guest_id: uuid.UUID, day: date) -> GroupsGame:
    """Return the player's board for the day, starting it (and its clock) on first open."""
    puzzle = get_playable_groups_puzzle(day)
    result = start_or_resume(guest_id, puzzle.daily_puzzle)
    return GroupsGame(result, puzzle, list(puzzle.groups.all()))


def _lock_in_progress(result: GameResult) -> GameResult:
    """Lock the result so two simultaneous guesses can't both count."""
    locked = GameResult.objects.select_for_update().get(pk=result.pk)
    if locked.status == GameResult.Status.COMPLETED:
        raise AlreadyPlayedError()
    return locked


def guess(guest_id: uuid.UUID, day: date, words: Sequence[str]) -> GroupsGame:
    """Try 4 words as a group.

    The 4 words must be different, on the board and not in a group found already
    (``InvalidGuessError``); the same 4 words again are refused without a mistake
    (``AlreadyGuessedError``). A right guess finds its group; a wrong one is a mistake, and says
    whether 3 of the 4 words were in one group. The game ends solved with all 4 groups found,
    or unsolved at the 4th mistake, scored by ``rules.score``.
    """
    game = open_game(guest_id, day)
    group_of = {word: group for group in game.groups for word in group.words}
    chosen = {rules.normalize(word) for word in words}
    if len(words) != rules.GROUP_SIZE or len(chosen) != rules.GROUP_SIZE:
        raise InvalidGuessError()
    if not chosen <= group_of.keys():
        raise InvalidGuessError()

    with transaction.atomic():
        result = _lock_in_progress(game.result)
        found: list[int] = result.details.get("found", [])
        guesses: list[dict] = result.details.get("guesses", [])
        mistakes: int = result.details.get("mistakes", 0)
        if any(group_of[word].level in found for word in chosen):
            raise InvalidGuessError()
        key = sorted(chosen)
        if any(previous["words"] == key for previous in guesses):
            raise AlreadyGuessedError()

        levels = {group_of[word].level for word in chosen}
        level = levels.pop() if len(levels) == 1 else None
        if level is None:
            mistakes += 1
            left = [set(group.words) for group in game.groups if group.level not in found]
            near = rules.one_away(chosen, left)
        else:
            found = [*found, level]
            near = False
        guesses = [*guesses, {"words": key, "level": level, "one_away": near}]
        details = {**result.details, "guesses": guesses, "found": found, "mistakes": mistakes}

        if len(found) == rules.GROUPS:
            result = complete(
                result, solved=True, score=rules.score(len(found), mistakes), details=details
            )
        elif mistakes >= rules.MAX_MISTAKES:
            result = complete(
                result, solved=False, score=rules.score(len(found), mistakes), details=details
            )
        else:
            result = save_progress(result, details)
    return GroupsGame(result, game.puzzle, game.groups)


def give_up(guest_id: uuid.UUID, day: date) -> GroupsGame:
    """End the game unsolved. The groups found so far keep their points (``rules.score``), and
    the board then shows every group."""
    game = open_game(guest_id, day)
    with transaction.atomic():
        result = _lock_in_progress(game.result)
        found = result.details.get("found", [])
        score = rules.score(len(found), result.details.get("mistakes", 0))
        result = give_up_result(result, score=score)
    return GroupsGame(result, game.puzzle, game.groups)


def _check_groups(groups: Sequence[tuple[str, Sequence[str]]]) -> None:
    if len(groups) != rules.GROUPS:
        raise ValueError(f"A board needs {rules.GROUPS} groups, not {len(groups)}.")
    words = [rules.normalize(word) for _title, group in groups for word in group]
    if any(len(group) != rules.GROUP_SIZE for _title, group in groups):
        raise ValueError(f"Each group needs {rules.GROUP_SIZE} words.")
    if len(set(words)) != rules.WORDS or not all(words):
        raise ValueError("The 16 words of a board must all be different.")


@transaction.atomic
def create_puzzle(
    daily_puzzle: DailyPuzzle, groups: Sequence[tuple[str, Sequence[str]]]
) -> GroupsPuzzle:
    """A board from 4 ``(title, words)`` groups, given from the easiest (level 1) to the
    hardest. ``ValueError`` unless there are 4 groups of 4 words, all 16 different."""
    _check_groups(groups)
    puzzle = GroupsPuzzle.objects.create(daily_puzzle=daily_puzzle)
    for level, (title, words) in enumerate(groups, start=1):
        word_1, word_2, word_3, word_4 = words
        Group.objects.create(
            puzzle=puzzle,
            level=level,
            title=title,
            word_1=word_1,
            word_2=word_2,
            word_3=word_3,
            word_4=word_4,
        )
    return puzzle


def sample_boards(path: Path = PUZZLES_FILE) -> list[list[tuple[str, list[str]]]]:
    """The sample boards that ``seed_dev`` fills days with."""
    boards = json.loads(path.read_text(encoding="utf-8"))
    return [[(group["title"], group["words"]) for group in board["groups"]] for board in boards]


def seed_puzzle(daily_puzzle: DailyPuzzle) -> None:
    """A sample board for ``seed_dev``: one of the boards in ``data/puzzles.json``, by date."""
    boards = sample_boards()
    create_puzzle(daily_puzzle, boards[daily_puzzle.date.toordinal() % len(boards)])
