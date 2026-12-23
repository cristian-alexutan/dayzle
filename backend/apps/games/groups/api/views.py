"""API views for the Grupuri game app."""

from datetime import date

from drf_spectacular.utils import extend_schema
from rest_framework.decorators import api_view
from rest_framework.request import Request
from rest_framework.response import Response

from apps.common.players import get_guest_id

from .. import services
from .serializers import GroupsGameSerializer, GroupsGuessInputSerializer


@extend_schema(responses=GroupsGameSerializer)
@api_view(["GET"])
def game(request: Request, day: date) -> Response:
    """The day's 16 words and the player's progress. The first open starts the clock."""
    return Response(GroupsGameSerializer(services.open_game(get_guest_id(request), day)).data)


@extend_schema(request=GroupsGuessInputSerializer, responses=GroupsGameSerializer)
@api_view(["POST"])
def guess(request: Request, day: date) -> Response:
    """Try 4 words as a group (400 ``invalid``, 409 ``already_guessed`` for the same 4 again)."""
    data = GroupsGuessInputSerializer(data=request.data)
    data.is_valid(raise_exception=True)
    groups_game = services.guess(get_guest_id(request), day, data.validated_data["words"])
    return Response(GroupsGameSerializer(groups_game).data)


@extend_schema(request=None, responses=GroupsGameSerializer)
@api_view(["POST"])
def give_up(request: Request, day: date) -> Response:
    """End the game unsolved; the board comes back with every group."""
    return Response(GroupsGameSerializer(services.give_up(get_guest_id(request), day)).data)
