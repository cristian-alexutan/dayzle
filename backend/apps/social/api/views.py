"""API views for the social app."""

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from .. import selectors, services
from .serializers import (
    FriendListResponseSerializer,
    FriendRequestSerializer,
    FriendRequestsResponseSerializer,
    SendFriendRequestSerializer,
    UserSearchQuerySerializer,
    UserSearchResponseSerializer,
)


@extend_schema(responses=FriendListResponseSerializer)
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def friends_list(request: Request) -> Response:
    """Return the signed-in user's accepted friends."""
    friends = selectors.list_friends(request.user)
    return Response(FriendListResponseSerializer({"friends": friends}).data)


@extend_schema(methods=["GET"], responses=FriendRequestsResponseSerializer)
@extend_schema(
    methods=["POST"],
    request=SendFriendRequestSerializer,
    responses={201: FriendRequestSerializer},
)
@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def friend_requests(request: Request) -> Response:
    """List pending received/sent requests or send a new friend request."""
    if request.method == "POST":
        serializer = SendFriendRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        friendship = services.send_friend_request(
            request.user, serializer.validated_data["to_user_id"]
        )
        return Response(
            FriendRequestSerializer(friendship).data,
            status=status.HTTP_201_CREATED,
        )

    payload = {
        "received": selectors.list_received_requests(request.user),
        "sent": selectors.list_sent_requests(request.user),
    }
    return Response(FriendRequestsResponseSerializer(payload).data)


@extend_schema(request=None, responses=FriendRequestSerializer)
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def accept_request(request: Request, request_id: int) -> Response:
    """Accept a pending friend request sent to the signed-in user."""
    friendship = services.accept_friend_request(request.user, request_id)
    return Response(FriendRequestSerializer(friendship).data)


@extend_schema(request=None, responses=FriendRequestSerializer)
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def decline_request(request: Request, request_id: int) -> Response:
    """Decline a pending friend request sent to the signed-in user."""
    friendship = services.decline_friend_request(request.user, request_id)
    return Response(FriendRequestSerializer(friendship).data)


@extend_schema(parameters=[UserSearchQuerySerializer], responses=UserSearchResponseSerializer)
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def search_users(request: Request) -> Response:
    """Search active users by display name with relationship status to the signed-in user."""
    query = UserSearchQuerySerializer(data=request.query_params)
    query.is_valid(raise_exception=True)
    results = selectors.search_users(request.user, query.validated_data["q"])
    return Response(UserSearchResponseSerializer({"results": results}).data)
