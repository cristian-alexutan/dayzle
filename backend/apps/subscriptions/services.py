"""Write operations and business rules for the subscriptions app.

A subscription is only a flag on the user: there is no payment. Activating it unlocks the
archive right away and cancelling locks it again. Archive results the player already has stay
saved and still count towards stats, because they live in ``results`` and are never touched here.
"""

from apps.accounts.models import User


def activate(user: User) -> User:
    """Turn the user's subscription on. Activating twice changes nothing."""
    if not user.is_subscriber:
        user.is_subscriber = True
        user.save(update_fields=["is_subscriber"])
    return user


def cancel(user: User) -> User:
    """Turn the user's subscription off. Cancelling twice changes nothing."""
    if user.is_subscriber:
        user.is_subscriber = False
        user.save(update_fields=["is_subscriber"])
    return user
