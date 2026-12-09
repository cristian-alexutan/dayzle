import random
from datetime import timedelta

import pytest

from apps.accounts.models import User
from apps.common.time import today_in_romania
from apps.games.math import rules, services
from apps.games.math.exceptions import GenerationFailedError
from apps.puzzles.tests.factories import DailyPuzzleFactory
from apps.results.models import GameResult, PracticeGame

from .factories import MathPuzzleFactory

pytestmark = pytest.mark.django_db

PRACTICE_URL = "/api/v1/games/math/practice/"
NEW_URL = "/api/v1/games/math/practice/new/"
PROGRESS_URL = "/api/v1/games/math/practice/progress/"
SUBMIT_URL = "/api/v1/games/math/practice/submit/"
HINT_URL = "/api/v1/games/math/practice/hint/"
GIVE_UP_URL = "/api/v1/games/math/practice/give-up/"
DAILY_URL = "/api/v1/games/math/today/"
DAILY_SUBMIT_URL = "/api/v1/games/math/today/submit/"

SECRETS = ("solution", "min_operations", "difficulty")
PRACTICE_NUMBERS = [1, 2, 3, 25, 50, 100]


def body(*steps: tuple[int, str, int]) -> dict:
    return {"steps": [{"left": left, "op": op, "right": right} for left, op, right in steps]}


SOLVED = body((100, "*", 2), (50, "+", 3), (200, "+", 53))


@pytest.fixture(autouse=True)
def todays_puzzle():
    MathPuzzleFactory(target=101, numbers=[1, 1, 2, 2, 100, 75])


@pytest.fixture
def practice_puzzle(monkeypatch):
    content = services.prepare_puzzle(PRACTICE_NUMBERS, 253)
    monkeypatch.setattr(services, "_random_content", lambda rng: content)
    return content


@pytest.fixture
def subscriber(api_client):
    user = User.objects.create_user(username="ana", is_subscriber=True)
    api_client.force_login(user)
    return user


@pytest.mark.parametrize(
    "url", [PRACTICE_URL, NEW_URL, PROGRESS_URL, SUBMIT_URL, HINT_URL, GIVE_UP_URL]
)
def test_guests_cannot_practice(api_client, url):
    response = api_client.get(url) if url == PRACTICE_URL else api_client.post(url, SOLVED)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "authentication_required"
    assert not PracticeGame.objects.exists()


def test_signed_in_players_without_a_subscription_cannot_practice(api_client):
    api_client.force_login(User.objects.create_user(username="ion"))

    assert api_client.get(PRACTICE_URL).json()["error"]["code"] == "insufficient_tier"


def test_a_subscriber_gets_a_generated_board_without_secrets(api_client, subscriber):
    response = api_client.get(PRACTICE_URL)

    assert response.status_code == 200
    data = response.data
    assert data["status"] == "in_progress"
    assert "date" not in data and "duration_ms" not in data
    assert all(data[key] is None for key in SECRETS)
    assert rules.solve(data["numbers"], data["target"]) is not None
    assert api_client.get(PRACTICE_URL).data["numbers"] == data["numbers"]


def test_steps_are_saved_and_an_exact_step_finishes(api_client, subscriber, practice_puzzle):
    api_client.get(PRACTICE_URL)

    saved = api_client.post(PROGRESS_URL, body((100, "*", 2)), format="json")
    undone = api_client.post(PROGRESS_URL, body(), format="json")
    finished = api_client.post(PROGRESS_URL, SOLVED, format="json")

    assert saved.data["steps"] == [{"left": 100, "op": "*", "right": 2, "result": 200}]
    assert undone.data["steps"] == []
    assert finished.data["status"] == "completed"
    assert finished.data["solved"] is True
    assert finished.data["score"] == rules.EXACT_SCORE
    assert finished.data["difficulty"] == practice_puzzle.difficulty
    assert len(finished.data["solution"]) == practice_puzzle.min_operations


