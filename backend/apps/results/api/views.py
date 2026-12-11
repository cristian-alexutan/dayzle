"""API views for the results app."""

from datetime import date

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.request import Request
from rest_framework.response import Response

from apps.common.permissions import IsSubscriber
from apps.common.players import get_guest_id

from .. import selectors, services
from .serializers import DailyStatusSerializer


@extend_schema(responses=DailyStatusSerializer)
@api_view(["GET"])
def daily_status(request: Request, game: str, day: date) -> Response:
    """The player's status for a game's daily puzzle. Reading it doesn't start the game."""
    daily = selectors.get_daily_status(get_guest_id(request), game, day)
    return Response(DailyStatusSerializer(daily).data)


@extend_schema(request=None, responses={204: None})
@api_view(["POST"])
def heartbeat(request: Request, game: str, day: date) -> Response:
    """Count the player as active. The frontend calls this every 15 s while the game is visible."""
    services.heartbeat(get_guest_id(request), game, day)
    return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(request=None, responses={204: None})
@api_view(["POST"])
@permission_classes([IsSubscriber])
def practice_heartbeat(request: Request, game: str) -> Response:
    """Count the subscriber as active in their current practice of the game, every 15 s while
    it's visible (404 ``not_started`` without one, 409 once it's finished)."""
    services.practice_heartbeat(get_guest_id(request), game)
    return Response(status=status.HTTP_204_NO_CONTENT)
