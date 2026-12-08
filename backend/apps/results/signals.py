"""Signals of the results app: other apps react to results without results importing them."""

from django.dispatch import Signal

# Sent when a result becomes completed (solved, failed or given up), inside the transaction that
# saves it. Arguments: ``result``, the completed ``GameResult``.
game_finished = Signal()
