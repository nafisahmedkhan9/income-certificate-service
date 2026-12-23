"""Service deadline: a prototype calculation, not a legal guarantee."""

from datetime import UTC, datetime, time, timedelta

from app.schemas.settings import SystemSettings
from app.utils.time import IST


def compute_due_at(start: datetime, settings: SystemSettings) -> datetime:
    """End of the last permitted day in IST, returned in UTC. The start day is not counted."""
    day = start.astimezone(IST).date()
    if settings.day_type == "calendar":
        day += timedelta(days=settings.service_days)
    else:
        remaining = settings.service_days
        while remaining:
            day += timedelta(days=1)
            if day.weekday() not in settings.weekly_offs and day not in settings.holidays:
                remaining -= 1
    return datetime.combine(day, time.max, tzinfo=IST).astimezone(UTC)
