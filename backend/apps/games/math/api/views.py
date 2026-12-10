"""API views for the Math game app."""

from datetime import date

from drf_spectacular.utils import extend_schema
from rest_framework.decorators import api_view, permission_classes
from rest_framework.request import Request
from rest_framework.response import Response

from apps.common.permissions import IsSubscriber
from apps.common.players import get_guest_id

from .. import services
from .serializers import (
    MathGameSerializer,
    MathPracticeSerializer,
    StepsInputSerializer,
    SubmitInputSerializer,
)


@extend_schema(responses=MathGameSerializer)
@api_view(["GET"])
def game(request: Request, day: date) -> Response:
    """The player's board for the day. Opening it the first time starts the clock."""
    math_game = services.open_game(get_guest_id(request), day)
    return Response(MathGameSerializer(math_game).data)


@extend_schema(request=StepsInputSerializer, responses=MathGameSerializer)
@api_view(["POST"])
def progress(request: Request, day: date) -> Response:
    """Save the board after a step, undo or reset. The server replays every step.

    A step that reaches the target finishes the game: the board comes back completed, with the
    score and the example solution, as from submit.
    """
    data = StepsInputSerializer(data=request.data)
    data.is_valid(raise_exception=True)
    math_game = services.save_steps(get_guest_id(request), day, data.to_steps())
    return Response(MathGameSerializer(math_game).data)


@extend_schema(request=SubmitInputSerializer, responses=MathGameSerializer)
@api_view(["POST"])
def submit(request: Request, day: date) -> Response:
    """Finish the game; the board comes back with the score and the example solution."""
    data = SubmitInputSerializer(data=request.data)
    data.is_valid(raise_exception=True)
    math_game = services.submit(get_guest_id(request), day, data.to_steps())
    return Response(MathGameSerializer(math_game).data)


@extend_schema(request=None, responses=MathGameSerializer)
@api_view(["POST"])
def give_up(request: Request, day: date) -> Response:
    """End the game as failed with score 0; the board comes back with the example solution."""
    math_game = services.give_up(get_guest_id(request), day)
    return Response(MathGameSerializer(math_game).data)


@extend_schema(request=None, responses=MathGameSerializer)
@api_view(["POST"])
def hint(request: Request, day: date) -> Response:
    """Reveal the next step of the solution (``hint_steps``), whatever the board looks like. Each
    costs ``hint_penalty`` points; 409 ``nothing_to_hint`` once every step is shown."""
    math_game = services.hint(get_guest_id(request), day)
    return Response(MathGameSerializer(math_game).data)


@extend_schema(responses=MathPracticeSerializer)
@api_view(["GET"])
@permission_classes([IsSubscriber])
def practice(request: Request) -> Response:
    """The subscriber's current practice board (subscribers and admins only)."""
    return Response(MathPracticeSerializer(services.open_practice(get_guest_id(request))).data)


@extend_schema(request=None, responses=MathPracticeSerializer)
@api_view(["POST"])
@permission_classes([IsSubscriber])
def practice_new(request: Request) -> Response:
    """Start a new practice with a freshly generated puzzle, finished or not."""
    return Response(MathPracticeSerializer(services.new_practice(get_guest_id(request))).data)


@extend_schema(request=StepsInputSerializer, responses=MathPracticeSerializer)
@api_view(["POST"])
@permission_classes([IsSubscriber])
def practice_progress(request: Request) -> Response:
    data = StepsInputSerializer(data=request.data)
    data.is_valid(raise_exception=True)
    practice_game = services.practice_save_steps(get_guest_id(request), data.to_steps())
    return Response(MathPracticeSerializer(practice_game).data)


@extend_schema(request=SubmitInputSerializer, responses=MathPracticeSerializer)
@api_view(["POST"])
@permission_classes([IsSubscriber])
def practice_submit(request: Request) -> Response:
    data = SubmitInputSerializer(data=request.data)
    data.is_valid(raise_exception=True)
    practice_game = services.practice_submit(get_guest_id(request), data.to_steps())
    return Response(MathPracticeSerializer(practice_game).data)


@extend_schema(request=None, responses=MathPracticeSerializer)
@api_view(["POST"])
@permission_classes([IsSubscriber])
def practice_give_up(request: Request) -> Response:
    """End the practice as failed with score 0; the board comes back with the example solution."""
    practice_game = services.practice_give_up(get_guest_id(request))
    return Response(MathPracticeSerializer(practice_game).data)


@extend_schema(request=None, responses=MathPracticeSerializer)
@api_view(["POST"])
@permission_classes([IsSubscriber])
def practice_hint(request: Request) -> Response:
    """Reveal the next step of the practice puzzle's solution, like the daily ``hint``."""
    practice_game = services.practice_hint(get_guest_id(request))
    return Response(MathPracticeSerializer(practice_game).data)
