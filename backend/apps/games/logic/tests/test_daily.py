import uuid
from datetime import timedelta

import pytest

from apps.common.time import today_in_romania
from apps.games.logic import rules, services
from apps.games.logic.models import LogicPuzzle
from apps.puzzles.exceptions import ArchiveUnavailableError, NoPuzzleError
from apps.puzzles.models import DailyPuzzle, Game
from apps.puzzles.tests.factories import DailyPuzzleFactory

from .factories import LogicPuzzleFactory

pytestmark = pytest.mark.django_db


def open_today(guest_id=None):
    return services.open_game(guest_id or uuid.uuid4(), today_in_romania())


def test_opening_a_day_with_no_puzzle_generates_one():
    game = open_today()

    today = today_in_romania()
    assert DailyPuzzle.objects.filter(game=Game.LOGIC, date=today).exists()
    puzzle = game.puzzle
    assert puzzle.size == rules.size_for(today)
    puzzle.full_clean()  # the same checks as an admin's grid: rules and exactly one solution


def test_every_player_gets_the_same_grid():
    first = open_today(uuid.uuid4()).puzzle
    second = open_today(uuid.uuid4()).puzzle

    assert first.pk == second.pk
    assert LogicPuzzle.objects.count() == 1


def test_a_day_with_a_calendar_entry_but_no_grid_gets_one():
    DailyPuzzleFactory(game=Game.LOGIC)

    assert open_today().puzzle.size == rules.size_for(today_in_romania())


def test_a_grid_added_by_an_admin_is_kept():
    puzzle = LogicPuzzleFactory()  # the demo level

    assert open_today().puzzle == puzzle
    assert open_today().puzzle.regions == rules.DEMO_REGIONS


def test_the_demo_level_is_used_if_the_generator_fails(monkeypatch):
    def fail(size, rng=None):
        raise rules.GenerationFailedError("no luck")

    monkeypatch.setattr(rules, "generate", fail)

    assert open_today().puzzle.regions == rules.DEMO_REGIONS


def test_a_grid_made_by_another_request_at_the_same_time_is_used(monkeypatch):
    daily_puzzle = DailyPuzzleFactory(game=Game.LOGIC)
    theirs = LogicPuzzleFactory(daily_puzzle=daily_puzzle)
    calls = []
    real = services.get_logic_puzzle

    def not_there_yet_on_the_first_look(day):
        calls.append(day)
        return None if len(calls) == 1 else real(day)

    monkeypatch.setattr(services, "get_logic_puzzle", not_there_yet_on_the_first_look)

    assert services.ensure_daily_puzzle(daily_puzzle) == theirs


def test_future_and_past_days_are_not_generated():
    today = today_in_romania()

    with pytest.raises(NoPuzzleError):
        services.open_game(uuid.uuid4(), today + timedelta(days=1))
    with pytest.raises(ArchiveUnavailableError):
        services.open_game(uuid.uuid4(), today - timedelta(days=1))
    assert not LogicPuzzle.objects.exists()


def test_seed_generates_the_grid_of_a_future_day():
    tomorrow = DailyPuzzleFactory(game=Game.LOGIC, date=today_in_romania() + timedelta(days=1))

    services.seed_puzzle(tomorrow)

    puzzle = LogicPuzzle.objects.get(daily_puzzle=tomorrow)
    assert puzzle.size == rules.size_for(tomorrow.date)
    puzzle.full_clean()
