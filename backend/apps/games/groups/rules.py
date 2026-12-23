"""The rules of Grupuri: 16 words hide 4 groups of 4. Pure code, no database."""

import random
from collections.abc import Iterable

GROUPS = 4
GROUP_SIZE = 4
WORDS = GROUPS * GROUP_SIZE
MAX_MISTAKES = 4
LEVELS = range(1, GROUPS + 1)

POINTS_PER_GROUP = 25
POINTS_PER_MISTAKE = 5
MAX_SCORE = GROUPS * POINTS_PER_GROUP


def normalize(word: str) -> str:
    """How a word is stored and compared: trimmed, in capitals."""
    return " ".join(word.split()).upper()


def score(groups_found: int, mistakes: int) -> int:
    """25 points for each group found, 5 less for each mistake, never below 0.

    All four groups without a mistake make the maximum, 100. Found with 3 mistakes, 85. A game
    lost at the fourth mistake keeps the points of the groups found before it.
    """
    return max(0, groups_found * POINTS_PER_GROUP - mistakes * POINTS_PER_MISTAKE)


def one_away(guess: set[str], groups: Iterable[set[str]]) -> bool:
    """Whether a wrong guess has 3 of its 4 words in one group."""
    return any(len(guess & group) == GROUP_SIZE - 1 for group in groups)


def board_order(words: Iterable[str], seed: object) -> list[str]:
    """The 16 words in the order the board shows them: shuffled, so the order never gives a
    group away, and the same for every player of the puzzle (``seed`` is the puzzle)."""
    shuffled = sorted(words)
    random.Random(f"groups-{seed}").shuffle(shuffled)
    return shuffled
