"""API views for the subscriptions app."""

from drf_spectacular.utils import extend_schema
from rest_framework.decorators import api_view, permission_classes
from rest_framework.request import Request
from rest_framework.response import Response

from apps.common.permissions import IsUser, get_tier

from .. import selectors, services
from .serializers import SubscriptionStatusSerializer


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
