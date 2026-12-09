"""API routes for the Logic game app."""

from django.urls import path

from . import views

urlpatterns = [
    path("practice/", views.practice, name="logic-practice"),
    path("practice/new/", views.practice_new, name="logic-practice-new"),
    path("practice/cell/", views.practice_cell, name="logic-practice-cell"),
    path("practice/clear/", views.practice_clear, name="logic-practice-clear"),
    path("practice/hint/", views.practice_hint, name="logic-practice-hint"),
    path("practice/give-up/", views.practice_give_up, name="logic-practice-give-up"),
    path("<game_day:day>/", views.game, name="logic-game"),
    path("<game_day:day>/cell/", views.cell, name="logic-cell"),
    path("<game_day:day>/clear/", views.clear, name="logic-clear"),
    path("<game_day:day>/hint/", views.hint, name="logic-hint"),
    path("<game_day:day>/give-up/", views.give_up, name="logic-give-up"),
]
