from datetime import timedelta

import pytest

from apps.accounts.models import User
from apps.common.time import today_in_romania
from apps.games.trivia import services
from apps.games.trivia.models import Category, Choice
from apps.puzzles.exceptions import NoPuzzleError
from apps.puzzles.tests.factories import DailyPuzzleFactory
from apps.results.models import GameResult, PracticeGame

from .factories import QuestionFactory, TriviaPuzzleFactory

pytestmark = pytest.mark.django_db

PRACTICE_URL = "/api/v1/games/trivia/practice/"
NEW_URL = "/api/v1/games/trivia/practice/new/"
ANSWER_URL = "/api/v1/games/trivia/practice/answer/"
HINT_URL = "/api/v1/games/trivia/practice/hint/"
GIVE_UP_URL = "/api/v1/games/trivia/practice/give-up/"
DAILY_URL = "/api/v1/games/trivia/today/"
DAILY_ANSWER_URL = "/api/v1/games/trivia/today/answer/"


@pytest.fixture(autouse=True)
def todays_quiz():
    return TriviaPuzzleFactory()


@pytest.fixture
def bank():
    return [QuestionFactory(category=category) for category in list(Category)[:5]]


@pytest.fixture
def subscriber(api_client):
    user = User.objects.create_user(username="ana", is_subscriber=True)
    api_client.force_login(user)
    return user


def correct(question_id: int) -> int:
    return Choice.objects.get(question_id=question_id, is_correct=True).pk


def wrong(question_id: int) -> int:
    return Choice.objects.filter(question_id=question_id, is_correct=False).first().pk


def question_ids(data) -> list[int]:
    return [question["id"] for question in data["questions"]]


@pytest.mark.parametrize("url", [PRACTICE_URL, NEW_URL, ANSWER_URL, HINT_URL, GIVE_UP_URL])
def test_guests_cannot_practice(api_client, bank, url):
    response = api_client.get(url) if url == PRACTICE_URL else api_client.post(url)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "authentication_required"
    assert not PracticeGame.objects.exists()


def test_signed_in_players_without_a_subscription_cannot_practice(api_client, bank):
    api_client.force_login(User.objects.create_user(username="ion"))

    assert api_client.get(PRACTICE_URL).json()["error"]["code"] == "insufficient_tier"


def test_practice_never_uses_a_question_of_today_or_a_coming_day(
    api_client, subscriber, todays_quiz, bank
):
    tomorrow = DailyPuzzleFactory(game="trivia", date=today_in_romania() + timedelta(days=1))
    TriviaPuzzleFactory(daily_puzzle=tomorrow)

    response = api_client.get(PRACTICE_URL)

    assert response.status_code == 200
    assert sorted(question_ids(response.data)) == sorted(question.pk for question in bank)
    assert "date" not in response.data and "duration_ms" not in response.data
    assert "is_correct" not in response.content.decode()


def test_a_subscriber_plays_a_practice_quiz_to_the_end(api_client, subscriber, bank):
    ids = question_ids(api_client.get(PRACTICE_URL).data)

    out_of_order = api_client.post(
        ANSWER_URL, {"question": ids[1], "choice": correct(ids[1])}, format="json"
    )
    first = api_client.post(
        ANSWER_URL, {"question": ids[0], "choice": wrong(ids[0])}, format="json"
    )
    hinted = api_client.post(HINT_URL)
    for question in ids[1:]:
        response = api_client.post(
            ANSWER_URL, {"question": question, "choice": correct(question)}, format="json"
        )

    assert out_of_order.json()["error"]["code"] == "out_of_order"
    assert first.data["answers"][0]["correct_choice"] == correct(ids[0])
    assert len(hinted.data["hints"][0]["removed"]) == 2
    assert response.data["status"] == "completed"
    assert response.data["solved"] is False
    assert response.data["score"] == 3.5
    again = api_client.post(ANSWER_URL, {"question": ids[4], "choice": correct(ids[4])})
    assert again.status_code == 409


def test_giving_up_a_practice_keeps_the_points_and_shows_every_answer(api_client, subscriber, bank):
    ids = question_ids(api_client.get(PRACTICE_URL).data)
    api_client.post(ANSWER_URL, {"question": ids[0], "choice": correct(ids[0])}, format="json")

    response = api_client.post(GIVE_UP_URL)

    assert response.data["status"] == "completed"
    assert response.data["given_up"] is True
    assert response.data["solved"] is False
    assert response.data["score"] == 1
    assert [row["correct_choice"] for row in response.data["solution"]] == [
        correct(question) for question in ids
    ]
    assert api_client.post(GIVE_UP_URL).status_code == 409
    assert not GameResult.objects.exists()


def test_practice_never_counts_and_leaves_the_daily_playable(api_client, subscriber, bank):
    ids = question_ids(api_client.get(PRACTICE_URL).data)
    for question in ids:
        api_client.post(ANSWER_URL, {"question": question, "choice": correct(question)})

    assert not GameResult.objects.exists()
    daily = api_client.get(DAILY_URL).data
    assert daily["status"] == "in_progress"
    assert daily["answers"] == []


def test_a_finished_daily_does_not_block_practice(api_client, subscriber, todays_quiz, bank):
    for entry in todays_quiz.entries.all():
        question = entry.question_id
        api_client.post(DAILY_ANSWER_URL, {"question": question, "choice": correct(question)})

    assert api_client.get(PRACTICE_URL).data["status"] == "in_progress"


def test_play_again_avoids_the_previous_quiz_when_the_bank_allows(api_client, subscriber, bank):
    more = [QuestionFactory(category=category) for category in list(Category)[:5]]
    first = question_ids(api_client.get(PRACTICE_URL).data)

    response = api_client.post(NEW_URL)

    assert response.data["status"] == "in_progress"
    assert response.data["answers"] == []
    second = question_ids(response.data)
    assert not set(first) & set(second)
    assert set(first) | set(second) == {question.pk for question in bank + more}


def test_with_a_small_bank_play_again_may_repeat_questions(api_client, subscriber, bank):
    first = question_ids(api_client.get(PRACTICE_URL).data)

    second = question_ids(api_client.post(NEW_URL).data)

    assert sorted(first) == sorted(second)


def test_too_few_questions_outside_the_dailies_means_no_practice(subscriber):
    with pytest.raises(NoPuzzleError):
        services.new_practice(subscriber.player_id)


def test_questions_come_from_easy_to_hard(subscriber):
    for difficulty in ("hard", "easy", "medium", "easy", "hard"):
        QuestionFactory(difficulty=difficulty)

    practice = services.new_practice(subscriber.player_id)

    order = {"easy": 0, "medium": 1, "hard": 2}
    levels = [order[question.difficulty] for question in practice.questions]
    assert levels == sorted(levels)


def test_admins_can_practice_without_a_subscription(api_client, bank):
    api_client.force_login(User.objects.create_user(username="admin2", is_staff=True))

    assert api_client.get(PRACTICE_URL).status_code == 200
