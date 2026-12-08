import uuid
from datetime import timedelta

import pytest

from apps.puzzles.models import Game
from apps.stats.models import PLATFORM, Streak
from apps.stats.selectors import StreakValue, get_user_streaks

from .conftest import TODAY

pytestmark = pytest.mark.django_db

DAY = timedelta(days=1)


def test_consecutive_days_build_the_game_and_platform_streaks(user, play, clock):
    for offset in (2, 1, 0):
        play(user.player_id, Game.WORD, TODAY - offset * DAY)

    streaks = get_user_streaks(user)

    assert streaks.platform == StreakValue(current=3, best=3)
    assert streaks.games[Game.WORD] == StreakValue(current=3, best=3)


def test_each_game_has_its_own_streak(user, play, clock):
    play(user.player_id, Game.WORD, TODAY - DAY)
    play(user.player_id, Game.LOGIC, TODAY - DAY)
    play(user.player_id, Game.WORD, TODAY)

    streaks = get_user_streaks(user)

    assert streaks.games[Game.WORD] == StreakValue(current=2, best=2)
    assert streaks.games[Game.LOGIC] == StreakValue(current=1, best=1)
    assert streaks.games[Game.MATH] == StreakValue(current=0, best=0)
    assert streaks.platform == StreakValue(current=2, best=2)


def test_several_games_on_one_day_count_once_for_the_platform(user, play, clock):
    for game in (Game.WORD, Game.MATH, Game.TRIVIA):
        play(user.player_id, game, TODAY)

    assert get_user_streaks(user).platform == StreakValue(current=1, best=1)


def test_today_not_played_yet_keeps_the_streak_up_to_yesterday(user, play, clock):
    play(user.player_id, Game.WORD, TODAY - 2 * DAY)
    play(user.player_id, Game.WORD, TODAY - DAY)
    clock(TODAY, hour=23)

    streaks = get_user_streaks(user)

    assert streaks.games[Game.WORD] == StreakValue(current=2, best=2)
    assert streaks.platform == StreakValue(current=2, best=2)


def test_a_missed_day_resets_current_and_keeps_best(user, play, clock):
    for offset in (5, 4, 3):
        play(user.player_id, Game.WORD, TODAY - offset * DAY)
    clock(TODAY)

    assert get_user_streaks(user).games[Game.WORD] == StreakValue(current=0, best=3)

    play(user.player_id, Game.WORD, TODAY)

    assert get_user_streaks(user).games[Game.WORD] == StreakValue(current=1, best=3)


def test_given_up_and_lost_games_count_as_finished(user, play, clock):
    play(user.player_id, Game.WORD, TODAY - DAY, give_up=True)
    play(user.player_id, Game.WORD, TODAY)

    assert get_user_streaks(user).games[Game.WORD] == StreakValue(current=2, best=2)


def test_a_game_finished_after_its_day_ended_does_not_count(user, play, clock):
    play(user.player_id, Game.WORD, TODAY - DAY, finished_on=TODAY)

    assert not Streak.objects.exists()


def test_archive_games_do_not_count(user, play, clock):
    play(user.player_id, Game.WORD, TODAY, is_archive=True)

    assert not Streak.objects.exists()


def test_guests_get_no_streaks(play, clock):
    play(uuid.uuid4(), Game.WORD, TODAY)

    assert not Streak.objects.exists()


def test_a_result_linked_to_the_user_counts(user, play, clock):
    play(uuid.uuid4(), Game.GEO, TODAY, user=user)

    streaks = get_user_streaks(user)
    assert streaks.games[Game.GEO] == StreakValue(current=1, best=1)
    assert Streak.objects.filter(user=user, game=PLATFORM).exists()


def test_a_user_who_never_played_has_zero_streaks(user):
    streaks = get_user_streaks(user)

    assert streaks.platform == StreakValue()
    assert set(streaks.games) == set(Game.values)
    assert all(value == StreakValue() for value in streaks.games.values())
