import pytest

from apps.accounts.models import User
from apps.results.models import GameResult, PracticeGame

from .factories import BetweenPuzzleFactory

pytestmark = pytest.mark.usefixtures("dictionary")

URL = "/api/v1/games/between/practice/"


@pytest.fixture(autouse=True)
def daily(dictionary):
    return BetweenPuzzleFactory(word="floare")


@pytest.fixture
def subscriber(api_client):
    user = User.objects.create_user(username="ana", is_subscriber=True)
    api_client.force_login(user)
    return user


def guess(client, word):
    return client.post(f"{URL}guess/", {"guess": word}, content_type="application/json")


def test_guests_and_normal_users_cannot_practice(api_client):
    assert api_client.get(URL).status_code == 401

    api_client.force_login(User.objects.create_user(username="ion"))
    response = api_client.get(URL)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "insufficient_tier"


def test_practice_never_uses_the_daily_secret(api_client, subscriber):
    game = api_client.get(URL).json()

    assert PracticeGame.objects.get().content == {"answer": "fluture"}
    assert (game["start"], game["end"], game["answer"]) == ("fag", "zid", None)


def test_a_practice_round_never_counts_as_a_result(api_client, subscriber):
    api_client.get(URL)
    hinted = api_client.post(f"{URL}hint/").json()
    assert hinted["known_prefix"] == "f"
    assert guess(api_client, "flaut").json()["guesses"][0]["distance"] == 4

    game = guess(api_client, "fluture").json()

    assert (game["status"], game["solved"], game["score"]) == ("completed", True, 7)
    assert not GameResult.objects.exists()


def test_giving_up_and_starting_again(api_client, subscriber):
    api_client.get(URL)
    game = api_client.post(f"{URL}give-up/").json()
    assert (game["given_up"], game["answer"]) == (True, "fluture")

    again = api_client.post(f"{URL}new/").json()

    assert (again["status"], again["guesses"], again["answer"]) == ("in_progress", [], None)
