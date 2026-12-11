"""Unit tests for social app services and selectors."""

import pytest
from django.db import IntegrityError, transaction

from apps.social.exceptions import (
    AlreadyFriendsError,
    FriendRequestAlreadyExistsError,
    FriendRequestNotFoundError,
    FriendRequestNotPendingError,
    FriendRequestPermissionError,
    SelfFriendRequestError,
    UserNotFoundError,
)
from apps.social.models import Friendship
from apps.social.selectors import (
    RelationshipStatus,
    get_friend_player_ids,
    list_friends,
    list_received_requests,
    list_sent_requests,
    search_users,
)
from apps.social.services import (
    accept_friend_request,
    decline_friend_request,
    send_friend_request,
)

from .factories import FriendshipFactory, UserFactory

pytestmark = pytest.mark.django_db


def test_send_friend_request_creates_pending_friendship():
    alice = UserFactory(first_name="Alice", last_name="Pop")
    bob = UserFactory(first_name="Bob", last_name="Ionescu")

    friendship = send_friend_request(alice, bob.id)

    assert friendship.from_user == alice
    assert friendship.to_user == bob
    assert friendship.status == Friendship.Status.PENDING
    assert str(friendship) == f"{alice} -> {bob} (pending)"


def test_send_friend_request_rejects_self_and_missing_or_inactive_users():
    alice = UserFactory()
    inactive = UserFactory(is_active=False)

    with pytest.raises(SelfFriendRequestError):
        send_friend_request(alice, alice.id)

    with pytest.raises(UserNotFoundError):
        send_friend_request(alice, 999_999)

    with pytest.raises(UserNotFoundError):
        send_friend_request(alice, inactive.id)


def test_send_friend_request_prevents_duplicates_in_either_direction():
    alice = UserFactory()
    bob = UserFactory()
    send_friend_request(alice, bob.id)

    with pytest.raises(FriendRequestAlreadyExistsError):
        send_friend_request(alice, bob.id)

    with pytest.raises(FriendRequestAlreadyExistsError):
        send_friend_request(bob, alice.id)


def test_send_friend_request_rejects_already_friends():
    alice = UserFactory()
    bob = UserFactory()
    FriendshipFactory(from_user=alice, to_user=bob, status=Friendship.Status.ACCEPTED)

    with pytest.raises(AlreadyFriendsError):
        send_friend_request(alice, bob.id)

    with pytest.raises(AlreadyFriendsError):
        send_friend_request(bob, alice.id)


def test_send_friend_request_reuses_declined_row_without_duplication():
    alice = UserFactory()
    bob = UserFactory()
    friendship = send_friend_request(alice, bob.id)
    declined = decline_friend_request(bob, friendship.id)
    assert declined.status == Friendship.Status.DECLINED

    reopened = send_friend_request(bob, alice.id)

    assert reopened.id == friendship.id
    assert reopened.from_user == bob
    assert reopened.to_user == alice
    assert reopened.status == Friendship.Status.PENDING
    assert Friendship.objects.count() == 1


def test_database_constraints_block_self_and_reverse_duplicate_friendships():
    alice = UserFactory()
    bob = UserFactory()

    with pytest.raises(IntegrityError), transaction.atomic():
        Friendship.objects.create(from_user=alice, to_user=alice)

    Friendship.objects.create(from_user=alice, to_user=bob)
    with pytest.raises(IntegrityError), transaction.atomic():
        Friendship.objects.create(from_user=bob, to_user=alice)


def test_accept_and_decline_require_recipient_and_pending_status():
    alice = UserFactory()
    bob = UserFactory()
    carol = UserFactory()
    friendship = send_friend_request(alice, bob.id)

    with pytest.raises(FriendRequestNotFoundError):
        accept_friend_request(bob, 999_999)

    with pytest.raises(FriendRequestPermissionError):
        accept_friend_request(alice, friendship.id)

    with pytest.raises(FriendRequestPermissionError):
        decline_friend_request(carol, friendship.id)

    accepted = accept_friend_request(bob, friendship.id)
    assert accepted.status == Friendship.Status.ACCEPTED

    with pytest.raises(FriendRequestNotPendingError):
        accept_friend_request(bob, friendship.id)

    with pytest.raises(FriendRequestNotPendingError):
        decline_friend_request(bob, friendship.id)


