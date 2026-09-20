"""Assembles the `Weather` schema object: try FMI first, fall back to
Open-Meteo, and compute `feels_like_c` server-side using the standard NWS
wind-chill / heat-index formulas (ported from
`ArcticDashboard/src/hooks/useWeatherData.js::calculateFeelsLikeTemperature`).
"""

import logging
from datetime import UTC, datetime, timedelta

from app.modules.dashboard.schemas import Weather
from app.modules.weather.fmi_client import WeatherReading, fetch_fmi
from app.modules.weather.open_meteo_client import fetch_open_meteo

logger = logging.getLogger(__name__)

_LAST_KNOWN_CLOUD_MAX_AGE = timedelta(hours=3)
_last_known_cloud: tuple[datetime, float] | None = None


def feels_like_c(temp_c: float, wind_speed_kmh: float, humidity_pct: float) -> float:
    """NWS wind-chill / heat-index "feels like" temperature, in Celsius.

    - Wind chill applies when temp <= 10C and wind > ~4.8 km/h (3 mph).
    - Heat index applies when temp >= 27C and humidity >= 40%.
    - Otherwise, a mild linear wind-cooling adjustment (matches the old
      ArcticDashboard "moderate temperatures" branch).
    """
    temp_f = temp_c * 9 / 5 + 32
    wind_mph = wind_speed_kmh * 0.621371

    if temp_c <= 10 and wind_speed_kmh > 4.8:
        wind_chill_f = (
            35.74
            + 0.6215 * temp_f
            - 35.75 * (wind_mph**0.16)
            + 0.4275 * temp_f * (wind_mph**0.16)
        )
        return (wind_chill_f - 32) * 5 / 9

    if temp_c >= 27 and humidity_pct >= 40:
        heat_index_f = (
            -42.379
            + 2.04901523 * temp_f
            + 10.14333127 * humidity_pct
            - 0.22475541 * temp_f * humidity_pct
            - 0.00683783 * temp_f * temp_f
            - 0.05481717 * humidity_pct * humidity_pct
            + 0.00122874 * temp_f * temp_f * humidity_pct
            + 0.00085282 * temp_f * humidity_pct * humidity_pct
            - 0.00000199 * temp_f * temp_f * humidity_pct * humidity_pct
        )
        return (heat_index_f - 32) * 5 / 9

    # Mild adjustment for moderate conditions — matches the old project's
    # "light wind cooling effect", capped at 2C.
    return temp_c - min(wind_speed_kmh * 0.1, 2.0)


def _round_int(value: float | None) -> int | None:
    return int(round(value)) if value is not None else None


async def _resolve_cloud_cover(
    reading: WeatherReading, source: str, lat: float, lon: float, timezone: str
) -> float | None:
    """Cloud cover drives the aurora score, and FMI's value (a manual-observation okta field) is
    intermittently absent — for over an hour at a time. Fall back to Open-Meteo's current value,
    then to the last known value (max 3h old) rather than reporting `None` for that one field."""
    global _last_known_cloud
    cloud = reading.cloud_cover_pct
    if cloud is None and source == "fmi":
        logger.info("FMI reported no cloud cover, using Open-Meteo for that field")
        cloud = (await fetch_open_meteo(lat, lon, timezone)).cloud_cover_pct

    now = datetime.now(UTC)
    if cloud is not None:
        _last_known_cloud = (now, cloud)
        return cloud
    if _last_known_cloud is not None and now - _last_known_cloud[0] <= _LAST_KNOWN_CLOUD_MAX_AGE:
        logger.info("No live cloud cover from any source, reusing last known value")
        return _last_known_cloud[1]
    return None


async def get_weather(lat: float, lon: float, city: str, timezone: str) -> Weather:
    """Try FMI first; fall back to Open-Meteo if FMI is unreachable or returns
    no temperature. `source` on the returned `Weather` reflects which upstream
    actually answered this tick (cloud cover alone may come from a fallback, see
    `_resolve_cloud_cover`)."""
    source = "fmi"
    reading = await fetch_fmi(lat, lon, city)
    if reading is None or reading.temperature_c is None:
        logger.info("FMI unavailable or incomplete for %s, falling back to Open-Meteo", city)
        source = "open_meteo"
        reading = await fetch_open_meteo(lat, lon, timezone)

    cloud_cover = await _resolve_cloud_cover(reading, source, lat, lon, timezone)
    return _build_weather(source, reading, cloud_cover)


def _build_weather(source: str, reading: WeatherReading, cloud_cover: float | None) -> Weather:
    feels_like = None
    if reading.temperature_c is not None:
        feels_like = feels_like_c(
            reading.temperature_c,
            reading.wind_speed_kmh or 0.0,
            reading.humidity_pct or 0.0,
        )

    return Weather(
        source=source,
        temperature_c=reading.temperature_c,
        feels_like_c=round(feels_like, 1) if feels_like is not None else None,
        cloud_cover_pct=_round_int(cloud_cover),
        humidity_pct=_round_int(reading.humidity_pct),
        wind_speed_kmh=reading.wind_speed_kmh,
        wind_direction_deg=_round_int(reading.wind_direction_deg),
        pressure_hpa=reading.pressure_hpa,
        visibility_m=_round_int(reading.visibility_m),
    )


async def get_weather_for_point(lat: float, lon: float) -> Weather:
    """Open-Meteo only, by coordinates — for any location other than the default one.

    Deliberately skips `get_weather`: its FMI backup query is pinned to the Rovaniemi station and
    would fill gaps with Rovaniemi's readings, and its last-known-cloud fallback is one global value
    that would leak between locations.
    """
    reading = await fetch_open_meteo(lat, lon, "auto")
    return _build_weather("open_meteo", reading, reading.cloud_cover_pct)
