"""API views for the GeoGuesser game app."""

from datetime import date

from drf_spectacular.utils import extend_schema
from rest_framework.decorators import api_view, permission_classes
from rest_framework.request import Request
from rest_framework.response import Response

from apps.common.permissions import IsSubscriber
from apps.common.players import get_guest_id

from .. import services
from ..selectors import active_regions
from .serializers import (
    GeoGameSerializer,
    GeoGuessInputSerializer,
    GeoPracticeSerializer,
    PracticeInputSerializer,
    RegionQuerySerializer,
    RegionSerializer,
)


def _region_key(request: Request) -> str | None:
    query = RegionQuerySerializer(data=request.query_params)
    query.is_valid(raise_exception=True)
    return query.validated_data.get("region")


@extend_schema(responses=RegionSerializer(many=True))
@api_view(["GET"])
def regions(request: Request) -> Response:
    """The regions a player can choose, the default one first."""
    return Response(RegionSerializer(active_regions(), many=True).data)


@extend_schema(parameters=[RegionQuerySerializer], responses=GeoGameSerializer)
@api_view(["GET"])
def game(request: Request, day: date) -> Response:
    """The current round's panorama and the guessed rounds. The first open starts the clock."""
    geo_game = services.open_game(get_guest_id(request), _region_key(request), day)
    return Response(GeoGameSerializer(geo_game).data)


@extend_schema(
    parameters=[RegionQuerySerializer], request=GeoGuessInputSerializer, responses=GeoGameSerializer
)
@api_view(["POST"])
def guess(request: Request, day: date) -> Response:
    """Guess the current round; the game comes back with its location and the next panorama."""
    region_key = _region_key(request)
    data = GeoGuessInputSerializer(data=request.data)
    data.is_valid(raise_exception=True)
    geo_game = services.guess(
        get_guest_id(request),
        region_key,
        day,
        data.validated_data["round"],
        data.validated_data["lat"],
        data.validated_data["lng"],
    )
    return Response(GeoGameSerializer(geo_game).data)


@extend_schema(parameters=[RegionQuerySerializer], request=None, responses=GeoGameSerializer)
@api_view(["POST"])
def hint(request: Request, day: date) -> Response:
    """Draw a circle that holds the current round's spot (409 ``nothing_to_hint`` if the round
    already had its hint). The round then scores ``hint_penalty`` points less."""
    geo_game = services.hint(get_guest_id(request), _region_key(request), day)
    return Response(GeoGameSerializer(geo_game).data)


@extend_schema(parameters=[RegionQuerySerializer], request=None, responses=GeoGameSerializer)
@api_view(["POST"])
def give_up(request: Request, day: date) -> Response:
    """End the game as failed: rounds not guessed score 0, and the game comes back with every
    round's location (``missed_rounds`` for those not guessed)."""
    geo_game = services.give_up(get_guest_id(request), _region_key(request), day)
    return Response(GeoGameSerializer(geo_game).data)


def _practice_response(practice) -> Response:
    return Response(GeoPracticeSerializer(practice).data)


@extend_schema(responses=GeoPracticeSerializer)
@api_view(["GET"])
@permission_classes([IsSubscriber])
def practice(request: Request) -> Response:
    """The subscriber's current practice game (subscribers and admins only)."""
    return _practice_response(services.open_practice(get_guest_id(request)))


@extend_schema(request=PracticeInputSerializer, responses=GeoPracticeSerializer)
@api_view(["POST"])
@permission_classes([IsSubscriber])
def practice_new(request: Request) -> Response:
    """Start a new practice game in the chosen region, finished or not."""
    data = PracticeInputSerializer(data=request.data)
    data.is_valid(raise_exception=True)
    return _practice_response(
        services.new_practice(get_guest_id(request), data.validated_data.get("region"))
    )


@extend_schema(request=GeoGuessInputSerializer, responses=GeoPracticeSerializer)
@api_view(["POST"])
@permission_classes([IsSubscriber])
def practice_guess(request: Request) -> Response:
    data = GeoGuessInputSerializer(data=request.data)
    data.is_valid(raise_exception=True)
    return _practice_response(
        services.practice_guess(
            get_guest_id(request),
            data.validated_data["round"],
            data.validated_data["lat"],
            data.validated_data["lng"],
        )
    )


@extend_schema(request=None, responses=GeoPracticeSerializer)
@api_view(["POST"])
@permission_classes([IsSubscriber])
def practice_hint(request: Request) -> Response:
    return _practice_response(services.practice_hint(get_guest_id(request)))


@extend_schema(request=None, responses=GeoPracticeSerializer)
@api_view(["POST"])
@permission_classes([IsSubscriber])
def practice_give_up(request: Request) -> Response:
    """End the practice as failed, with every round's location."""
    return _practice_response(services.practice_give_up(get_guest_id(request)))
