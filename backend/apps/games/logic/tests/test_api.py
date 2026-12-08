import pytest

from apps.games.logic import rules

from .factories import LogicPuzzleFactory

pytestmark = pytest.mark.django_db

GAME_URL = "/api/v1/games/logic/today/"
CELL_URL = "/api/v1/games/logic/today/cell/"
CLEAR_URL = "/api/v1/games/logic/today/clear/"
HINT_URL = "/api/v1/games/logic/today/hint/"
GIVE_UP_URL = "/api/v1/games/logic/today/give-up/"
SOLUTION_CELLS = list(enumerate(rules.DEMO_SOLUTION))


@pytest.fixture(autouse=True)
def todays_puzzle():
    LogicPuzzleFactory()


def set_cell(api_client, row, col, content="sun"):
    return api_client.post(CELL_URL, {"row": row, "col": col, "content": content}, format="json")


def test_board_shows_the_grid_without_the_solution(api_client):
    response = api_client.get(GAME_URL)

    assert response.status_code == 200
    data = response.data
    assert data["status"] == "in_progress"
    assert data["size"] == 6
    assert data["regions"] == rules.DEMO_REGIONS
    assert data["suns"] == [] and data["marks"] == []
    assert data["mistakes"] == 0
    assert data["score"] is None
    assert data["elapsed_ms"] == 0
    assert data["solution"] is None


def test_accepted_and_rejected_suns(api_client):
    accepted = set_cell(api_client, 0, 2).data
    rejected = set_cell(api_client, 0, 3).data

    assert accepted["rejected"] is False
    assert rejected["rejected"] is True
    assert rejected["conflicts"] == [[0, 2]]
    assert rejected["game"]["suns"] == [[0, 2]]
    assert rejected["game"]["mistakes"] == 1


def test_marks_are_saved_and_restored(api_client):
    set_cell(api_client, 1, 1, "mark")
    set_cell(api_client, 2, 2, "mark")

    assert api_client.get(GAME_URL).data["marks"] == [[1, 1], [2, 2]]


def test_a_cell_can_be_emptied(api_client):
    set_cell(api_client, 0, 0)

    response = set_cell(api_client, 0, 0, "empty")

    assert response.data["game"]["suns"] == []


def test_finishing_returns_the_score_duration_and_solution(api_client):
    response = None
    for row, col in SOLUTION_CELLS:
        response = set_cell(api_client, row, col)

    game = response.data["game"]
    assert game["status"] == "completed"
    assert game["solved"] is True
    assert 900 <= game["score"] <= 1000
    assert game["duration_ms"] is not None
    assert game["elapsed_ms"] == game["duration_ms"]
    assert game["solution"] == [list(cell) for cell in SOLUTION_CELLS]
    assert game["given_up"] is False


def test_clear_empties_the_board(api_client):
    set_cell(api_client, 0, 2)
    set_cell(api_client, 3, 3, "mark")

    response = api_client.post(CLEAR_URL)

    assert response.status_code == 200
    assert response.data["suns"] == [] and response.data["marks"] == []


@pytest.mark.parametrize(
    "body",
    [
        {"row": 6, "col": 0, "content": "sun"},
        {"row": -1, "col": 0, "content": "sun"},
        {"row": 0, "col": 0, "content": "moon"},
        {"row": 0, "col": 0},
        {},
    ],
)
def test_invalid_requests_return_invalid(api_client, body):
    response = api_client.post(CELL_URL, body, format="json")

    assert response.status_code == 400
    assert response.data["error"]["code"] == "invalid"


def test_playing_after_finishing_is_already_played(api_client):
    for row, col in SOLUTION_CELLS:
        set_cell(api_client, row, col)

    response = set_cell(api_client, 0, 0, "mark")

    assert response.status_code == 409
    assert response.data["error"]["code"] == "already_played"


def test_each_guest_has_their_own_game(api_client, client):
    set_cell(api_client, 0, 2)

    assert client.get(GAME_URL).json()["suns"] == []


def test_hint_returns_the_board_with_a_solution_cell(api_client):
    assert api_client.get(GAME_URL).data["hints"] == []

    response = api_client.post(HINT_URL)

    assert response.status_code == 200
    assert response.data["suns"] == []
    assert response.data["hint_penalty"] == 100
    [hint] = response.data["hints"]
    assert tuple(hint) in SOLUTION_CELLS


def test_hint_when_every_row_is_known_is_nothing_to_hint(api_client):
    for _ in SOLUTION_CELLS:
        api_client.post(HINT_URL)

    response = api_client.post(HINT_URL)

    assert response.status_code == 409
    assert response.data["error"]["code"] == "nothing_to_hint"


def test_giving_up_reveals_the_solution_without_a_solve_time(api_client):
    set_cell(api_client, *SOLUTION_CELLS[0])
    assert api_client.get(GAME_URL).data["given_up"] is False

    response = api_client.post(GIVE_UP_URL)

    assert response.status_code == 200
    data = response.data
    assert data["status"] == "completed"
    assert data["given_up"] is True
    assert data["solved"] is False
    assert data["score"] == 0
    assert data["duration_ms"] is None
    assert data["solution"] == [list(cell) for cell in SOLUTION_CELLS]
    assert data["suns"] == [list(SOLUTION_CELLS[0])]


def test_giving_up_twice_is_already_played(api_client):
    api_client.post(GIVE_UP_URL)

    response = api_client.post(GIVE_UP_URL)

    assert response.status_code == 409
    assert response.data["error"]["code"] == "already_played"
