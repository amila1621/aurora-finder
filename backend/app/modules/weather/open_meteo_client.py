"""Fallback weather source: Open-Meteo (no API key required). Used when FMI is
unreachable or returns no usable data for the requested location."""

import logging
from datetime import UTC, datetime

import httpx

from app.modules.weather.fmi_client import WeatherReading

logger = logging.getLogger(__name__)

TIMEOUT_SECONDS = 10.0
OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

CURRENT_PARAMS = "temperature_2m,relative_humidity_2m,wind_speed_10m,wind_direction_10m,cloud_cover,pressure_msl,visibility"


async def fetch_open_meteo(lat: float, lon: float, timezone: str) -> WeatherReading:
    """Always returns a `WeatherReading` — this is already the last-resort
    fallback, so on failure it returns an all-`None` reading rather than `None`
    itself (there's nothing further for the caller to fall back to)."""
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": CURRENT_PARAMS,
        "timezone": timezone,
    }
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as http_client:
            resp = await http_client.get(OPEN_METEO_URL, params=params)
            resp.raise_for_status()
        data = resp.json()
        return _reading_from_current(data.get("current", {}))
    except Exception as e:
        logger.error("Open-Meteo fetch failed (both weather sources unavailable): %s", e)
        return WeatherReading()


def _reading_from_current(current: dict) -> WeatherReading:
    return WeatherReading(
        temperature_c=current.get("temperature_2m"),
        humidity_pct=current.get("relative_humidity_2m"),
        wind_speed_kmh=current.get("wind_speed_10m"),
        wind_direction_deg=current.get("wind_direction_10m"),
        pressure_hpa=current.get("pressure_msl"),
        cloud_cover_pct=current.get("cloud_cover"),
        visibility_m=current.get("visibility"),
    )


async def fetch_open_meteo_batch(locations: list[tuple[float, float]], timezone: str) -> list[WeatherReading]:
    """Fetches many locations in ONE request via Open-Meteo's comma-separated
    lat/lon batching, instead of one request per location — firing dozens of
    concurrent per-location requests (as the regional aurora map originally
    did) triggers Open-Meteo's rate limit (HTTP 429) well before 30 locations.
    Returns one `WeatherReading` per input location, in the same order;
    all-`None` readings for every location on total failure.
    """
    if not locations:
        return []

    params = {
        "latitude": ",".join(str(lat) for lat, _ in locations),
        "longitude": ",".join(str(lon) for _, lon in locations),
        "current": CURRENT_PARAMS,
        "timezone": timezone,
    }
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as http_client:
            resp = await http_client.get(OPEN_METEO_URL, params=params)
            resp.raise_for_status()
        data = resp.json()
        # A single-location query returns one object, not a list — normalize
        # so callers always get a list of one WeatherReading per location.
        entries = data if isinstance(data, list) else [data]
        return [_reading_from_current(entry.get("current", {})) for entry in entries]
    except Exception as e:
        logger.error("Open-Meteo batch fetch failed: %s", e)
        return [WeatherReading() for _ in locations]


def _average_cloud_cover_in_window(
    times: list[str], clouds: list[float | None], window_start: datetime, window_end: datetime
) -> float | None:
    in_window = [
        cloud
        for t, cloud in zip(times, clouds)
        # Requested with timezone=UTC, so Open-Meteo's naive "YYYY-MM-DDTHH:MM"
        # strings are UTC — attach tzinfo to compare against the (UTC-aware)
        # window bounds without raising on naive-vs-aware comparison.
        if cloud is not None and window_start <= datetime.fromisoformat(t).replace(tzinfo=UTC) <= window_end
    ]
    return sum(in_window) / len(in_window) if in_window else None


def nearest_hour_index(hourly_time_tags: list[str], target: datetime) -> int | None:
    """Index into an hourly array whose UTC timestamp is closest to `target`. `None` if the
    array is empty."""
    if not hourly_time_tags:
        return None
    best_index = 0
    best_delta = None
    for i, t in enumerate(hourly_time_tags):
        try:
            candidate = datetime.fromisoformat(t).replace(tzinfo=UTC)
        except ValueError:
            continue
        delta = abs((candidate - target).total_seconds())
        if best_delta is None or delta < best_delta:
            best_delta = delta
            best_index = i
    return best_index if best_delta is not None else None


async def fetch_cloud_cover_forecast_series(
    locations: list[tuple[float, float]],
) -> tuple[list[str], list[list[float | None]]]:
    """Batched hourly cloud-cover forecast, returned as raw per-hour arrays (NOT averaged
    into a single window value — see `average_cloud_cover_in_window_batch` for that, a pure
    reduction over this function's result). This is the ONE Open-Meteo cloud-cover network
    call per tick — both the regional map's "now" score and its forecast slider consume this
    same result rather than each fetching independently (see that function's docstring for
    why sharing one fetch matters here).

    Returns `(hourly_time_tags, per_location_hourly_cloud_cover)`: `hourly_time_tags` is the
    shared UTC hour axis (all locations share it since request params are identical);
    `per_location_hourly_cloud_cover[i]` is that location's hourly cloud-cover array, in the
    same order as `locations`. Empty/all-`None` on no locations or fetch failure.
    """
    if not locations:
        return [], []

    params = {
        "latitude": ",".join(str(lat) for lat, _ in locations),
        "longitude": ",".join(str(lon) for _, lon in locations),
        "hourly": "cloud_cover",
        "forecast_days": 2,
        "timezone": "UTC",
    }
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as http_client:
            resp = await http_client.get(OPEN_METEO_URL, params=params)
            resp.raise_for_status()
        data = resp.json()
        entries = data if isinstance(data, list) else [data]
        hourly_time_tags = entries[0].get("hourly", {}).get("time", []) if entries else []
        per_location = [entry.get("hourly", {}).get("cloud_cover", []) for entry in entries]
        return hourly_time_tags, per_location
    except Exception as e:
        logger.error("Open-Meteo hourly forecast series fetch failed: %s", e)
        return [], [[] for _ in locations]


def average_cloud_cover_in_window_batch(
    hourly_time_tags: list[str],
    per_location_clouds: list[list[float | None]],
    window_start: datetime | None,
    window_end: datetime | None,
) -> list[float | None]:
    """Reduces an ALREADY-FETCHED `fetch_cloud_cover_forecast_series` result to one
    window-averaged value per location (e.g. tonight's optimal viewing window) — a more
    meaningful "will it be clear when it matters" signal than instantaneous current cloud
    cover. No network call — pure reduction, so the caller decides when/whether to fetch.

    This used to be its own `fetch_...` function making its own Open-Meteo request. The
    regional map's "now" score and its forecast slider both need the identical underlying
    per-hour data (same locations, same 48h horizon) — fetching it twice per tick (once here,
    once for the forecast) was tripping Open-Meteo's rate limit against itself. Callers now
    fetch the series once (see `regional_aurora/service.py::get_regional_scores`) and share it
    between this function (for "now") and the forecast assembly (for future hours).

    Returns `None` per location if the window is unset (e.g. polar day — nothing to average)
    or the series itself is empty (fetch failed upstream).
    """
    if not per_location_clouds:
        return []
    if window_start is None or window_end is None or not hourly_time_tags:
        return [None for _ in per_location_clouds]

    return [
        _average_cloud_cover_in_window(hourly_time_tags, clouds, window_start, window_end)
        for clouds in per_location_clouds
    ]
