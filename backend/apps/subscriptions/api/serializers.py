"""API serializers for the subscriptions app."""

from rest_framework import serializers


class SubscriptionStatusSerializer(serializers.Serializer):
    """The signed-in user's subscription and what it unlocks."""

    is_subscriber = serializers.BooleanField(read_only=True)
    tier = serializers.CharField(read_only=True)
    has_archive_access = serializers.BooleanField(read_only=True)
