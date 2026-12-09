"""API views for the Logic game app."""

from datetime import date

from drf_spectacular.utils import extend_schema
from rest_framework.decorators import api_view, permission_classes
from rest_framework.request import Request
from rest_framework.response import Response

from apps.common.permissions import IsSubscriber
from apps.common.players import get_guest_id

from .. import services
from .serializers import (
    CellInputSerializer,
    CellResultSerializer,
    LogicGameSerializer,
    LogicPracticeInputSerializer,
    LogicPracticeSerializer,
    PracticeCellResultSerializer,
)


@extend_schema(responses=LogicGameSerializer)
@api_view(["GET"])
def game(request: Request, day: date) -> Response:
    """The player's board for the day. Opening it the first time starts the clock."""
    logic_game = services.open_game(get_guest_id(request), day)
    return Response(LogicGameSerializer(logic_game).data)


@extend_schema(request=CellInputSerializer, responses=CellResultSerializer)
@api_view(["POST"])
def cell(request: Request, day: date) -> Response:
    """Set a cell to empty, an X or a sun. A sun that breaks a rule is rejected as a mistake;
    the last sun ends the game."""
    data = CellInputSerializer(data=request.data)
    data.is_valid(raise_exception=True)
    outcome = services.set_cell(
        get_guest_id(request),
        day,
        data.validated_data["row"],
        data.validated_data["col"],
        services.CellContent(data.validated_data["content"]),
    )
    return Response(CellResultSerializer(outcome).data)


@extend_schema(request=None, responses=LogicGameSerializer)
@api_view(["POST"])
def clear(request: Request, day: date) -> Response:
    """Remove every sun and X from the board. Mistakes and time are kept."""
    logic_game = services.clear_board(get_guest_id(request), day)
    return Response(LogicGameSerializer(logic_game).data)


@extend_schema(request=None, responses=LogicGameSerializer)
@api_view(["POST"])
def hint(request: Request, day: date) -> Response:
    """Show where a sun of the solution goes (409 ``nothing_to_hint`` when every row has its sun
    or a hint). Nothing is placed; each hint costs points at the end."""
    logic_game = services.hint(get_guest_id(request), day)
    return Response(LogicGameSerializer(logic_game).data)


@extend_schema(request=None, responses=LogicGameSerializer)
@api_view(["POST"])
def give_up(request: Request, day: date) -> Response:
    """End the game as failed, with no solve time; the board comes back with the solution."""
    logic_game = services.give_up(get_guest_id(request), day)
    return Response(LogicGameSerializer(logic_game).data)


def _practice_response(practice) -> Response:
    return Response(LogicPracticeSerializer(practice).data)


@extend_schema(responses=LogicPracticeSerializer)
@api_view(["GET"])
@permission_classes([IsSubscriber])
def practice(request: Request) -> Response:
    """The subscriber's current practice board (subscribers and admins only)."""
    return _practice_response(services.open_practice(get_guest_id(request)))


@extend_schema(request=LogicPracticeInputSerializer, responses=LogicPracticeSerializer)
@api_view(["POST"])
@permission_classes([IsSubscriber])
def practice_new(request: Request) -> Response:
    """Start a practice on a newly generated grid of the chosen size, finished or not."""
    data = LogicPracticeInputSerializer(data=request.data)
    data.is_valid(raise_exception=True)
    return _practice_response(
        services.new_practice(get_guest_id(request), data.validated_data.get("size"))
    )


@extend_schema(request=CellInputSerializer, responses=PracticeCellResultSerializer)
@api_view(["POST"])
@permission_classes([IsSubscriber])
def practice_cell(request: Request) -> Response:
    data = CellInputSerializer(data=request.data)
    data.is_valid(raise_exception=True)
    outcome = services.practice_set_cell(
        get_guest_id(request),
        data.validated_data["row"],
        data.validated_data["col"],
        services.CellContent(data.validated_data["content"]),
    )
    return Response(PracticeCellResultSerializer(outcome).data)


@extend_schema(request=None, responses=LogicPracticeSerializer)
@api_view(["POST"])
@permission_classes([IsSubscriber])
def practice_clear(request: Request) -> Response:
    return _practice_response(services.practice_clear(get_guest_id(request)))


@extend_schema(request=None, responses=LogicPracticeSerializer)
@api_view(["POST"])
@permission_classes([IsSubscriber])
def practice_hint(request: Request) -> Response:
    return _practice_response(services.practice_hint(get_guest_id(request)))


@extend_schema(request=None, responses=LogicPracticeSerializer)
@api_view(["POST"])
@permission_classes([IsSubscriber])
def practice_give_up(request: Request) -> Response:
    """End the practice as failed, with no solve time; the board shows the solution."""
    return _practice_response(services.practice_give_up(get_guest_id(request)))
