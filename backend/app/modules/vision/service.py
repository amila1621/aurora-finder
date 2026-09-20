"""Concurrent fetch+analyze pipeline that turns webcam configs into
`WebcamObservation`s for the dashboard snapshot.
"""

import asyncio
import logging
from datetime import UTC, datetime

from app.modules.astronomy.solar_position import get_sun_elevation
from app.modules.dashboard.schemas import WebcamObservation
from app.modules.vision.analyzer import analyze_frame
from app.modules.vision.webcam_client import fetch_webcam_frame

logger = logging.getLogger(__name__)

# The colour heuristic only means something on a dark sky: a daytime frame full of green trees or blue sky
# would score as aurora. Skip analysis until the sun is this far below the horizon at the camera.
MAX_SUN_ELEVATION_DEG = -6.0


def _too_bright(webcam: dict, now: datetime) -> bool:
    """True when the camera has a position and the sun is too high there to see aurora. Cameras without
    `lat`/`lon` are never gated."""
    lat, lon = webcam.get("lat"), webcam.get("lon")
    if lat is None or lon is None:
        return False
    return get_sun_elevation(lat, lon, now) > MAX_SUN_ELEVATION_DEG


async def _observe_one(webcam: dict, now: datetime) -> WebcamObservation:
    webcam_id = webcam["id"]
    try:
        if _too_bright(webcam, now):
            # Same shape as an unreachable feed: no detection data this tick, and no fetch spent on it.
            return WebcamObservation(id=webcam_id, aurora_probability=None, detected_colors=[], confidence=None)

        frame = await fetch_webcam_frame(webcam["url"])
        if frame is None:
            return WebcamObservation(id=webcam_id, aurora_probability=None, detected_colors=[], confidence=None)

        result = analyze_frame(frame)
        return WebcamObservation(
            id=webcam_id,
            aurora_probability=result["score"],
            detected_colors=result["detected_colors"],
            confidence=result["confidence"],
        )
    except Exception:
        # Decode/analysis failures (corrupt image, etc.) must degrade the same
        # way an unreachable webcam does — never drop the entry or crash the tick.
        logger.warning("webcam analysis failed for %s", webcam_id, exc_info=True)
        return WebcamObservation(id=webcam_id, aurora_probability=None, detected_colors=[], confidence=None)


async def get_webcam_observations(webcams: list[dict], now: datetime | None = None) -> list[WebcamObservation]:
    """Fetch + analyze every `"image"`-type webcam concurrently, skipping any whose sky is still bright.

    `"iframe"`-type webcams (display-only embeds) are skipped entirely — there's
    no raw frame to analyze for them, so no `WebcamObservation` is emitted.
    """
    image_webcams = [w for w in webcams if w.get("type") == "image"]
    if not image_webcams:
        return []
    now = now or datetime.now(UTC)
    return list(await asyncio.gather(*(_observe_one(w, now) for w in image_webcams)))
