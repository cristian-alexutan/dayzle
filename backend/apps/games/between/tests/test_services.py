import uuid

import pytest

from apps.common.time import today_in_romania
from apps.games.between import rules, services
from apps.games.between.exceptions import (
    InvalidGuessError,
    NotAWordError,
    NothingToHintError,
    OutOfRangeError,
)
from apps.games.between.models import BetweenPuzzle, DictionaryWord
from apps.puzzles.exceptions import NoPuzzleError
from apps.puzzles.models import Game
from apps.puzzles.tests.factories import DailyPuzzleFactory
from apps.results.exceptions import AlreadyPlayedError
from apps.results.models import GameResult

from .conftest import WORDS
from .factories import BetweenPuzzleFactory

pytestmark = pytest.mark.usefixtures("dictionary")

GUEST = uuid.uuid4()


def today():
    return today_in_romania()


def play(*words):
    for word in words:
        game = services.guess(GUEST, today(), word)
    return game


class TestDictionary:
    def test_import_ranks_words_and_marks_forms_and_secrets(self):
        words = list(DictionaryWord.objects.values_list("text", "rank", "is_lemma"))

        assert words[:3] == [("ac", 0, True), ("casă", 1, True), ("case", 2, False)]
        assert [w for w, _, _ in words] == sorted((w for w, _, _ in words), key=rules.sort_key)
        answers = DictionaryWord.objects.filter(is_answer=True)
        assert [word.text for word in answers] == ["floare", "fluture"]

    def test_import_skips_secrets_that_cannot_be_used(self):
        report = services.import_dictionary(WORDS, ["ac", "zid", "flori", "nicăieri", "floare"])

        assert report.skipped == ["ac", "zid", "flori", "nicăieri"]
        assert report.answers == 1

    def test_importing_again_updates_ranks_and_keeps_chosen_secrets(self):
        DictionaryWord.objects.filter(text="fag").update(is_answer=True)
        words = [word for word in WORDS if word != "case"] + ["abac*", "ac"]

        services.import_dictionary(words, ["floare"])

        fag = DictionaryWord.objects.get(text="fag")
        assert (fag.rank, fag.is_answer) == (4, True)
        assert not DictionaryWord.objects.filter(text="case").exists()
        # Listed twice, once as a dictionary form.
        assert DictionaryWord.objects.get(text="ac").is_lemma


class TestStart:
    def test_starts_about_as_far_on_each_side(self):
        BetweenPuzzleFactory()

        secret = services.open_game(GUEST, today()).secret

        assert (secret.start.text, secret.end.text) == ("casă", "sare")

    def test_starting_words_are_dictionary_forms(self):
        # 5 places before "floarea" (7) is "case" (2), an inflected form between "casă" and "drum".
        secret = services.get_secret(DictionaryWord.objects.get(text="floarea"))

        assert secret.start.text in ("casă", "drum")

    def test_no_secret_for_the_day(self):
        DailyPuzzleFactory(game=Game.BETWEEN)

        with pytest.raises(NoPuzzleError):
            services.open_game(GUEST, today())


class TestGuess:
    @pytest.fixture(autouse=True)
    def puzzle(self, dictionary):
        return BetweenPuzzleFactory()

    def test_says_the_place_and_the_distance(self):
        game = play("drum", "Fulg")

        assert game.played.details["guesses"] == [
            {"word": "drum", "position": "before", "distance": 3},
            {"word": "fulg", "position": "after", "distance": 4},
        ]
        assert game.played.status == GameResult.Status.IN_PROGRESS

    def test_inflected_forms_are_accepted(self):
        assert play("flori").played.details["guesses"][0]["distance"] == 2

    def test_the_secret_solves_the_game(self):
        result = play("drum", "floare").played

        assert (result.status, result.solved, result.score) == ("completed", True, 9)
        assert result.details["guesses"][-1] == {
            "word": "floare",
            "position": "correct",
            "distance": 0,
        }

    def test_the_last_wrong_guess_ends_the_game(self, monkeypatch):
        monkeypatch.setattr(rules, "MAX_ATTEMPTS", 2)

        result = play("drum", "fulg").played

        assert (result.status, result.solved, result.score) == ("completed", False, 0)
        with pytest.raises(AlreadyPlayedError):
            play("floare")

    # The starting words, words outside them, a guessed word and one outside the new range.
    @pytest.mark.parametrize("word", ["casă", "sare", "ac", "șarpe", "fag", "drum"])
    def test_out_of_range_words_cost_nothing(self, word):
        play("fag")

        with pytest.raises(OutOfRangeError) as error:
            play(word)

        assert error.value.details == {"start": "fag", "end": "sare"}
        assert len(GameResult.objects.get().details["guesses"]) == 1

    def test_unknown_and_malformed_words_cost_nothing(self):
        with pytest.raises(NotAWordError):
            play("floar")
        with pytest.raises(InvalidGuessError):
            play("două cuvinte")

        assert GameResult.objects.get().details.get("guesses", []) == []

    def test_diacritics_are_required(self):
        with pytest.raises(NotAWordError):
            play("sarpe")


class TestHint:
    @pytest.fixture(autouse=True)
    def puzzle(self, dictionary):
        return BetweenPuzzleFactory()

    def test_reveals_the_next_letter_and_costs_points(self):
        services.hint(GUEST, today())
        game = services.hint(GUEST, today())

        assert game.played.details["hints"] == ["f", "fl"]
        assert play("floare").played.score == 10 - 2 * rules.HINT_PENALTY

    def test_skips_the_letters_both_ends_share(self):
        play("flaut", "fluture")

        game = services.hint(GUEST, today())

        # Between "flaut" and "fluture" every word starts with "fl".
        assert game.played.details["hints"] == ["flo"]

    def test_nothing_left_to_hint(self):
        for _ in "floare":
            services.hint(GUEST, today())

        with pytest.raises(NothingToHintError):
            services.hint(GUEST, today())


def test_give_up_ends_the_game_unsolved():
    BetweenPuzzleFactory()
    play("drum")

    result = services.give_up(GUEST, today()).played

    assert (result.status, result.solved, result.score) == ("completed", False, 0)
    assert result.given_up


def test_seed_uses_a_secret_not_used_yet():
    BetweenPuzzleFactory(word="floare")
    day = DailyPuzzleFactory(game=Game.BETWEEN, date=today().replace(year=today().year + 1, day=1))

    services.seed_puzzle(day)

    assert BetweenPuzzle.objects.get(daily_puzzle=day).answer.text == "fluture"
