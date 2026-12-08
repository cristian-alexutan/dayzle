"""Read queries for the subscriptions app."""

from apps.common.permissions import Tier, get_tier


def has_archive_access(user) -> bool:
    """Subscribers and admins can play past puzzles."""
    return get_tier(user) >= Tier.SUBSCRIBER
