"""API views for the subscriptions app."""

from datetime import date

from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.decorators import api_view, permission_classes
from rest_framework.request import Request
from rest_framework.response import Response

from apps.common.permissions import IsSubscriber, IsUser, get_tier
from apps.common.players import get_guest_id

from .. import selectors, services
from .serializers import ArchiveEntrySerializer, SubscriptionStatusSerializer


def _status(user) -> Response:
    data = {
        "is_subscriber": user.is_subscriber,
        "tier": get_tier(user).label,
        "has_archive_access": selectors.has_archive_access(user),
    }
    return Response(SubscriptionStatusSerializer(data).data)


@extend_schema(responses=SubscriptionStatusSerializer)
@api_view(["GET"])
@permission_classes([IsUser])
def status(request: Request) -> Response:
    """The signed-in user's subscription status."""
    return _status(request.user)


@extend_schema(request=None, responses=SubscriptionStatusSerializer)
@api_view(["POST"])
@permission_classes([IsUser])
def activate(request: Request) -> Response:
    """Activate the subscription (no payment). The archive unlocks right away."""
    return _status(services.activate(request.user))


@extend_schema(request=None, responses=SubscriptionStatusSerializer)
@api_view(["POST"])
@permission_classes([IsUser])
def cancel(request: Request) -> Response:
    """Cancel the subscription. The archive locks again; archive results stay saved."""
    return _status(services.cancel(request.user))


@extend_schema(
    parameters=[OpenApiParameter("game", str, required=False)],
    responses=ArchiveEntrySerializer(many=True),
)
@api_view(["GET"])
@permission_classes([IsSubscriber])
def archive_list(request: Request) -> Response:
    """Past puzzles of all games, or of one with ``?game=``, for subscribers and admins."""
    entries = selectors.list_archive(get_guest_id(request), request.query_params.get("game"))
    return Response(ArchiveEntrySerializer(entries, many=True).data)


@extend_schema(responses=ArchiveEntrySerializer)
@api_view(["GET"])
@permission_classes([IsSubscriber])
def archive_puzzle(request: Request, game: str, day: date) -> Response:
    """Load a past puzzle to play (409 ``already_played`` once finished, 404 if missing)."""
    entry = services.load_archive_puzzle(get_guest_id(request), game, day)
    return Response(ArchiveEntrySerializer(entry).data)
