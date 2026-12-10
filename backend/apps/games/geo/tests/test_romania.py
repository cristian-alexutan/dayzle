"""Romania, the default region: the whole country, with an outline that keeps its locations
inside the border."""

import random

import pytest

from apps.common.time import today_in_romania
from apps.games.geo import rules, services, streetview
from apps.games.geo.models import Location, Region

from .factories import LocationFactory

pytestmark = pytest.mark.django_db

GAME_URL = "/api/v1/games/geo/today/"
GUESS_URL = "/api/v1/games/geo/today/guess/"

CITIES = {
    "bucuresti": (44.4268, 26.1025),
    "cluj": (46.7712, 23.6236),
    "iasi": (47.1585, 27.6014),
    "timisoara": (45.7489, 21.2087),
    "brasov": (45.6427, 25.5887),
    "craiova": (44.3302, 23.7949),
    "constanta": (44.1598, 28.6348),
}
# Inside Romania's bounding box, but in a neighbouring country.
CHISINAU = (47.0105, 28.8638)
RUSE = (43.8356, 25.9657)


@pytest.fixture(autouse=True)
def only_cluj():
    """Overrides the fixture of the same name in conftest.py: here Romania stays the default."""


@pytest.fixture
def romania() -> Region:
    return Region.objects.get(key="romania")


@pytest.fixture
def city_locations(romania):
    return [
        LocationFactory(region=romania, panorama_id=f"pano-{name}", latitude=lat, longitude=lng)
        for name, (lat, lng) in CITIES.items()
    ]


def test_romania_is_the_default_region_and_cluj_is_still_playable(romania):
    assert romania.is_default and romania.is_active
    assert romania.score_scale_m == 100_000
    assert len(romania.outline) > 50
    cluj = Region.objects.get(key="cluj-napoca")
    assert cluj.is_active and not cluj.is_default


def test_regions_list_romania_first(api_client):
    response = api_client.get("/api/v1/games/geo/regions/")

    assert response.json()[0] == {
        "key": "romania",
        "name": "România",
        "bounds": {"south": 43.6, "west": 20.2, "north": 48.3, "east": 29.8},
        "has_daily_game": True,
    }


def test_the_practice_cities_are_active_without_daily_games(romania):
    cities = Region.objects.filter(has_daily_game=False)

    assert set(cities.values_list("key", flat=True)) == {
        "bucuresti",
        "bacau",
        "galati",
        "satu-mare",
        "zalau",
        "husi",
    }
    for city in cities:
        assert city.is_active and not city.is_default
        center = rules.Point((city.south + city.north) / 2, (city.west + city.east) / 2)
        outline = [rules.Point(lat, lng) for lat, lng in romania.outline]
        assert rules.inside_outline(center, outline, 0)


def test_the_daily_game_is_played_across_romania(api_client, city_locations):
    game = api_client.get(GAME_URL).json()

    assert game["region"]["key"] == "romania"
    assert game["panorama_id"] in {location.panorama_id for location in city_locations}
    # The day's 5 spots are at least 50 km apart.
    spots = [location.point for location in Location.objects.filter(entries__isnull=False)]
    assert len(spots) == 5
    assert rules.is_spaced(spots, 50_000)


def test_a_guess_anywhere_in_the_country_is_scored_on_the_country_scale(api_client, city_locations):
    api_client.get(GAME_URL)
    first = Location.objects.get(entries__position=1)

    # 20 km north of the spot.
    response = api_client.post(
        GUESS_URL,
        {"round": 1, "lat": first.latitude + 0.18, "lng": first.longitude},
        format="json",
    )

    assert response.status_code == 200
    round_result = response.json()["results"][0]
    assert 19_000 < round_result["distance_m"] < 21_000
    assert round_result["score"] == rules.round_score(round_result["distance_m"], 100_000)
    assert round_result["score"] > 800


def test_a_guess_outside_romanias_frame_is_refused(api_client, city_locations):
    api_client.get(GAME_URL)

    response = api_client.post(
        GUESS_URL, {"round": 1, "lat": 47.4979, "lng": 19.0402}, format="json"
    )  # Budapest

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"bounds": "outside"}


def test_the_hint_circle_is_sized_for_the_country(api_client, city_locations):
    api_client.get(GAME_URL)

    game = api_client.post("/api/v1/games/geo/today/hint/").json()

    assert game["hints"][0]["radius_m"] == rules.hint_radius_m(
        Region.objects.get(key="romania").bounds
    )
    assert 150_000 <= game["hints"][0]["radius_m"] <= 180_000


@pytest.mark.parametrize(
    ("point", "holds"),
    [
        (CITIES["bucuresti"], True),
        (CITIES["constanta"], True),
        (CHISINAU, False),
        (RUSE, False),
        # Giurgiu is on the Danube, right across from Ruse: inside the safety margin.
        ((43.9037, 25.9699), False),
        # Budapest: outside the frame altogether.
        ((47.4979, 19.0402), False),
    ],
)
def test_romania_holds_locations_only_inside_its_border(romania, point, holds):
    assert romania.can_hold(rules.Point(*point)) is holds


def test_generate_keeps_only_panoramas_inside_romania(monkeypatch, romania):
    starts = []
    found = iter(
        [
            streetview.Panorama("chisinau", *CHISINAU),
            streetview.Panorama("ruse", *RUSE),
            streetview.Panorama("bucuresti", *CITIES["bucuresti"]),
            streetview.Panorama("iasi", *CITIES["iasi"]),
        ]
    )

    def find(lat, lng, radius):
        starts.append(rules.Point(lat, lng))
        return next(found, None)

    monkeypatch.setattr(streetview, "find_panorama", find)

    report = services.generate_locations(romania, 2, random.Random(1))

    assert report.added == 2
    assert set(romania.locations.values_list("panorama_id", flat=True)) == {"bucuresti", "iasi"}
    # No Google request was spent on a point in a neighbouring country.
    assert all(romania.can_hold(start) for start in starts)


def test_recheck_deactivates_a_location_that_moved_across_the_border(monkeypatch, romania):
    location = LocationFactory(region=romania, latitude=47.15, longitude=27.60)
    monkeypatch.setattr(
        streetview, "get_panorama", lambda pano: streetview.Panorama(pano, *CHISINAU)
    )

    report = services.recheck_locations([location])

    assert report.outside == [location]
    location.refresh_from_db()
    assert not location.is_active


def test_cluj_is_still_played_when_asked_for(api_client):
    LocationFactory.create_batch(5)

    response = api_client.get(GAME_URL, {"region": "cluj-napoca"})

    assert response.status_code == 200
    assert response.json()["region"]["key"] == "cluj-napoca"


def test_the_romania_game_is_made_for_today(api_client, city_locations):
    assert api_client.get(GAME_URL).json()["date"] == today_in_romania().isoformat()
