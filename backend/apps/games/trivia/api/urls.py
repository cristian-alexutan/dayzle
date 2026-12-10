"""API routes for the Trivia game app."""

from django.urls import path

from . import views

urlpatterns = [
    path("practice/", views.practice, name="trivia-practice"),
    path("practice/new/", views.practice_new, name="trivia-practice-new"),
    path("practice/answer/", views.practice_answer, name="trivia-practice-answer"),
    path("practice/hint/", views.practice_hint, name="trivia-practice-hint"),
    path("practice/give-up/", views.practice_give_up, name="trivia-practice-give-up"),
    path("<game_day:day>/", views.game, name="trivia-game"),
    path("<game_day:day>/answer/", views.answer, name="trivia-answer"),
    path("<game_day:day>/hint/", views.hint, name="trivia-hint"),
    path("<game_day:day>/give-up/", views.give_up, name="trivia-give-up"),
]
