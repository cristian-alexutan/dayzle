import pytest
from django.core.exceptions import ValidationError
from django.urls import reverse

from apps.games.between.models import BetweenPuzzle, DictionaryWord
from apps.puzzles.models import Game
from apps.puzzles.tests.factories import DailyPuzzleFactory

from .factories import BetweenPuzzleFactory

pytestmark = pytest.mark.usefixtures("dictionary")


@pytest.mark.parametrize("word", ["flori", "ac", "zid"])
def test_words_that_cannot_be_secrets(word):
    entry = DictionaryWord.objects.get(text=word)
    entry.is_answer = True

    with pytest.raises(ValidationError):
        entry.full_clean()


def test_a_dictionary_form_with_enough_words_around_it_can_be_a_secret():
    entry = DictionaryWord.objects.get(text="floare")
    entry.full_clean()


def test_admin_schedules_a_secret(admin_client):
    puzzle = DailyPuzzleFactory(game=Game.BETWEEN)
    answer = DictionaryWord.objects.get(text="floare")

    response = admin_client.post(
        reverse("admin:games_between_betweenpuzzle_add"),
        {"daily_puzzle": puzzle.pk, "answer": answer.pk},
    )

    assert response.status_code == 302
    assert BetweenPuzzle.objects.get().answer == answer


def test_admin_lists_and_searches_the_dictionary(admin_client):
    url = reverse("admin:games_between_dictionaryword_changelist")

    page = admin_client.get(url, {"q": "flo"}).content.decode()

    assert "floarea" in page
    assert "drum" not in page
    assert admin_client.get(reverse("admin:games_between_dictionaryword_add")).status_code == 403


def test_admin_warns_about_a_repeated_secret(admin_client):
    first = BetweenPuzzleFactory()
    other = DailyPuzzleFactory(game=Game.BETWEEN, date=first.daily_puzzle.date.replace(year=2030))

    response = admin_client.post(
        reverse("admin:games_between_betweenpuzzle_add"),
        {"daily_puzzle": other.pk, "answer": first.answer.pk},
        follow=True,
    )

    assert "is also the secret of" in response.content.decode()
