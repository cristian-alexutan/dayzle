import pytest

from apps.games.between import rules


def test_words_sort_in_romanian_alphabetical_order():
    words = ["țap", "sac", "tac", "șal", "zid", "în", "in", "ăla", "azi", "ac"]

    assert sorted(words, key=rules.sort_key) == [
        "ac",
        "azi",
        "ăla",
        "in",
        "în",
        "sac",
        "șal",
        "tac",
        "țap",
        "zid",
    ]


def test_a_word_comes_before_the_longer_words_it_starts():
    assert rules.sort_key("mașin") < rules.sort_key("mașina") < rules.sort_key("mașină")


def test_normalize_lowercases_and_fixes_old_diacritics():
    assert rules.normalize("  ŞARPE ") == "șarpe"
    assert rules.normalize("s\u0326arpe") == "șarpe"


@pytest.mark.parametrize("word", ["", "două cuvinte", "abc1", "dintr-un", "a" * 33])
def test_malformed_words(word):
    assert not rules.is_well_formed(word)


def test_closest_words_are_the_last_guess_on_each_side():
    guesses = [
        {"word": "drum", "position": rules.BEFORE},
        {"word": "sare", "position": rules.AFTER},
        {"word": "fag", "position": rules.BEFORE},
    ]

    assert rules.closest_words("casă", "soare", []) == ("casă", "soare")
    assert rules.closest_words("casă", "soare", guesses) == ("fag", "sare")


def test_known_letters_come_from_hints_or_from_both_ends():
    assert rules.known_letters("floare", "casă", "soare", hinted=0) == 0
    assert rules.known_letters("floare", "flaut", "fluture", hinted=0) == 2
    assert rules.known_letters("floare", "flaut", "fluture", hinted=3) == 3


@pytest.mark.parametrize(
    ("attempts", "hints", "expected"), [(1, 0, 10), (10, 0, 1), (3, 1, 6), (8, 3, 1)]
)
def test_score_of_a_solved_game(attempts, hints, expected):
    assert rules.score(solved=True, attempts=attempts, hints=hints) == expected


def test_an_unsolved_game_scores_0():
    assert rules.score(solved=False, attempts=10) == 0
