"""Domain errors raised by the Between game app."""

from apps.common.exceptions import DomainError


class InvalidGuessError(DomainError):
    status_code = 400
    code = "invalid"
    default_message = "A guess must be one word, with letters of the Romanian alphabet."


class NotAWordError(DomainError):
    status_code = 400
    code = "not_a_word"
    default_message = "This word is not in the dictionary."


class OutOfRangeError(DomainError):
    status_code = 400
    code = "out_of_range"
    default_message = "This word is not between the two closest words."


class NothingToHintError(DomainError):
    status_code = 409
    code = "nothing_to_hint"
    default_message = "Every letter of the word is already known."
