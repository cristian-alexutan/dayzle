"""API routes for the Between game app."""

from django.urls import path

from . import views

urlpatterns = [
    path("practice/", views.practice, name="between-practice"),
    path("practice/new/", views.practice_new, name="between-practice-new"),
    path("practice/guess/", views.practice_guess, name="between-practice-guess"),
    path("practice/hint/", views.practice_hint, name="between-practice-hint"),
    path("practice/give-up/", views.practice_give_up, name="between-practice-give-up"),
    path("<game_day:day>/", views.game, name="between-game"),
    path("<game_day:day>/guess/", views.guess, name="between-guess"),
    path("<game_day:day>/hint/", views.hint, name="between-hint"),
    path("<game_day:day>/give-up/", views.give_up, name="between-give-up"),
]
