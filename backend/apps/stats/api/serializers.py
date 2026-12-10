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
