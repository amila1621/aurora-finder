"""NOAA OVATION aurora probability grid — real per-location aurora
probability, sampled at each of our candidate towns, instead of relying on
one shared Kp scalar for every location.

Free, no API key, same NOAA SWPC family already used in
`space_weather/client.py`. The grid refreshes roughly hourly, so results are
cached in-memory for `CACHE_TTL_SECONDS` rather than refetched every ~50s
tick — the same "don't hammer a free API for data that barely changes"
principle behind `weather/open_meteo_client.py::fetch_open_meteo_batch`.
"""

import logging
import time

import httpx

logger = logging.getLogger(__name__)

TIMEOUT_SECONDS = 15.0
OVATION_URL = "https://services.swpc.noaa.gov/json/ovation_aurora_latest.json"
CACHE_TTL_SECONDS = 15 * 60

_cache: dict[tuple[int, int], int] | None = None
_cache_fetched_at: float = 0.0


def _grid_to_lookup(coordinates: list[list[float]]) -> dict[tuple[int, int], int]:
    """The grid is confirmed integer-degree-stepped (`[lon, lat, probability]`
    triples), so an exact dict keyed by rounded (lon, lat) is a correct O(1)
    lookup — no nearest-neighbor search needed."""
    return {(round(lon), round(lat)): int(prob) for lon, lat, prob in coordinates}


async def _get_lookup() -> dict[tuple[int, int], int]:
    global _cache, _cache_fetched_at
    now = time.monotonic()
    if _cache is not None and (now - _cache_fetched_at) < CACHE_TTL_SECONDS:
        return _cache

    try:
        async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as http_client:
            resp = await http_client.get(OVATION_URL)
            resp.raise_for_status()
        data = resp.json()
        _cache = _grid_to_lookup(data["coordinates"])
        _cache_fetched_at = now
    except Exception as e:
        logger.warning("OVATION fetch failed: %s", e)
        if _cache is None:
            _cache = {}
    return _cache


def _lon_to_grid_key(lon: float) -> int:
    """Grid longitudes are 0-360; our locations are stored as -180..180."""
    return round(lon % 360)


async def get_probabilities(locations: list[dict]) -> list[int | None]:
    """Returns one aurora probability (0-100) per input location, in order,
    or `None` per-location if the grid is unavailable."""
    lookup = await _get_lookup()
    if not lookup:
        return [None] * len(locations)
    return [lookup.get((_lon_to_grid_key(loc["lon"]), round(loc["lat"]))) for loc in locations]
