import uuid

import pytest

from apps.common.time import today_in_romania
from apps.games.groups import rules, services
from apps.games.groups.exceptions import AlreadyGuessedError, InvalidGuessError
from apps.puzzles.exceptions import NoPuzzleError
from apps.puzzles.models import Game
from apps.puzzles.tests.factories import DailyPuzzleFactory
from apps.results.exceptions import AlreadyPlayedError
from apps.results.models import GameResult

from .factories import BOARD, GroupsPuzzleFactory, words_of

pytestmark = pytest.mark.django_db

PLAYER = uuid.uuid4()


@pytest.fixture
def board():
    return GroupsPuzzleFactory()


def play(words, player=PLAYER):
    return services.guess(player, today_in_romania(), words)


def mixed() -> list[str]:
    """A wrong guess: 3 words of level 1 and one of level 2."""
    return words_of(1)[:3] + words_of(2)[:1]


def far_off() -> list[str]:
    """A wrong guess with 2 words of each of two groups."""
    return words_of(1)[:2] + words_of(2)[:2]


def test_opening_the_board_starts_the_game(board):
    game = services.open_game(PLAYER, today_in_romania())

    assert game.result.status == GameResult.Status.IN_PROGRESS
    assert [group.level for group in game.groups] == [1, 2, 3, 4]


def test_a_right_guess_finds_its_group_in_any_order_and_case(board):
    game = play([word.lower() for word in reversed(words_of(3))])

    assert game.result.details["found"] == [3]
    assert game.result.details["mistakes"] == 0
    assert game.result.status == GameResult.Status.IN_PROGRESS


def test_a_wrong_guess_is_a_mistake_and_says_when_it_was_one_away(board):
    play(mixed())
    game = play(far_off())

    assert game.result.details["mistakes"] == 2
    assert [guess["one_away"] for guess in game.result.details["guesses"]] == [True, False]
    assert all(guess["level"] is None for guess in game.result.details["guesses"])


def test_one_away_only_looks_at_groups_not_found_yet(board):
    play(words_of(2))
    with pytest.raises(InvalidGuessError):
        play(mixed())


def test_finding_every_group_solves_the_game_with_the_score_of_its_mistakes(board):
    play(mixed())
    for level in (1, 2, 3):
        play(words_of(level))

    game = play(words_of(4))

    assert game.result.status == GameResult.Status.COMPLETED
    assert game.result.solved is True
    assert game.result.score == rules.score(4, 1) == 95


def test_the_fourth_mistake_ends_the_game_unsolved(board):
    play(words_of(4))
    wrong = [
        words_of(1)[:3] + words_of(2)[:1],
        words_of(1)[:3] + words_of(2)[1:2],
        words_of(1)[:3] + words_of(2)[2:3],
        words_of(1)[:3] + words_of(2)[3:4],
    ]
    for words in wrong:
        game = play(words)

    assert game.result.status == GameResult.Status.COMPLETED
    assert game.result.solved is False
    assert game.result.score == rules.score(1, 4) == 5


def test_the_same_four_words_again_are_refused_without_a_mistake(board):
    play(mixed())

    with pytest.raises(AlreadyGuessedError):
        play(list(reversed(mixed())))
    assert services.open_game(PLAYER, today_in_romania()).result.details["mistakes"] == 1


@pytest.mark.parametrize(
    "words",
    [
        ["OLT", "MUREȘ", "SIRET"],
        ["OLT", "OLT", "MUREȘ", "SIRET"],
        ["OLT", "MUREȘ", "SIRET", "DUNĂRE"],
    ],
)
def test_a_guess_needs_4_different_words_of_the_board(board, words):
    with pytest.raises(InvalidGuessError):
        play(words)


def test_no_guess_after_the_game_ends(board):
    for level in (1, 2, 3, 4):
        play(words_of(level))

    with pytest.raises(AlreadyPlayedError):
        play(mixed())


def test_giving_up_keeps_the_points_of_the_groups_found(board):
    play(words_of(1))
    play(words_of(2)[:3] + words_of(3)[:1])

    game = services.give_up(PLAYER, today_in_romania())

    assert game.result.given_up is True
    assert game.result.solved is False
    assert game.result.score == rules.score(1, 1) == 20


def test_players_have_their_own_boards(board):
    play(words_of(1))

    other = services.open_game(uuid.uuid4(), today_in_romania())

    assert other.result.details == {}


def test_a_calendar_day_without_its_groups_has_no_puzzle():
    DailyPuzzleFactory(game=Game.GROUPS)

    with pytest.raises(NoPuzzleError):
        services.open_game(PLAYER, today_in_romania())


@pytest.mark.parametrize(
    "groups",
    [
        BOARD[:3],
        [*BOARD[:3], ("Repetat", ["OLT", "A", "B", "C"])],
        [*BOARD[:3], ("Trei", ["A", "B", "C"])],
    ],
)
def test_create_puzzle_needs_4_groups_of_4_different_words(groups):
    with pytest.raises(ValueError):
        services.create_puzzle(DailyPuzzleFactory(game=Game.GROUPS), groups)


def test_every_sample_board_is_valid():
    for board in services.sample_boards():
        services._check_groups(board)


def test_seed_makes_a_playable_board():
    daily = DailyPuzzleFactory(game=Game.GROUPS)

    services.seed_puzzle(daily)

    assert len(services.open_game(PLAYER, today_in_romania()).groups) == rules.GROUPS
