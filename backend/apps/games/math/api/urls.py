"""API routes for the Math game app."""

from django.urls import path

from . import views

urlpatterns = [
    path("<game_day:day>/", views.game, name="math-game"),
    path("<game_day:day>/progress/", views.progress, name="math-progress"),
    path("<game_day:day>/submit/", views.submit, name="math-submit"),
    path("<game_day:day>/hint/", views.hint, name="math-hint"),
    path("<game_day:day>/give-up/", views.give_up, name="math-give-up"),
]
