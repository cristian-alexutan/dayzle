import random
from datetime import timedelta

import pytest
from django.utils import timezone

from apps.accounts.models import User
from apps.games.logic import rules, services
from apps.results.models import GameResult, PracticeGame

from .factories import LogicPuzzleFactory

pytestmark = pytest.mark.django_db

PRACTICE_URL = "/api/v1/games/logic/practice/"
NEW_URL = "/api/v1/games/logic/practice/new/"
CELL_URL = "/api/v1/games/logic/practice/cell/"
CLEAR_URL = "/api/v1/games/logic/practice/clear/"
HINT_URL = "/api/v1/games/logic/practice/hint/"
GIVE_UP_URL = "/api/v1/games/logic/practice/give-up/"
HEARTBEAT_URL = "/api/v1/results/logic/practice/heartbeat/"
DAILY_URL = "/api/v1/games/logic/today/"
DAILY_CELL_URL = "/api/v1/games/logic/today/cell/"


@pytest.fixture
def subscriber(api_client):
    user = User.objects.create_user(username="ana", is_subscriber=True)
    api_client.force_login(user)
    return user


def practice_of(user) -> PracticeGame:
    return PracticeGame.objects.filter(player_id=user.player_id).latest("created_at")


def set_cell(api_client, row, col, content="sun", url=CELL_URL):
    return api_client.post(url, {"row": row, "col": col, "content": content}, format="json")


def solve(api_client, user):
    response = None
    for row, col in enumerate(practice_of(user).content["solution"]):
        response = set_cell(api_client, row, col)
    return response


@pytest.mark.parametrize("size", rules.PRACTICE_SIZES)
def test_generated_grids_are_valid_with_one_solution(size):
    rng = random.Random(size)
    for _ in range(3):
        regions, solution = rules.generate(size, rng)
        assert rules.validate_puzzle(size, regions, solution) == []


def test_the_generator_gives_up_after_its_tries(monkeypatch):
    monkeypatch.setattr(rules, "GENERATION_TRIES", 3)
    monkeypatch.setattr(rules, "count_solutions", lambda regions: 2)

    with pytest.raises(rules.GenerationFailedError):
        rules.generate(6, random.Random(1))


@pytest.mark.parametrize(
    "request_practice",
    [
        lambda client: client.get(PRACTICE_URL),
        lambda client: client.post(NEW_URL),
        lambda client: set_cell(client, 0, 0),
        lambda client: client.post(CLEAR_URL),
        lambda client: client.post(HINT_URL),
        lambda client: client.post(GIVE_UP_URL),
        lambda client: client.post(HEARTBEAT_URL),
    ],
)
def test_guests_cannot_practice(api_client, request_practice):
    response = request_practice(api_client)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "authentication_required"


def test_signed_in_players_without_a_subscription_cannot_practice(api_client):
    api_client.force_login(User.objects.create_user(username="ion"))

    assert api_client.get(PRACTICE_URL).json()["error"]["code"] == "insufficient_tier"


def test_a_first_practice_is_a_generated_six_by_six_grid_without_its_solution(
    api_client, subscriber
):
    data = api_client.get(PRACTICE_URL).json()

    content = practice_of(subscriber).content
    assert data["size"] == 6
    assert data["regions"] == content["regions"]
    assert rules.validate_puzzle(6, content["regions"], content["solution"]) == []
    assert data["solution"] is None
    assert "date" not in data


def test_a_subscriber_solves_a_practice_and_is_scored_on_time_like_the_daily(
    api_client, subscriber
):
    api_client.get(PRACTICE_URL)
    PracticeGame.objects.filter(pk=practice_of(subscriber).pk).update(
        active_ms=3 * 60_000, last_active_at=timezone.now()
    )

    response = solve(api_client, subscriber)

    game = response.json()["game"]
    assert game["status"] == "completed"
    assert game["solved"] is True
    assert game["duration_ms"] >= 3 * 60_000
    assert game["score"] == rules.score(6, game["duration_ms"], 0)
    assert game["solution"] == [
        [row, col] for row, col in enumerate(practice_of(subscriber).content["solution"])
    ]
    assert set_cell(api_client, 0, 0).status_code == 409


def test_practice_never_counts_and_leaves_the_daily_playable(api_client, subscriber):
    LogicPuzzleFactory()
    api_client.get(PRACTICE_URL)
    solve(api_client, subscriber)

    assert not GameResult.objects.exists()
    daily = api_client.get(DAILY_URL).json()
    assert daily["status"] == "in_progress"
    assert daily["suns"] == []


