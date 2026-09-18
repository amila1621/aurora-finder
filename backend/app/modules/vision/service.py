"""Concurrent fetch+analyze pipeline that turns webcam configs into
`WebcamObservation`s for the dashboard snapshot.
"""

import asyncio
import logging

from app.modules.dashboard.schemas import WebcamObservation
from app.modules.vision.analyzer import analyze_frame
from app.modules.vision.webcam_client import fetch_webcam_frame

logger = logging.getLogger(__name__)


async def _observe_one(webcam: dict) -> WebcamObservation:
    webcam_id = webcam["id"]
    try:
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


async def get_webcam_observations(webcams: list[dict]) -> list[WebcamObservation]:
    """Fetch + analyze every `"image"`-type webcam concurrently.

    `"iframe"`-type webcams (display-only embeds) are skipped entirely — there's
    no raw frame to analyze for them, so no `WebcamObservation` is emitted.
    """
    image_webcams = [w for w in webcams if w.get("type") == "image"]
    if not image_webcams:
        return []
    return list(await asyncio.gather(*(_observe_one(w) for w in image_webcams)))
