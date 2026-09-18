"""Fetches raw webcam JPEG frames over HTTP."""

import logging

import httpx

logger = logging.getLogger(__name__)

TIMEOUT_SECONDS = 5.0


async def fetch_webcam_frame(url: str) -> bytes | None:
    """GET the webcam's current JPEG image. Returns the raw bytes, or `None` on
    any failure/timeout. Webcams are flaky and slow — a short timeout and a
    `None` return (never a raised exception) keep one dead feed from blocking
    the whole snapshot tick.
    """
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as client:
            response = await client.get(url)
            response.raise_for_status()
            return response.content
    except Exception:
        logger.warning("failed to fetch webcam frame from %s", url, exc_info=True)
        return None
