"""API routes for the GeoGuesser game app."""

from django.urls import path

from . import views

urlpatterns = [
    path("regions/", views.regions, name="geo-regions"),
    path("practice/", views.practice, name="geo-practice"),
    path("practice/new/", views.practice_new, name="geo-practice-new"),
    path("practice/guess/", views.practice_guess, name="geo-practice-guess"),
    path("practice/hint/", views.practice_hint, name="geo-practice-hint"),
    path("practice/give-up/", views.practice_give_up, name="geo-practice-give-up"),
    path("<game_day:day>/", views.game, name="geo-game"),
    path("<game_day:day>/guess/", views.guess, name="geo-guess"),
    path("<game_day:day>/hint/", views.hint, name="geo-hint"),
    path("<game_day:day>/give-up/", views.give_up, name="geo-give-up"),
]
