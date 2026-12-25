"""Phase 2 integration point: one tick = fetch every module's live data,
score, cache, persist, broadcast. Wired into the scheduler from `app.main`.
"""

import asyncio
import json
import logging
from datetime import UTC, datetime

from app.core.cache import cache, regional_cache, regional_forecast_cache
from app.core.config import settings
from app.core.db import async_session_factory
from app.core.websocket_manager import manager
from app.modules.astronomy.magnetic import is_within_viewing_window
from app.modules.astronomy.service import get_astronomy
from app.modules.aurora.scorer import compute_aurora_score
from app.modules.dashboard.schemas import DashboardSnapshot, Location
from app.modules.dashboard.service import build_free_snapshot_dict
from app.modules.dashboard.tonight import build_tonight
from app.modules.history.repository import insert_snapshot, insert_webcam_observations
from app.modules.regional_aurora.forecast_service import get_regional_forecast
from app.modules.regional_aurora.service import get_regional_scores
from app.modules.space_weather.service import get_space_weather
from app.modules.vision.service import get_webcam_observations
from app.modules.vision.webcam_config import WEBCAMS
from app.modules.weather.service import get_weather

logger = logging.getLogger(__name__)

# Rovaniemi timezone — matches DEFAULT_LAT/LON/CITY (the tick only ever serves the default location).
_DEFAULT_TIMEZONE = "Europe/Helsinki"


async def run_tick() -> None:
    lat, lon, city = settings.DEFAULT_LAT, settings.DEFAULT_LON, settings.DEFAULT_CITY

    space_weather_task = asyncio.create_task(get_space_weather())
    weather_task = asyncio.create_task(get_weather(lat, lon, city, _DEFAULT_TIMEZONE))
    webcams_task = asyncio.create_task(get_webcam_observations(WEBCAMS))

    space_weather = await space_weather_task
    weather = await weather_task

    kp_value = space_weather.kp.value if space_weather.kp.value is not None else 0.0

    # Astronomy is pure local math (no network call), so computing it before
    # kicking off the AI-touching tasks below costs no meaningful tick latency.
    astronomy = await get_astronomy(lat, lon, city, kp_value)

    # The aurora score's Claude adjustment is attempted every tick (premium accounts get it
    # around the clock, not just during the optimal viewing window) but the actual API call is
    # throttled to once per AI_ADJUSTMENT_INTERVAL_SECONDS in ai_enhancer. `ai_window_active` is
    # still computed here — it's what `build_free_snapshot_dict` uses to knock free-tier
    # snapshots back down to the base score outside the window, same as AI being unavailable.
    # The regional map has no AI call at all — every factor there is a deterministic lookup
    # (see regional_aurora/service.py).
    ai_window_active = is_within_viewing_window(astronomy.optimal_viewing_window, datetime.now(UTC))

    regional_task = asyncio.create_task(get_regional_scores(kp_value, astronomy.optimal_viewing_window))
    aurora = await compute_aurora_score(kp_value, space_weather.solar_wind, weather)
    webcams = await webcams_task
    regional_map, regional_hourly_time_tags, regional_per_location_clouds = await regional_task
    await regional_cache.set(regional_map.model_dump(mode="json"))

    # Forecast reuses this tick's already-fetched Kp forecast, the just-computed "now" map,
    # AND the cloud-cover series get_regional_scores already fetched above — no extra
    # NOAA/Open-Meteo calls (fetching cloud cover twice per tick used to trip Open-Meteo's
    # rate limit against itself). Runs concurrently with the rest of the tick below.
    forecast_task = asyncio.create_task(
        get_regional_forecast(
            regional_map,
            space_weather.kp_forecast,
            kp_value,
            regional_hourly_time_tags,
            regional_per_location_clouds,
        )
    )

    snapshot = DashboardSnapshot(
        generated_at=datetime.now(UTC),
        space_weather=space_weather,
        weather=weather,
        astronomy=astronomy,
        aurora=aurora,
        webcams=webcams,
        location=Location(lat=lat, lon=lon, city=city),
        # Reads the cloud series that regional_task has just fetched.
        tonight=build_tonight(space_weather.kp_forecast, astronomy.optimal_viewing_window, lat, city),
    )

    await cache.set(snapshot.model_dump(mode="json"))

    async with async_session_factory() as session:
        await insert_snapshot(session, snapshot)
        if webcams:
            await insert_webcam_observations(session, snapshot.generated_at, webcams)

    premium_json = snapshot.model_dump_json()
    free_json = json.dumps(build_free_snapshot_dict(snapshot.model_dump(mode="json"), ai_window_active))
    await manager.broadcast(premium_message=premium_json, free_message=free_json)

    regional_forecast = await forecast_task
    await regional_forecast_cache.set(regional_forecast.model_dump(mode="json"))
    logger.info(
        "tick complete: kp=%s aurora_score=%s weather_source=%s clients=%d",
        kp_value, aurora.score, weather.source, manager.connection_count,
    )
