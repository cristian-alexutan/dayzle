"""Tests for badge awarding: the rules, the levels and the reaction to a finished game."""

from datetime import timedelta

import pytest

from apps.accounts.models import User
from apps.common.time import today_in_romania
from apps.games.word.tests.factories import WordFactory, WordPuzzleFactory
from apps.puzzles.models import Game
from apps.puzzles.tests.factories import DailyPuzzleFactory
from apps.results.models import GameResult
from apps.results.tests.factories import GameResultFactory
from apps.stats import rules
from apps.stats.models import BadgeDefinition, UserBadge
from apps.stats.services import award_badges

pytestmark = pytest.mark.django_db

DONE = GameResult.Status.COMPLETED


@pytest.fixture
def user() -> User:
    return User.objects.create_user("ana")


def finished(user, game=Game.WORD, day=None, *, solved=True, details=None, archive=False):
    """A finished result of the user (stored under their player id, as the games do)."""
    puzzle = DailyPuzzleFactory(game=game, date=day or today_in_romania())
    return GameResultFactory(
        daily_puzzle=puzzle,
        guest_id=user.player_id,
        status=DONE,
        solved=solved,
        details=details or {},
        is_archive=archive,
    )


def keys(user) -> dict[str, int]:
    return {item.badge.key: item.level for item in UserBadge.objects.filter(user=user)}


def test_definitions_are_synced_after_migrating():
    assert set(BadgeDefinition.objects.values_list("key", flat=True)) == {
        "streak",
        "regular",
        "completionist",
        "first_try",
        "perfect_quiz",
        "flawless",
        "on_target",
        "bullseye",
        "clean_sweep",
    }
    assert BadgeDefinition.objects.get(key="streak").levels == [7, 30, 100]


def test_guests_earn_nothing():
    result = GameResultFactory(status=DONE, solved=True, details={"guesses": [{}]})

    assert award_badges(result) == []
    assert UserBadge.objects.count() == 0


def test_an_unfinished_game_earns_nothing(user):
    result = finished(user, details={"guesses": [{}]})
    result.status = GameResult.Status.IN_PROGRESS

    assert award_badges(result) == []


# Perfect play


@pytest.mark.parametrize(
    ("game", "solved", "details", "badge"),
    [
        (Game.WORD, True, {"guesses": [{}]}, "first_try"),
        (Game.LOGIC, True, {"mistakes": 0, "hints": []}, "flawless"),
        (Game.MATH, True, {"distance": 0, "hints": 0}, "on_target"),
        (Game.TRIVIA, True, {"answers": [{"is_correct": True}] * 5}, "perfect_quiz"),
        (Game.GEO, True, {"guesses": [{"score": 400}, {"score": 1000}]}, "bullseye"),
        (Game.GROUPS, True, {"found": [1, 2, 3, 4], "mistakes": 0}, "clean_sweep"),
    ],
)
def test_perfect_play_earns_the_games_badge(user, game, solved, details, badge):
    award_badges(finished(user, game, solved=solved, details=details))

    assert keys(user)[badge] == 1


@pytest.mark.parametrize(
    ("game", "solved", "details"),
    [
        (Game.WORD, True, {"guesses": [{}, {}]}),
        (Game.WORD, False, {"guesses": [{}]}),
        (Game.LOGIC, True, {"mistakes": 1}),
        (Game.MATH, True, {"distance": 0, "hints": 0}),  # replaced below with a miss
        (Game.TRIVIA, True, {"answers": [{"is_correct": True}] * 4 + [{"is_correct": False}]}),
        (Game.GEO, True, {"guesses": [{"score": 999}]}),
        (Game.GROUPS, True, {"found": [1, 2, 3, 4], "mistakes": 1}),
        (Game.GROUPS, False, {"found": [1, 2], "mistakes": 0}),
    ],
)
def test_near_misses_earn_no_game_badge(user, game, solved, details):
    if game == Game.MATH:
        details = {"distance": 3, "hints": 0}

    award_badges(finished(user, game, solved=solved, details=details))

    assert set(keys(user)) <= {"regular", "streak"}


@pytest.mark.parametrize(
    ("game", "details"),
    [
        (Game.WORD, {"guesses": [{}], "hints": ["a"]}),
        (Game.LOGIC, {"mistakes": 0, "hints": [[0, 0]]}),
        (Game.MATH, {"distance": 0, "hints": 1}),
        (Game.TRIVIA, {"answers": [{"is_correct": True}] * 5, "hints": [{"question": 1}]}),
        (Game.GEO, {"guesses": [{"score": 1000}], "hints": [{"round": 1}]}),
    ],
)
def test_a_hint_rules_out_the_perfect_play_badge(user, game, details):
    award_badges(finished(user, game, details=details))

    assert set(keys(user)) <= {"regular", "streak"}


