"""API serializers for the subscriptions app."""

from rest_framework import serializers


class SubscriptionStatusSerializer(serializers.Serializer):
    """The signed-in user's subscription and what it unlocks."""

    is_subscriber = serializers.BooleanField(read_only=True)
    tier = serializers.CharField(read_only=True)
    has_archive_access = serializers.BooleanField(read_only=True)


class ArchiveEntrySerializer(serializers.Serializer):
    """A past puzzle and the player's own status on it."""

    game = serializers.CharField(read_only=True)
    date = serializers.DateField(read_only=True)
    status = serializers.ChoiceField(
        choices=["not_played", "in_progress", "completed"], read_only=True
    )
