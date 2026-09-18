"""Solar elevation / twilight calculation — pure math, no network calls.
Ported from `ArcticDashboard/src/utils/astronomicalCalculations.js`
(`getSunElevation`, `isAstronomicalNight`, `getTwilightInfo`).
"""

import math
from datetime import UTC, datetime
from typing import Literal

TwilightType = Literal["Daylight", "Civil", "Nautical", "Astronomical Night"]


def _to_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _day_of_year(dt: datetime) -> int:
    start_of_year = datetime(dt.year, 1, 1, tzinfo=dt.tzinfo)
    return (dt - start_of_year).days + 1


def get_sun_elevation(lat: float, lon: float, dt: datetime) -> float:
    """Solar elevation angle in degrees, via day-of-year -> declination -> hour
    angle -> spherical-trig elevation. `dt` is normalized to UTC before use."""
    dt = _to_utc(dt)
    day_of_year = _day_of_year(dt)

    declination_deg = 23.45 * math.sin(math.radians(360 * (284 + day_of_year) / 365))

    hours = dt.hour + dt.minute / 60 + lon / 15
    hour_angle_deg = 15 * (hours - 12)

    elevation_rad = math.asin(
        math.sin(math.radians(declination_deg)) * math.sin(math.radians(lat))
        + math.cos(math.radians(declination_deg))
        * math.cos(math.radians(lat))
        * math.cos(math.radians(hour_angle_deg))
    )
    return math.degrees(elevation_rad)


def is_astronomical_night(lat: float, lon: float, dt: datetime) -> bool:
    return get_sun_elevation(lat, lon, dt) < -18


def get_twilight_type(lat: float, lon: float, dt: datetime) -> TwilightType:
    """Bucket by elevation using boundaries 0 / -6 / -18. Note the schema only
    has 4 twilight buckets (no separate "Astronomical" vs "Night"), so the
    classic nautical (-6 to -12) and astronomical (-12 to -18) twilight bands
    are merged into a single "Nautical" bucket here, with "Astronomical Night"
    reserved for elevation < -18 (matching `is_astronomical_night`)."""
    elevation = get_sun_elevation(lat, lon, dt)
    if elevation > 0:
        return "Daylight"
    if elevation > -6:
        return "Civil"
    if elevation > -18:
        return "Nautical"
    return "Astronomical Night"