def test_giving_up_a_practice_shows_the_solution_and_scores_nothing(
    api_client, subscriber, practice_puzzle
):
    api_client.get(PRACTICE_URL)
    api_client.post(PROGRESS_URL, body((100, "*", 2)), format="json")

    response = api_client.post(GIVE_UP_URL)

    assert response.data["status"] == "completed"
    assert response.data["given_up"] is True
    assert response.data["solved"] is False
    assert response.data["score"] == 0
    assert len(response.data["solution"]) == practice_puzzle.min_operations
    assert api_client.post(GIVE_UP_URL).status_code == 409
    assert not GameResult.objects.exists()


def test_submit_scores_like_the_daily_and_hints_cost_points(
    api_client, subscriber, practice_puzzle
):
    api_client.get(PRACTICE_URL)

    hint = api_client.post(HINT_URL)
    response = api_client.post(SUBMIT_URL, body((100, "*", 2), (50, "+", 3)), format="json")

    assert hint.status_code == 200
    assert hint.data["hints"] == 1
    assert hint.data["hint_steps"] == practice_puzzle.solution[:1]
    assert hint.data["solution"] is None
    assert response.data["final_result"] == 200
    assert response.data["distance"] == 53
    assert response.data["score"] == rules.score(53, hints=1)
    assert api_client.post(SUBMIT_URL, SOLVED, format="json").status_code == 409


def test_practice_never_counts_and_leaves_the_daily_playable(
    api_client, subscriber, practice_puzzle
):
    api_client.get(PRACTICE_URL)
    api_client.post(PROGRESS_URL, SOLVED, format="json")

    assert not GameResult.objects.exists()
    daily = api_client.get(DAILY_URL).data
    assert daily["status"] == "in_progress"
    assert daily["steps"] == []


def test_a_finished_daily_does_not_block_practice(api_client, subscriber):
    api_client.post(DAILY_SUBMIT_URL, body((100, "+", 1)), format="json")

    assert api_client.get(PRACTICE_URL).data["status"] == "in_progress"


def test_play_again_starts_a_fresh_board(api_client, subscriber, practice_puzzle):
    api_client.get(PRACTICE_URL)
    api_client.post(PROGRESS_URL, SOLVED, format="json")

    response = api_client.post(NEW_URL)

    assert response.data["status"] == "in_progress"
    assert response.data["steps"] == []
    assert PracticeGame.objects.count() == 2


def test_practice_is_never_a_daily_puzzle_from_today_on(monkeypatch):
    tomorrow = DailyPuzzleFactory(game="math", date=today_in_romania() + timedelta(days=1))
    MathPuzzleFactory(daily_puzzle=tomorrow)
    daily = services.prepare_puzzle(PRACTICE_NUMBERS, 253)
    other = services.prepare_puzzle(PRACTICE_NUMBERS, 252)
    drawn = iter([daily, other])
    monkeypatch.setattr(services, "_random_content", lambda rng: next(drawn))

    practice = services.new_practice(User.objects.create_user(username="ana").player_id)

    assert practice.math_puzzle.target == 252


def test_a_failing_generator_falls_back_to_another_difficulty(monkeypatch):
    tried = []

    def generate(difficulty, rng=None):
        tried.append(difficulty)
        if len(tried) == 1:
            raise GenerationFailedError()
        return services.prepare_puzzle(PRACTICE_NUMBERS, 253)

    monkeypatch.setattr(services, "generate_puzzle", generate)

    content = services._random_content(random.Random(1))

    assert content.target == 253
    assert len(tried) == 2 and tried[0] != tried[1]


def test_without_any_generated_puzzle_practice_uses_the_fixed_one(monkeypatch):
    def fail(difficulty, rng=None):
        raise GenerationFailedError()

    monkeypatch.setattr(services, "generate_puzzle", fail)

    content = services._random_content(random.Random(1))

    assert (content.numbers, content.target) == (
        list(services.FALLBACK_NUMBERS),
        services.FALLBACK_TARGET,
    )


def test_practice_hints_run_out_once_the_whole_solution_is_shown(
    api_client, subscriber, practice_puzzle
):
    api_client.get(PRACTICE_URL)
    for _ in practice_puzzle.solution:
        api_client.post(HINT_URL)

    response = api_client.post(HINT_URL)

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "nothing_to_hint"
