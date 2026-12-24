"""Write operations and business rules for the Between game app."""

import gzip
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
from .exceptions import InvalidGuessError, NotAWordError, NothingToHintError, OutOfRangeError
from .models import BetweenPuzzle, DictionaryWord
from .selectors import (
    Secret,
    find_word,
    get_playable_between_puzzle,
    get_secret,
    pick_practice_answer,
    pick_unused_answer,
)

DATA_DIR = Path(__file__).resolve().parent / "data"
DICTIONARY_FILE = DATA_DIR / "dictionary.txt.gz"
ANSWERS_FILE = DATA_DIR / "answers.txt"
# Marks a dictionary form in the dictionary file.
LEMMA_MARK = "*"


@dataclass(frozen=True)
class BetweenGame:
    """A player's game, daily or practice, and its secret (hidden until the game ends)."""

    played: GameResult | PracticeGame
    secret: Secret


def open_game(guest_id: uuid.UUID, day: date) -> BetweenGame:
    """Return the player's game for the day, starting it (and its clock) on first open."""
    puzzle = get_playable_between_puzzle(day)
    secret = get_secret(puzzle.answer)
    return BetweenGame(start_or_resume(guest_id, puzzle.daily_puzzle), secret)


def _lock_in_progress(result: GameResult) -> GameResult:
    """Lock the result so two simultaneous moves can't both build on the same state."""
    locked = GameResult.objects.select_for_update().get(pk=result.pk)
    if locked.status == GameResult.Status.COMPLETED:
        raise AlreadyPlayedError()
    return locked


def _find_guess(text: str) -> DictionaryWord:
    text = rules.normalize(text)
    if not rules.is_well_formed(text):
        raise InvalidGuessError()
    word = find_word(text)
    if word is None:
        raise NotAWordError()
    return word


@dataclass(frozen=True)
class _Move:
    details: dict
    finished: bool = False
    solved: bool = False
    score: int = 0


def _check_in_range(word: str, secret: Secret, guesses: list[dict]) -> None:
    start, end = rules.closest_words(secret.start.text, secret.end.text, guesses)
    if not rules.sort_key(start) < rules.sort_key(word) < rules.sort_key(end):
        raise OutOfRangeError(details={"start": start, "end": end})


def _play_guess(details: dict, word: DictionaryWord, secret: Secret) -> _Move:
    """Add a guess with its place and distance. The last guess or a correct one finishes the
    game, scored with ``rules.score`` (hints taken lower the score)."""
    guesses = details.get("guesses", [])
    _check_in_range(word.text, secret, guesses)
    distance = word.rank - secret.answer.rank
    solved = distance == 0
    position = rules.CORRECT if solved else rules.BEFORE if distance < 0 else rules.AFTER
    guesses = [*guesses, {"word": word.text, "position": position, "distance": abs(distance)}]
    details = {**details, "guesses": guesses}
    if not solved and len(guesses) < rules.MAX_ATTEMPTS:
        return _Move(details)
    score = rules.score(solved=solved, attempts=len(guesses), hints=len(details.get("hints", [])))
    return _Move(details, finished=True, solved=solved, score=score)


def _take_hint(details: dict, secret: Secret) -> dict:
    """Reveal the secret's next letter, after the ones the player already knows. ``hints`` keeps
    what each hint revealed: the secret's beginning up to and including the new letter."""
    answer = secret.answer.text
    known = known_letter_count(details, secret)
    if known >= len(answer):
        raise NothingToHintError()
    return {**details, "hints": [*details.get("hints", []), answer[: known + 1]]}


def known_letter_count(details: dict, secret: Secret) -> int:
    """How many of the secret's first letters the player knows (see ``rules.known_letters``)."""
    start, end = rules.closest_words(secret.start.text, secret.end.text, details.get("guesses", []))
    hinted = max((len(hint) for hint in details.get("hints", [])), default=0)
    return rules.known_letters(secret.answer.text, start, end, hinted)


def guess(guest_id: uuid.UUID, day: date, text: str) -> BetweenGame:
    """Place one guess. A word that is unknown or out of range doesn't use up an attempt."""
    game = open_game(guest_id, day)
    word = _find_guess(text)
    with transaction.atomic():
        result = _lock_in_progress(game.played)
        move = _play_guess(result.details, word, game.secret)
        if move.finished:
            result = complete(result, solved=move.solved, score=move.score, details=move.details)
        else:
            result = save_progress(result, move.details)
    return BetweenGame(result, game.secret)


def hint(guest_id: uuid.UUID, day: date) -> BetweenGame:
    """Reveal the secret's next letter.

    Hints don't use up an attempt but cost points (``rules.HINT_PENALTY``) if the game is
    solved. ``NothingToHintError`` when every letter is already known.
    """
    game = open_game(guest_id, day)
    with transaction.atomic():
        result = _lock_in_progress(game.played)
        result = save_progress(result, _take_hint(result.details, game.secret))
    return BetweenGame(result, game.secret)


