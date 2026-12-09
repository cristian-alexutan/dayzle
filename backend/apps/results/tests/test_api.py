import uuid
from datetime import timedelta

import pytest
from django.utils import timezone

from apps.common.players import GUEST_ID_SESSION_KEY
from apps.puzzles.tests.factories import DailyPuzzleFactory
from apps.results import services

from .factories import GameResultFactory

pytestmark = pytest.mark.django_db

HEARTBEAT_URL = "/api/v1/results/word/today/heartbeat/"


def play_as(api_client, guest_id):
    session = api_client.session
    session[GUEST_ID_SESSION_KEY] = str(guest_id)
    session.save()


def test_heartbeat_counts_active_time(api_client):
    guest_id = uuid.uuid4()
    play_as(api_client, guest_id)
    result = GameResultFactory(
        daily_puzzle=DailyPuzzleFactory(),
        guest_id=guest_id,
        last_active_at=timezone.now() - timedelta(seconds=10),
    )

    response = api_client.post(HEARTBEAT_URL)

    assert response.status_code == 204
    result.refresh_from_db()
    assert 10_000 <= result.active_ms < 15_000


def test_heartbeat_before_opening_the_game_is_rejected(api_client):
    DailyPuzzleFactory()

    response = api_client.post(HEARTBEAT_URL)

    assert response.status_code == 404
    assert response.data["error"]["code"] == "not_started"


def test_heartbeat_after_finishing_is_rejected(api_client):
    guest_id = uuid.uuid4()
    play_as(api_client, guest_id)
    result = GameResultFactory(daily_puzzle=DailyPuzzleFactory(), guest_id=guest_id)
    services.complete(result, solved=True, score=100)

    response = api_client.post(HEARTBEAT_URL)

    assert response.status_code == 409
    assert response.data["error"]["code"] == "already_played"


def test_heartbeat_without_a_puzzle_today_is_rejected(api_client):
    response = api_client.post(HEARTBEAT_URL)

    assert response.status_code == 404
    assert response.data["error"]["code"] == "no_puzzle"


STATUS_URL = "/api/v1/results/word/today/"


def test_status_of_an_unopened_game_is_not_started(api_client):
    DailyPuzzleFactory()

    response = api_client.get(STATUS_URL)

    assert response.status_code == 200
    assert response.data["status"] == "not_started"
    assert response.data["score"] is None
    assert response.data["next_puzzle_at"]


def test_reading_the_status_does_not_start_the_game(api_client):
    puzzle = DailyPuzzleFactory()

    api_client.get(STATUS_URL)

    assert not puzzle.results.exists()


def test_status_without_a_puzzle_today_is_not_started(api_client):
    # The GeoGuesser makes its day on first open, so the landing page may come first.
    response = api_client.get("/api/v1/results/geo/today/")

    assert response.status_code == 200
    assert response.data["status"] == "not_started"


def test_status_of_a_game_in_progress_hides_the_result(api_client):
    guest_id = uuid.uuid4()
    play_as(api_client, guest_id)
    GameResultFactory(daily_puzzle=DailyPuzzleFactory(), guest_id=guest_id)

    response = api_client.get(STATUS_URL)

    assert response.data["status"] == "in_progress"
    assert response.data["solved"] is None
    assert response.data["score"] is None


def test_status_of_a_completed_game_has_its_result(api_client):
    guest_id = uuid.uuid4()
    play_as(api_client, guest_id)
    result = GameResultFactory(daily_puzzle=DailyPuzzleFactory(), guest_id=guest_id)
    guesses = [{"word": "carte", "colors": []}, {"word": "masă", "colors": []}]
    services.complete(result, solved=True, score=5, details={"guesses": guesses})

    response = api_client.get(STATUS_URL)

    assert response.data["status"] == "completed"
    assert response.data["solved"] is True
    assert response.data["given_up"] is False
    assert response.data["score"] == 5
    assert response.data["guesses"] == 2
    assert response.data["duration_ms"] is not None


def test_status_of_a_given_up_game_says_so(api_client):
    guest_id = uuid.uuid4()
    play_as(api_client, guest_id)
    result = GameResultFactory(daily_puzzle=DailyPuzzleFactory(), guest_id=guest_id)
    services.give_up(result, score=0)

    response = api_client.get(STATUS_URL)

    assert response.data["status"] == "completed"
    assert response.data["given_up"] is True
    assert response.data["solved"] is False


def test_status_is_per_player(api_client):
    result = GameResultFactory(daily_puzzle=DailyPuzzleFactory())
    services.complete(result, solved=True, score=5)

    response = api_client.get(STATUS_URL)

    assert response.data["status"] == "not_started"


def test_status_of_an_unknown_game_is_not_found(api_client):
    response = api_client.get("/api/v1/results/chess/today/")

    assert response.status_code == 404
    assert response.data["error"]["code"] == "no_puzzle"


def test_status_of_a_past_day_needs_a_subscription(api_client):
    # Like playing the archive (``puzzles.permissions.ArchiveAccess``).
    response = api_client.get("/api/v1/results/word/2020-01-01/")

    assert response.status_code == 401
    assert response.data["error"]["code"] == "authentication_required"
