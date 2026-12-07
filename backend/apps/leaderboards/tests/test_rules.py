import uuid
from datetime import UTC, datetime, timedelta

from apps.games.trivia import rules as trivia_rules
from apps.leaderboards.rules import SCORE_SCALES, Row, rank, shown_score
from apps.puzzles.models import Game

START = datetime(2026, 12, 6, 12, tzinfo=UTC)


def row(name, *, score=0, duration_ms=60_000, finished=0):
    return Row(
        player_id=uuid.uuid4(),
        name=name,
        solved=True,
        score=score,
        duration_ms=duration_ms,
        completed_at=START + timedelta(minutes=finished),
    )


def names_and_ranks(rows):
    return [(r.name, r.rank) for r in rows]


def test_higher_score_first_then_less_time():
    rows = [
        row("low", score=3000),
        row("high slow", score=4500, duration_ms=120_000),
        row("high fast", score=4500, duration_ms=40_000),
    ]

    assert names_and_ranks(rank(rows)) == [("high fast", 1), ("high slow", 2), ("low", 3)]


def test_tied_players_share_a_rank_and_the_earlier_finish_is_listed_first():
    rows = [
        row("third", score=10),
        row("tied later", score=50, finished=5),
        row("tied first", score=50, finished=1),
    ]

    assert names_and_ranks(rank(rows)) == [("tied first", 1), ("tied later", 1), ("third", 3)]


def test_empty_board():
    assert rank([]) == []


def test_trivia_half_points_are_shown_as_points():
    assert shown_score(Game.TRIVIA, 7) == 3.5
    assert shown_score(Game.TRIVIA, 10) == 5
    assert shown_score(Game.GEO, 4321) == 4321


def test_the_trivia_scale_matches_the_trivia_game():
    assert SCORE_SCALES[Game.TRIVIA] == trivia_rules.SCORE_SCALE
