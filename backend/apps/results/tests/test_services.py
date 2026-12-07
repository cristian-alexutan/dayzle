import uuid
from datetime import timedelta

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.puzzles.tests.factories import DailyPuzzleFactory
from apps.results import services
from apps.results.exceptions import AlreadyPlayedError
from apps.results.models import GameResult, PracticeGame
from apps.results.selectors import get_current_practice, get_result

from .factories import GameResultFactory

pytestmark = pytest.mark.django_db


def test_start_creates_an_in_progress_result_and_resume_returns_it():
    guest_id, puzzle = uuid.uuid4(), DailyPuzzleFactory()

    first = services.start_or_resume(guest_id, puzzle)
    again = services.start_or_resume(guest_id, puzzle)

    assert first.pk == again.pk
    assert first.status == GameResult.Status.IN_PROGRESS
    assert first.is_archive is False
    assert get_result(guest_id, puzzle) == first


def test_each_guest_gets_their_own_result():
    puzzle = DailyPuzzleFactory()

    first = services.start_or_resume(uuid.uuid4(), puzzle)
    second = services.start_or_resume(uuid.uuid4(), puzzle)

    assert first.pk != second.pk


def test_progress_is_saved_in_details():
    result = GameResultFactory()

    services.save_progress(result, {"guesses": ["CASĂ"]})

    result.refresh_from_db()
    assert result.details == {"guesses": ["CASĂ"]}


def test_complete_records_score_and_active_time_as_duration():
    result = GameResultFactory(
        active_ms=60_000, last_active_at=timezone.now() - timedelta(seconds=10)
    )

    done = services.complete(result, solved=True, score=300, details={"guesses": 3})

    assert done.status == GameResult.Status.COMPLETED
    assert done.solved is True
    assert done.score == 300
    assert done.details == {"guesses": 3}
    assert 70_000 <= done.duration_ms < 75_000


def test_activity_counts_the_time_since_the_last_activity():
    result = GameResultFactory(last_active_at=timezone.now() - timedelta(seconds=10))

    services.record_activity(result)

    result.refresh_from_db()
    assert 10_000 <= result.active_ms < 15_000


def test_time_away_from_the_game_counts_only_up_to_the_cap():
    # The player opened the game, left for hours and came back to finish it.
    result = GameResultFactory(
        started_at=timezone.now() - timedelta(hours=5),
        active_ms=20_000,
        last_active_at=timezone.now() - timedelta(hours=5),
    )

    done = services.complete(result, solved=True, score=100)

    cap_ms = int(services.ACTIVITY_GAP_CAP.total_seconds() * 1000)
    assert done.duration_ms == 20_000 + cap_ms


def test_saving_progress_counts_as_activity():
    result = GameResultFactory(last_active_at=timezone.now() - timedelta(seconds=5))

    services.save_progress(result, {"guesses": ["CASĂ"]})

    result.refresh_from_db()
    assert 5_000 <= result.active_ms < 10_000


def test_a_completed_puzzle_cannot_be_played_again():
    result = services.complete(GameResultFactory(), solved=False, score=0)

    with pytest.raises(AlreadyPlayedError):
        services.complete(result, solved=True, score=100)
    with pytest.raises(AlreadyPlayedError):
        services.save_progress(result, {})
    with pytest.raises(AlreadyPlayedError):
        services.record_activity(result)


def test_give_up_finishes_the_game_unsolved_with_the_score_so_far():
    result = GameResultFactory(
        active_ms=60_000, last_active_at=timezone.now() - timedelta(seconds=10)
    )

    done = services.give_up(result, score=40, details={"answers": 2})

    done.refresh_from_db()
    assert done.status == GameResult.Status.COMPLETED
    assert done.given_up is True
    assert done.solved is False
    assert done.score == 40
    assert done.details == {"answers": 2}
    assert done.completed_at is not None
    assert 70_000 <= done.duration_ms < 75_000


def test_give_up_can_leave_out_the_duration():
    done = services.give_up(GameResultFactory(active_ms=60_000), score=0, record_duration=False)

    done.refresh_from_db()
    assert done.duration_ms is None
    assert done.active_ms >= 60_000


def test_a_finished_game_cannot_be_given_up_and_a_given_up_one_cannot_be_played():
    puzzle = DailyPuzzleFactory()
    finished = services.complete(GameResultFactory(daily_puzzle=puzzle), solved=True, score=100)
    given_up = services.give_up(GameResultFactory(daily_puzzle=puzzle), score=0)

    with pytest.raises(AlreadyPlayedError):
        services.give_up(finished, score=0)
    with pytest.raises(AlreadyPlayedError):
        services.give_up(given_up, score=0)
    with pytest.raises(AlreadyPlayedError):
        services.complete(given_up, solved=True, score=100)
    assert finished.given_up is False


def test_result_must_belong_to_a_player():
    with pytest.raises(IntegrityError):
        GameResultFactory(guest_id=None)


def _content(answer):
    return lambda previous: {"answer": answer, "previous": previous and previous.pk}


def _move(practice, write):
    with transaction.atomic():
        return write(services.lock_practice_in_progress(practice))


def test_practice_is_kept_apart_from_daily_results():
    player = uuid.uuid4()

    practice = services.start_practice(player, "word", _content("munte"))
    practice = _move(practice, lambda p: services.save_practice_progress(p, {"guesses": ["x"]}))
    practice = _move(
        practice,
        lambda p: services.complete_practice(p, solved=True, score=4, details={"guesses": []}),
    )

    assert practice.status == GameResult.Status.COMPLETED
    assert practice.completed_at is not None
    assert (practice.solved, practice.score, practice.given_up) == (True, 4, False)
    assert not GameResult.objects.exists()
    with pytest.raises(AlreadyPlayedError):
        _move(practice, lambda p: services.save_practice_progress(p, {}))


def test_giving_up_a_practice_ends_it_unsolved():
    practice = services.start_practice(uuid.uuid4(), "word", _content("munte"))
    practice = _move(practice, lambda p: services.save_practice_progress(p, {"guesses": ["x"]}))

    practice = _move(practice, services.give_up_practice)

    assert practice.status == GameResult.Status.COMPLETED
    assert (practice.solved, practice.score, practice.given_up) == (False, 0, True)
    assert practice.details == {"guesses": ["x"]}


def test_the_current_practice_is_the_latest_of_that_game():
    player = uuid.uuid4()
    first = services.start_practice(player, "word", _content("carte"))
    latest = services.start_practice(player, "word", _content("munte"))
    services.start_practice(player, "math", _content(""))
    services.start_practice(uuid.uuid4(), "word", _content(""))

    assert latest.content["previous"] == first.pk
    assert get_current_practice(player, "word") == latest
    assert get_current_practice(uuid.uuid4(), "word") is None


def test_opening_practice_starts_one_only_when_there_is_none():
    player = uuid.uuid4()

    opened = services.open_practice(player, "word", _content("munte"))
    again = services.open_practice(player, "word", _content("carte"))

    assert again == opened
    assert again.content["answer"] == "munte"
    assert PracticeGame.objects.count() == 1
