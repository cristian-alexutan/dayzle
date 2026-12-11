"""Django admin registration for the social app."""

from django.contrib import admin

from .models import Friendship


@admin.register(Friendship)
class FriendshipAdmin(admin.ModelAdmin):
    list_display = ["id", "from_user", "to_user", "status", "created_at"]
    list_filter = ["status"]
    search_fields = [
        "from_user__username",
        "from_user__first_name",
        "from_user__last_name",
        "to_user__username",
        "to_user__first_name",
        "to_user__last_name",
    ]
