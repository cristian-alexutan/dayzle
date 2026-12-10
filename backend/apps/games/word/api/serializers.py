"""API serializers for the Word game app."""

from rest_framework import serializers

from apps.results.models import GameResult

from .. import rules


class GuessInputSerializer(serializers.Serializer):
    guess = serializers.CharField(max_length=20, trim_whitespace=True)


class GuessSerializer(serializers.Serializer):
    word = serializers.CharField()
    colors = serializers.ListField(
        child=serializers.ChoiceField(choices=[rules.CORRECT, rules.PRESENT, rules.ABSENT])
    )


class _BoardSerializer(serializers.Serializer):
    """A board, daily or practice. ``answer``, ``solved`` and ``score`` stay null until the
    game ends.

    ``hints`` are the letters revealed by hints, in the order they were taken; each costs
    ``hint_penalty`` points when the game is solved. ``given_up``: the player gave up (the game
    is completed, unsolved).
    """

    word_length = serializers.SerializerMethodField()
    max_attempts = serializers.SerializerMethodField()
    guesses = serializers.SerializerMethodField()
    hints = serializers.SerializerMethodField()
    hint_penalty = serializers.SerializerMethodField()
    answer = serializers.SerializerMethodField()
    solved = serializers.SerializerMethodField()
    score = serializers.SerializerMethodField()
    given_up = serializers.SerializerMethodField()

    def _played(self, game):
        raise NotImplementedError

    def _answer(self, game) -> str:
        raise NotImplementedError

    def _finished(self, game) -> bool:
        return self._played(game).status == GameResult.Status.COMPLETED

    def get_word_length(self, game) -> int:
        return rules.WORD_LENGTH

    def get_max_attempts(self, game) -> int:
        return rules.MAX_ATTEMPTS

    def get_guesses(self, game) -> list[dict]:
        return GuessSerializer(self._played(game).details.get("guesses", []), many=True).data

    def get_hints(self, game) -> list[str]:
        return list(self._played(game).details.get("hints", []))

    def get_hint_penalty(self, game) -> int:
        return rules.HINT_PENALTY

    def get_answer(self, game) -> str | None:
        return self._answer(game) if self._finished(game) else None

    def get_solved(self, game) -> bool | None:
        return self._played(game).solved if self._finished(game) else None

    def get_score(self, game) -> int | None:
        return self._played(game).score if self._finished(game) else None

    def get_given_up(self, game) -> bool:
        return self._played(game).given_up


class WordGameSerializer(_BoardSerializer):
    """The player's daily board."""

    date = serializers.DateField(source="word_puzzle.daily_puzzle.date")
    status = serializers.ChoiceField(choices=GameResult.Status.choices, source="result.status")
    duration_ms = serializers.SerializerMethodField()

    def _played(self, game):
        return game.result

    def _answer(self, game) -> str:
        return game.word_puzzle.answer.text

    def get_duration_ms(self, game) -> int | None:
        return game.result.duration_ms if self._finished(game) else None


class WordPracticeSerializer(_BoardSerializer):
    """The player's practice board, a random word apart from the daily one."""

    status = serializers.ChoiceField(choices=GameResult.Status.choices, read_only=True)

    def _played(self, game):
        return game

    def _answer(self, game) -> str:
        return game.content["answer"]
