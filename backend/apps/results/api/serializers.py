"""API serializers for the results app."""

from rest_framework import serializers

from ..models import GameResult
from ..selectors import NOT_STARTED, DailyStatus


class DailyStatusSerializer(serializers.Serializer):
    """A game's daily puzzle as its landing page shows it. Result fields are null until the
    game is completed."""

    status = serializers.ChoiceField(choices=[NOT_STARTED, *GameResult.Status.values])
    next_puzzle_at = serializers.DateTimeField(help_text="When the next daily puzzle starts.")
    solved = serializers.SerializerMethodField()
    given_up = serializers.SerializerMethodField()
    score = serializers.SerializerMethodField(
        help_text="The stored score (Trivia keeps half points: 0 to 10)."
    )
    duration_ms = serializers.SerializerMethodField()
    guesses = serializers.SerializerMethodField(
        help_text="How many guesses the game took, for games that keep them (Word, Geo, Between)."
    )

    @staticmethod
    def _completed(status: DailyStatus) -> GameResult | None:
        result = status.result
        return result if result and result.status == GameResult.Status.COMPLETED else None

    def get_solved(self, status: DailyStatus) -> bool | None:
        result = self._completed(status)
        return result.solved if result else None

    def get_given_up(self, status: DailyStatus) -> bool | None:
        result = self._completed(status)
        return result.given_up if result else None

    def get_score(self, status: DailyStatus) -> int | None:
        result = self._completed(status)
        return result.score if result else None

    def get_duration_ms(self, status: DailyStatus) -> int | None:
        result = self._completed(status)
        return result.duration_ms if result else None

    def get_guesses(self, status: DailyStatus) -> int | None:
        result = self._completed(status)
        if result is None or not isinstance(result.details.get("guesses"), list):
            return None
        return len(result.details["guesses"])
