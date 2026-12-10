"""API routes for the Word game app."""

from django.urls import path

from . import views

urlpatterns = [
    path("practice/", views.practice, name="word-practice"),
    path("practice/new/", views.practice_new, name="word-practice-new"),
    path("practice/guess/", views.practice_guess, name="word-practice-guess"),
    path("practice/hint/", views.practice_hint, name="word-practice-hint"),
    path("practice/give-up/", views.practice_give_up, name="word-practice-give-up"),
    path("<game_day:day>/", views.game, name="word-game"),
    path("<game_day:day>/guess/", views.guess, name="word-guess"),
    path("<game_day:day>/hint/", views.hint, name="word-hint"),
    path("<game_day:day>/give-up/", views.give_up, name="word-give-up"),
]
