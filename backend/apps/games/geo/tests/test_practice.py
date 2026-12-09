from datetime import timedelta

import pytest

from apps.accounts.models import User
from apps.common.time import today_in_romania
from apps.games.geo import services
from apps.games.geo.models import Location
from apps.puzzles.models import Game
from apps.puzzles.tests.factories import DailyPuzzleFactory
from apps.results.models import GameResult, PracticeGame

from .factories import GeoPuzzleFactory, LocationFactory, RegionFactory

pytestmark = pytest.mark.django_db

PRACTICE_URL = "/api/v1/games/geo/practice/"
NEW_URL = "/api/v1/games/geo/practice/new/"
GUESS_URL = "/api/v1/games/geo/practice/guess/"
HINT_URL = "/api/v1/games/geo/practice/hint/"
GIVE_UP_URL = "/api/v1/games/geo/practice/give-up/"
DAILY_URL = "/api/v1/games/geo/today/"
DAILY_GUESS_URL = "/api/v1/games/geo/today/guess/"


@pytest.fixture
def subscriber(api_client):
    user = User.objects.create_user(username="ana", is_subscriber=True)
    api_client.force_login(user)
    return user


@pytest.fixture
def bank():
    return LocationFactory.create_batch(15)


@pytest.fixture
def oradea():
    """A region only for practice, with a bank of its own."""
    region = RegionFactory(key="oradea", name="Oradea", has_daily_game=False)
    for index in range(8):
        LocationFactory(
            region=region,
            latitude=47.03 + (index % 3) * 0.025,
            longitude=21.89 + (index // 3) * 0.03,
        )
    return region


def practice_of(user) -> PracticeGame:
    return PracticeGame.objects.filter(player_id=user.player_id).latest("created_at")


def locations_of(user) -> list[Location]:
    ids = practice_of(user).content["locations"]
    by_id = Location.objects.in_bulk(ids)
    return [by_id[pk] for pk in ids]


def guess(api_client, number, location, lat_shift=0.0):
    return api_client.post(
        GUESS_URL,
        {"round": number, "lat": location.latitude + lat_shift, "lng": location.longitude},
        format="json",
    )


@pytest.mark.parametrize("url", [PRACTICE_URL, NEW_URL, GUESS_URL, HINT_URL, GIVE_UP_URL])
def test_guests_cannot_practice(api_client, bank, url):
    response = api_client.get(url) if url == PRACTICE_URL else api_client.post(url)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "authentication_required"


def test_signed_in_players_without_a_subscription_cannot_practice(api_client, bank):
    api_client.force_login(User.objects.create_user(username="ion"))

    assert api_client.get(PRACTICE_URL).json()["error"]["code"] == "insufficient_tier"


def test_a_first_practice_is_in_the_default_region_and_shows_one_panorama(
    api_client, subscriber, bank
):
    response = api_client.get(PRACTICE_URL)

    data = response.json()
    locations = locations_of(subscriber)
    assert response.status_code == 200
    assert data["region"]["key"] == "cluj-napoca"
    assert (data["rounds"], data["current_round"]) == (5, 1)
    assert data["panorama_id"] == locations[0].panorama_id
    assert "date" not in data
    assert "duration_ms" not in data
    for location in locations[1:]:
        assert location.panorama_id not in response.content.decode()


def test_a_subscriber_plays_a_practice_to_the_end(api_client, subscriber, bank):
    api_client.get(PRACTICE_URL)
    locations = locations_of(subscriber)

    for number, location in enumerate(locations, start=1):
        response = guess(api_client, number, location, lat_shift=0.009)

    data = response.json()
    assert data["status"] == "completed"
    assert [row["score"] for row in data["results"]] == [513] * 5
    assert data["total_score"] == 2565
    assert data["solved"] is True
    assert guess(api_client, 5, locations[4]).status_code == 409


def test_practice_never_counts_and_leaves_the_daily_playable(api_client, subscriber, bank):
    GeoPuzzleFactory()
    api_client.get(PRACTICE_URL)
    guess(api_client, 1, locations_of(subscriber)[0])

    assert not GameResult.objects.exists()
    daily = api_client.get(DAILY_URL).json()
    assert daily["status"] == "in_progress"
    assert daily["current_round"] == 1


def test_a_finished_daily_does_not_block_practice(api_client, subscriber, bank):
    puzzle = GeoPuzzleFactory()
    api_client.get(DAILY_URL)
    for number, entry in enumerate(puzzle.entries.order_by("position"), start=1):
        location = entry.location
        api_client.post(
            DAILY_GUESS_URL,
            {"round": number, "lat": location.latitude, "lng": location.longitude},
            format="json",
        )

    response = api_client.get(PRACTICE_URL)

    assert response.status_code == 200
    assert response.json()["status"] == "in_progress"


def test_practice_never_uses_a_location_of_today_or_a_coming_day(subscriber, bank):
    today = GeoPuzzleFactory(locations=bank[:5])
    coming = GeoPuzzleFactory(
        daily_puzzle=DailyPuzzleFactory(game=Game.GEO, date=today_in_romania() + timedelta(days=3)),
        locations=bank[5:10],
    )
    GeoPuzzleFactory(
        daily_puzzle=DailyPuzzleFactory(game=Game.GEO, date=today_in_romania() - timedelta(days=1)),
        locations=bank[10:],
    )
    daily = {entry.location_id for puzzle in (today, coming) for entry in puzzle.entries.all()}

    for _ in range(4):
        services.new_practice(subscriber.player_id)
        assert not daily & set(practice_of(subscriber).content["locations"])


def test_games_of_a_region_without_daily_games_do_not_hold_back_its_locations(subscriber, oradea):
    bank = list(oradea.locations.order_by("pk"))
    GeoPuzzleFactory(region=oradea, locations=bank[:5])
    oradea.locations.filter(pk__in=[location.pk for location in bank[5:]]).update(is_active=False)

    practice = services.new_practice(subscriber.player_id, "oradea")

    assert len(practice.locations) == 5


def test_play_again_avoids_the_previous_locations_when_the_bank_allows(
    api_client, subscriber, bank
):
    api_client.get(PRACTICE_URL)
    first = set(practice_of(subscriber).content["locations"])

    response = api_client.post(NEW_URL)

    assert response.status_code == 200
    assert response.json()["current_round"] == 1
    assert not first & set(practice_of(subscriber).content["locations"])


def test_with_a_small_bank_play_again_may_repeat_locations(api_client, subscriber):
    LocationFactory.create_batch(5)
    api_client.get(PRACTICE_URL)

    response = api_client.post(NEW_URL)

    assert response.status_code == 200
    assert PracticeGame.objects.count() == 2


def test_too_few_locations_means_no_practice(api_client, subscriber):
    LocationFactory.create_batch(4)

    response = api_client.get(PRACTICE_URL)

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "no_puzzle"


def test_a_subscriber_picks_the_region_and_play_again_stays_there(
    api_client, subscriber, bank, oradea
):
    api_client.get(PRACTICE_URL)

    chosen = api_client.post(NEW_URL, {"region": "oradea"}, format="json")
    again = api_client.post(NEW_URL)

    assert chosen.json()["region"]["key"] == "oradea"
    assert again.json()["region"]["key"] == "oradea"
    assert all(location.region == oradea for location in locations_of(subscriber))


def test_an_unknown_region_is_refused(api_client, subscriber, bank):
    response = api_client.post(NEW_URL, {"region": "atlantis"}, format="json")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "no_region"


def test_a_practice_only_region_has_no_daily_game(api_client, subscriber, bank, oradea):
    regions = api_client.get("/api/v1/games/geo/regions/").json()

    assert {"oradea": False, "cluj-napoca": True} == {
        region["key"]: region["has_daily_game"] for region in regions
    }
    daily = api_client.get(DAILY_URL, {"region": "oradea"})
    assert daily.status_code == 404
    assert daily.json()["error"]["code"] == "no_region"


def test_a_guess_outside_the_region_does_not_use_up_the_round(api_client, subscriber, bank):
    api_client.get(PRACTICE_URL)

    response = api_client.post(GUESS_URL, {"round": 1, "lat": 44.4, "lng": 26.1}, format="json")

    assert response.status_code == 400
    assert response.json()["error"]["details"]["bounds"] == "outside"
    assert api_client.get(PRACTICE_URL).json()["current_round"] == 1


def test_hints_cost_points_like_the_daily(api_client, subscriber, bank):
    api_client.get(PRACTICE_URL)
    location = locations_of(subscriber)[0]

    hinted = api_client.post(HINT_URL)
    response = guess(api_client, 1, location)

    assert len(hinted.json()["hints"]) == 1
    assert api_client.post(HINT_URL).json()["hints"][-1]["round"] == 2
    assert response.json()["results"][0]["hinted"] is True
    assert response.json()["results"][0]["score"] == 1000 - response.json()["hint_penalty"]


def test_giving_up_keeps_the_guessed_rounds_and_shows_the_others(api_client, subscriber, bank):
    api_client.get(PRACTICE_URL)
    locations = locations_of(subscriber)
    guess(api_client, 1, locations[0])

    response = api_client.post(GIVE_UP_URL)

    data = response.json()
    assert data["status"] == "completed"
    assert data["given_up"] is True
    assert data["solved"] is False
    assert data["total_score"] == 1000
    assert [row["round"] for row in data["missed_rounds"]] == [2, 3, 4, 5]
    assert api_client.post(GIVE_UP_URL).status_code == 409
    assert not GameResult.objects.exists()


def test_admins_can_practice_without_a_subscription(api_client, bank):
    api_client.force_login(User.objects.create_user(username="admin2", is_staff=True))

    assert api_client.get(PRACTICE_URL).status_code == 200


def test_a_practice_with_a_deleted_location_is_replaced_by_a_new_one(api_client, subscriber, bank):
    api_client.get(PRACTICE_URL)
    old = PracticeGame.objects.get()
    Location.objects.filter(pk=old.content["locations"][0]).delete()

    response = api_client.get(PRACTICE_URL)

    assert response.status_code == 200
    assert PracticeGame.objects.count() == 2
    assert response.json()["region"]["key"] == old.content["region"]


def test_a_practice_in_a_region_switched_off_moves_to_the_default_region(
    api_client, subscriber, bank, oradea
):
    api_client.post(NEW_URL, {"region": "oradea"}, format="json")
    oradea.is_active = False
    oradea.save()

    response = api_client.get(PRACTICE_URL)

    assert response.status_code == 200
    assert response.json()["region"]["key"] == "cluj-napoca"
