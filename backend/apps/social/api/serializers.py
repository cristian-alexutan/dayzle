"""API serializers for the social app."""

from rest_framework import serializers

from apps.accounts.models import User

from .. import selectors
from ..models import Friendship


class SocialUserSerializer(serializers.ModelSerializer):
    """Public user representation exposed across friend lists, requests, and search results."""

    display_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "username", "display_name"]
        read_only_fields = fields

    def get_display_name(self, user: User) -> str:
        return selectors.get_display_name(user)


class FriendListResponseSerializer(serializers.Serializer):
    friends = SocialUserSerializer(many=True, read_only=True)


class FriendRequestSerializer(serializers.ModelSerializer):
    from_user = SocialUserSerializer(read_only=True)
    to_user = SocialUserSerializer(read_only=True)

    class Meta:
        model = Friendship
        fields = ["id", "from_user", "to_user", "status", "created_at"]
        read_only_fields = fields


class FriendRequestsResponseSerializer(serializers.Serializer):
    received = FriendRequestSerializer(many=True, read_only=True)
    sent = FriendRequestSerializer(many=True, read_only=True)


class SendFriendRequestSerializer(serializers.Serializer):
    to_user_id = serializers.IntegerField(min_value=1)


class UserSearchQuerySerializer(serializers.Serializer):
    q = serializers.CharField(required=False, default="", allow_blank=True, trim_whitespace=True)


class UserSearchResultSerializer(serializers.Serializer):
    id = serializers.IntegerField(source="user.id", read_only=True)
    username = serializers.CharField(source="user.username", read_only=True)
    display_name = serializers.SerializerMethodField()
    relationship = serializers.ChoiceField(
        choices=[status.value for status in selectors.RelationshipStatus],
        read_only=True,
    )
    friendship_id = serializers.IntegerField(allow_null=True, read_only=True)

    def get_display_name(self, result: selectors.UserSearchResult) -> str:
        return selectors.get_display_name(result.user)


class UserSearchResponseSerializer(serializers.Serializer):
    results = UserSearchResultSerializer(many=True, read_only=True)
