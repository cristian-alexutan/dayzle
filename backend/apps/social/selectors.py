"""Read queries for the social app."""

import uuid
from dataclasses import dataclass
from enum import StrEnum

from django.db.models import CharField, F, Q, QuerySet, Value
from django.db.models.functions import Coalesce, Concat, NullIf, Trim

from apps.accounts.models import User

from .models import Friendship


class RelationshipStatus(StrEnum):
    FRIEND = "friend"
    REQUEST_SENT = "request_sent"
    REQUEST_RECEIVED = "request_received"
    NONE = "none"


@dataclass(frozen=True)
class UserSearchResult:
    user: User
    relationship: RelationshipStatus
    friendship_id: int | None


def get_display_name(user: User) -> str:
    """Return the user's full name if present, otherwise their username."""
    full_name = user.get_full_name().strip()
    return full_name or user.username


def list_friends(user: User) -> list[User]:
    """Return active users who have an accepted friendship with ``user``."""
    friendships = Friendship.objects.filter(
        Q(from_user=user) | Q(to_user=user),
        status=Friendship.Status.ACCEPTED,
    ).select_related("from_user", "to_user")

    friends: list[User] = []
    for friendship in friendships:
        other = friendship.to_user if friendship.from_user_id == user.pk else friendship.from_user
        if other.is_active:
            friends.append(other)

    friends.sort(key=lambda friend: (get_display_name(friend).lower(), friend.pk))
    return friends


def get_friend_player_ids(user: User) -> set[uuid.UUID]:
    """Return the ``player_id`` UUIDs of all accepted friends of ``user``.

    Does not include ``user.player_id`` itself; callers that need both (such as the friends
    leaderboard) should combine ``{user.player_id} | get_friend_player_ids(user)``.
    """
    return {friend.player_id for friend in list_friends(user)}


def list_received_requests(user: User) -> QuerySet[Friendship]:
    """Return pending friend requests addressed to ``user``, newest first."""
    return (
        Friendship.objects.filter(
            to_user=user,
            status=Friendship.Status.PENDING,
            from_user__is_active=True,
        )
        .select_related("from_user", "to_user")
        .order_by("-created_at")
    )


def list_sent_requests(user: User) -> QuerySet[Friendship]:
    """Return pending friend requests sent by ``user``, newest first."""
    return (
        Friendship.objects.filter(
            from_user=user,
            status=Friendship.Status.PENDING,
            to_user__is_active=True,
        )
        .select_related("from_user", "to_user")
        .order_by("-created_at")
    )


def search_users(user: User, query: str, *, limit: int = 20) -> list[UserSearchResult]:
    """Search active users by display name, excluding ``user``, with relationship status."""
    term = query.strip()
    if not term:
        return []

    full_name_expr = Trim(Concat("first_name", Value(" "), "last_name"))
    display_name_expr = Coalesce(
        NullIf(full_name_expr, Value("")),
        F("username"),
        output_field=CharField(),
    )

    matches = list(
        User.objects.filter(is_active=True)
        .exclude(pk=user.pk)
        .annotate(computed_display_name=display_name_expr)
        .filter(computed_display_name__icontains=term)
        .order_by("computed_display_name", "id")[:limit]
    )
    if not matches:
        return []

    match_ids = [match.pk for match in matches]
    friendships = Friendship.objects.filter(
        Q(from_user=user, to_user_id__in=match_ids) | Q(to_user=user, from_user_id__in=match_ids)
    )

    by_other_id: dict[int, Friendship] = {}
    for friendship in friendships:
        other_id = (
            friendship.to_user_id if friendship.from_user_id == user.pk else friendship.from_user_id
        )
        by_other_id[other_id] = friendship

    results: list[UserSearchResult] = []
    for candidate in matches:
        friendship = by_other_id.get(candidate.pk)
        relationship = RelationshipStatus.NONE
        friendship_id: int | None = None

        if friendship is not None:
            if friendship.status == Friendship.Status.ACCEPTED:
                relationship = RelationshipStatus.FRIEND
                friendship_id = friendship.pk
            elif friendship.status == Friendship.Status.PENDING:
                relationship = (
                    RelationshipStatus.REQUEST_SENT
                    if friendship.from_user_id == user.pk
                    else RelationshipStatus.REQUEST_RECEIVED
                )
                friendship_id = friendship.pk

        results.append(
            UserSearchResult(
                user=candidate,
                relationship=relationship,
                friendship_id=friendship_id,
            )
        )

    return results
