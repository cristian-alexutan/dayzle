from datetime import timedelta

import pytest

from apps.common.time import today_in_romania

from .factories import BetweenPuzzleFactory

pytestmark = pytest.mark.usefixtures("dictionary")

URL = "/api/v1/games/between/today/"
GUESS_URL = f"{URL}guess/"
HINT_URL = f"{URL}hint/"
GIVE_UP_URL = f"{URL}give-up/"


@pytest.fixture(autouse=True)
def puzzle(dictionary):
    return BetweenPuzzleFactory()


def guess(client, word):
    return client.post(GUESS_URL, {"guess": word}, content_type="application/json")


def error_code(response):
    return response.json()["error"]["code"]


def test_opening_the_game_shows_the_range_but_not_the_secret(api_client):
    response = api_client.get(URL)

    assert response.status_code == 200
    assert "floare" not in response.content.decode()
    assert response.json() == {
        "date": today_in_romania().isoformat(),
        "status": "in_progress",
        "start": "casă",
        "end": "sare",
        "range_side": 5,
        "max_attempts": 10,
        "guesses": [],
        "known_prefix": "",
        "hints_used": 0,
        "hint_penalty": 2,
        "answer": None,
        "solved": None,
        "score": None,
        "given_up": False,
        "duration_ms": None,
    }


def test_guessing_until_solved(api_client):
    first = guess(api_client, "fag").json()
    assert first["guesses"] == [{"word": "fag", "position": "before", "distance": 2}]
    assert first["answer"] is None

    last = guess(api_client, "floare").json()
    assert (last["status"], last["solved"], last["score"]) == ("completed", True, 9)
    assert last["answer"] == "floare"
    assert last["duration_ms"] is not None

    assert error_code(guess(api_client, "fulg")) == "already_played"


@pytest.mark.parametrize(
    ("word", "code"),
    [("zid", "out_of_range"), ("xyz", "not_a_word"), ("a b", "invalid"), ("", "invalid")],
)
def test_refused_guesses(api_client, word, code):
    response = guess(api_client, word)

    assert response.status_code == 400
    assert error_code(response) == code


def test_a_hint_shows_the_known_letters(api_client):
    game = api_client.post(HINT_URL).json()

    assert (game["known_prefix"], game["hints_used"]) == ("f", 1)


def test_letters_both_ends_share_are_known_without_hints(api_client):
    guess(api_client, "flaut")
    game = guess(api_client, "fluture").json()

    assert (game["known_prefix"], game["hints_used"]) == ("fl", 0)


def test_giving_up_reveals_the_secret(api_client):
    game = api_client.post(GIVE_UP_URL).json()

    assert (game["given_up"], game["solved"], game["answer"]) == (True, False, "floare")


def test_the_landing_page_status_counts_the_guesses(api_client):
    guess(api_client, "fag")
    guess(api_client, "floare")

    status = api_client.get("/api/v1/results/between/today/").json()

    assert (status["status"], status["guesses"], status["score"]) == ("completed", 2, 9)


def test_a_day_without_a_puzzle(api_client, puzzle):
    puzzle.delete()

    response = api_client.get(URL)

    assert response.status_code == 404
    assert error_code(response) == "no_puzzle"


def test_a_past_day_is_not_open_to_guests(api_client):
    yesterday = today_in_romania() - timedelta(days=1)

    assert api_client.get(f"/api/v1/games/between/{yesterday}/").status_code in (401, 403)
