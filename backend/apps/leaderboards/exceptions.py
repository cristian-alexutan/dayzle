"""Domain errors raised by the leaderboards app."""

from apps.common.exceptions import DomainError


class UnknownGameError(DomainError):
    status_code = 404
    code = "unknown_game"
    default_message = "There is no game with this key."
