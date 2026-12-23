"""Domain errors raised by the Grupuri game app."""

from apps.common.exceptions import DomainError


class InvalidGuessError(DomainError):
    status_code = 400
    code = "invalid"
    default_message = "Pick 4 different words of the board that aren't in a group found already."


class AlreadyGuessedError(DomainError):
    status_code = 409
    code = "already_guessed"
    default_message = "You already tried these 4 words."
