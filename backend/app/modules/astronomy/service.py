"""Assembles the `Astronomy` schema object from the pure-math helpers in this
module. No network calls — `async def` purely to match the calling convention
of the other module services (space_weather, weather) for a uniform
aggregator in `scheduler_job.py`.
"""

from datetime import UTC, datetime

from app.modules.astronomy.darksky import get_dark_sky_info
from app.modules.astronomy.magnetic import get_magnetic_midnight, get_optimal_viewing_window
from app.modules.astronomy.moon import get_moon_phase
from app.modules.astronomy.solar_position import get_sun_elevation, get_twilight_type, is_astronomical_night
from app.modules.dashboard.schemas import Astronomy


async def get_astronomy(lat: float, lon: float, city: str, kp: float | None) -> Astronomy:
    now = datetime.now(UTC)

    return Astronomy(
        moon=get_moon_phase(now),
        sun_elevation_deg=round(get_sun_elevation(lat, lon, now), 2),
        twilight_type=get_twilight_type(lat, lon, now),
        is_astronomical_night=is_astronomical_night(lat, lon, now),
        magnetic_midnight_local=get_magnetic_midnight(lat, lon, now),
        optimal_viewing_window=get_optimal_viewing_window(lat, lon, now),
        dark_sky=get_dark_sky_info(kp, city),
    )
