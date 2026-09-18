"""Magnetic declination / magnetic midnight / optimal viewing window — pure
math, no network calls. Ported from
`ArcticDashboard/src/utils/astronomicalCalculations.js`
(`getMagneticDeclination`, `getMagneticMidnight`, `getOptimalViewingWindow`).
"""

from datetime import datetime, timedelta

from app.modules.astronomy.solar_position import is_astronomical_night
from app.modules.dashboard.schemas import ViewingWindow


def get_magnetic_declination(lat: float, lon: float) -> float:
    """PLACEHOLDER: a crude hardcoded lookup for Northern Europe/Finland, not a
    real World Magnetic Model (WMM) calculation. Ported as-is from the old
    ArcticDashboard client-side implementation — good enough for the
    Rovaniemi-centric v1 scope, should be replaced with real WMM data later."""
    if lat > 68 and 20 < lon < 32:
        return 8.5  # Northern Finland
    if lat > 60 and 20 < lon < 32:
        return 7.5  # Southern Finland
    return 8.0  # General Northern Europe approximation


def _magnetic_midnight_offset_hours(lat: float, lon: float) -> float:
    """Hours after 23:00 local time that magnetic midnight falls at, derived
    from magnetic declination (declination degrees / 15 = hours)."""
    return get_magnetic_declination(lat, lon) / 15


def get_magnetic_midnight(lat: float, lon: float, date: datetime) -> str:
    """Returns local magnetic midnight as an "HH:MM" string, ~23:00 local plus
    a declination-derived offset."""
    midnight_hour = 23 + _magnetic_midnight_offset_hours(lat, lon)
    hour = int(midnight_hour) % 24
    minute = int(round((midnight_hour % 1) * 60))
    if minute == 60:
        minute = 0
        hour = (hour + 1) % 24
    return f"{hour:02d}:{minute:02d}"


def is_within_viewing_window(window: ViewingWindow, now: datetime) -> bool:
    """Whether `now` falls inside an already-computed `ViewingWindow`. `False`
    when the window is unset (e.g. polar day — no darkness at all)."""
    if window.start is None or window.end is None:
        return False
    return datetime.fromisoformat(window.start) <= now <= datetime.fromisoformat(window.end)


def get_optimal_viewing_window(lat: float, lon: float, date: datetime) -> ViewingWindow:
    """Loop hourly from 18:00 through 06:00 the next day to find the
    astronomical-night window, then intersect it with a +/-2h window around
    magnetic midnight. `date`'s date portion (in its own tzinfo, UTC if naive)
    anchors the search; only the calendar day is used."""
    day_start = datetime(date.year, date.month, date.day, tzinfo=date.tzinfo)

    dark_start = None
    dark_end = None
    for hour_offset in range(18, 31):  # 18:00 today -> 06:00 tomorrow
        check_time = day_start + timedelta(hours=hour_offset)
        night = is_astronomical_night(lat, lon, check_time)
        if night and dark_start is None:
            dark_start = check_time
        elif not night and dark_start is not None and dark_end is None:
            dark_end = check_time
            break

    if dark_start is None:
        # No darkness found in the window at all (e.g. polar day).
        return ViewingWindow(start=None, end=None)

    if dark_end is None:
        # Darkness persists through 06:00 (e.g. polar night) — cap at 08:00.
        dark_end = day_start + timedelta(days=1, hours=8)

    magnetic_midnight = day_start + timedelta(hours=23 + _magnetic_midnight_offset_hours(lat, lon))
    magnetic_window_start = magnetic_midnight - timedelta(hours=2)
    magnetic_window_end = magnetic_midnight + timedelta(hours=2)

    overlap_start = max(dark_start, magnetic_window_start)
    overlap_end = min(dark_end, magnetic_window_end)

    if overlap_start < overlap_end:
        return ViewingWindow(start=overlap_start.isoformat(), end=overlap_end.isoformat())

    # No overlap between darkness and the magnetic-midnight window — fall back
    # to reporting the plain astronomical-darkness period.
    return ViewingWindow(start=dark_start.isoformat(), end=dark_end.isoformat())
