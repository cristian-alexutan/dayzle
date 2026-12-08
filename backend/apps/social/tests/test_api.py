"""API tests for the social app."""

import pytest
from rest_framework.test import APIClient

from .factories import FriendshipFactory, UserFactory

pytestmark = pytest.mark.django_db

FRIENDS_URL = "/api/v1/social/friends/"
REQUESTS_URL = "/api/v1/social/requests/"
SEARCH_URL = "/api/v1/social/users/search/"
CSRF_TOKEN = "a" * 32


@pytest.mark.parametrize(
    ("method", "url"),
    [
        ("get", FRIENDS_URL),
        ("get", REQUESTS_URL),
        ("post", REQUESTS_URL),
        ("post", f"{REQUESTS_URL}1/accept/"),
        ("post", f"{REQUESTS_URL}1/decline/"),
        ("get", f"{SEARCH_URL}?q=andrei"),
    ],
)
def test_social_endpoints_require_authentication(api_client, method, url):
    response = getattr(api_client, method)(url)
    assert response.status_code == 403


def test_friend_request_accept_and_friends_list_flow(api_client):
    alice = UserFactory(username="alice", first_name="Alice", last_name="Pop")
    bob = UserFactory(username="bob", first_name="Bob", last_name="Ionescu")

    api_client.force_authenticate(user=alice)
    sent = api_client.post(REQUESTS_URL, {"to_user_id": bob.id}, format="json")
    assert sent.status_code == 201
    request_id = sent.json()["id"]
    assert sent.json()["status"] == "pending"
    assert sent.json()["from_user"] == {
        "id": alice.id,
        "username": "alice",
        "display_name": "Alice Pop",
    }
    assert sent.json()["to_user"] == {
        "id": bob.id,
        "username": "bob",
        "display_name": "Bob Ionescu",
    }
    assert "email" not in sent.json()["from_user"]
    assert "email" not in sent.json()["to_user"]

    alice_requests = api_client.get(REQUESTS_URL).json()
    assert len(alice_requests["sent"]) == 1
    assert alice_requests["received"] == []

    bob_client = APIClient()
    bob_client.force_authenticate(user=bob)
    bob_requests = bob_client.get(REQUESTS_URL).json()
    assert len(bob_requests["received"]) == 1
    assert bob_requests["received"][0]["id"] == request_id
    assert bob_requests["sent"] == []

    accepted = bob_client.post(f"{REQUESTS_URL}{request_id}/accept/")
    assert accepted.status_code == 200
    assert accepted.json()["status"] == "accepted"

    assert bob_client.get(REQUESTS_URL).json() == {"received": [], "sent": []}
    assert api_client.get(FRIENDS_URL).json() == {
        "friends": [{"id": bob.id, "username": "bob", "display_name": "Bob Ionescu"}]
    }
    assert bob_client.get(FRIENDS_URL).json() == {
        "friends": [{"id": alice.id, "username": "alice", "display_name": "Alice Pop"}]
    }


def test_decline_friend_request_flow_and_error_codes(api_client):
    alice = UserFactory(username="alice")
    bob = UserFactory(username="bob")
    carol = UserFactory(username="carol")

    api_client.force_authenticate(user=alice)

    self_req = api_client.post(REQUESTS_URL, {"to_user_id": alice.id}, format="json")
    assert self_req.status_code == 400
    assert self_req.json()["error"]["code"] == "self_friend_request"

    missing_user = api_client.post(REQUESTS_URL, {"to_user_id": 999_999}, format="json")
    assert missing_user.status_code == 404
    assert missing_user.json()["error"]["code"] == "user_not_found"

    created = api_client.post(REQUESTS_URL, {"to_user_id": bob.id}, format="json")
    assert created.status_code == 201
    request_id = created.json()["id"]

    duplicate = api_client.post(REQUESTS_URL, {"to_user_id": bob.id}, format="json")
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "friend_request_exists"

    # Sender cannot accept or decline their own outgoing request.
    sender_accept = api_client.post(f"{REQUESTS_URL}{request_id}/accept/")
    assert sender_accept.status_code == 403
    assert sender_accept.json()["error"]["code"] == "not_request_recipient"

    bob_client = APIClient()
    bob_client.force_authenticate(user=bob)
    declined = bob_client.post(f"{REQUESTS_URL}{request_id}/decline/")
    assert declined.status_code == 200
    assert declined.json()["status"] == "declined"
    assert bob_client.get(FRIENDS_URL).json() == {"friends": []}

    not_pending = bob_client.post(f"{REQUESTS_URL}{request_id}/accept/")
    assert not_pending.status_code == 409
    assert not_pending.json()["error"]["code"] == "friend_request_not_pending"

    missing_req = bob_client.post(f"{REQUESTS_URL}999999/decline/")
    assert missing_req.status_code == 404
    assert missing_req.json()["error"]["code"] == "friend_request_not_found"

    FriendshipFactory(from_user=alice, to_user=carol, status="accepted")
    already_friends = api_client.post(REQUESTS_URL, {"to_user_id": carol.id}, format="json")
    assert already_friends.status_code == 409
    assert already_friends.json()["error"]["code"] == "already_friends"


def test_user_search_returns_relationship_statuses_and_omits_email(api_client):
    me = UserFactory(username="andrei_me", first_name="Andrei", last_name="Me")
    friend = UserFactory(username="andrei_f", first_name="Andrei", last_name="Friend")
    sent_to = UserFactory(username="andrei_s", first_name="Andrei", last_name="Sent")
    received_from = UserFactory(username="andrei_r", first_name="Andrei", last_name="Received")
    stranger = UserFactory(username="andrei_n", first_name="Andrei", last_name="New")

    f1 = FriendshipFactory(from_user=me, to_user=friend, status="accepted")
    f2 = FriendshipFactory(from_user=me, to_user=sent_to, status="pending")
    f3 = FriendshipFactory(from_user=received_from, to_user=me, status="pending")

    api_client.force_authenticate(user=me)
    response = api_client.get(f"{SEARCH_URL}?q=andrei")

    assert response.status_code == 200
    results = response.json()["results"]
    assert all("email" not in item for item in results)
    by_id = {item["id"]: item for item in results}
    assert set(by_id) == {friend.id, sent_to.id, received_from.id, stranger.id}
    assert by_id[friend.id]["relationship"] == "friend"
    assert by_id[friend.id]["friendship_id"] == f1.id
    assert by_id[sent_to.id]["relationship"] == "request_sent"
    assert by_id[sent_to.id]["friendship_id"] == f2.id
    assert by_id[received_from.id]["relationship"] == "request_received"
    assert by_id[received_from.id]["friendship_id"] == f3.id
    assert by_id[stranger.id]["relationship"] == "none"
    assert by_id[stranger.id]["friendship_id"] is None

    empty_response = api_client.get(SEARCH_URL)
    assert empty_response.status_code == 200
    assert empty_response.json() == {"results": []}


def test_post_endpoints_enforce_csrf_for_session_authenticated_users():
    alice = UserFactory()
    bob = UserFactory()
    client = APIClient(enforce_csrf_checks=True)
    client.force_login(alice)
    client.cookies["csrftoken"] = CSRF_TOKEN

    rejected = client.post(REQUESTS_URL, {"to_user_id": bob.id}, format="json")
    assert rejected.status_code == 403

    accepted = client.post(
        REQUESTS_URL,
        {"to_user_id": bob.id},
        format="json",
        HTTP_X_CSRFTOKEN=CSRF_TOKEN,
    )
    assert accepted.status_code == 201
