"""Moon phase calculation — pure math, no network calls. Ported from
`ArcticDashboard/src/utils/astronomicalCalculations.js::getMoonPhase`.
"""

import math
from datetime import UTC, datetime

from app.modules.dashboard.schemas import MoonInfo

SYNODIC_MONTH_DAYS = 29.53058867
KNOWN_NEW_MOON = datetime(2000, 1, 6, 18, 14, tzinfo=UTC)

# (upper bound, name) — phase is checked in order, first match wins.
_PHASE_NAME_THRESHOLDS: list[tuple[float, str]] = [
    (0.0625, "New"),
    (0.1875, "Waxing Crescent"),
    (0.3125, "First Quarter"),
    (0.4375, "Waxing Gibbous"),
    (0.5625, "Full"),
    (0.6875, "Waning Gibbous"),
    (0.8125, "Last Quarter"),
    (1.0, "Waning Crescent"),
]


def _phase_name(phase: float) -> str:
    for threshold, name in _PHASE_NAME_THRESHOLDS:
        if phase < threshold:
            return name
    return "Waning Crescent"


def get_moon_phase(date: datetime) -> MoonInfo:
    """`date` may be naive (treated as UTC) or timezone-aware."""
    if date.tzinfo is None:
        date = date.replace(tzinfo=UTC)

    days_since_known_new = (date - KNOWN_NEW_MOON).total_seconds() / 86400
    phase = (days_since_known_new % SYNODIC_MONTH_DAYS) / SYNODIC_MONTH_DAYS

    illumination_pct = round((1 - math.cos(phase * 2 * math.pi)) * 50)

    return MoonInfo(
        phase_name=_phase_name(phase),
        illumination_pct=illumination_pct,
        phase=round(phase, 4),
    )
