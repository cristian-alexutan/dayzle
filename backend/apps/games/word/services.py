"""Write operations and business rules for the Word game app."""

import random
import uuid
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from pathlib import Path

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
from .exceptions import InvalidGuessError, NotAWordError, NothingToHintError
from .models import Word, WordPuzzle
from .selectors import (
    get_playable_word_puzzle,
    is_known_word,
    pick_practice_answer,
    pick_unused_answer,
)

DATA_DIR = Path(__file__).resolve().parent / "data"
GUESSES_FILE = DATA_DIR / "guesses.txt"
ANSWERS_FILE = DATA_DIR / "answers.txt"


@dataclass(frozen=True)
class WordGame:
    """A player's daily game: their result and the day's word (secret until the game ends)."""

    result: GameResult
    word_puzzle: WordPuzzle


def open_game(guest_id: uuid.UUID, day: date) -> WordGame:
    """Return the player's game for the day, starting it (and its clock) on first open."""
    word_puzzle = get_playable_word_puzzle(day)
    return WordGame(start_or_resume(guest_id, word_puzzle.daily_puzzle), word_puzzle)


def _lock_in_progress(result: GameResult) -> GameResult:
    """Lock the result so two simultaneous moves can't both build on the same state."""
    locked = GameResult.objects.select_for_update().get(pk=result.pk)
    if locked.status == GameResult.Status.COMPLETED:
        raise AlreadyPlayedError()
    return locked


def _check_guess(text: str) -> str:
    word = rules.normalize(text)
    if not rules.is_well_formed(word):
        raise InvalidGuessError()
    return word


@dataclass(frozen=True)
class _Move:
    details: dict
    finished: bool = False
    solved: bool = False
    score: int = 0


def _play_guess(details: dict, word: str, answer: str) -> _Move:
    """Add a colored guess. The sixth guess or a correct one finishes the game, scored with
    ``rules.score`` (hints taken lower the score)."""
    if not is_known_word(word):
        raise NotAWordError()
    guesses = [
        *details.get("guesses", []),
        {"word": word, "colors": rules.color_guess(word, answer)},
    ]
    details = {**details, "guesses": guesses}
    solved = word == answer
    if not solved and len(guesses) < rules.MAX_ATTEMPTS:
        return _Move(details)
    hints = len(details.get("hints", []))
    score = rules.score(solved=solved, attempts=len(guesses), hints=hints)
    return _Move(details, finished=True, solved=solved, score=score)


def _take_hint(details: dict, answer: str) -> dict:
    """Reveal a random letter of the answer the player hasn't discovered yet."""
    guesses = details.get("guesses", [])
    hints = details.get("hints", [])
    letters = rules.undiscovered_letters(answer, guesses, hints)
    if not letters:
        raise NothingToHintError()
    return {**details, "hints": [*hints, random.choice(letters)]}


def guess(guest_id: uuid.UUID, day: date, text: str) -> WordGame:
    """Check and color one guess. Invalid and unknown words don't use up an attempt."""
    game = open_game(guest_id, day)
    word = _check_guess(text)
    with transaction.atomic():
        result = _lock_in_progress(game.result)
        move = _play_guess(result.details, word, game.word_puzzle.answer.text)
        if move.finished:
            result = complete(result, solved=move.solved, score=move.score, details=move.details)
        else:
            result = save_progress(result, move.details)
    return WordGame(result, game.word_puzzle)


def hint(guest_id: uuid.UUID, day: date) -> WordGame:
    """Reveal a random letter of the answer the player hasn't discovered yet.

    Hints don't use up an attempt but cost points (``rules.HINT_PENALTY``) if the game is
    solved. ``NothingToHintError`` when every letter is already green, yellow or hinted.
    """
    game = open_game(guest_id, day)
    with transaction.atomic():
        result = _lock_in_progress(game.result)
        details = _take_hint(result.details, game.word_puzzle.answer.text)
        result = save_progress(result, details)
    return WordGame(result, game.word_puzzle)


