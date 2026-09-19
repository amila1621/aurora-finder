"""Assembles the regional map's forecast set — one snapshot per offset in
`FORECAST_OFFSETS_HOURS`, reusing the exact same tick's "now" result for offset 0 and the
Kp-band approximation (`kp_latitude.py`) for every offset beyond that. See that module's
docstring for why: OVATION (the "now" data source) has no forecast horizon at all.

No extra external API calls: offset 0 reuses `now_map` (already computed this tick), and
`hourly_time_tags`/`per_location_clouds` are the SAME cloud-cover series
`regional_aurora/service.py::get_regional_scores` already fetched this tick for the "now"
score — passed in here rather than fetched again. Fetching it twice per tick used to trip
Open-Meteo's rate limit against itself (see `open_meteo_client.py`'s docstrings).
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from app.modules.astronomy.solar_position import is_astronomical_night
from app.modules.dashboard.schemas import KpForecastPoint
from app.modules.regional_aurora.kp_latitude import aurora_probability_from_kp_band
from app.modules.regional_aurora.locations import LOCATIONS
from app.modules.regional_aurora.schemas import (
    RegionalAuroraForecast,
    RegionalAuroraForecastSnapshot,
    RegionalAuroraMap,
)
from app.modules.regional_aurora.service import build_point
from app.modules.weather.open_meteo_client import nearest_hour_index

# Matches the Kp forecast's native ~3-hour NOAA resolution (finer steps add nothing real) and
# covers "the rest of tonight plus tomorrow night" — the realistic tourist planning horizon.
FORECAST_OFFSETS_HOURS: list[int] = [0, 3, 6, 9, 12, 15, 18, 21, 24]


def _nearest_kp(kp_forecast: list[KpForecastPoint], target: datetime, fallback_kp: float) -> float:
    if not kp_forecast:
        return fallback_kp

    best_kp = fallback_kp
    best_delta = None
    for point in kp_forecast:
        try:
            candidate = datetime.fromisoformat(point.time_tag.replace("Z", "+00:00"))
            if candidate.tzinfo is None:
                candidate = candidate.replace(tzinfo=UTC)
        except ValueError:
            continue
        delta = abs((candidate - target).total_seconds())
        if best_delta is None or delta < best_delta:
            best_delta = delta
            best_kp = point.kp
    return best_kp


async def get_regional_forecast(
    now_map: RegionalAuroraMap,
    kp_forecast: list[KpForecastPoint],
    fallback_kp: float,
    hourly_time_tags: list[str],
    per_location_clouds: list[list[float | None]],
) -> RegionalAuroraForecast:
    now = datetime.now(UTC)

    snapshots: list[RegionalAuroraForecastSnapshot] = [
        RegionalAuroraForecastSnapshot(
            hours_ahead=0,
            generated_at=now_map.generated_at,
            kp=now_map.kp,
            is_approximate=False,
            points=now_map.points,
        )
    ]

    for offset in FORECAST_OFFSETS_HOURS[1:]:
        target = now + timedelta(hours=offset)
        kp_at_offset = _nearest_kp(kp_forecast, target, fallback_kp)
        cloud_index = nearest_hour_index(hourly_time_tags, target)

        points = []
        for i, location in enumerate(LOCATIONS):
            probability = aurora_probability_from_kp_band(location["lat"], kp_at_offset)
            cloud_cover = None
            if cloud_index is not None and cloud_index < len(per_location_clouds[i]):
                cloud_cover = per_location_clouds[i][cloud_index]
            is_dark = is_astronomical_night(location["lat"], location["lon"], target)
            points.append(build_point(location, probability, cloud_cover, is_dark))

        snapshots.append(
            RegionalAuroraForecastSnapshot(
                hours_ahead=offset,
                generated_at=now,
                kp=kp_at_offset,
                is_approximate=True,
                points=points,
            )
        )

    return RegionalAuroraForecast(generated_at=now, snapshots=snapshots)
