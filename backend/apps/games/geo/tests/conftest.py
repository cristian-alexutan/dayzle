"""Fixtures for the GeoGuesser tests. Google is never called: every request is mocked."""

import pytest

from apps.games.geo import streetview


@pytest.fixture(autouse=True)
def no_network(settings, monkeypatch):
    """A fake key, and an error if any code path reaches Google for real."""
    settings.GOOGLE_MAPS_SERVER_KEY = "test-key"

    def refuse(*args, **kwargs):
        raise AssertionError("Tests must not call Google; mock apps.games.geo.streetview.")

    monkeypatch.setattr(streetview.urllib.request, "urlopen", refuse)


@pytest.fixture(autouse=True)
def only_cluj(request):
    """Play as before Romania: Cluj-Napoca is the only active region, and the default.

    The tests here are about how the game plays and are written for Cluj's city-sized data.
    Romania, the real default, has its own tests in test_romania.py, which overrides this.
    """
    if "django_db" not in request.keywords:
        return
    request.getfixturevalue("db")
    from apps.games.geo.models import Region

    Region.objects.exclude(key="cluj-napoca").update(is_default=False, is_active=False)
    Region.objects.filter(key="cluj-napoca").update(is_default=True)
