"""API views for the stats app."""

from drf_spectacular.utils import extend_schema
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from .. import selectors
from .serializers import GameStatsSerializer, StreaksSerializer


@extend_schema(responses=StreaksSerializer)
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def streaks(request: Request) -> Response:
    """The signed-in user's platform streak and per-game streaks (403 for guests: no streaks)."""
    return Response(StreaksSerializer(selectors.get_user_streaks(request.user)).data)


@extend_schema(responses=GameStatsSerializer)
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def game_stats(request: Request) -> Response:
    """The signed-in user's stats for all five games (403 for guests: no stats)."""
    return Response(GameStatsSerializer(selectors.get_user_game_stats(request.user)).data)
