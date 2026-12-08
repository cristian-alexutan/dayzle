"""Write operations and business rules for the social app."""

from django.db import IntegrityError, transaction
from django.db.models import Q

from apps.accounts.models import User

from .exceptions import (
    AlreadyFriendsError,
    FriendRequestAlreadyExistsError,
    FriendRequestNotFoundError,
    FriendRequestNotPendingError,
    FriendRequestPermissionError,
    SelfFriendRequestError,
    UserNotFoundError,
)
from .models import Friendship


@transaction.atomic
def send_friend_request(from_user: User, to_user_id: int) -> Friendship:
    """Create (or reopen from declined) a pending friend request from ``from_user``."""
    if from_user.pk == to_user_id:
        raise SelfFriendRequestError()

    to_user = User.objects.filter(pk=to_user_id, is_active=True).first()
    if to_user is None:
        raise UserNotFoundError()

    existing = (
        Friendship.objects.select_for_update()
        .filter(Q(from_user=from_user, to_user=to_user) | Q(from_user=to_user, to_user=from_user))
        .first()
    )

    if existing is not None:
        if existing.status == Friendship.Status.ACCEPTED:
            raise AlreadyFriendsError()
        if existing.status == Friendship.Status.PENDING:
            raise FriendRequestAlreadyExistsError()

        # Reusing the declined row guarantees there is never more than one record per pair.
        existing.from_user = from_user
        existing.to_user = to_user
        existing.status = Friendship.Status.PENDING
        existing.save(update_fields=["from_user", "to_user", "status", "updated_at"])
        return existing

    try:
        return Friendship.objects.create(
            from_user=from_user,
            to_user=to_user,
            status=Friendship.Status.PENDING,
        )
    except IntegrityError as exc:
        raise FriendRequestAlreadyExistsError() from exc


@transaction.atomic
def _respond_to_request(
    user: User, request_id: int, target_status: Friendship.Status
) -> Friendship:
    friendship = (
        Friendship.objects.select_for_update()
        .select_related("from_user", "to_user")
        .filter(pk=request_id)
        .first()
    )
    if friendship is None:
        raise FriendRequestNotFoundError()
    if friendship.to_user_id != user.pk:
        raise FriendRequestPermissionError()
    if friendship.status != Friendship.Status.PENDING:
        raise FriendRequestNotPendingError()

    friendship.status = target_status
    friendship.save(update_fields=["status", "updated_at"])
    return friendship


def accept_friend_request(user: User, request_id: int) -> Friendship:
    """Accept a pending friend request addressed to ``user``."""
    return _respond_to_request(user, request_id, Friendship.Status.ACCEPTED)


def decline_friend_request(user: User, request_id: int) -> Friendship:
    """Decline a pending friend request addressed to ``user``."""
    return _respond_to_request(user, request_id, Friendship.Status.DECLINED)
