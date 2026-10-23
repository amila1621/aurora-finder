"""When a pass starts. A buyer can pick a start date up to 12 months ahead (a trip booked months
in advance); today means "start now". A future pass starts at noon Finnish time on that date, not
midnight — aurora watching happens at night, so a 1-day pass starting at 00:00 would split the
chosen night in half, while noon-to-noon covers all of it.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, time
from zoneinfo import ZoneInfo

HELSINKI = ZoneInfo("Europe/Helsinki")
FUTURE_PASS_START_TIME = time(12, 0)
ADVANCE_BOOKING_MONTHS = 12


def today_in_finland(now: datetime | None = None) -> date:
    return (now or datetime.now(UTC)).astimezone(HELSINKI).date()


def latest_start_date(today: date) -> date:
    year = today.year + ADVANCE_BOOKING_MONTHS // 12
    try:
        return today.replace(year=year)
    except ValueError:  # 29 Feb with no leap day next year
        return today.replace(year=year, day=28)


def validate_start_date(start_date: date, now: datetime | None = None) -> None:
    """Raises ValueError with a user-facing message if `start_date` isn't bookable."""
    today = today_in_finland(now)
    if start_date < today:
        raise ValueError("The start date can't be in the past.")
    if start_date > latest_start_date(today):
        raise ValueError(f"Passes can be bought up to {ADVANCE_BOOKING_MONTHS} months ahead.")


def pass_starts_at(start_date: date | None, now: datetime | None = None) -> datetime:
    """Today (or no date) starts the pass now; a later date starts it at noon Finnish time. Never
    earlier than `now`, so a delayed payment for a date that has since arrived isn't cut short."""
    now = now or datetime.now(UTC)
    if start_date is None or start_date <= today_in_finland(now):
        return now
    return max(now, datetime.combine(start_date, FUTURE_PASS_START_TIME, tzinfo=HELSINKI).astimezone(UTC))
