"""API routes for the GeoGuesser game app."""

from django.urls import path

from . import views

urlpatterns = [
    path("regions/", views.regions, name="geo-regions"),
    path("<game_day:day>/", views.game, name="geo-game"),
    path("<game_day:day>/guess/", views.guess, name="geo-guess"),
    path("<game_day:day>/hint/", views.hint, name="geo-hint"),
    path("<game_day:day>/give-up/", views.give_up, name="geo-give-up"),
]