def test_a_finished_daily_does_not_block_practice(api_client, subscriber):
    LogicPuzzleFactory()
    for row, col in enumerate(rules.DEMO_SOLUTION):
        set_cell(api_client, row, col, url=DAILY_CELL_URL)

    response = api_client.get(PRACTICE_URL)

    assert response.status_code == 200
    assert response.json()["status"] == "in_progress"


def test_a_heartbeat_counts_practice_time(api_client, subscriber):
    api_client.get(PRACTICE_URL)
    PracticeGame.objects.filter(pk=practice_of(subscriber).pk).update(
        last_active_at=timezone.now() - timedelta(seconds=10)
    )

    response = api_client.post(HEARTBEAT_URL)

    assert response.status_code == 204
    assert practice_of(subscriber).active_ms >= 10_000
    assert api_client.get(PRACTICE_URL).json()["elapsed_ms"] >= 10_000


def test_a_heartbeat_needs_a_practice_in_progress(api_client, subscriber):
    assert api_client.post(HEARTBEAT_URL).json()["error"]["code"] == "not_started"

    api_client.get(PRACTICE_URL)
    api_client.post(GIVE_UP_URL)

    assert api_client.post(HEARTBEAT_URL).json()["error"]["code"] == "already_played"


def test_the_player_picks_the_size_and_play_again_keeps_it(api_client, subscriber):
    api_client.get(PRACTICE_URL)
    first = practice_of(subscriber).content["regions"]

    chosen = api_client.post(NEW_URL, {"size": 5}, format="json").json()
    again = api_client.post(NEW_URL).json()

    assert (chosen["size"], again["size"]) == (5, 5)
    assert again["suns"] == [] and again["status"] == "in_progress"
    assert practice_of(subscriber).content["regions"] != first


@pytest.mark.parametrize("size", [4, 9, "big"])
def test_sizes_outside_the_practice_range_are_refused(api_client, subscriber, size):
    response = api_client.post(NEW_URL, {"size": size}, format="json")

    assert response.status_code == 400


def test_practice_never_gives_a_daily_grid_from_today_on(subscriber, monkeypatch):
    LogicPuzzleFactory()
    grids = iter(
        [
            ([row[:] for row in rules.DEMO_REGIONS], rules.DEMO_SOLUTION[:]),
            rules.generate(6, random.Random(3)),
        ]
    )
    monkeypatch.setattr(rules, "generate", lambda size, rng: next(grids))

    practice = services.new_practice(subscriber.player_id)

    assert practice.puzzle.regions != rules.DEMO_REGIONS


def test_no_grid_found_means_no_practice(api_client, subscriber, monkeypatch):
    def fail(size, rng):
        raise rules.GenerationFailedError()

    monkeypatch.setattr(rules, "generate", fail)

    response = api_client.get(PRACTICE_URL)

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "no_puzzle"


def test_mistakes_hints_and_clearing_work_like_the_daily(api_client, subscriber):
    api_client.get(PRACTICE_URL)
    row, col = 0, practice_of(subscriber).content["solution"][0]
    set_cell(api_client, row, col)

    rejected = set_cell(api_client, row, (col + 1) % 6).json()
    hinted = api_client.post(HINT_URL).json()
    cleared = api_client.post(CLEAR_URL).json()

    assert rejected["rejected"] is True
    assert rejected["game"]["mistakes"] == 1
    assert len(hinted["hints"]) == 1
    assert cleared["suns"] == []
    assert (cleared["mistakes"], len(cleared["hints"])) == (1, 1)


def test_giving_up_scores_zero_with_no_time_and_shows_the_solution(api_client, subscriber):
    api_client.get(PRACTICE_URL)

    data = api_client.post(GIVE_UP_URL).json()

    assert data["status"] == "completed"
    assert data["given_up"] is True
    assert (data["solved"], data["score"], data["duration_ms"]) == (False, 0, None)
    assert data["solution"] == [
        [row, col] for row, col in enumerate(practice_of(subscriber).content["solution"])
    ]
    assert not GameResult.objects.exists()


def test_admins_can_practice_without_a_subscription(api_client):
    api_client.force_login(User.objects.create_user(username="admin2", is_staff=True))

    assert api_client.get(PRACTICE_URL).status_code == 200
