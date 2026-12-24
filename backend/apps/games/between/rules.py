"""Rules of the Between game that need no database: alphabetical order, hints and scoring.

The player looks for a secret word hidden between two words of the dictionary. Every guess says
whether it comes before or after the secret, and how many dictionary words away it is.
"""

import unicodedata

MAX_ATTEMPTS = 10
# Points a solved game loses for each hint (a hint is worth two extra guesses).
HINT_PENALTY = 2
# How many dictionary words (every form counts) are on each side of the secret at the start.
RANGE_SIDE = 10_000
MAX_WORD_LENGTH = 32

# Romanian alphabetical order: each letter with a diacritic is its own letter, right after the
# plain one.
ALPHABET = "aăâbcdefghiîjklmnopqrsștțuvwxyz"
_LETTER_ORDER = {letter: index for index, letter in enumerate(ALPHABET)}

# Where a guess is, compared with the secret.
BEFORE = "before"
AFTER = "after"
CORRECT = "correct"


def normalize(text: str) -> str:
    """Lowercase, compose accents and turn the old cedilla ş/ţ into ș/ț."""
    text = unicodedata.normalize("NFC", text.strip()).lower()
    return text.replace("ş", "ș").replace("ţ", "ț")


def is_well_formed(word: str) -> bool:
    """Whether a normalized word has only letters of the alphabet, and not too many."""
    return 0 < len(word) <= MAX_WORD_LENGTH and set(word) <= _LETTER_ORDER.keys()


def sort_key(word: str) -> list[int]:
    """Sorts normalized words in Romanian alphabetical order."""
    return [_LETTER_ORDER[letter] for letter in word]


def common_prefix_length(first: str, second: str) -> int:
    length = 0
    for a, b in zip(first, second, strict=False):
        if a != b:
            break
        length += 1
    return length


def closest_words(start: str, end: str, guesses: list[dict]) -> tuple[str, str]:
    """The two words the secret is known to be between: the closest guess on each side, or the
    starting word of a side with no guess yet. Every accepted guess is inside the previous
    range, so the last one on a side is the closest."""
    for guess in guesses:
        if guess["position"] == BEFORE:
            start = guess["word"]
        elif guess["position"] == AFTER:
            end = guess["word"]
    return start, end


def known_letters(answer: str, start: str, end: str, hinted: int) -> int:
    """How many of the secret's first letters the player knows: those revealed by hints, or
    those that both ends of the range share (every word between them starts the same)."""
    return max(hinted, common_prefix_length(start, end))


def score(*, solved: bool, attempts: int, hints: int = 0) -> int:
    """11 minus the attempts when solved (10 on the first try, 1 on the tenth), else 0.

    Each hint costs ``HINT_PENALTY`` points, but a solved game always scores at least 1.
    """
    if not solved:
        return 0
    return max(1, MAX_ATTEMPTS + 1 - attempts - HINT_PENALTY * hints)
