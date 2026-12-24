import pytest

from .factories import BOARD, GroupsPuzzleFactory, words_of

pytestmark = pytest.mark.django_db

GAME_URL = "/api/v1/games/groups/today/"
GUESS_URL = "/api/v1/games/groups/today/guess/"
GIVE_UP_URL = "/api/v1/games/groups/today/give-up/"


@pytest.fixture(autouse=True)
def board():
    return GroupsPuzzleFactory()


def guess(api_client, words):
    return api_client.post(GUESS_URL, {"words": words}, format="json")


def test_the_board_shows_16_shuffled_words_and_never_the_groups(api_client):
    response = api_client.get(GAME_URL)

    assert response.status_code == 200
    data = response.data
    assert data["status"] == "in_progress"
    assert sorted(data["words"]) == sorted(word for _title, words in BOARD for word in words)
    assert data["words"][:4] != words_of(1)
    assert data["found"] == []
    assert data["solution"] is None
    assert data["score"] is None
    assert data["max_mistakes"] == 4
    assert data["max_score"] == 100
    for _title, _words in BOARD:
        assert _title not in response.content.decode()


def test_a_right_guess_reveals_only_its_group(api_client):
    response = guess(api_client, words_of(2))

    assert response.status_code == 200
    assert response.data["found"] == [
        {"level": 2, "title": BOARD[1][0], "words": words_of(2)},
    ]
    assert response.data["guesses"] == [
        {"words": sorted(words_of(2)), "correct": True, "one_away": False},
    ]
    assert BOARD[0][0] not in response.content.decode()


def test_a_wrong_guess_counts_a_mistake(api_client):
    response = guess(api_client, words_of(1)[:3] + words_of(2)[:1])

    assert response.status_code == 200
    assert response.data["mistakes"] == 1
    assert response.data["guesses"][0]["correct"] is False
    assert response.data["guesses"][0]["one_away"] is True


def test_the_finished_game_has_its_score_time_and_every_group(api_client):
    for level in (1, 2, 3, 4):
        response = guess(api_client, words_of(level))

    assert response.data["status"] == "completed"
    assert response.data["solved"] is True
    assert response.data["score"] == 100
    assert response.data["duration_ms"] is not None
    assert [group["title"] for group in response.data["solution"]] == [t for t, _w in BOARD]


@pytest.mark.parametrize(
    ("words", "status", "code"),
    [
        (["OLT", "MUREȘ", "SIRET"], 400, "invalid"),
        (["OLT", "MUREȘ", "SIRET", "DUNĂRE"], 400, "invalid"),
    ],
)
def test_bad_guesses_are_refused(api_client, words, status, code):
    response = guess(api_client, words)

    assert response.status_code == status
    assert response.data["error"]["code"] == code


def test_the_same_guess_twice_is_a_conflict(api_client):
    words = words_of(1)[:2] + words_of(2)[:2]
    guess(api_client, words)

    response = guess(api_client, words)

    assert response.status_code == 409
    assert response.data["error"]["code"] == "already_guessed"


def test_giving_up_reveals_every_group(api_client):
    guess(api_client, words_of(1))

    response = api_client.post(GIVE_UP_URL)

    assert response.status_code == 200
    assert response.data["given_up"] is True
    assert response.data["score"] == 25
    assert len(response.data["solution"]) == 4


def test_a_finished_game_cant_be_played_again(api_client):
    api_client.post(GIVE_UP_URL)

    response = guess(api_client, words_of(1))

    assert response.status_code == 409
    assert response.data["error"]["code"] == "already_played"
