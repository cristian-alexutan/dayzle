import uuid
from datetime import UTC, datetime, timedelta

from apps.leaderboards.rules import Row, rank
from apps.puzzles.models import Game

START = datetime(2026, 12, 6, 12, tzinfo=UTC)


def row(name, *, solved=True, score=0, attempts=0, duration_ms=60_000, finished=0):
    return Row(
        player_id=uuid.uuid4(),
        name=name,
        solved=solved,
        score=score,
        attempts=attempts,
        duration_ms=duration_ms,
        completed_at=START + timedelta(minutes=finished),
    )


def names_and_ranks(rows):
    return [(r.name, r.rank) for r in rows]


def test_word_ranks_solved_games_by_fewer_guesses_then_time():
    rows = [
        row("six", attempts=6),
        row("lost", solved=False, attempts=6, duration_ms=1_000),
        row("two slow", attempts=2, duration_ms=90_000),
        row("two fast", attempts=2, duration_ms=30_000),
    ]

    assert names_and_ranks(rank(Game.WORD, rows)) == [
        ("two fast", 1),
        ("two slow", 2),
        ("six", 3),
        ("lost", 4),
    ]


def test_logic_ranks_by_time_only():
    rows = [
        row("slow", score=900, duration_ms=200_000),
        row("fast", score=100, duration_ms=50_000),
    ]

    assert names_and_ranks(rank(Game.LOGIC, rows)) == [("fast", 1), ("slow", 2)]


def test_score_games_rank_by_higher_score_then_time():
    rows = [
        row("low", score=3000),
        row("high slow", score=4500, duration_ms=120_000),
        row("high fast", score=4500, duration_ms=40_000),
    ]

    for game in (Game.MATH, Game.TRIVIA, Game.GEO):
        assert names_and_ranks(rank(game, rows)) == [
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
