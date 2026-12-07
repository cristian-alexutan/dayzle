from datetime import timedelta

import pytest

from apps.accounts.models import User
from apps.common.time import today_in_romania
from apps.games.word import services
from apps.puzzles.models import Game
from apps.puzzles.tests.factories import DailyPuzzleFactory
from apps.results.models import GameResult, PracticeGame

from .factories import WordFactory, WordPuzzleFactory

pytestmark = pytest.mark.django_db

PRACTICE_URL = "/api/v1/games/word/practice/"
NEW_URL = "/api/v1/games/word/practice/new/"
GUESS_URL = "/api/v1/games/word/practice/guess/"
HINT_URL = "/api/v1/games/word/practice/hint/"
GIVE_UP_URL = "/api/v1/games/word/practice/give-up/"
DAILY_URL = "/api/v1/games/word/today/"
DAILY_GUESS_URL = "/api/v1/games/word/today/guess/"


@pytest.fixture(autouse=True)
def bank():
    WordFactory(text="tunel", is_answer=False)
    WordPuzzleFactory(answer=WordFactory(text="carte"))
    WordFactory(text="munte")


@pytest.fixture
def subscriber(api_client):
    user = User.objects.create_user(username="ana", is_subscriber=True)
    api_client.force_login(user)
    return user


def answer_of(user) -> str:
    return (
        PracticeGame.objects.filter(player_id=user.player_id).latest("created_at").content["answer"]
    )


@pytest.mark.parametrize("url", [PRACTICE_URL, NEW_URL, GUESS_URL, HINT_URL, GIVE_UP_URL])
def test_guests_cannot_practice(api_client, url):
    response = api_client.get(url) if url == PRACTICE_URL else api_client.post(url)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "authentication_required"
    assert not PracticeGame.objects.exists()


def test_signed_in_players_without_a_subscription_cannot_practice(api_client):
    api_client.force_login(User.objects.create_user(username="ion"))

    response = api_client.get(PRACTICE_URL)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "insufficient_tier"


def test_admins_can_practice_without_a_subscription(api_client):
    api_client.force_login(User.objects.create_user(username="admin2", is_staff=True))

    assert api_client.get(PRACTICE_URL).status_code == 200


def test_the_practice_word_is_never_a_daily_word_from_today_on(api_client, subscriber):
    tomorrow = DailyPuzzleFactory(date=today_in_romania() + timedelta(days=1))
    WordPuzzleFactory(daily_puzzle=tomorrow, answer=WordFactory(text="lapte"))

    response = api_client.get(PRACTICE_URL)

    assert response.status_code == 200
    assert response.data["status"] == "in_progress"
    assert response.data["answer"] is None
    assert "date" not in response.data
    assert answer_of(subscriber) == "munte"
    assert "munte" not in response.content.decode()


def test_a_subscriber_plays_a_practice_to_the_end(api_client, subscriber):
    api_client.get(PRACTICE_URL)

    api_client.post(GUESS_URL, {"guess": "tunel"}, format="json")
    response = api_client.post(GUESS_URL, {"guess": "munte"}, format="json")

    assert response.data["status"] == "completed"
    assert response.data["solved"] is True
    assert response.data["answer"] == "munte"
    assert response.data["score"] == 5
    assert [guess["word"] for guess in response.data["guesses"]] == ["tunel", "munte"]
    assert api_client.post(GUESS_URL, {"guess": "munte"}, format="json").status_code == 409


def test_practice_never_counts_and_leaves_the_daily_playable(api_client, subscriber):
    api_client.get(PRACTICE_URL)
    api_client.post(GUESS_URL, {"guess": "munte"}, format="json")

    assert not GameResult.objects.exists()
    daily = api_client.get(DAILY_URL)
    assert daily.data["status"] == "in_progress"
    assert daily.data["guesses"] == []


def test_a_finished_daily_does_not_block_practice(api_client, subscriber):
    api_client.post(DAILY_GUESS_URL, {"guess": "carte"}, format="json")

    response = api_client.get(PRACTICE_URL)

    assert response.status_code == 200
    assert response.data["status"] == "in_progress"


def test_giving_up_a_practice_shows_the_word_and_scores_nothing(api_client, subscriber):
    api_client.get(PRACTICE_URL)
    api_client.post(GUESS_URL, {"guess": "tunel"}, format="json")

    response = api_client.post(GIVE_UP_URL)

    assert response.data["status"] == "completed"
    assert response.data["given_up"] is True
    assert response.data["solved"] is False
    assert response.data["score"] == 0
    assert response.data["answer"] == "munte"
    assert api_client.post(GIVE_UP_URL).status_code == 409
    assert not GameResult.objects.exists()


def test_play_again_starts_a_fresh_board_with_another_word(api_client, subscriber):
    WordFactory(text="lapte")
    api_client.get(PRACTICE_URL)
    first = answer_of(subscriber)
    api_client.post(GUESS_URL, {"guess": first}, format="json")

    response = api_client.post(NEW_URL)

    assert response.data["status"] == "in_progress"
    assert response.data["guesses"] == []
    assert answer_of(subscriber) != first
    assert api_client.get(PRACTICE_URL).data["guesses"] == []


def test_hints_reveal_letters_of_the_practice_word(api_client, subscriber):
    api_client.get(PRACTICE_URL)

    response = api_client.post(HINT_URL)

    assert response.status_code == 200
    [letter] = response.data["hints"]
    assert letter in "munte"


def test_unknown_words_do_not_use_up_a_practice_attempt(api_client, subscriber):
    api_client.get(PRACTICE_URL)

    response = api_client.post(GUESS_URL, {"guess": "zzzzz"}, format="json")

    assert response.json()["error"]["code"] == "not_a_word"
    assert api_client.get(PRACTICE_URL).data["guesses"] == []


def test_each_player_has_their_own_practice(subscriber):
    other = User.objects.create_user(username="dan", is_subscriber=True)
    mine = services.open_practice(subscriber.player_id)

    theirs = services.open_practice(other.player_id)

    assert mine.pk != theirs.pk
    assert theirs.game == Game.WORD
