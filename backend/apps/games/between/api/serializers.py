"""API serializers for the Between game app."""

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.results.models import GameResult

from .. import rules
from ..services import BetweenGame, known_letter_count


class BetweenGuessInputSerializer(serializers.Serializer):
    guess = serializers.CharField(max_length=64, trim_whitespace=True)


class BetweenGuessSerializer(serializers.Serializer):
    word = serializers.CharField()
    position = serializers.ChoiceField(
        choices=[rules.BEFORE, rules.AFTER, rules.CORRECT],
        help_text="Where the guess is in the dictionary, compared with the secret.",
    )
    distance = serializers.IntegerField(help_text="How many dictionary words away the secret is.")


class BetweenPracticeSerializer(serializers.Serializer):
    """A board. ``answer``, ``solved`` and ``score`` stay null until the game ends.

    ``start`` and ``end`` are the two words the game starts from, each about ``range_side``
    dictionary words away from the secret. ``known_prefix``: the secret's first letters the
    player knows, from hints or because both ends of the range start with them. Each of the
    ``hints_used`` costs ``hint_penalty`` points when the game is solved. ``given_up``: the
    player gave up (the game is completed, unsolved).
    """

    status = serializers.ChoiceField(choices=GameResult.Status.choices, source="played.status")
    start = serializers.CharField(source="secret.start.text")
    end = serializers.CharField(source="secret.end.text")
    range_side = serializers.SerializerMethodField()
    max_attempts = serializers.SerializerMethodField()
    guesses = serializers.SerializerMethodField()
    known_prefix = serializers.SerializerMethodField()
    hints_used = serializers.SerializerMethodField()
    hint_penalty = serializers.SerializerMethodField()
    answer = serializers.SerializerMethodField()
    solved = serializers.SerializerMethodField()
    score = serializers.SerializerMethodField()
    given_up = serializers.BooleanField(source="played.given_up")

    def _finished(self, game: BetweenGame) -> bool:
        return game.played.status == GameResult.Status.COMPLETED

    def get_range_side(self, game) -> int:
        return rules.RANGE_SIDE

    def get_max_attempts(self, game) -> int:
        return rules.MAX_ATTEMPTS

    @extend_schema_field(BetweenGuessSerializer(many=True))
    def get_guesses(self, game):
        return BetweenGuessSerializer(game.played.details.get("guesses", []), many=True).data

    def get_known_prefix(self, game) -> str:
        return game.secret.answer.text[: known_letter_count(game.played.details, game.secret)]

    def get_hints_used(self, game) -> int:
        return len(game.played.details.get("hints", []))

    def get_hint_penalty(self, game) -> int:
        return rules.HINT_PENALTY

    def get_answer(self, game) -> str | None:
        return game.secret.answer.text if self._finished(game) else None

    def get_solved(self, game) -> bool | None:
        return game.played.solved if self._finished(game) else None

    def get_score(self, game) -> int | None:
        return game.played.score if self._finished(game) else None


class BetweenGameSerializer(BetweenPracticeSerializer):
    """The player's daily board: a board with its day and, once finished, its time."""

    date = serializers.DateField(source="played.daily_puzzle.date")
    duration_ms = serializers.SerializerMethodField()

    def get_duration_ms(self, game) -> int | None:
        return game.played.duration_ms if self._finished(game) else None
