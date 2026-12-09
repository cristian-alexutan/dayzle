"""API tests for the badges endpoints."""

import pytest

from apps.accounts.models import User
from apps.common.time import today_in_romania
from apps.games.word.tests.factories import WordFactory, WordPuzzleFactory
from apps.stats.models import BadgeDefinition, UserBadge

pytestmark = pytest.mark.django_db


@pytest.fixture
def user() -> User:
    return User.objects.create_user("ana")


def test_guests_get_401(api_client):
    assert api_client.get("/api/v1/stats/badges/").status_code == 401
    today = today_in_romania()
    assert api_client.get(f"/api/v1/stats/badges/earned/word/{today}/").status_code == 401


def test_every_badge_is_listed_with_the_players_progress(api_client, user):
    from django.utils import timezone

    UserBadge.objects.create(
        user=user,
        badge=BadgeDefinition.objects.get(key="streak"),
        level=2,
        awarded_at=timezone.now(),
    )
    api_client.force_login(user)

    body = api_client.get("/api/v1/stats/badges/").json()

    by_key = {badge["key"]: badge for badge in body}
    assert len(body) == 8
    assert by_key["streak"]["earned"] is True
    assert by_key["streak"]["level"] == 2
    assert by_key["streak"]["levels"] == [7, 30, 100]
    assert by_key["bullseye"]["earned"] is False
    assert by_key["bullseye"]["level"] == 0
    assert by_key["bullseye"]["rule"]


def test_badges_earned_by_a_finished_game(api_client, user, django_capture_on_commit_callbacks):
    WordFactory(text="carte")
    WordPuzzleFactory(answer=WordFactory(text="carte"))
    api_client.force_login(user)
    url = f"/api/v1/stats/badges/earned/word/{today_in_romania()}/"
    assert api_client.get(url).json() == []

    with django_capture_on_commit_callbacks(execute=True):
        api_client.post("/api/v1/games/word/today/guess/", {"guess": "carte"}, format="json")

    assert api_client.get(url).json() == [
        {"key": "first_try", "name": "First try", "level": 1, "levels": []}
    ]
