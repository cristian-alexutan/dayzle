"""API serializers for the GeoGuesser game app."""

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.results.models import GameResult

from .. import rules


class RegionQuerySerializer(serializers.Serializer):
    region = serializers.SlugField(
        required=False, help_text="The region's key. Defaults to the default region."
    )


class GeoGuessInputSerializer(serializers.Serializer):
    round = serializers.IntegerField(min_value=1, max_value=rules.ROUNDS)
    lat = serializers.FloatField(min_value=-90, max_value=90)
    lng = serializers.FloatField(min_value=-180, max_value=180)


class BoundsSerializer(serializers.Serializer):
    south = serializers.FloatField()
    west = serializers.FloatField()
    north = serializers.FloatField()
    east = serializers.FloatField()


class RegionSerializer(serializers.Serializer):
    """A region the player can choose. Its bounds limit the guess map; they aren't secret.
    ``has_daily_game``: false for a region that's only for practice."""

    key = serializers.CharField()
    name = serializers.CharField()
    bounds = BoundsSerializer()
    has_daily_game = serializers.BooleanField()


class PointSerializer(serializers.Serializer):
    lat = serializers.FloatField()
    lng = serializers.FloatField()


class RoundResultSerializer(serializers.Serializer):
    """A guessed round: the player's point and, now that it's guessed, the real one."""

    round = serializers.IntegerField()
    guess = PointSerializer()
    location = PointSerializer()
    distance_m = serializers.IntegerField()
    # Points after the hint's cost, if the round had one.
    score = serializers.IntegerField()
    hinted = serializers.BooleanField(default=False)


class MissedRoundSerializer(serializers.Serializer):
    """A round the player didn't guess because they gave up, with its real location."""

    round = serializers.IntegerField()
    location = PointSerializer()


class HintCircleSerializer(serializers.Serializer):
    """A hint: a circle that holds the round's spot, which is never at its center."""

    round = serializers.IntegerField()
    center = PointSerializer()
    radius_m = serializers.IntegerField()


class PracticeInputSerializer(serializers.Serializer):
    region = serializers.SlugField(
        required=False,
        help_text="The region's key. Defaults to the region of the last practice, or the "
        "default region.",
    )


class _GeoBoardSerializer(serializers.Serializer):
    """A game, daily or practice. Only the current round's panorama is sent, never its
    coordinates.

    A location's coordinates appear only in ``results``, after its round is guessed, or in
    ``missed_rounds`` once the player gave up (``given_up``). ``solved`` stays null until the
    game ends.
    """

    region = RegionSerializer()
    status = serializers.ChoiceField(
        choices=GameResult.Status.choices, source="result.status", read_only=True
    )
    given_up = serializers.BooleanField(source="result.given_up")
    rounds = serializers.SerializerMethodField()
    current_round = serializers.SerializerMethodField()
    panorama_id = serializers.SerializerMethodField()
    results = serializers.SerializerMethodField()
    missed_rounds = serializers.SerializerMethodField()
    total_score = serializers.SerializerMethodField()
    max_score = serializers.SerializerMethodField()
    hints = serializers.SerializerMethodField()
    hint_penalty = serializers.SerializerMethodField()
    solved = serializers.SerializerMethodField()

    def _guesses(self, game) -> list[dict]:
        return game.result.details.get("guesses", [])

    def _finished(self, game) -> bool:
        return game.result.status == GameResult.Status.COMPLETED

    def get_rounds(self, game) -> int:
        return len(game.locations)

    def get_current_round(self, game) -> int | None:
        return None if self._finished(game) else len(self._guesses(game)) + 1

    def get_panorama_id(self, game) -> str | None:
        if self._finished(game):
            return None
        return game.locations[len(self._guesses(game))].panorama_id

    @extend_schema_field(RoundResultSerializer(many=True))
    def get_results(self, game) -> list[dict]:
        rows = []
        for given in self._guesses(game):
            location = game.locations[given["round"] - 1]
            rows.append(
                {
                    "round": given["round"],
                    "guess": {"lat": given["lat"], "lng": given["lng"]},
                    "location": {"lat": location.latitude, "lng": location.longitude},
                    "distance_m": given["distance_m"],
                    "score": given["score"],
                    "hinted": given.get("hinted", False),
                }
            )
        return RoundResultSerializer(rows, many=True).data

    @extend_schema_field(MissedRoundSerializer(many=True))
    def get_missed_rounds(self, game) -> list[dict]:
        """The rounds left unguessed, with their locations; empty until the game ends."""
        if not self._finished(game):
            return []
        rows = [
            {"round": number, "location": {"lat": location.latitude, "lng": location.longitude}}
            for number, location in enumerate(game.locations, start=1)
            if number > len(self._guesses(game))
        ]
        return MissedRoundSerializer(rows, many=True).data

    @extend_schema_field(HintCircleSerializer(many=True))
    def get_hints(self, game) -> list[dict]:
        """The hint circles taken, one per round at most; the current round's is the last."""
        circles = [
            {
                "round": hint["round"],
                "center": {"lat": hint["lat"], "lng": hint["lng"]},
                "radius_m": hint["radius_m"],
            }
            for hint in game.result.details.get("hints", [])
        ]
        return HintCircleSerializer(circles, many=True).data

    def get_hint_penalty(self, game) -> int:
        return rules.HINT_PENALTY

    def get_total_score(self, game) -> int:
        return rules.total_score(given["score"] for given in self._guesses(game))

    def get_max_score(self, game) -> int:
        return rules.MAX_SCORE

    def get_solved(self, game) -> bool | None:
        return game.result.solved if self._finished(game) else None


class GeoGameSerializer(_GeoBoardSerializer):
    """The player's daily game; ``duration_ms`` stays null until the game ends."""

    date = serializers.DateField(source="puzzle.daily_puzzle.date")
    duration_ms = serializers.SerializerMethodField()

    def get_duration_ms(self, game) -> int | None:
        return game.result.duration_ms if self._finished(game) else None


class GeoPracticeSerializer(_GeoBoardSerializer):
    """The player's practice game, in a region they chose, apart from the daily one."""
