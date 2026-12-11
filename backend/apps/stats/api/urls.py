"""API routes for the stats app."""

from django.urls import path

from . import views

urlpatterns = [
    path("badges/", views.badges, name="stats-badges"),
    path(
        "badges/earned/<str:game>/<game_day:day>/",
        views.badges_earned_in_game,
        name="stats-badges-earned",
    ),
    path("streaks/", views.streaks, name="stats-streaks"),
    path("games/", views.game_stats, name="stats-games"),
]
