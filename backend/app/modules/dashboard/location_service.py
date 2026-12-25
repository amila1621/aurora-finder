"""Dashboard snapshot for a location other than the default one (`GET /api/dashboard/at`).

Kp, solar wind, the Kp forecast and webcams are global, so they come from the tick's cached
snapshot. Only weather is location-specific and costs an upstream call, so that is what's cached
per grid cell; astronomy and the score are pure math and recomputed on every request, which keeps
them as fresh as the tick. The AI adjustment is never applied here — the score is `base_score`
alone (the same shape as "AI unavailable").
"""

import asyncio
import logging
import time
from collections import OrderedDict, deque

from app.core.config import settings
from app.modules.astronomy.service import get_astronomy
from app.modules.aurora.scorer import compute_aurora_score
from app.modules.dashboard.places import NEAREST_PLACE_MAX_KM, PLACES, nearest_place, place_id, snap_to_grid
from app.modules.dashboard.schemas import DashboardSnapshot, KeyFactor, Location, Weather
from app.modules.dashboard.tonight import LOW_LATITUDE_PROBABILITY, build_tonight
from app.modules.regional_aurora.kp_latitude import aurora_probability_from_kp_band
from app.modules.weather.service import get_weather_for_point

logger = logging.getLogger(__name__)

_MAX_CACHED_CELLS = 256

DEVICE_LOCATION_CITY = "Your location"


class LocationBusy(Exception):
    """Too many upstream weather fetches this minute; try again shortly."""


class UnknownPlace(Exception):
    """A place id that isn't one of the curated places."""


class LocationWeatherCache:
    """Bounded TTL cache of `Weather` per (lat, lon) cell, with one fetch in flight per cell and a
    global per-minute cap on upstream fetches."""

    def __init__(self, ttl_seconds: int, fetches_per_minute: int, max_cells: int = _MAX_CACHED_CELLS) -> None:
        self._ttl = ttl_seconds
        self._fetches_per_minute = fetches_per_minute
        self._max_cells = max_cells
        self._entries: OrderedDict[tuple[float, float], tuple[float, Weather]] = OrderedDict()
        self._locks: dict[tuple[float, float], asyncio.Lock] = {}
        self._fetch_times: deque[float] = deque()

    def _fresh(self, key: tuple[float, float]) -> Weather | None:
        entry = self._entries.get(key)
        if entry is not None and time.monotonic() - entry[0] < self._ttl:
            self._entries.move_to_end(key)
            return entry[1]
        return None

    def _reserve_fetch(self) -> None:
        now = time.monotonic()
        while self._fetch_times and now - self._fetch_times[0] >= 60:
            self._fetch_times.popleft()
        if len(self._fetch_times) >= self._fetches_per_minute:
            raise LocationBusy
        self._fetch_times.append(now)

    async def get(self, lat: float, lon: float) -> Weather:
        key = (lat, lon)
        cached = self._fresh(key)
        if cached is not None:
            return cached

        lock = self._locks.setdefault(key, asyncio.Lock())
        try:
            async with lock:
                # Someone else may have filled it while we waited for the lock.
                cached = self._fresh(key)
                if cached is not None:
                    return cached
                self._reserve_fetch()
                weather = await get_weather_for_point(lat, lon)
                # A failed fetch comes back all-None; don't pin that for a whole TTL.
                if weather.temperature_c is not None:
                    self._entries[key] = (time.monotonic(), weather)
                    while len(self._entries) > self._max_cells:
                        self._entries.popitem(last=False)
                return weather
        finally:
            if not lock.locked():
                self._locks.pop(key, None)


location_weather_cache = LocationWeatherCache(
    settings.LOCATION_WEATHER_TTL_SECONDS, settings.LOCATION_FETCH_LIMIT_PER_MINUTE
)


async def build_location_snapshot(
    base: DashboardSnapshot, lat: float, lon: float, city: str, *, light_city: str | None = None
) -> DashboardSnapshot:
    """`base` is the tick's snapshot (global data). For a browser location, `city` is a display
    label and `light_city` names the curated place whose light pollution and cloud forecast to use."""
    kp = base.space_weather.kp.value if base.space_weather.kp.value is not None else 0.0
    weather = await location_weather_cache.get(lat, lon)

    astronomy = await get_astronomy(lat, lon, light_city or city, kp)
    aurora = await compute_aurora_score(kp, base.space_weather.solar_wind, weather, ai_window_active=False)

    # Far enough south that the score is misleading on its own.
    if aurora_probability_from_kp_band(lat, kp) < LOW_LATITUDE_PROBABILITY:
        aurora.key_factors.append(
            KeyFactor(name="Far from the aurora oval", impact="negative", value=f"{abs(lat):.0f}° latitude")
        )

    return DashboardSnapshot(
        generated_at=base.generated_at,
        space_weather=base.space_weather,
        weather=weather,
        astronomy=astronomy,
        aurora=aurora,
        webcams=base.webcams,
        location=Location(lat=lat, lon=lon, city=city),
        tonight=build_tonight(
            base.space_weather.kp_forecast, astronomy.optimal_viewing_window, lat, light_city or city
        ),
    )


async def build_device_snapshot(base: DashboardSnapshot, lat: float, lon: float) -> DashboardSnapshot:
    """A browser-supplied location: snapped to the grid, light pollution borrowed from the nearest
    curated place if one is within NEAREST_PLACE_MAX_KM (else flagged as an estimate)."""
    lat, lon = snap_to_grid(lat, lon)
    place, km = nearest_place(lat, lon)
    near = km <= NEAREST_PLACE_MAX_KM

    snapshot = await build_location_snapshot(
        base, lat, lon, DEVICE_LOCATION_CITY, light_city=place["city"] if near else None
    )
    dark_sky = snapshot.astronomy.dark_sky
    if near:
        dark_sky.nearest_place = place["city"].split(",")[0]
        dark_sky.nearest_distance_km = round(km)
    else:
        dark_sky.estimated = True
    return snapshot


async def snapshot_for_selection(
    base: DashboardSnapshot, *, place: str | None = None, lat: float | None = None, lon: float | None = None
) -> DashboardSnapshot:
    """The snapshot for a viewer's chosen location: a curated `place` id, or browser `lat` + `lon`.
    The default place is `base` itself (the tick's snapshot, AI adjustment included). Raises
    `UnknownPlace` / `LocationBusy`; callers decide how loudly to fail."""
    if place is None:
        return await build_device_snapshot(base, lat, lon)
    if place not in PLACES:
        raise UnknownPlace(place)
    if place == place_id(settings.DEFAULT_CITY):
        return base
    loc = PLACES[place]
    return await build_location_snapshot(base, loc["lat"], loc["lon"], loc["city"])
