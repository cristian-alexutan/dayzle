import uuid
from datetime import date, timedelta

import pytest

from apps.games.groups import rules as groups_rules
from apps.puzzles.models import DailyPuzzle, Game
from apps.results import services
from apps.results.tests.factories import GameResultFactory
from apps.stats import selectors

pytestmark = pytest.mark.django_db

_days = iter(range(1, 10_000))


@pytest.fixture
def finish(clock):
    """Finish a new ``game`` puzzle as ``player_id``: solved, failed or given up."""

    def play(
        player_id,
        game: str,
        *,
        solved=False,
        score=0,
        details=None,
        give_up=False,
        active_ms=0,
        is_archive=False,
        record_duration=True,
    ):
        # Each game on its own puzzle day; the clock stays at TODAY, which is fine for stats.
        day = date(2026, 1, 1) + timedelta(days=next(_days))
        puzzle = DailyPuzzle.objects.create(game=game, date=day)
        started = GameResultFactory(
            daily_puzzle=puzzle,
            guest_id=player_id,
            active_ms=active_ms,
            is_archive=is_archive,
            details=details or {},
        )
        if give_up:
            return services.give_up(started, score=score, record_duration=record_duration)
        return services.complete(started, solved=solved, score=score)

    return play


def guesses(count: int) -> dict:
    return {"guesses": [{"word": "carte"}] * count}


def test_word_counts_wins_and_attempts_of_won_games_only(user, finish):
    finish(user.player_id, Game.WORD, solved=True, details=guesses(3))
    finish(user.player_id, Game.WORD, solved=True, details=guesses(4))
    finish(user.player_id, Game.WORD, solved=False, details=guesses(6))
    # Given up after 2 guesses: a loss, and its guesses don't count as attempts.
    finish(user.player_id, Game.WORD, give_up=True, details=guesses(2))

    word = selectors.get_user_game_stats(user).word

    assert word == selectors.WordStats(played=4, win_rate=50, avg_attempts=3.5)


def test_logic_given_up_counts_as_played_without_a_solve_time(user, finish):
    finish(user.player_id, Game.LOGIC, solved=True, active_ms=90_000)
    finish(user.player_id, Game.LOGIC, solved=True, active_ms=60_000)
    finish(user.player_id, Game.LOGIC, give_up=True, active_ms=5_000, record_duration=False)

    logic = selectors.get_user_game_stats(user).logic

    assert logic == selectors.LogicStats(played=3, avg_solve_ms=75_000, best_solve_ms=60_000)


def test_logic_keeps_a_best_solve_time_of_0(user, finish):
    # A best of 0 is a best, not "none yet": a slower solve after it doesn't replace it.
    finish(user.player_id, Game.LOGIC, solved=True, active_ms=0)
    finish(user.player_id, Game.LOGIC, solved=True, active_ms=40_000)

    assert selectors.get_user_game_stats(user).logic.best_solve_ms == 0


def test_math_averages_scores_and_counts_exact_solves(user, finish):
    finish(user.player_id, Game.MATH, solved=True, score=1000)
    finish(user.player_id, Game.MATH, solved=False, score=800)
    finish(user.player_id, Game.MATH, give_up=True, score=0)

    math = selectors.get_user_game_stats(user).math

    assert math == selectors.MathStats(played=3, avg_score=600.0, exact_solves=1)


def test_trivia_scores_are_out_of_5_and_given_up_answers_keep_their_points(user, finish):
    finish(user.player_id, Game.TRIVIA, solved=True, score=10)
    finish(user.player_id, Game.TRIVIA, solved=False, score=7)
    # Given up after 2 right answers, one of them hinted: 1.5 points.
    finish(user.player_id, Game.TRIVIA, give_up=True, score=3)

    trivia = selectors.get_user_game_stats(user).trivia

    assert trivia == selectors.TriviaStats(played=3, avg_score=3.3, perfect_quizzes=1)


def test_groups_counts_wins_and_games_without_a_mistake(user, finish):
    finish(user.player_id, Game.GROUPS, solved=True, score=100)
    finish(user.player_id, Game.GROUPS, solved=True, score=90)
    finish(user.player_id, Game.GROUPS, solved=False, score=30)
    finish(user.player_id, Game.GROUPS, give_up=True, score=25)

    groups = selectors.get_user_game_stats(user).groups

    assert groups == selectors.GroupsStats(played=4, win_rate=50, perfect_games=1)


def test_the_groups_best_score_matches_the_groups_game():
    assert selectors.GROUPS_MAX_SCORE == groups_rules.MAX_SCORE


def test_geo_averages_totals_and_keeps_the_best(user, finish):
    finish(user.player_id, Game.GEO, solved=True, score=4200)
    finish(user.player_id, Game.GEO, solved=False, score=1800)
    finish(user.player_id, Game.GEO, give_up=True, score=900)

    geo = selectors.get_user_game_stats(user).geo

    assert geo == selectors.GeoStats(played=3, avg_score=2300.0, best_score=4200)


def test_archive_games_count(user, finish):
    finish(user.player_id, Game.MATH, solved=True, score=1000, is_archive=True)

    assert selectors.get_user_game_stats(user).math.played == 1


def test_another_players_games_do_not_count(user, finish):
    finish(uuid.uuid4(), Game.WORD, solved=True, details=guesses(3))

    assert selectors.get_user_game_stats(user).word == selectors.WordStats()


def test_unfinished_games_do_not_count(user):
    puzzle = DailyPuzzle.objects.create(game=Game.WORD, date=date(2026, 1, 1))
    GameResultFactory(daily_puzzle=puzzle, guest_id=user.player_id, details=guesses(2))

    assert selectors.get_user_game_stats(user).word == selectors.WordStats()


def test_a_user_who_never_played_gets_empty_stats(user):
    stats = selectors.get_user_game_stats(user)

    assert stats.word == selectors.WordStats()
    assert stats.geo == selectors.GeoStats()


def test_api_needs_a_signed_in_player(api_client):
    response = api_client.get("/api/v1/stats/games/")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "authentication_required"


def test_api_returns_every_game(api_client, user, finish):
    finish(user.player_id, Game.WORD, solved=True, details=guesses(3))
    finish(user.player_id, Game.TRIVIA, solved=False, score=7)
    api_client.force_login(user)

    response = api_client.get("/api/v1/stats/games/")

    assert response.status_code == 200
    assert response.json() == {
        "word": {"played": 1, "win_rate": 100, "avg_attempts": 3.0},
        "logic": {"played": 0, "avg_solve_ms": None, "best_solve_ms": None},
        "math": {"played": 0, "avg_score": None, "exact_solves": 0},
        "trivia": {"played": 1, "avg_score": 3.5, "perfect_quizzes": 0},
        "geo": {"played": 0, "avg_score": None, "best_score": None},
        "groups": {"played": 0, "win_rate": None, "perfect_games": 0},
    }
