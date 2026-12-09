"""API tests for the subscriptions app."""

import pytest

from apps.accounts.models import User

pytestmark = pytest.mark.django_db


@pytest.fixture
def user() -> User:
    return User.objects.create_user("ana", email="ana@example.com")


def test_guest_gets_401(api_client):
    for method, url in [
        ("get", "status"),
        ("post", "activate"),
        ("post", "cancel"),
    ]:
        response = getattr(api_client, method)(f"/api/v1/subscriptions/{url}/")
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "authentication_required"


def test_new_user_is_not_a_subscriber(api_client, user):
    api_client.force_login(user)

    body = api_client.get("/api/v1/subscriptions/status/").json()

    assert body == {"is_subscriber": False, "tier": "user", "has_archive_access": False}


def test_activate_unlocks_the_archive_and_cancel_locks_it(api_client, user):
    api_client.force_login(user)

    activated = api_client.post("/api/v1/subscriptions/activate/").json()
    assert activated == {"is_subscriber": True, "tier": "subscriber", "has_archive_access": True}
    user.refresh_from_db()
    assert user.is_subscriber is True

    cancelled = api_client.post("/api/v1/subscriptions/cancel/").json()
    assert cancelled == {"is_subscriber": False, "tier": "user", "has_archive_access": False}
    user.refresh_from_db()
    assert user.is_subscriber is False


def test_activating_and_cancelling_twice_is_harmless(api_client, user):
    api_client.force_login(user)

    assert api_client.post("/api/v1/subscriptions/activate/").status_code == 200
    assert api_client.post("/api/v1/subscriptions/activate/").status_code == 200
    assert api_client.post("/api/v1/subscriptions/cancel/").status_code == 200
    assert api_client.post("/api/v1/subscriptions/cancel/").status_code == 200


def test_admin_keeps_archive_access_without_a_subscription(api_client):
    admin = User.objects.create_user("admin2", is_staff=True)
    api_client.force_login(admin)

    body = api_client.get("/api/v1/subscriptions/status/").json()

    assert body == {"is_subscriber": False, "tier": "admin", "has_archive_access": True}


def test_cancelling_keeps_archive_results(api_client, user):
    from apps.results.tests.factories import GameResultFactory

    result = GameResultFactory(user=user, guest_id=user.player_id, is_archive=True)
    api_client.force_login(user)
    api_client.post("/api/v1/subscriptions/activate/")

    api_client.post("/api/v1/subscriptions/cancel/")

    result.refresh_from_db()
    assert result.is_archive is True
    assert result.user_id == user.id
