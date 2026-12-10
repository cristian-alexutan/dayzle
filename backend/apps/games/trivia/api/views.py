"""API views for the Trivia game app."""

from datetime import date

from drf_spectacular.utils import extend_schema
from rest_framework.decorators import api_view, permission_classes
from rest_framework.request import Request
from rest_framework.response import Response

from apps.common.permissions import IsSubscriber
from apps.common.players import get_guest_id

from .. import services
from .serializers import AnswerInputSerializer, TriviaGameSerializer, TriviaPracticeSerializer


@extend_schema(responses=TriviaGameSerializer)
@api_view(["GET"])
def game(request: Request, day: date) -> Response:
    """The day's 5 questions and the player's answers so far. The first open starts the clock."""
    trivia_game = services.open_game(get_guest_id(request), day)
    return Response(TriviaGameSerializer(trivia_game).data)


@extend_schema(request=AnswerInputSerializer, responses=TriviaGameSerializer)
@api_view(["POST"])
def answer(request: Request, day: date) -> Response:
    """Answer the next question; the quiz comes back with that question's correct choice."""
    data = AnswerInputSerializer(data=request.data)
    data.is_valid(raise_exception=True)
    trivia_game = services.answer(
        get_guest_id(request),
        day,
        data.validated_data["question"],
        data.validated_data["choice"],
    )
    return Response(TriviaGameSerializer(trivia_game).data)


@extend_schema(request=None, responses=TriviaGameSerializer)
@api_view(["POST"])
def hint(request: Request, day: date) -> Response:
    """50/50 on the current question: two wrong choices are removed (409 ``nothing_to_hint`` if
    it already had its hint). A correct answer to it is then worth half a point."""
    trivia_game = services.hint(get_guest_id(request), day)
    return Response(TriviaGameSerializer(trivia_game).data)


@extend_schema(request=None, responses=TriviaGameSerializer)
@api_view(["POST"])
def give_up(request: Request, day: date) -> Response:
    """End the quiz as failed: unanswered questions score 0, and the quiz comes back with the
    correct choice of every question."""
    trivia_game = services.give_up(get_guest_id(request), day)
    return Response(TriviaGameSerializer(trivia_game).data)


@extend_schema(responses=TriviaPracticeSerializer)
@api_view(["GET"])
@permission_classes([IsSubscriber])
def practice(request: Request) -> Response:
    """The subscriber's current practice quiz (subscribers and admins only)."""
    return Response(TriviaPracticeSerializer(services.open_practice(get_guest_id(request))).data)


@extend_schema(request=None, responses=TriviaPracticeSerializer)
@api_view(["POST"])
@permission_classes([IsSubscriber])
def practice_new(request: Request) -> Response:
    """Start a new practice quiz, finished or not."""
    return Response(TriviaPracticeSerializer(services.new_practice(get_guest_id(request))).data)


@extend_schema(request=AnswerInputSerializer, responses=TriviaPracticeSerializer)
@api_view(["POST"])
@permission_classes([IsSubscriber])
def practice_answer(request: Request) -> Response:
    data = AnswerInputSerializer(data=request.data)
    data.is_valid(raise_exception=True)
    practice_quiz = services.practice_answer(
        get_guest_id(request), data.validated_data["question"], data.validated_data["choice"]
    )
    return Response(TriviaPracticeSerializer(practice_quiz).data)


@extend_schema(request=None, responses=TriviaPracticeSerializer)
@api_view(["POST"])
@permission_classes([IsSubscriber])
def practice_hint(request: Request) -> Response:
    return Response(TriviaPracticeSerializer(services.practice_hint(get_guest_id(request))).data)


@extend_schema(request=None, responses=TriviaPracticeSerializer)
@api_view(["POST"])
@permission_classes([IsSubscriber])
def practice_give_up(request: Request) -> Response:
    """End the practice quiz as failed, with the correct choice of every question."""
    return Response(TriviaPracticeSerializer(services.practice_give_up(get_guest_id(request))).data)
