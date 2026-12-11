"""API routes for the social app."""

from django.urls import path

from . import views

urlpatterns = [
    path("friends/", views.friends_list, name="friends-list"),
    path("requests/", views.friend_requests, name="friend-requests"),
    path("requests/<int:request_id>/accept/", views.accept_request, name="accept-friend-request"),
    path(
        "requests/<int:request_id>/decline/", views.decline_request, name="decline-friend-request"
    ),
    path("users/search/", views.search_users, name="search-users"),
]
