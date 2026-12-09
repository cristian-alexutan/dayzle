"""API serializers for the Logic game app."""

from rest_framework import serializers

from apps.results.models import GameResult

from .. import rules
from ..services import CellContent


class CellInputSerializer(serializers.Serializer):
    row = serializers.IntegerField(min_value=0)
    col = serializers.IntegerField(min_value=0)
    content = serializers.ChoiceField(choices=[content.value for content in CellContent])


class LogicGameSerializer(serializers.Serializer):
    """The player's board. ``solved``, ``score`` and ``duration_ms`` stay null until the game
    ends. ``elapsed_ms`` is only for display. The solution is sent only once the game is
    finished (``solution``, the sun of every row); before that, only the cells the player paid
    for: ``hints``, each costing ``hint_penalty`` points. ``given_up``: the player gave up."""

    date = serializers.DateField(source="puzzle.daily_puzzle.date")
    status = serializers.ChoiceField(choices=GameResult.Status.choices, source="result.status")
    given_up = serializers.BooleanField(source="result.given_up")
    size = serializers.IntegerField(source="puzzle.size")
    regions = serializers.ListField(
        child=serializers.ListField(child=serializers.IntegerField()), source="puzzle.regions"
    )
    suns = serializers.SerializerMethodField()
    marks = serializers.SerializerMethodField()
    mistakes = serializers.SerializerMethodField()
    hints = serializers.SerializerMethodField()
    hint_penalty = serializers.SerializerMethodField()
    solved = serializers.SerializerMethodField()
    score = serializers.SerializerMethodField()
    duration_ms = serializers.SerializerMethodField()
    elapsed_ms = serializers.SerializerMethodField()
    solution = serializers.SerializerMethodField()

    def _finished(self, game) -> bool:
        return game.result.status == GameResult.Status.COMPLETED

    # Secret until the game is finished: it would place every sun.
    def get_solution(self, game) -> list[list[int]] | None:
        if not self._finished(game):
            return None
        return [[row, col] for row, col in enumerate(game.puzzle.solution)]

    def get_suns(self, game) -> list[list[int]]:
        return game.result.details.get("suns", [])

    def get_marks(self, game) -> list[list[int]]:
        return game.result.details.get("marks", [])

    def get_mistakes(self, game) -> int:
        return game.result.details.get("mistakes", 0)

    def get_hints(self, game) -> list[list[int]]:
        return game.result.details.get("hints", [])

    def get_hint_penalty(self, game) -> int:
        return rules.HINT_PENALTY

    def get_solved(self, game) -> bool | None:
        return game.result.solved if self._finished(game) else None

    def get_score(self, game) -> int | None:
        return game.result.score if self._finished(game) else None

    def get_duration_ms(self, game) -> int | None:
        return game.result.duration_ms if self._finished(game) else None

    def get_elapsed_ms(self, game) -> int:
        """Active play time so far, so the on-screen timer continues after a refresh."""
        if self._finished(game) and game.result.duration_ms is not None:
            return game.result.duration_ms
        return game.result.active_ms


class CellResultSerializer(serializers.Serializer):
    """Whether a new sun was rejected, the suns it conflicts with, and the updated board."""

    rejected = serializers.BooleanField()
    conflicts = serializers.ListField(child=serializers.ListField(child=serializers.IntegerField()))
    game = LogicGameSerializer()
