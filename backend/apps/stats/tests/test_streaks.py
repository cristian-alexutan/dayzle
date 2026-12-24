"""Tests for streaks: worked out from the player's finished daily games when read."""

import uuid
from datetime import date, timedelta

import pytest

from apps.puzzles.models import Game
from apps.stats import rules
from apps.stats.selectors import StreakValue, get_user_streaks

from .conftest import TODAY

DAY = timedelta(days=1)


def test_best_streak_is_the_longest_run_of_days():
    days = [
        date(2026, 1, 1),
        date(2026, 1, 2),
        date(2026, 1, 5),
        date(2026, 1, 6),
        date(2026, 1, 7),
    ]

    assert rules.best_streak(days) == 3
    assert rules.best_streak([]) == 0


def test_current_streak_runs_until_a_whole_day_is_missed():
    days = [TODAY - 2 * DAY, TODAY - DAY]

    assert rules.current_streak(days, TODAY) == 2
    assert rules.current_streak(days, TODAY + DAY) == 0


@pytest.mark.django_db
class TestUserStreaks:
    def test_consecutive_days_build_the_game_and_platform_streaks(self, user, play):
        for offset in (2, 1, 0):
            play(user.player_id, Game.WORD, TODAY - offset * DAY)

        streaks = get_user_streaks(user)

        assert streaks.platform == StreakValue(current=3, best=3)
        assert streaks.games[Game.WORD] == StreakValue(current=3, best=3)

    def test_each_game_has_its_own_streak(self, user, play):
        play(user.player_id, Game.WORD, TODAY - DAY)
        play(user.player_id, Game.LOGIC, TODAY - DAY)
        play(user.player_id, Game.WORD, TODAY)

        streaks = get_user_streaks(user)

        assert streaks.games[Game.WORD] == StreakValue(current=2, best=2)
        assert streaks.games[Game.LOGIC] == StreakValue(current=1, best=1)
        assert streaks.games[Game.MATH] == StreakValue(current=0, best=0)
        assert streaks.platform == StreakValue(current=2, best=2)

    def test_the_platform_streak_joins_days_of_different_games(self, user, play):
        play(user.player_id, Game.WORD, TODAY - DAY)
        play(user.player_id, Game.GEO, TODAY)

        streaks = get_user_streaks(user)

        assert streaks.platform == StreakValue(current=2, best=2)
        assert streaks.games[Game.WORD] == StreakValue(current=1, best=1)

    def test_several_games_on_one_day_count_once_for_the_platform(self, user, play):
        for game in (Game.WORD, Game.MATH, Game.TRIVIA):
            play(user.player_id, game, TODAY)

        assert get_user_streaks(user).platform == StreakValue(current=1, best=1)

    def test_today_not_played_yet_keeps_the_streak_up_to_yesterday(self, user, play, clock):
        play(user.player_id, Game.WORD, TODAY - 2 * DAY)
        play(user.player_id, Game.WORD, TODAY - DAY)
        clock(TODAY, hour=23)

        streaks = get_user_streaks(user)

        assert streaks.games[Game.WORD] == StreakValue(current=2, best=2)
        assert streaks.platform == StreakValue(current=2, best=2)

    def test_a_missed_day_resets_current_and_keeps_best(self, user, play, clock):
        for offset in (5, 4, 3):
            play(user.player_id, Game.WORD, TODAY - offset * DAY)
        clock(TODAY)

        assert get_user_streaks(user).games[Game.WORD] == StreakValue(current=0, best=3)

        play(user.player_id, Game.WORD, TODAY)

        assert get_user_streaks(user).games[Game.WORD] == StreakValue(current=1, best=3)

    def test_given_up_games_count_as_finished(self, user, play):
        play(user.player_id, Game.WORD, TODAY - DAY, give_up=True)
        play(user.player_id, Game.WORD, TODAY)

        assert get_user_streaks(user).games[Game.WORD] == StreakValue(current=2, best=2)

    def test_unfinished_games_do_not_count(self, user, play):
        play(user.player_id, Game.WORD, TODAY, finish=False)

        assert get_user_streaks(user).games[Game.WORD] == StreakValue()

    def test_archive_games_do_not_count(self, user, play):
        play(user.player_id, Game.WORD, TODAY, is_archive=True)

        assert get_user_streaks(user).platform == StreakValue()

    def test_another_players_games_do_not_count(self, user, play):
        play(uuid.uuid4(), Game.WORD, TODAY)

        assert get_user_streaks(user).platform == StreakValue()

    def test_a_result_linked_to_the_user_counts(self, user, play):
        play(uuid.uuid4(), Game.GEO, TODAY, user=user)

        streaks = get_user_streaks(user)

        assert streaks.games[Game.GEO] == StreakValue(current=1, best=1)
        assert streaks.platform == StreakValue(current=1, best=1)

    def test_a_user_who_never_played_has_zero_streaks(self, user):
        streaks = get_user_streaks(user)

        assert streaks.platform == StreakValue()
        assert set(streaks.games) == set(Game.values)
        assert all(value == StreakValue() for value in streaks.games.values())


URL = "/api/v1/stats/streaks/"


@pytest.mark.django_db
class TestStreaksApi:
    def test_guests_must_sign_in(self, api_client):
        response = api_client.get(URL)

        assert response.status_code == 401
        assert response.json()["error"]["code"] == "authentication_required"

    def test_signed_in_user_gets_the_platform_and_every_game_streak(self, api_client, user, play):
        play(user.player_id, Game.WORD, TODAY - DAY)
        play(user.player_id, Game.WORD, TODAY)
        play(user.player_id, Game.GEO, TODAY)
        api_client.force_login(user)

        response = api_client.get(URL)

        assert response.status_code == 200
        zero = {"current": 0, "best": 0}
        assert response.json() == {
            "platform": {"current": 2, "best": 2},
            "games": {
                "word": {"current": 2, "best": 2},
                "logic": zero,
                "math": zero,
                "trivia": zero,
                "geo": {"current": 1, "best": 1},
                "between": zero,
            },
        }
