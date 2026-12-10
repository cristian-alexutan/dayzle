"""API serializers for the Trivia game app."""

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.results.models import GameResult

from .. import rules
from ..models import Category


class AnswerInputSerializer(serializers.Serializer):
    question = serializers.IntegerField()
    choice = serializers.IntegerField()


class ChoiceSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    text = serializers.CharField()


class QuestionSerializer(serializers.Serializer):
    """A question as the player sees it: which choice is correct is never included."""

    id = serializers.IntegerField()
    category = serializers.ChoiceField(choices=Category.choices)
    text = serializers.CharField()
    choices = ChoiceSerializer(many=True, source="choices.all")


class AnswerSerializer(serializers.Serializer):
    """An answer the player gave, with the correct choice revealed."""

    question = serializers.IntegerField()
    choice = serializers.IntegerField()
    correct_choice = serializers.IntegerField()
    is_correct = serializers.BooleanField()
    # Whether the question had a hint (worth half a point when correct).
    hinted = serializers.BooleanField(default=False)


class HintSerializer(serializers.Serializer):
    """A 50/50 on a question: the two wrong choices it removed."""

    question = serializers.IntegerField()
    removed = serializers.ListField(child=serializers.IntegerField())


class CorrectChoiceSerializer(serializers.Serializer):
    question = serializers.IntegerField()
    correct_choice = serializers.IntegerField()


class _QuizSerializer(serializers.Serializer):
    """A quiz, daily or practice. The correct choice of a question is revealed only once it's
    answered.

    ``score`` and ``solved`` stay null until the quiz ends. ``score`` goes from 0 to
    ``max_score`` (5) in halves: a correct answer after a hint is worth half a point.
    ``given_up``: the player gave up, so some questions may have no answer; ``solution`` (the
    correct choice of every question) is sent once the quiz ends.
    """

    status = serializers.ChoiceField(
        choices=GameResult.Status.choices, source="result.status", read_only=True
    )
    given_up = serializers.BooleanField(source="result.given_up")
    questions = QuestionSerializer(many=True)
    answers = serializers.SerializerMethodField()
    hints = serializers.SerializerMethodField()
    score = serializers.SerializerMethodField()
    max_score = serializers.SerializerMethodField()
    solved = serializers.SerializerMethodField()
    solution = serializers.SerializerMethodField()

    def _finished(self, game) -> bool:
        return game.result.status == GameResult.Status.COMPLETED

    # Secret until the quiz ends: it answers the questions not answered yet.
    @extend_schema_field(CorrectChoiceSerializer(many=True, allow_null=True))
    def get_solution(self, game) -> list[dict] | None:
        if not self._finished(game):
            return None
        rows = [
            {
                "question": question.pk,
                "correct_choice": next(c.pk for c in question.choices.all() if c.is_correct),
            }
            for question in game.questions
        ]
        return CorrectChoiceSerializer(rows, many=True).data

    @extend_schema_field(AnswerSerializer(many=True))
    def get_answers(self, game) -> list[dict]:
        return AnswerSerializer(game.result.details.get("answers", []), many=True).data

    @extend_schema_field(HintSerializer(many=True))
    def get_hints(self, game) -> list[dict]:
        return HintSerializer(game.result.details.get("hints", []), many=True).data

    def get_score(self, game) -> float | None:
        # Stored in half points (see ``rules.SCORE_SCALE``), shown from 0 to 5.
        if not self._finished(game):
            return None
        return game.result.score / rules.SCORE_SCALE

    def get_max_score(self, game) -> int:
        return len(game.questions)

    def get_solved(self, game) -> bool | None:
        return game.result.solved if self._finished(game) else None


class TriviaGameSerializer(_QuizSerializer):
    """The player's daily quiz; ``duration_ms`` stays null until the quiz ends."""

    date = serializers.DateField(source="puzzle.daily_puzzle.date")
    duration_ms = serializers.SerializerMethodField()

    def get_duration_ms(self, game) -> int | None:
        return game.result.duration_ms if self._finished(game) else None


class TriviaPracticeSerializer(_QuizSerializer):
    """The player's practice quiz: random questions apart from the daily ones."""
