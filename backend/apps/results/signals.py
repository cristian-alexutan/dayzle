"""Signals sent by the results app, so other apps can react without results knowing them."""

from django.dispatch import Signal

# Sent once a game is finished and saved, with the finished ``GameResult`` as ``result``.
# Receivers (badges, later streaks and stats) run after the database commit, and an error in one
# is logged and never undoes or blocks the player's result.
game_completed = Signal()
