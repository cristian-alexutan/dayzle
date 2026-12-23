"""API serializers for the Grupuri game app."""

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.results.models import GameResult

from .. import rules


class GroupsGuessInputSerializer(serializers.Serializer):
    words = serializers.ListField(
        child=serializers.CharField(max_length=30, trim_whitespace=True),
        min_length=rules.GROUP_SIZE,
        max_length=rules.GROUP_SIZE,
    )


class FoundGroupSerializer(serializers.Serializer):
    level = serializers.IntegerField(help_text="1 is the easiest group, 4 the hardest.")
    title = serializers.CharField()
    words = serializers.ListField(child=serializers.CharField())


class GroupsGuessSerializer(serializers.Serializer):
    words = serializers.ListField(child=serializers.CharField())
    correct = serializers.SerializerMethodField()
    one_away = serializers.BooleanField(help_text="Wrong, but 3 of the 4 words were a group.")

    def get_correct(self, guess) -> bool:
        return guess["level"] is not None


class GroupsGameSerializer(serializers.Serializer):
    """The player's board for the day.

    ``words`` are the 16 words in the board's order, the found ones included. While the game is
    in progress only the groups found so far are sent (``found``, in the order they were
    found); ``solution`` (every group) comes once the game ends. ``score``, ``solved`` and
    ``duration_ms`` stay null until then. ``given_up``: the player gave up.
    """

    date = serializers.DateField(source="puzzle.daily_puzzle.date")
    status = serializers.ChoiceField(
        choices=GameResult.Status.choices, source="result.status", read_only=True
    )
    given_up = serializers.BooleanField(source="result.given_up")
    words = serializers.SerializerMethodField()
    found = serializers.SerializerMethodField()
    guesses = serializers.SerializerMethodField()
    mistakes = serializers.SerializerMethodField()
    max_mistakes = serializers.SerializerMethodField()
    score = serializers.SerializerMethodField()
    max_score = serializers.SerializerMethodField()
    solved = serializers.SerializerMethodField()
    duration_ms = serializers.SerializerMethodField()
    solution = serializers.SerializerMethodField()

    def _finished(self, game) -> bool:
        return game.result.status == GameResult.Status.COMPLETED

    @staticmethod
    def _group(group) -> dict:
        return {"level": group.level, "title": group.title, "words": group.words}

    @extend_schema_field(serializers.ListField(child=serializers.CharField()))
    def get_words(self, game) -> list[str]:
        words = [word for group in game.groups for word in group.words]
        return rules.board_order(words, game.puzzle.pk)

    @extend_schema_field(FoundGroupSerializer(many=True))
    def get_found(self, game) -> list[dict]:
        by_level = {group.level: group for group in game.groups}
        found = game.result.details.get("found", [])
        return FoundGroupSerializer(
            [self._group(by_level[level]) for level in found], many=True
        ).data

    @extend_schema_field(GroupsGuessSerializer(many=True))
    def get_guesses(self, game) -> list[dict]:
        return GroupsGuessSerializer(game.result.details.get("guesses", []), many=True).data

    def get_mistakes(self, game) -> int:
        return game.result.details.get("mistakes", 0)

    def get_max_mistakes(self, game) -> int:
        return rules.MAX_MISTAKES

    def get_score(self, game) -> int | None:
        return game.result.score if self._finished(game) else None

    def get_max_score(self, game) -> int:
        return rules.MAX_SCORE

    def get_solved(self, game) -> bool | None:
        return game.result.solved if self._finished(game) else None

    def get_duration_ms(self, game) -> int | None:
        return game.result.duration_ms if self._finished(game) else None

    @extend_schema_field(FoundGroupSerializer(many=True, allow_null=True))
    def get_solution(self, game) -> list[dict] | None:
        if not self._finished(game):
            return None
        return FoundGroupSerializer([self._group(group) for group in game.groups], many=True).data
