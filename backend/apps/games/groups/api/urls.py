"""API routes for the Grupuri game app."""

from django.urls import path

from . import views

urlpatterns = [
    path("<game_day:day>/", views.game, name="groups-game"),
    path("<game_day:day>/guess/", views.guess, name="groups-guess"),
    path("<game_day:day>/give-up/", views.give_up, name="groups-give-up"),
]
