"""Tests for the access tiers and the shared permission checks."""

from types import SimpleNamespace

import pytest

from apps.common.permissions import (
    AuthenticationRequiredError,
    InsufficientTierError,
    Tier,
    ensure_tier,
    get_tier,
)


def _user(**attrs):
    defaults = {
        "is_authenticated": True,
        "is_staff": False,
        "is_superuser": False,
        "is_subscriber": False,
    }
    return SimpleNamespace(**{**defaults, **attrs})


def test_tiers_are_ordered():
    assert Tier.GUEST < Tier.USER < Tier.SUBSCRIBER < Tier.ADMIN


@pytest.mark.parametrize(
    ("user", "expected"),
    [
        (None, Tier.GUEST),
        (SimpleNamespace(is_authenticated=False), Tier.GUEST),
        (_user(), Tier.USER),
        (_user(is_subscriber=True), Tier.SUBSCRIBER),
        (_user(is_staff=True), Tier.ADMIN),
        (_user(is_superuser=True), Tier.ADMIN),
        (_user(is_staff=True, is_subscriber=True), Tier.ADMIN),
    ],
)
def test_get_tier(user, expected):
    assert get_tier(user) == expected


def test_guest_gets_401_on_a_locked_check():
    with pytest.raises(AuthenticationRequiredError) as raised:
        ensure_tier(None, Tier.USER)
    assert raised.value.status_code == 401


def test_user_gets_403_below_the_required_tier():
    with pytest.raises(InsufficientTierError) as raised:
        ensure_tier(_user(), Tier.SUBSCRIBER)
    assert raised.value.status_code == 403
    assert raised.value.details == {"required": "subscriber", "tier": "user"}


def test_higher_tiers_pass_lower_checks():
    assert ensure_tier(_user(is_subscriber=True), Tier.USER) == Tier.SUBSCRIBER
    assert ensure_tier(_user(is_staff=True), Tier.SUBSCRIBER) == Tier.ADMIN
