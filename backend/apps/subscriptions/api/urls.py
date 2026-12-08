"""API routes for the subscriptions app."""

from django.urls import path

from . import views

urlpatterns = [
    path("status/", views.status, name="subscriptions-status"),
    path("activate/", views.activate, name="subscriptions-activate"),
    path("archive/", views.archive_list, name="subscriptions-archive-list"),
    path("archive/<str:game>/<game_day:day>/", views.archive_puzzle, name="subscriptions-archive"),
    path("cancel/", views.cancel, name="subscriptions-cancel"),
]
