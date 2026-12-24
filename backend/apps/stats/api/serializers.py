"""API serializers for the stats app."""

from rest_framework import serializers


class BadgeStatusSerializer(serializers.Serializer):
    key = serializers.CharField(read_only=True)
    name = serializers.CharField(read_only=True)
    rule = serializers.CharField(read_only=True)
    # Thresholds of a badge with levels (for example 7, 30, 100); empty for a one-level badge.
    levels = serializers.ListField(child=serializers.IntegerField(), read_only=True)
    earned = serializers.BooleanField(read_only=True)
    level = serializers.IntegerField(read_only=True)
    awarded_at = serializers.DateTimeField(read_only=True, allow_null=True)


class EarnedBadgeSerializer(serializers.Serializer):
    key = serializers.CharField(source="badge.key", read_only=True)
    name = serializers.CharField(source="badge.name", read_only=True)
    level = serializers.IntegerField(read_only=True)
    levels = serializers.ListField(
        source="badge.levels", child=serializers.IntegerField(), read_only=True
    )


class StreakSerializer(serializers.Serializer):
    current = serializers.IntegerField(
        help_text="Days in a row up to today, or up to yesterday if not played yet today."
    )
    best = serializers.IntegerField(help_text="The longest streak so far.")


class GameStreaksSerializer(serializers.Serializer):
    """One streak per game: days in a row that game was finished on its own puzzle day."""

    word = StreakSerializer()
    logic = StreakSerializer()
    math = StreakSerializer()
    trivia = StreakSerializer()
    geo = StreakSerializer()
    groups = StreakSerializer()


class StreaksSerializer(serializers.Serializer):
    """The signed-in user's streaks. ``platform``: days in a row with any daily game finished."""

    platform = StreakSerializer()
    games = GameStreaksSerializer()


class WordStatsSerializer(serializers.Serializer):
    played = serializers.IntegerField(help_text="Games finished, given-up ones included.")
    win_rate = serializers.IntegerField(
        allow_null=True, help_text="Percent of games won, 0 to 100; given-up games are losses."
    )
    avg_attempts = serializers.FloatField(
        allow_null=True, help_text="Average guesses of the games won."
    )


class LogicStatsSerializer(serializers.Serializer):
    played = serializers.IntegerField(help_text="Games finished, given-up ones included.")
    avg_solve_ms = serializers.IntegerField(
        allow_null=True, help_text="Average solve time in ms; given-up games have none."
    )
    best_solve_ms = serializers.IntegerField(allow_null=True, help_text="Fastest solve in ms.")


class MathStatsSerializer(serializers.Serializer):
    played = serializers.IntegerField(help_text="Games finished, given-up ones included.")
    avg_score = serializers.FloatField(
        allow_null=True, help_text="Average score; a given-up game scores 0."
    )
    exact_solves = serializers.IntegerField(help_text="Games that reached the target exactly.")


class TriviaStatsSerializer(serializers.Serializer):
    played = serializers.IntegerField(help_text="Quizzes finished, given-up ones included.")
    avg_score = serializers.FloatField(allow_null=True, help_text="Average score out of 5.")
    perfect_quizzes = serializers.IntegerField(help_text="Quizzes with all 5 answers right.")


class GeoStatsSerializer(serializers.Serializer):
    played = serializers.IntegerField(help_text="Games finished, given-up ones included.")
    avg_score = serializers.FloatField(allow_null=True, help_text="Average total score.")
    best_score = serializers.IntegerField(allow_null=True, help_text="Best total score.")


class GroupsStatsSerializer(serializers.Serializer):
    played = serializers.IntegerField(help_text="Games finished, given-up ones included.")
    win_rate = serializers.IntegerField(
        allow_null=True, help_text="Percent of games with all 4 groups found, 0 to 100."
    )
    perfect_games = serializers.IntegerField(help_text="Games with every group and no mistake.")


class GameStatsSerializer(serializers.Serializer):
    """The signed-in user's stats per game, over daily and archive games.

    Averages and bests are null until there is something to average.
    """

    word = WordStatsSerializer()
    logic = LogicStatsSerializer()
    math = MathStatsSerializer()
    trivia = TriviaStatsSerializer()
    geo = GeoStatsSerializer()
    groups = GroupsStatsSerializer()
