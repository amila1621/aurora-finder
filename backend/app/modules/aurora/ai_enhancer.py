"""Optional, bounded AI adjustment on top of the deterministic aurora score.

This NEVER produces a second competing score — only a small `[-10, 10]`
nudge plus a one-line rationale, or `(0, None)` if AI isn't configured/available.
Must never raise: any failure here degrades to "no adjustment" rather than
breaking the aurora score (and therefore the whole dashboard snapshot).
"""

import asyncio
import json
import logging
import time

from app.core.ai_client import get_ai_client
from app.core.config import settings
from app.modules.dashboard.schemas import SolarWind, Weather
from app.modules.space_weather.bz import describe_bz

logger = logging.getLogger(__name__)

MODEL = "claude-haiku-4-5-20251001"
MAX_TOKENS = 150
TIMEOUT_SECONDS = 2.0
MIN_ADJUSTMENT = -10
MAX_ADJUSTMENT = 10


# Last successful (monotonic timestamp, adjustment, rationale). The nudge is one global value shared
# by every viewer, so the Claude call runs at most once per AI_ADJUSTMENT_INTERVAL_SECONDS and the
# ticks in between reuse it — the base score underneath still updates every tick.
_last_result: tuple[float, int, str | None] | None = None


def reset_cache() -> None:
    global _last_result
    _last_result = None


async def get_ai_adjustment(
    base_score: int,
    confidence: int,
    kp: float,
    solar_wind: SolarWind,
    weather: Weather,
) -> tuple[int, str | None]:
    global _last_result
    now = time.monotonic()
    if _last_result is not None and now - _last_result[0] < settings.AI_ADJUSTMENT_INTERVAL_SECONDS:
        return _last_result[1], _last_result[2]

    adjustment, rationale = await _request_adjustment(base_score, confidence, kp, solar_wind, weather)
    # Only a successful call is cached (a rationale is only ever set alongside one — see
    # _parse_adjustment), so a failure or missing key is retried on the next tick.
    if rationale is not None:
        _last_result = (now, adjustment, rationale)
    return adjustment, rationale


async def _request_adjustment(
    base_score: int,
    confidence: int,
    kp: float,
    solar_wind: SolarWind,
    weather: Weather,
) -> tuple[int, str | None]:
    client = get_ai_client()
    if client is None:
        return 0, None

    prompt = _build_prompt(base_score, confidence, kp, solar_wind, weather)

    try:
        response = await asyncio.wait_for(
            client.messages.create(
                model=MODEL,
                max_tokens=MAX_TOKENS,
                messages=[{"role": "user", "content": prompt}],
            ),
            timeout=TIMEOUT_SECONDS,
        )
    except Exception:
        logger.warning("aurora AI adjustment call failed", exc_info=True)
        return 0, None

    text = _extract_text(response)
    return _parse_adjustment(text)


def _extract_text(response) -> str:
    try:
        blocks = response.content or []
        return "".join(getattr(b, "text", "") for b in blocks)
    except Exception:
        return ""


def _build_prompt(base_score: int, confidence: int, kp: float, solar_wind: SolarWind, weather: Weather) -> str:
    return f"""You are refining an aurora visibility score for a forecast dashboard.
A deterministic heuristic already computed a base score of {base_score}/100
(confidence {confidence}/100) from these inputs:
- Kp index: {kp}
- Solar wind speed: {solar_wind.speed} km/s
- Solar wind Bz (10-minute average): {describe_bz(solar_wind.bz)}
- Solar wind density: {solar_wind.density} p/cm3
- Cloud cover: {weather.cloud_cover_pct}%

If you see something the heuristic under- or over-weighted, suggest a small
adjustment. Respond with ONLY a JSON object and nothing else:
{{"adjustment": <integer between -10 and 10>, "rationale": "<one sentence>"}}"""


def _parse_adjustment(text: str) -> tuple[int, str | None]:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if "\n" in cleaned:
            cleaned = cleaned.split("\n", 1)[1]

    try:
        data = json.loads(cleaned)
        adjustment = int(data["adjustment"])
        rationale = data.get("rationale")
        if not isinstance(rationale, str) or not rationale.strip():
            raise ValueError("missing/invalid rationale")
        adjustment = max(MIN_ADJUSTMENT, min(MAX_ADJUSTMENT, adjustment))
        return adjustment, rationale.strip()
    except Exception:
        logger.warning("could not parse aurora AI adjustment response: %r", text)
        return 0, None
