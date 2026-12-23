"""Django admin registration for the Grupuri game app."""

from django import forms
from django.contrib import admin, messages

from . import rules
from .models import Group, GroupsPuzzle
from .selectors import has_players


class GroupFormSet(forms.BaseInlineFormSet):
    """The 4 groups of a board: levels 1 to 4 once each, and 16 different words."""

    def clean(self):
        super().clean()
        kept = [
            form.cleaned_data
            for form in self.forms
            if form.cleaned_data and not form.cleaned_data.get("DELETE")
        ]
        levels = sorted(data["level"] for data in kept if data.get("level"))
        if levels != list(rules.LEVELS):
            raise forms.ValidationError(f"Use each level from 1 to {rules.GROUPS} exactly once.")
        words = [
            rules.normalize(data.get(field) or "")
            for data in kept
            for field in ("word_1", "word_2", "word_3", "word_4")
        ]
        repeated = sorted({word for word in words if word and words.count(word) > 1})
        if repeated:
            raise forms.ValidationError(
                "A word can be in only one group: " + ", ".join(repeated) + "."
            )


class LockedOncePlayedMixin:
    """Read-only once players have opened the board: their progress follows its groups."""

    def _locked(self, obj) -> bool:
        return obj is not None and obj.pk is not None and has_players(obj)

    def has_change_permission(self, request, obj=None):
        return not self._locked(obj) and super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return not self._locked(obj) and super().has_delete_permission(request, obj)


class GroupInline(LockedOncePlayedMixin, admin.TabularInline):
    model = Group
    formset = GroupFormSet
    extra = 0
    min_num = max_num = rules.GROUPS
    validate_min = validate_max = True
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return not self._locked(obj) and super().has_add_permission(request, obj)


@admin.register(GroupsPuzzle)
class GroupsPuzzleAdmin(LockedOncePlayedMixin, admin.ModelAdmin):
    list_display = ["daily_puzzle"]
    list_select_related = ["daily_puzzle"]
    ordering = ["-daily_puzzle__date"]
    inlines = [GroupInline]

    def change_view(self, request, object_id, form_url="", extra_context=None):
        puzzle = self.get_object(request, object_id)
        if request.method == "GET" and self._locked(puzzle):
            self.message_user(
                request,
                "Players have already started this board, so its groups can't be changed.",
                level=messages.WARNING,
            )
        return super().change_view(request, object_id, form_url, extra_context)
