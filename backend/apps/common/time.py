"""Game-day helpers. The daily reset happens at midnight in Romania."""

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.utils import timezone

ROMANIA_TZ = ZoneInfo("Europe/Bucharest")


def today_in_romania() -> date:
    """Return the current game day. No other code should compute "today"."""
    return timezone.localdate(timezone=ROMANIA_TZ)


def next_game_day_start() -> datetime:
    """When the next game day starts: the coming midnight in Romania, as an aware datetime."""
    tomorrow = today_in_romania() + timedelta(days=1)
    return datetime.combine(tomorrow, time.min, tzinfo=ROMANIA_TZ)
