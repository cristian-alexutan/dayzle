"""API views for the Between game app."""

from datetime import date

from drf_spectacular.utils import extend_schema
from rest_framework.decorators import api_view, permission_classes
from rest_framework.request import Request
from rest_framework.response import Response

from apps.common.permissions import IsSubscriber
from apps.common.players import get_guest_id

from .. import services
from .serializers import (
    BetweenGameSerializer,
    BetweenGuessInputSerializer,
    BetweenPracticeSerializer,
)


@extend_schema(responses=BetweenGameSerializer)
@api_view(["GET"])
def game(request: Request, day: date) -> Response:
    """The player's board for the day. Opening it the first time starts the clock."""
    between_game = services.open_game(get_guest_id(request), day)
    return Response(BetweenGameSerializer(between_game).data)


@extend_schema(request=BetweenGuessInputSerializer, responses=BetweenGameSerializer)
@api_view(["POST"])
def guess(request: Request, day: date) -> Response:
    """Send a guess; the board comes back with its place and distance (the answer once finished)."""
    data = BetweenGuessInputSerializer(data=request.data)
    data.is_valid(raise_exception=True)
    between_game = services.guess(get_guest_id(request), day, data.validated_data["guess"])
    return Response(BetweenGameSerializer(between_game).data)


@extend_schema(request=None, responses=BetweenGameSerializer)
@api_view(["POST"])
def hint(request: Request, day: date) -> Response:
    """Reveal the next letter of the secret (409 ``nothing_to_hint`` if all are known)."""
    between_game = services.hint(get_guest_id(request), day)
    return Response(BetweenGameSerializer(between_game).data)


@extend_schema(request=None, responses=BetweenGameSerializer)
@api_view(["POST"])
def give_up(request: Request, day: date) -> Response:
    """End the game as failed; the board comes back with the secret (409 if already finished)."""
    between_game = services.give_up(get_guest_id(request), day)
    return Response(BetweenGameSerializer(between_game).data)


def _practice_response(practice) -> Response:
    return Response(BetweenPracticeSerializer(practice).data)


@extend_schema(responses=BetweenPracticeSerializer)
@api_view(["GET"])
@permission_classes([IsSubscriber])
def practice(request: Request) -> Response:
    """The subscriber's current practice board (subscribers and admins only)."""
    return _practice_response(services.open_practice(get_guest_id(request)))


@extend_schema(request=None, responses=BetweenPracticeSerializer)
@api_view(["POST"])
@permission_classes([IsSubscriber])
def practice_new(request: Request) -> Response:
    """Start a new practice with another random secret, finished or not."""
    return _practice_response(services.new_practice(get_guest_id(request)))


@extend_schema(request=BetweenGuessInputSerializer, responses=BetweenPracticeSerializer)
@api_view(["POST"])
@permission_classes([IsSubscriber])
def practice_guess(request: Request) -> Response:
    data = BetweenGuessInputSerializer(data=request.data)
    data.is_valid(raise_exception=True)
    practice = services.practice_guess(get_guest_id(request), data.validated_data["guess"])
    return _practice_response(practice)


@extend_schema(request=None, responses=BetweenPracticeSerializer)
@api_view(["POST"])
@permission_classes([IsSubscriber])
def practice_hint(request: Request) -> Response:
    return _practice_response(services.practice_hint(get_guest_id(request)))


@extend_schema(request=None, responses=BetweenPracticeSerializer)
@api_view(["POST"])
@permission_classes([IsSubscriber])
def practice_give_up(request: Request) -> Response:
    """End the practice unsolved; the board comes back with the secret."""
    return _practice_response(services.practice_give_up(get_guest_id(request)))
