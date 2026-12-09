"""API routes for the leaderboards app."""

from django.urls import path

from . import views

urlpatterns = [
    path("<str:game>/<game_day:day>/", views.global_leaderboard, name="leaderboards-global"),
]
