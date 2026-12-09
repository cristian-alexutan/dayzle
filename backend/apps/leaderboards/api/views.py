"""API views for the leaderboards app."""

import uuid
from datetime import date

from drf_spectacular.utils import extend_schema
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response

from ..selectors import get_leaderboard
from .serializers import LeaderboardQuerySerializer, LeaderboardSerializer


def _viewer(request: Request) -> uuid.UUID | None:
    """The signed-in viewer's player id. Guests aren't on leaderboards, so they have none."""
    user = request.user
    return user.player_id if user.is_authenticated else None


@extend_schema(parameters=[LeaderboardQuerySerializer], responses=LeaderboardSerializer)
@api_view(["GET"])
@permission_classes([AllowAny])  # past days answer with their own 403, not the archive tier
def global_leaderboard(request: Request, game: str, day: date) -> Response:
    """A game's leaderboard for today (``today`` or today's date): signed-in players only, open
    to everyone, guests included.

    It starts empty every day with the new puzzle. 404 ``unknown_game`` for a game that doesn't
    exist, 403 ``archive_unavailable`` for any other day.
    """
    query = LeaderboardQuerySerializer(data=request.query_params)
    query.is_valid(raise_exception=True)
    viewer = _viewer(request)
    board = get_leaderboard(game, day, viewer, limit=query.validated_data["limit"])
    context = {"viewer": viewer, "game": game}
    return Response(LeaderboardSerializer(board, context=context).data)
