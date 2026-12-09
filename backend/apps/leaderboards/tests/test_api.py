import uuid
from datetime import timedelta

import pytest
from django.utils import timezone

from apps.accounts.models import User
from apps.common.time import today_in_romania
from apps.puzzles.models import Game
from apps.puzzles.tests.factories import DailyPuzzleFactory
from apps.results.models import GameResult
from apps.results.tests.factories import GameResultFactory

pytestmark = pytest.mark.django_db

URL = "/api/v1/leaderboards/{game}/today/"


def player(username, first_name="", last_name=""):
    return User.objects.create_user(
        username=username,
        email=f"{username}@example.com",
        first_name=first_name,
        last_name=last_name,
    )


def finished(puzzle, guest_id, *, score=0, duration_ms=60_000, solved=True, **fields):
    return GameResultFactory(
        daily_puzzle=puzzle,
        guest_id=guest_id,
        status=GameResult.Status.COMPLETED,
        completed_at=timezone.now(),
        solved=solved,
        score=score,
        duration_ms=duration_ms,
        **fields,
    )


@pytest.fixture
def trivia():
    return DailyPuzzleFactory(game=Game.TRIVIA)


def test_ranks_signed_in_players_by_score(api_client, trivia):
    ana = player("ana", "Ana", "Pop")
    dan = player("dan", "Dan")
    # Trivia stores half points: 8 is 4 out of 5, 10 a perfect quiz.
    finished(trivia, ana.player_id, score=8)
    finished(trivia, dan.player_id, score=10)

    response = api_client.get(URL.format(game="trivia"))

    assert response.status_code == 200
    body = response.json()
    assert body["game"] == "trivia"
    assert body["date"] == today_in_romania().isoformat()
    assert body["total"] == 2
    assert [(row["rank"], row["name"], row["score"]) for row in body["entries"]] == [
        (1, "Dan", 5),
        (2, "Ana P.", 4),
    ]


def test_guests_are_not_ranked_but_can_view_the_board(api_client, trivia):
    finished(trivia, uuid.uuid4(), score=5)

    response = api_client.get(URL.format(game="trivia"))

    assert response.status_code == 200
    assert response.json()["entries"] == []
    assert response.json()["me"] is None
    assert response.json()["signed_in"] is False


def test_unfinished_and_archive_results_never_count(api_client, trivia):
    ana, dan = player("ana"), player("dan")
    GameResultFactory(daily_puzzle=trivia, guest_id=ana.player_id)
    finished(trivia, dan.player_id, score=5, is_archive=True)

    response = api_client.get(URL.format(game="trivia"))

    assert response.json()["total"] == 0


def test_only_todays_puzzle_counts(api_client):
    yesterday = DailyPuzzleFactory(game=Game.MATH, date=today_in_romania() - timedelta(days=1))
    finished(yesterday, player("ana").player_id, score=5)

    response = api_client.get(URL.format(game="math"))

    assert response.json()["entries"] == []


def test_word_ranks_by_score_so_hints_count(api_client):
    word = DailyPuzzleFactory(game=Game.WORD)
    ana, dan = player("ana", "Ana"), player("dan", "Dan")
    # Ana: 4 guesses, no hints. Dan: 3 guesses but 2 hints, so a lower score.
    finished(word, ana.player_id, score=3, details={"guesses": [{}] * 4})
    finished(word, dan.player_id, score=2, details={"guesses": [{}] * 3, "hints": ["a", "b"]})

    response = api_client.get(URL.format(game="word"))

    assert [(row["name"], row["score"]) for row in response.json()["entries"]] == [
        ("Ana", 3),
        ("Dan", 2),
    ]


def test_logic_ranks_a_slower_solve_without_hints_above_a_fast_one_with_hints(api_client):
    logic = DailyPuzzleFactory(game=Game.LOGIC)
    alone, hinted = player("alone", "Alone"), player("hinted", "Hinted")
    finished(logic, alone.player_id, score=600, duration_ms=90_000)
    finished(logic, hinted.player_id, score=0, duration_ms=40_000)

    response = api_client.get(URL.format(game="logic"))

    assert [row["name"] for row in response.json()["entries"]] == ["Alone", "Hinted"]


def test_given_up_games_stay_on_the_board_below_finished_ones(api_client, trivia):
    finished(trivia, player("ana", "Ana").player_id, score=6)
    finished(
        trivia,
        player("dan", "Dan").player_id,
        score=6,
        solved=False,
        given_up=True,
        duration_ms=1_000,
    )

    entries = api_client.get(URL.format(game="trivia")).json()["entries"]

    assert [(row["name"], row["given_up"]) for row in entries] == [("Ana", False), ("Dan", True)]


def test_a_given_up_logic_game_comes_last_with_no_time(api_client):
    logic = DailyPuzzleFactory(game=Game.LOGIC)
    finished(logic, player("slow", "Slow").player_id, score=0, duration_ms=900_000)
    finished(
        logic,
        player("quit", "Quit").player_id,
        score=0,
        solved=False,
        given_up=True,
        duration_ms=None,
    )

    entries = api_client.get(URL.format(game="logic")).json()["entries"]

    assert [(row["name"], row["duration_ms"]) for row in entries] == [
        ("Slow", 900_000),
        ("Quit", None),
    ]


def test_trivia_half_points_are_sent_as_the_quiz_shows_them(api_client, trivia):
    # 4 correct answers, one after a hint: stored as 7 half points, shown as 3.5.
    finished(trivia, player("ana", "Ana").player_id, score=7)

    response = api_client.get(URL.format(game="trivia"))

    assert response.json()["entries"][0]["score"] == 3.5


def test_the_viewers_own_row_is_returned_even_below_the_top(api_client, trivia):
    me = player("me", "Me")
    for index in range(3):
        finished(trivia, player(f"p{index}").player_id, score=10 + index)
    finished(trivia, me.player_id, score=1)
    api_client.force_login(me)

    response = api_client.get(URL.format(game="trivia"), {"limit": 2})

    body = response.json()
    assert len(body["entries"]) == 2
    assert not any(row["is_me"] for row in body["entries"])
    assert body["total"] == 4
    assert body["me"]["rank"] == 4
    assert body["me"]["is_me"] is True


def test_the_viewers_row_is_marked_in_the_top(api_client, trivia):
    me = player("me", "Me")
    finished(trivia, me.player_id, score=5)
    api_client.force_login(me)

    body = api_client.get(URL.format(game="trivia")).json()

    assert body["entries"][0]["is_me"] is True
    assert body["me"]["rank"] == 1
    assert body["signed_in"] is True


def test_player_ids_and_emails_are_never_sent(api_client, trivia):
    ana = player("ana")
    finished(trivia, ana.player_id, score=5)

    text = api_client.get(URL.format(game="trivia")).content.decode()

    assert str(ana.player_id) not in text
    assert ana.email not in text


def test_unknown_game_is_404(api_client):
    response = api_client.get(URL.format(game="chess"))

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "unknown_game"


def test_other_days_are_not_available(api_client):
    yesterday = (today_in_romania() - timedelta(days=1)).isoformat()

    response = api_client.get(f"/api/v1/leaderboards/trivia/{yesterday}/")

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "archive_unavailable"


@pytest.mark.parametrize("limit", [0, 101, "many"])
def test_limit_is_validated(api_client, limit):
    response = api_client.get(URL.format(game="trivia"), {"limit": limit})

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid"