def give_up(guest_id: uuid.UUID, day: date) -> WordGame:
    """End the game unsolved with score 0; the board then shows the word.

    It counts as a failed game, like six wrong guesses.
    """
    game = open_game(guest_id, day)
    with transaction.atomic():
        result = _lock_in_progress(game.result)
        result = give_up_result(result, score=0)
    return WordGame(result, game.word_puzzle)


def _practice_content(previous: PracticeGame | None) -> dict:
    """A random answer that isn't a daily word from today on, nor the previous practice word."""
    answer = pick_practice_answer(exclude=previous.content.get("answer") if previous else None)
    return {"answer": answer.text}


def new_practice(player_id: uuid.UUID) -> PracticeGame:
    """Start a practice with another random word."""
    return start_practice(player_id, Game.WORD, _practice_content)


def open_practice(player_id: uuid.UUID) -> PracticeGame:
    """The player's current practice, finished or not, or a new one if they have none."""
    return open_current_practice(player_id, Game.WORD, _practice_content)


def practice_guess(player_id: uuid.UUID, text: str) -> PracticeGame:
    practice = open_practice(player_id)
    word = _check_guess(text)
    with transaction.atomic():
        practice = lock_practice_in_progress(practice)
        move = _play_guess(practice.details, word, practice.content["answer"])
        if move.finished:
            return complete_practice(
                practice, solved=move.solved, score=move.score, details=move.details
            )
        return save_practice_progress(practice, move.details)


def practice_hint(player_id: uuid.UUID) -> PracticeGame:
    practice = open_practice(player_id)
    with transaction.atomic():
        practice = lock_practice_in_progress(practice)
        details = _take_hint(practice.details, practice.content["answer"])
        return save_practice_progress(practice, details)


def practice_give_up(player_id: uuid.UUID) -> PracticeGame:
    """End the practice unsolved with score 0; the board then shows the word."""
    practice = open_practice(player_id)
    with transaction.atomic():
        return give_up_practice(lock_practice_in_progress(practice))


def _read_word_file(path: Path) -> list[str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [line for line in lines if line.strip() and not line.lstrip().startswith("#")]


@dataclass(frozen=True)
class ImportReport:
    added: int
    answers: int
    skipped: list[str]


@transaction.atomic
def import_words(guesses: Iterable[str], answers: Iterable[str]) -> ImportReport:
    """Add words to the bank and mark the answers. Safe to run again.

    Existing words are kept, and words already marked as answers (e.g. in the admin) stay
    answers. Lines that aren't 5 letters of the alphabet are skipped and reported.
    """
    skipped = []

    def valid(words: Iterable[str]) -> set[str]:
        normalized = set()
        for raw in words:
            word = rules.normalize(raw)
            if rules.is_well_formed(word):
                normalized.add(word)
            else:
                skipped.append(raw.strip())
        return normalized

    answer_words = valid(answers)
    all_words = valid(guesses) | answer_words
    before = Word.objects.count()
    Word.objects.bulk_create(
        [Word(text=text) for text in sorted(all_words)], ignore_conflicts=True, batch_size=2000
    )
    Word.objects.filter(text__in=answer_words, is_answer=False).update(is_answer=True)
    return ImportReport(
        added=Word.objects.count() - before, answers=len(answer_words), skipped=skipped
    )


def import_word_files(
    guesses_path: Path = GUESSES_FILE, answers_path: Path = ANSWERS_FILE
) -> ImportReport:
    return import_words(_read_word_file(guesses_path), _read_word_file(answers_path))


def seed_puzzle(daily_puzzle: DailyPuzzle) -> None:
    """``seed_dev`` hook: give a new day an unused answer, importing the word lists if needed."""
    answer = pick_unused_answer()
    if answer is None:
        import_word_files()
        answer = pick_unused_answer()
    WordPuzzle.objects.create(daily_puzzle=daily_puzzle, answer=answer)
