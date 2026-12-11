"""API views for the stats app."""

from datetime import date

from drf_spectacular.utils import extend_schema
from rest_framework.decorators import api_view, permission_classes
from rest_framework.request import Request
from rest_framework.response import Response

from apps.common.permissions import IsUser

from .. import selectors
from .serializers import (
    BadgeStatusSerializer,
    EarnedBadgeSerializer,
    GameStatsSerializer,
    StreaksSerializer,
)


@extend_schema(responses=BadgeStatusSerializer(many=True))
@api_view(["GET"])
@permission_classes([IsUser])
def badges(request: Request) -> Response:
    """Every badge with the signed-in user's progress: earned ones have a level."""
    return Response(BadgeStatusSerializer(selectors.list_badges(request.user), many=True).data)


@extend_schema(responses=EarnedBadgeSerializer(many=True))
@api_view(["GET"])
@permission_classes([IsUser])
def badges_earned_in_game(request: Request, game: str, day: date) -> Response:
    """The badges the user's finished game of this day earned, for the end-of-game screen."""
    earned = selectors.badges_earned_in(request.user, game, day)
    return Response(EarnedBadgeSerializer(earned, many=True).data)


@extend_schema(responses=StreaksSerializer)
@api_view(["GET"])
@permission_classes([IsUser])
def streaks(request: Request) -> Response:
    """The signed-in user's platform streak and per-game streaks (guests have none)."""
    return Response(StreaksSerializer(selectors.get_user_streaks(request.user)).data)


@extend_schema(responses=GameStatsSerializer)
@api_view(["GET"])
@permission_classes([IsUser])
def game_stats(request: Request) -> Response:
    """The signed-in user's stats for all five games (guests have none)."""
    return Response(GameStatsSerializer(selectors.get_user_game_stats(request.user)).data)
