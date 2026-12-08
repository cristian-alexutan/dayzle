"""API serializers for the stats app."""

from rest_framework import serializers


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


class StreaksSerializer(serializers.Serializer):
    """The signed-in user's streaks. ``platform``: days in a row with any daily game finished."""

    platform = StreakSerializer()
    games = GameStreaksSerializer()
