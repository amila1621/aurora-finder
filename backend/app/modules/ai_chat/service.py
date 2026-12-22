"""Server-side Claude proxy for the dashboard chat panel.

Replaces ArcticDashboard's `AIChatPanel.jsx`, which called
`https://api.anthropic.com/v1/messages` directly from the browser with no API
key header — it never actually worked. This does the same conversation
server-side, with the key held only in the backend.
"""

import logging

from app.core.ai_client import get_ai_client
from app.modules.space_weather.bz import describe_bz

logger = logging.getLogger(__name__)

MODEL = "claude-haiku-4-5-20251001"
MAX_TOKENS = 300

UNAVAILABLE_MESSAGE = "AI chat is currently unavailable."
ERROR_MESSAGE = "Sorry, I couldn't process that right now. Please try again in a moment."

SYSTEM_PROMPT_BASE = (
    "You are the Aurora Finder assistant — an Arctic weather and aurora forecast "
    "expert helping travelers decide whether and when to go aurora hunting. "
    "Be concise, friendly, and specific to the conditions given. If you don't "
    "have live conditions data, say so and answer generally."
)


async def get_chat_reply(message: str, snapshot: dict | None) -> str:
    client = get_ai_client()
    if client is None:
        return UNAVAILABLE_MESSAGE

    system_prompt = _build_system_prompt(snapshot)

    try:
        response = await client.messages.create(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            system=system_prompt,
            messages=[{"role": "user", "content": message}],
        )
        blocks = response.content or []
        text = "".join(getattr(b, "text", "") for b in blocks).strip()
        return text or ERROR_MESSAGE
    except Exception:
        logger.exception("ai_chat reply failed")
        return ERROR_MESSAGE


def _describe_location(location: dict) -> str:
    city = location.get("city", "the current location")
    lat, lon = location.get("lat"), location.get("lon")
    if lat is None or lon is None:
        return city
    return f"{city} (lat {lat:.2f}, lon {lon:.2f})"


def _build_system_prompt(snapshot: dict | None) -> str:
    if not snapshot:
        return SYSTEM_PROMPT_BASE + "\n\nNo live conditions snapshot is available right now."

    location = snapshot.get("location") or {}
    space_weather = snapshot.get("space_weather") or {}
    weather = snapshot.get("weather") or {}
    aurora = snapshot.get("aurora") or {}
    solar_wind = space_weather.get("solar_wind") or {}
    kp = (space_weather.get("kp") or {}).get("value")

    context = f"""

Current conditions in {_describe_location(location)}:
- Aurora score: {aurora.get("score")}/100 (confidence {aurora.get("confidence")}/100)
- Kp index: {kp}
- Solar wind: speed {solar_wind.get("speed")} km/s, Bz {describe_bz(solar_wind.get("bz"))}, density {solar_wind.get("density")} p/cm3
- Cloud cover: {weather.get("cloud_cover_pct")}%
- Temperature: {weather.get("temperature_c")}°C (feels like {weather.get("feels_like_c")}°C)
- Wind: {weather.get("wind_speed_kmh")} km/h
"""
    return SYSTEM_PROMPT_BASE + context
