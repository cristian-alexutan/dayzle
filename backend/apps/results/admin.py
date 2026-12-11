"""Django admin registration for the results app."""

from django.contrib import admin

from .models import PracticeGame


@admin.register(PracticeGame)
class PracticeGameAdmin(admin.ModelAdmin):
    """Practice rounds, to look into one or clear old ones. Players make them; admins only read or
    delete."""

    list_display = ["created_at", "game", "player_id", "status", "solved", "score"]
    list_filter = ["game", "status"]
    search_fields = ["player_id"]
    date_hierarchy = "created_at"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
