"""Access to past puzzles, applied to every API view by default.

Any endpoint whose URL has a ``<game_day:day>`` that is earlier than today is the archive, so
it needs the subscriber tier (401 for a guest, 403 for a signed-in user without a
subscription, admins always pass). Today's puzzle stays open to everyone. This is the default
permission class (``REST_FRAMEWORK`` in the settings), so a new game's endpoints are covered
without doing anything; a view that sets its own ``permission_classes`` must include it.
"""

from datetime import date

from rest_framework.permissions import BasePermission

from apps.common.time import today_in_romania


class ArchiveAccess(BasePermission):
    def has_permission(self, request, view) -> bool:
        # Imported here: DRF loads this class while ``common.exceptions`` is still importing.
        from apps.common.permissions import Tier, ensure_tier

        day = getattr(view, "kwargs", {}).get("day")
        if isinstance(day, date) and day < today_in_romania():
            ensure_tier(request.user, Tier.SUBSCRIBER)
        return True