# Progress badges


def test_regular_levels_at_10_50_and_100_finished_games(user):
    assert [rules.level_for("regular", n) for n in (9, 10, 49, 50, 99, 100, 500)] == [
        0,
        1,
        1,
        2,
        2,
        3,
        3,
    ]


def test_regular_is_awarded_on_the_tenth_finished_game_and_counts_the_archive(user):
    today = today_in_romania()
    for offset in range(1, 10):
        finished(user, day=today - timedelta(days=offset * 2), archive=True)
    assert "regular" not in keys(user)

    awarded = award_badges(finished(user, day=today))

    assert [(item.key, item.level, item.is_new) for item in awarded] == [("regular", 1, True)]


def test_streak_counts_consecutive_days_ending_at_the_finished_game(user):
    today = today_in_romania()
    for offset in range(1, 7):
        finished(user, day=today - timedelta(days=offset))

    awarded = award_badges(finished(user, day=today))

    assert {(item.key, item.level) for item in awarded} == {("streak", 1)}


def test_a_gap_or_an_archive_game_does_not_extend_the_streak(user):
    today = today_in_romania()
    for offset in (1, 2, 3, 5, 6, 7):  # day 4 is missing
        finished(user, day=today - timedelta(days=offset))
    finished(user, Game.MATH, day=today - timedelta(days=4), archive=True)

    award_badges(finished(user, day=today))

    assert "streak" not in keys(user)


def test_streak_levels_at_7_30_and_100_days():
    assert [rules.level_for("streak", n) for n in (6, 7, 29, 30, 99, 100)] == [0, 1, 1, 2, 2, 3]


def test_completionist_needs_every_game_on_the_same_day(user):
    today = today_in_romania()
    for game in (Game.WORD, Game.LOGIC, Game.MATH, Game.TRIVIA, Game.GROUPS):
        award_badges(finished(user, game, day=today))
    assert "completionist" not in keys(user)

    awarded = award_badges(finished(user, Game.GEO, day=today))

    assert "completionist" in {item.key for item in awarded}


def test_games_on_different_days_are_not_a_completionist(user):
    today = today_in_romania()
    for offset, game in enumerate(Game.values):
        award_badges(finished(user, game, day=today - timedelta(days=offset)))

    assert "completionist" not in keys(user)


# Keeping badges


def test_a_badge_goes_up_a_level_and_is_never_taken_back(user):
    first = finished(user, details={"guesses": [{}]})
    award_badges(first)
    badge = UserBadge.objects.get(user=user, badge__key="first_try")
    badge.level = 1
    badge.save()

    # Earning it again changes nothing, and a worse game never lowers a badge.
    assert award_badges(finished(user, day=today_in_romania() - timedelta(days=2))) == []
    assert keys(user)["first_try"] == 1


def test_a_level_up_updates_the_same_badge(user):
    today = today_in_romania()
    for offset in range(9):
        finished(user, day=today - timedelta(days=offset * 2 + 1), archive=True)
    award_badges(finished(user, day=today))
    assert keys(user)["regular"] == 1

    for offset in range(40):
        finished(user, day=today - timedelta(days=100 + offset), archive=True)
    awarded = award_badges(finished(user, Game.MATH, day=today))

    assert [(item.key, item.level, item.is_new) for item in awarded] == [("regular", 2, False)]
    assert UserBadge.objects.filter(user=user, badge__key="regular").count() == 1


# Reacting to a finished game


def test_finishing_a_game_awards_badges_without_results_knowing(
    api_client, user, django_capture_on_commit_callbacks
):
    WordFactory(text="carte")
    WordPuzzleFactory(answer=WordFactory(text="carte"))
    api_client.force_login(user)

    with django_capture_on_commit_callbacks(execute=True):
        response = api_client.post(
            "/api/v1/games/word/today/guess/", {"guess": "carte"}, format="json"
        )

    assert response.status_code == 200
    assert keys(user) == {"first_try": 1}


def test_a_failing_receiver_does_not_break_the_result(
    api_client, user, django_capture_on_commit_callbacks, monkeypatch
):
    WordFactory(text="carte")
    WordPuzzleFactory(answer=WordFactory(text="carte"))
    api_client.force_login(user)

    def boom(result):
        raise RuntimeError("badge bug")

    monkeypatch.setattr("apps.stats.receivers.award_badges", boom)

    with django_capture_on_commit_callbacks(execute=True):
        response = api_client.post(
            "/api/v1/games/word/today/guess/", {"guess": "carte"}, format="json"
        )

    assert response.status_code == 200
    assert GameResult.objects.get().status == DONE
