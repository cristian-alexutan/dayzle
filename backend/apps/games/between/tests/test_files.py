"""The committed word lists: checked without loading the whole dictionary into the database."""

import gzip

from apps.games.between import rules, services
from apps.games.word.services import ANSWERS_FILE as WORD_ANSWERS_FILE


def test_every_secret_in_the_file_can_be_used():
    with gzip.open(services.DICTIONARY_FILE, "rt", encoding="utf-8") as file:
        lines = services._content_lines(file.read())
    rank = {line.removesuffix("*"): index for index, line in enumerate(lines)}
    lemmas = {line.removesuffix("*") for line in lines if line.endswith("*")}
    answers = services._content_lines(services.ANSWERS_FILE.read_text(encoding="utf-8"))
    word_answers = WORD_ANSWERS_FILE.read_text(encoding="utf-8").split()

    assert len(answers) == len(set(answers)) >= 300
    for answer in answers:
        assert answer in lemmas
        assert rules.RANGE_SIDE <= rank[answer] < len(lines) - rules.RANGE_SIDE
        assert answer not in word_answers  # so the two games never share a day's word


def test_the_dictionary_file_is_sorted_and_well_formed():
    with gzip.open(services.DICTIONARY_FILE, "rt", encoding="utf-8") as file:
        words = [line.removesuffix("*") for line in services._content_lines(file.read())]

    assert all(rules.is_well_formed(word) for word in words)
    keys = [rules.sort_key(word) for word in words]
    assert all(a < b for a, b in zip(keys, keys[1:], strict=False))
