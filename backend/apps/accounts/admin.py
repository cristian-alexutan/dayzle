"""Django admin registration for the accounts app."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = [*BaseUserAdmin.list_display, "is_subscriber"]
    list_filter = [*BaseUserAdmin.list_filter, "is_subscriber"]
    fieldsets = [*BaseUserAdmin.fieldsets, ("Subscription", {"fields": ["is_subscriber"]})]
