"""API views for the stats app."""

from drf_spectacular.utils import extend_schema
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response

from .. import selectors
from .serializers import StreaksSerializer


@extend_schema(responses=StreaksSerializer)
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def streaks(request: Request) -> Response:
    """The signed-in user's platform streak and per-game streaks (403 for guests: no streaks)."""
    return Response(StreaksSerializer(selectors.get_user_streaks(request.user)).data)
