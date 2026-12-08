from datetime import timedelta

import pytest

from apps.puzzles.models import Game

from .conftest import TODAY

pytestmark = pytest.mark.django_db

URL = "/api/v1/stats/streaks/"


def test_guests_get_no_streaks(api_client):
    response = api_client.get(URL)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "not_authenticated"


def test_signed_in_user_gets_the_platform_and_every_game_streak(api_client, user, play, clock):
    play(user.player_id, Game.WORD, TODAY - timedelta(days=1))
    play(user.player_id, Game.WORD, TODAY)
    play(user.player_id, Game.GEO, TODAY)
    api_client.force_login(user)

    response = api_client.get(URL)

    assert response.status_code == 200
    zero = {"current": 0, "best": 0}
    assert response.json() == {
        "platform": {"current": 2, "best": 2},
        "games": {
            "word": {"current": 2, "best": 2},
            "logic": zero,
            "math": zero,
            "trivia": zero,
            "geo": {"current": 1, "best": 1},
        },
    }
