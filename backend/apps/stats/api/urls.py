"""API routes for the stats app."""

from django.urls import path

from . import views

urlpatterns = [
    path("streaks/", views.streaks, name="stats-streaks"),
    path("games/", views.game_stats, name="stats-games"),
]
