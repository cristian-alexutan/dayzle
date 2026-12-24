import pytest

from apps.games.between import rules, services

# In Romanian alphabetical order. The secret in most tests is "floare" (place 6); with 5 words
# on each side the game goes from "casă" (place 1) to "sare" (place 11).
WORDS = [
    "ac*",
    "casă*",
    "case",
    "drum*",
    "fag*",
    "flaut*",
    "floare*",
    "floarea",
    "flori",
    "fluture*",
    "fulg*",
    "sare*",
    "soare*",
    "șarpe*",
    "zid*",
]


@pytest.fixture
def dictionary(monkeypatch, db):
    """A tiny dictionary with 5 words on each side of a secret."""
    monkeypatch.setattr(rules, "RANGE_SIDE", 5)
    return services.import_dictionary(WORDS, ["floare", "fluture"])
