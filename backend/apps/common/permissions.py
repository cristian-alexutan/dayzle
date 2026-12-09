"""Access tiers and the shared permission checks.

Every visitor has one tier, from lowest to highest: guest (not signed in), user, subscriber,
admin. A higher tier can do everything a lower one can. Use ``IsUser``, ``IsSubscriber`` or
``IsAdmin`` as ``permission_classes`` on an endpoint, or ``require_tier`` for a custom check:

* a guest calling a locked endpoint gets 401 (``authentication_required``),
* a signed-in user whose tier is too low gets 403 (``insufficient_tier``).

This module reads the tier from attributes of the request's user (``is_authenticated``,
``is_staff``, ``is_superuser``, ``is_subscriber``) and imports no other app.
"""

from enum import IntEnum

from rest_framework.permissions import BasePermission

from .exceptions import DomainError


class Tier(IntEnum):
    GUEST = 0
    USER = 1
    SUBSCRIBER = 2
    ADMIN = 3

    @property
    def label(self) -> str:
        return self.name.lower()


class AuthenticationRequiredError(DomainError):
    status_code = 401
    code = "authentication_required"
    default_message = "Sign in to use this."


class InsufficientTierError(DomainError):
    status_code = 403
    code = "insufficient_tier"
    default_message = "Your account can't use this."


def get_tier(user) -> Tier:
    """The tier of a request's user; ``None`` and anonymous users are guests."""
    if user is None or not user.is_authenticated:
        return Tier.GUEST
    if user.is_staff or user.is_superuser:
        return Tier.ADMIN
    if getattr(user, "is_subscriber", False):
        return Tier.SUBSCRIBER
    return Tier.USER


def ensure_tier(user, required: Tier) -> Tier:
    """Return the user's tier, or raise the 401 / 403 error when it is below ``required``."""
    tier = get_tier(user)
    if tier >= required:
        return tier
    if tier == Tier.GUEST:
        raise AuthenticationRequiredError()
    raise InsufficientTierError(details={"required": required.label, "tier": tier.label})


def require_tier(required: Tier) -> type[BasePermission]:
    """Build a DRF permission class that needs at least the given tier."""

    class TierPermission(BasePermission):
        def has_permission(self, request, view) -> bool:
            ensure_tier(request.user, required)
            return True

    TierPermission.__name__ = f"Requires{required.name.title()}"
    return TierPermission


IsUser = require_tier(Tier.USER)
IsSubscriber = require_tier(Tier.SUBSCRIBER)
IsAdmin = require_tier(Tier.ADMIN)
