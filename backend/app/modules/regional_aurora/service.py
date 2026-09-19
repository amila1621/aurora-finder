"""Assembles a `RegionalAuroraMap`: a real, per-location site score for each
discovered place (see locations.py), fusing three independent factors:

1. Auroral oval position — NOAA OVATION probability sampled at each location
   (`ovation_client.py`), instead of one shared Kp scalar for every town.
2. Cloud cover forecast during tonight's optimal viewing window
   (`weather/open_meteo_client.py::fetch_cloud_cover_forecast_series`, reduced via
   `average_cloud_cover_in_window_batch`).
3. Light pollution — real data once `scripts/build_light_pollution.py` has
   been run locally (`light_pollution.py`); `None`/neutral until then.

All three are deterministic data lookups — no AI/LLM involved. See
`site_score.py` for the weighted formula. This intentionally does NOT reuse
`aurora/scorer.py::score_base()` (which still governs the single-location
dashboard) — comparing many sites against each other is a different problem
from scoring one fixed location.

"Which location is best" is left for the frontend to derive from `points`
(max by `score`) rather than computed here — an AI-generated narrative used
to live in this spot, but once every score is already broken down into
visible factors (probability/cloud/light pollution), a sentence restating
"X is best because Y" added cost and a failure surface without adding
information the UI didn't already show.
"""

import asyncio
from datetime import UTC, datetime

from app.modules.astronomy.solar_position import is_astronomical_night
from app.modules.dashboard.schemas import ViewingWindow
from app.modules.regional_aurora.light_pollution import LIGHT_POLLUTION
from app.modules.regional_aurora.locations import LOCATIONS
from app.modules.regional_aurora.ovation_client import get_probabilities
from app.modules.regional_aurora.schemas import RegionalAuroraMap, RegionalAuroraPoint
from app.modules.regional_aurora.site_score import compute_site_score
from app.modules.weather.open_meteo_client import (
    average_cloud_cover_in_window_batch,
    fetch_cloud_cover_forecast_series,
)


def build_point(
    location: dict, aurora_probability: int | None, cloud_cover: float | None, is_dark: bool = True
) -> RegionalAuroraPoint:
    light_pollution = LIGHT_POLLUTION.get(location["city"])

    score = compute_site_score(
        aurora_probability_pct=aurora_probability,
        cloud_cover_pct=cloud_cover,
        light_pollution=light_pollution,
        is_dark=is_dark,
    )

    return RegionalAuroraPoint(
        city=location["city"],
        lat=location["lat"],
        lon=location["lon"],
        score=score,
        aurora_probability=aurora_probability,
        cloud_cover_pct=round(cloud_cover) if cloud_cover is not None else None,
        light_pollution=light_pollution,
        is_dark=is_dark,
    )


async def get_regional_scores(
    kp: float, viewing_window: ViewingWindow | None
) -> tuple[RegionalAuroraMap, list[str], list[list[float | None]]]:
    """Returns `(map, hourly_time_tags, per_location_clouds)` — the last two are the raw
    cloud-cover series this call already fetched, handed back so the caller (`scheduler_job.py`)
    can pass them into `forecast_service.get_regional_forecast` without a second Open-Meteo
    request for the same 48h/same-locations data."""
    window_start = datetime.fromisoformat(viewing_window.start) if viewing_window and viewing_window.start else None
    window_end = datetime.fromisoformat(viewing_window.end) if viewing_window and viewing_window.end else None

    locations = [(loc["lat"], loc["lon"]) for loc in LOCATIONS]
    probabilities, (hourly_time_tags, per_location_clouds) = await asyncio.gather(
        get_probabilities(LOCATIONS),
        fetch_cloud_cover_forecast_series(locations),
    )
    cloud_covers = average_cloud_cover_in_window_batch(hourly_time_tags, per_location_clouds, window_start, window_end)

    now = datetime.now(UTC)
    points = [
        build_point(loc, probability, cloud_cover, is_astronomical_night(loc["lat"], loc["lon"], now))
        for loc, probability, cloud_cover in zip(LOCATIONS, probabilities, cloud_covers)
    ]

    regional_map = RegionalAuroraMap(generated_at=now, kp=kp, points=points)
    return regional_map, hourly_time_tags, per_location_clouds
