"""API routes for the Math game app."""

from django.urls import path

from . import views

urlpatterns = [
    path("practice/", views.practice, name="math-practice"),
    path("practice/new/", views.practice_new, name="math-practice-new"),
    path("practice/progress/", views.practice_progress, name="math-practice-progress"),
    path("practice/submit/", views.practice_submit, name="math-practice-submit"),
    path("practice/hint/", views.practice_hint, name="math-practice-hint"),
    path("practice/give-up/", views.practice_give_up, name="math-practice-give-up"),
    path("<game_day:day>/", views.game, name="math-game"),
    path("<game_day:day>/progress/", views.progress, name="math-progress"),
    path("<game_day:day>/submit/", views.submit, name="math-submit"),
    path("<game_day:day>/hint/", views.hint, name="math-hint"),
    path("<game_day:day>/give-up/", views.give_up, name="math-give-up"),
]
