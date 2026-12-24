"""Django admin registration for the Between game app."""

from django.contrib import admin, messages

from .models import BetweenPuzzle, DictionaryWord
from .selectors import other_days_with_answer


@admin.register(DictionaryWord)
class DictionaryWordAdmin(admin.ModelAdmin):
    """The dictionary comes from ``import_dictionary``; here admins only choose the secrets."""

    list_display = ["text", "is_lemma", "is_answer"]
    list_editable = ["is_answer"]
    list_filter = ["is_answer", "is_lemma"]
    search_fields = ["text__startswith"]
    readonly_fields = ["text", "rank", "is_lemma"]
    show_full_result_count = False

    def has_add_permission(self, request) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False


@admin.register(BetweenPuzzle)
class BetweenPuzzleAdmin(admin.ModelAdmin):
    list_display = ["daily_puzzle", "answer"]
    list_select_related = ["daily_puzzle", "answer"]
    autocomplete_fields = ["answer"]
    ordering = ["-daily_puzzle__date"]

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        days = other_days_with_answer(obj)
        if days:
            listed = ", ".join(day.isoformat() for day in days)
            self.message_user(
                request, f"“{obj.answer}” is also the secret of: {listed}", level=messages.WARNING
            )
