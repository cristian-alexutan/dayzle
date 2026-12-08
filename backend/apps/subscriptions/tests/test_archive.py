"""Tests for archive access, the archive endpoints and archive play."""

from datetime import timedelta

import pytest

from apps.accounts.models import User
from apps.common.time import today_in_romania
from apps.games.word.tests.factories import WordFactory, WordPuzzleFactory
from apps.puzzles.models import Game
from apps.puzzles.tests.factories import DailyPuzzleFactory
from apps.results.models import GameResult
from apps.results.selectors import daily_results
from apps.results.tests.factories import GameResultFactory

pytestmark = pytest.mark.django_db

ARCHIVE = "/api/v1/subscriptions/archive/"


@pytest.fixture
def yesterday():
    return today_in_romania() - timedelta(days=1)


@pytest.fixture
def past_word(yesterday):
    """Yesterday's Word puzzle, with content."""
    WordFactory(text="vulpe")
    return WordPuzzleFactory(
        daily_puzzle=DailyPuzzleFactory(game=Game.WORD, date=yesterday),
        answer=WordFactory(text="carte"),
    )


def _login(api_client, **attrs) -> User:
    user = User.objects.create_user(f"u{User.objects.count()}", **attrs)
    api_client.force_login(user)
    return user


def test_guest_gets_401_and_user_gets_403_on_the_archive(api_client, past_word, yesterday):
    for url in (ARCHIVE, f"{ARCHIVE}word/{yesterday}/", f"/api/v1/games/word/{yesterday}/"):
        assert api_client.get(url).status_code == 401

    _login(api_client)
    for url in (ARCHIVE, f"{ARCHIVE}word/{yesterday}/", f"/api/v1/games/word/{yesterday}/"):
        response = api_client.get(url)
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "insufficient_tier"


def test_todays_game_stays_open_to_guests(api_client):
    WordFactory(text="vulpe")
    WordPuzzleFactory(answer=WordFactory(text="carte"))

    assert api_client.get("/api/v1/games/word/today/").status_code == 200


@pytest.mark.parametrize("attrs", [{"is_subscriber": True}, {"is_staff": True}])
def test_subscribers_and_admins_list_past_puzzles(api_client, past_word, yesterday, attrs):
    _login(api_client, **attrs)

    body = api_client.get(ARCHIVE).json()

    assert body == [{"game": "word", "date": yesterday.isoformat(), "status": "not_played"}]


def test_list_filters_by_game_and_skips_today_and_puzzles_without_content(
    api_client, past_word, yesterday
):
    DailyPuzzleFactory(game=Game.WORD, date=today_in_romania())
    DailyPuzzleFactory(game=Game.WORD, date=yesterday - timedelta(days=1))  # no content
    _login(api_client, is_subscriber=True)

    assert len(api_client.get(ARCHIVE).json()) == 1
    assert api_client.get(f"{ARCHIVE}?game=math").json() == []


def test_list_shows_what_the_player_already_played(api_client, past_word, yesterday):
    user = _login(api_client, is_subscriber=True)
    GameResultFactory(
        daily_puzzle=past_word.daily_puzzle,
        guest_id=user.player_id,
        user=user,
        status=GameResult.Status.COMPLETED,
        is_archive=True,
    )

    assert api_client.get(ARCHIVE).json()[0]["status"] == "completed"


def test_load_a_past_puzzle_then_play_it_once(api_client, past_word, yesterday):
    _login(api_client, is_subscriber=True)
    url = f"{ARCHIVE}word/{yesterday}/"

    assert api_client.get(url).json() == {
        "game": "word",
        "date": yesterday.isoformat(),
        "status": "not_played",
    }

    # Playing it through the game's own endpoints saves an archive result.
    for _ in range(6):
        api_client.post(f"/api/v1/games/word/{yesterday}/guess/", {"guess": "vulpe"}, format="json")
    result = GameResult.objects.get(daily_puzzle=past_word.daily_puzzle)
    assert result.is_archive is True
    assert result.status == GameResult.Status.COMPLETED

    again = api_client.get(url)
    assert again.status_code == 409
    assert again.json()["error"]["code"] == "already_played"


def test_an_unfinished_archive_game_can_be_resumed(api_client, past_word, yesterday):
    _login(api_client, is_subscriber=True)
    api_client.post(f"/api/v1/games/word/{yesterday}/guess/", {"guess": "vulpe"}, format="json")

    assert api_client.get(f"{ARCHIVE}word/{yesterday}/").json()["status"] == "in_progress"


def test_load_rejects_today_future_unknown_games_and_missing_puzzles(api_client, past_word):
    _login(api_client, is_subscriber=True)
    today = today_in_romania()

    assert api_client.get(f"{ARCHIVE}word/{today}/").status_code == 404
    assert api_client.get(f"{ARCHIVE}word/{today + timedelta(days=1)}/").status_code == 404
    assert api_client.get(f"{ARCHIVE}word/{today - timedelta(days=9)}/").status_code == 404
    assert api_client.get(f"{ARCHIVE}chess/{today - timedelta(days=1)}/").status_code == 404


def test_cancelling_locks_the_archive_again(api_client, past_word, yesterday):
    _login(api_client)
    api_client.post("/api/v1/subscriptions/activate/")
    assert api_client.get(ARCHIVE).status_code == 200

    api_client.post("/api/v1/subscriptions/cancel/")

    assert api_client.get(ARCHIVE).status_code == 403


def test_daily_results_leave_out_the_archive():
    daily = GameResultFactory(is_archive=False)
    GameResultFactory(
        is_archive=True,
        daily_puzzle=DailyPuzzleFactory(date=today_in_romania() - timedelta(days=1)),
    )

    assert list(daily_results()) == [daily]
    assert GameResult.objects.count() == 2  # stats read every result, archive included
