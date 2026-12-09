"""API serializers for the leaderboards app."""

from rest_framework import serializers

from apps.puzzles.models import Game

from .. import rules
from ..selectors import DEFAULT_LIMIT, MAX_LIMIT


class LeaderboardQuerySerializer(serializers.Serializer):
    limit = serializers.IntegerField(
        min_value=1,
        max_value=MAX_LIMIT,
        default=DEFAULT_LIMIT,
        help_text="How many of the top players to return.",
    )


class LeaderboardRowSerializer(serializers.Serializer):
    """One ranked player. Player ids are never sent: ``is_me`` marks the viewer's row."""

    rank = serializers.IntegerField()
    name = serializers.CharField()
    solved = serializers.BooleanField()
    score = serializers.SerializerMethodField(
        help_text="The score as the game's result screen shows it: Trivia's can be a half, "
        "e.g. 3.5."
    )
    duration_ms = serializers.IntegerField(
        allow_null=True, help_text="Null for a given-up Logic game, which has no solve time."
    )
    given_up = serializers.BooleanField(
        help_text="The player gave up: ranked below finished games with the same score."
    )
    is_me = serializers.SerializerMethodField()

    def get_score(self, row) -> float:
        return rules.shown_score(self.context["game"], row.score)

    def get_is_me(self, row) -> bool:
        viewer = self.context.get("viewer")
        return viewer is not None and row.player_id == viewer


class LeaderboardSerializer(serializers.Serializer):
    game = serializers.ChoiceField(choices=Game.choices)
    date = serializers.DateField()
    signed_in = serializers.SerializerMethodField(
        help_text="Whether the viewer is signed in, so on the board once they finish the game."
    )
    total = serializers.IntegerField(help_text="Players ranked, including those past the top.")
    entries = LeaderboardRowSerializer(many=True)
    me = LeaderboardRowSerializer(
        allow_null=True,
        help_text="The viewer's own row, also when it's below the top. Null for guests and for "
        "players who haven't finished today's game.",
    )

    def get_signed_in(self, board) -> bool:
        return self.context.get("viewer") is not None
