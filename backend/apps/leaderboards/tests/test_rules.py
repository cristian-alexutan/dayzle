import uuid
from datetime import UTC, datetime, timedelta

from apps.games.trivia import rules as trivia_rules
from apps.leaderboards.rules import SCORE_SCALES, Row, rank, shown_score
from apps.puzzles.models import Game

START = datetime(2026, 12, 6, 12, tzinfo=UTC)


def row(name, *, score=0, duration_ms=60_000, finished=0, given_up=False):
    return Row(
        player_id=uuid.uuid4(),
        name=name,
        solved=not given_up,
        score=score,
        duration_ms=duration_ms,
        completed_at=START + timedelta(minutes=finished),
        given_up=given_up,
    )


def names_and_ranks(rows):
    return [(r.name, r.rank) for r in rows]


def test_higher_score_first_then_less_time():
    rows = [
        row("low", score=3000),
        row("high slow", score=4500, duration_ms=120_000),
        row("high fast", score=4500, duration_ms=40_000),
    ]

    assert names_and_ranks(rank(Game.TRIVIA, rows)) == [
        ("high fast", 1),
        ("high slow", 2),
        ("low", 3),
    ]


def test_tied_players_share_a_rank_and_the_earlier_finish_is_listed_first():
    rows = [
        row("third", score=10),
        row("tied later", score=50, finished=5),
        row("tied first", score=50, finished=1),
    ]

    assert names_and_ranks(rank(Game.TRIVIA, rows)) == [
        ("tied first", 1),
        ("tied later", 1),
        ("third", 3),
    ]


def test_empty_board():
    assert rank(Game.GEO, []) == []


def test_trivia_half_points_are_shown_as_points():
    assert shown_score(Game.TRIVIA, 7) == 3.5
    assert shown_score(Game.TRIVIA, 10) == 5
    assert shown_score(Game.GEO, 4321) == 4321


def test_the_trivia_scale_matches_the_trivia_game():
    assert SCORE_SCALES[Game.TRIVIA] == trivia_rules.SCORE_SCALE


def test_a_given_up_game_ranks_below_finished_games_with_the_same_score():
    rows = [
        row("gave up fast", score=3000, duration_ms=10_000, given_up=True),
        row("finished slow", score=3000, duration_ms=300_000),
        row("lower", score=2000),
    ]

    assert names_and_ranks(rank(Game.GEO, rows)) == [
        ("finished slow", 1),
        ("gave up fast", 2),
        ("lower", 3),
    ]


def test_a_given_up_game_keeps_its_score_above_lower_finished_games():
    rows = [row("finished", score=2), row("gave up", score=6, given_up=True)]

    assert names_and_ranks(rank(Game.TRIVIA, rows)) == [("gave up", 1), ("finished", 2)]


def test_given_up_logic_games_come_last_even_against_a_score_of_zero():
    rows = [
        row("gave up", score=0, duration_ms=None, given_up=True),
        row("slow solve", score=0, duration_ms=900_000),
        row("good solve", score=700, duration_ms=60_000),
    ]

    assert names_and_ranks(rank(Game.LOGIC, rows)) == [
        ("good solve", 1),
        ("slow solve", 2),
        ("gave up", 3),
    ]


def test_no_time_counts_as_the_slowest():
    rows = [row("no time", score=5, duration_ms=None), row("timed", score=5)]

    assert [r.name for r in rank(Game.MATH, rows)] == ["timed", "no time"]