def test_list_friends_and_player_ids_include_both_directions_only_for_accepted():
    alice = UserFactory(first_name="Alice", last_name="A")
    bob = UserFactory(first_name="Bob", last_name="B")
    carol = UserFactory(first_name="Carol", last_name="C")
    dave = UserFactory(first_name="Dave", last_name="D")
    eve = UserFactory(first_name="Eve", last_name="E")
    inactive = UserFactory(first_name="Inactive", last_name="Friend", is_active=False)

    FriendshipFactory(from_user=alice, to_user=bob, status=Friendship.Status.ACCEPTED)
    FriendshipFactory(from_user=carol, to_user=alice, status=Friendship.Status.ACCEPTED)
    FriendshipFactory(from_user=alice, to_user=dave, status=Friendship.Status.PENDING)
    FriendshipFactory(from_user=eve, to_user=alice, status=Friendship.Status.DECLINED)
    FriendshipFactory(from_user=alice, to_user=inactive, status=Friendship.Status.ACCEPTED)

    friends = list_friends(alice)

    assert friends == [bob, carol]
    assert get_friend_player_ids(alice) == {bob.player_id, carol.player_id}
    assert list(list_sent_requests(alice)) == [
        Friendship.objects.get(from_user=alice, to_user=dave)
    ]
    assert list(list_received_requests(alice)) == []
    assert list(list_received_requests(dave)) == [
        Friendship.objects.get(from_user=alice, to_user=dave)
    ]


def test_search_users_matches_display_name_excludes_self_and_reports_relationship():
    me = UserFactory(username="alex_me", first_name="Alex", last_name="Viewer")
    friend_user = UserFactory(username="alex_f", first_name="Alex", last_name="Friend")
    sent_user = UserFactory(username="alex_s", first_name="Alex", last_name="Sent")
    received_user = UserFactory(username="alex_r", first_name="Alex", last_name="Received")
    declined_user = UserFactory(username="alex_d", first_name="Alex", last_name="Declined")
    username_fallback = UserFactory(username="alex_handle", first_name="", last_name="")
    inactive_user = UserFactory(
        username="alex_off", first_name="Alex", last_name="Off", is_active=False
    )
    UserFactory(username="maria", first_name="Maria", last_name="Popescu")

    f_acc = FriendshipFactory(from_user=friend_user, to_user=me, status=Friendship.Status.ACCEPTED)
    f_sent = FriendshipFactory(from_user=me, to_user=sent_user, status=Friendship.Status.PENDING)
    f_rec = FriendshipFactory(from_user=received_user, to_user=me, status=Friendship.Status.PENDING)
    FriendshipFactory(from_user=me, to_user=declined_user, status=Friendship.Status.DECLINED)

    assert search_users(me, "   ") == []

    results = search_users(me, "ALEX")
    by_id = {entry.user.id: entry for entry in results}

    assert me.id not in by_id
    assert inactive_user.id not in by_id
    assert set(by_id) == {
        friend_user.id,
        sent_user.id,
        received_user.id,
        declined_user.id,
        username_fallback.id,
    }
    assert (by_id[friend_user.id].relationship, by_id[friend_user.id].friendship_id) == (
        RelationshipStatus.FRIEND,
        f_acc.id,
    )
    assert (by_id[sent_user.id].relationship, by_id[sent_user.id].friendship_id) == (
        RelationshipStatus.REQUEST_SENT,
        f_sent.id,
    )
    assert (by_id[received_user.id].relationship, by_id[received_user.id].friendship_id) == (
        RelationshipStatus.REQUEST_RECEIVED,
        f_rec.id,
    )
    assert (by_id[declined_user.id].relationship, by_id[declined_user.id].friendship_id) == (
        RelationshipStatus.NONE,
        None,
    )
    assert (
        by_id[username_fallback.id].relationship,
        by_id[username_fallback.id].friendship_id,
    ) == (
        RelationshipStatus.NONE,
        None,
    )