def give_up(guest_id: uuid.UUID, day: date) -> BetweenGame:
    """End the game unsolved with score 0; the board then shows the secret."""
    game = open_game(guest_id, day)
    with transaction.atomic():
        result = give_up_result(_lock_in_progress(game.played), score=0)
    return BetweenGame(result, game.secret)


def _practice_content(previous: PracticeGame | None) -> dict:
    """A random secret that isn't a daily one from today on, nor the previous practice's."""
    answer = pick_practice_answer(exclude=previous.content.get("answer") if previous else None)
    return {"answer": answer.text}


def _practice_game(practice: PracticeGame) -> BetweenGame:
    answer = DictionaryWord.objects.get(text=practice.content["answer"])
    return BetweenGame(practice, get_secret(answer))


def new_practice(player_id: uuid.UUID) -> BetweenGame:
    """Start a practice with another random secret."""
    return _practice_game(start_practice(player_id, Game.BETWEEN, _practice_content))


def open_practice(player_id: uuid.UUID) -> BetweenGame:
    """The player's current practice, finished or not, or a new one if they have none."""
    return _practice_game(open_current_practice(player_id, Game.BETWEEN, _practice_content))


def practice_guess(player_id: uuid.UUID, text: str) -> BetweenGame:
    game = open_practice(player_id)
    word = _find_guess(text)
    with transaction.atomic():
        practice = lock_practice_in_progress(game.played)
        move = _play_guess(practice.details, word, game.secret)
        if move.finished:
            practice = complete_practice(
                practice, solved=move.solved, score=move.score, details=move.details
            )
        else:
            practice = save_practice_progress(practice, move.details)
    return BetweenGame(practice, game.secret)


def practice_hint(player_id: uuid.UUID) -> BetweenGame:
    game = open_practice(player_id)
    with transaction.atomic():
        practice = lock_practice_in_progress(game.played)
        practice = save_practice_progress(practice, _take_hint(practice.details, game.secret))
    return BetweenGame(practice, game.secret)


def practice_give_up(player_id: uuid.UUID) -> BetweenGame:
    """End the practice unsolved with score 0; the board then shows the secret."""
    game = open_practice(player_id)
    with transaction.atomic():
        practice = give_up_practice(lock_practice_in_progress(game.played))
    return BetweenGame(practice, game.secret)


@dataclass(frozen=True)
class ImportReport:
    words: int
    answers: int
    # Answers left out: not a dictionary form, or too close to an end of the dictionary.
    skipped: list[str]


@transaction.atomic
def import_dictionary(lines: Iterable[str], answers: Iterable[str]) -> ImportReport:
    """Make the dictionary match a word list, ranked in alphabetical order, and mark the
    possible secrets. Safe to run again: words already marked as secrets (e.g. in the admin)
    stay so. A line ending in ``*`` is a dictionary form.
    """
    is_lemma: dict[str, bool] = {}
    for line in lines:
        word = rules.normalize(line.removesuffix(LEMMA_MARK))
        if rules.is_well_formed(word):
            is_lemma[word] = is_lemma.get(word, False) or line.endswith(LEMMA_MARK)
    ordered = sorted(is_lemma, key=rules.sort_key)
    rank = {word: index for index, word in enumerate(ordered)}

    removed = set(DictionaryWord.objects.values_list("text", flat=True)) - rank.keys()
    DictionaryWord.objects.filter(text__in=removed).delete()
    DictionaryWord.objects.bulk_create(
        (DictionaryWord(text=word, rank=rank[word], is_lemma=is_lemma[word]) for word in ordered),
        update_conflicts=True,
        unique_fields=["text"],
        update_fields=["rank", "is_lemma"],
        batch_size=10_000,
    )

    last_rank = len(ordered) - 1
    chosen, skipped = set(), []
    for raw in answers:
        word = rules.normalize(raw)
        in_reach = rules.RANGE_SIDE <= rank.get(word, -1) <= last_rank - rules.RANGE_SIDE
        if is_lemma.get(word) and in_reach:
            chosen.add(word)
        else:
            skipped.append(word)
    DictionaryWord.objects.filter(text__in=chosen).update(is_answer=True)
    return ImportReport(words=len(ordered), answers=len(chosen), skipped=skipped)


def _content_lines(text: str) -> list[str]:
    return [line for line in text.splitlines() if line.strip() and not line.startswith("#")]


def import_dictionary_files(
    dictionary_path: Path = DICTIONARY_FILE, answers_path: Path = ANSWERS_FILE
) -> ImportReport:
    with gzip.open(dictionary_path, "rt", encoding="utf-8") as file:
        words = _content_lines(file.read())
    return import_dictionary(words, _content_lines(answers_path.read_text(encoding="utf-8")))


def seed_puzzle(daily_puzzle: DailyPuzzle) -> None:
    """``seed_dev`` hook: give a new day an unused secret, importing the dictionary if needed."""
    answer = pick_unused_answer()
    if answer is None:
        import_dictionary_files()
        answer = pick_unused_answer()
    BetweenPuzzle.objects.create(daily_puzzle=daily_puzzle, answer=answer)
