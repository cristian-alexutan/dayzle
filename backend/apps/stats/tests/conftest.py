"""Fixtures for the stats tests: a signed-in player and a clock set to a chosen day."""

from datetime import date, datetime, time

import pytest
from django.utils import timezone

from apps.accounts.models import User
from apps.common.time import ROMANIA_TZ
from apps.puzzles.models import DailyPuzzle
from apps.results import services
from apps.results.tests.factories import GameResultFactory

TODAY = date(2026, 12, 8)


@pytest.fixture
def user(db) -> User:
    return User.objects.create_user(username="ana", email="ana@example.com")


@pytest.fixture
def clock(monkeypatch):
    """Call with a day (and optionally an hour) to make it "now" in Romania."""

    def set_now(day: date, hour: int = 12) -> None:
        moment = datetime.combine(day, time(hour), tzinfo=ROMANIA_TZ)
        monkeypatch.setattr(timezone, "now", lambda: moment)

    set_now(TODAY)
    return set_now


@pytest.fixture
def play(clock):
    """Play ``game``'s puzzle of ``day`` as ``player_id`` on that day: finished unless ``finish``
    is false, given up with ``give_up``."""

    def finish(player_id, game: str, day: date, *, finish=True, give_up=False, **result):
        clock(day)
        puzzle, _ = DailyPuzzle.objects.get_or_create(game=game, date=day)
        started = GameResultFactory(daily_puzzle=puzzle, guest_id=player_id, **result)
        if not finish:
            return started
        if give_up:
            return services.give_up(started, score=0)
        return services.complete(started, solved=True, score=1)

    return finish
