"""Confidence scoring + UI factor chips.

Ported from ArcticDashboard's `EnhancedAuroraPrediction.jsx`
(`calculateConfidenceScore` / `getKeyFactors`), consolidated to work off the
server-side `SolarWind` / `Weather` schemas instead of ad-hoc JS objects.
"""

from datetime import UTC, datetime

from app.modules.dashboard.schemas import KeyFactor, SolarWind, Weather

MIN_CONFIDENCE = 10
MAX_CONFIDENCE = 95


def calculate_confidence(
    kp: float | None,
    solar_wind: SolarWind,
    weather: Weather,
    now: datetime | None = None,
) -> int:
    """10-95 confidence score: data completeness + clear-cut readings +
    seasonal + time-of-day bonuses.
    """
    now = now or datetime.now(UTC)
    confidence = 50

    has_kp = kp is not None
    has_speed = solar_wind.speed is not None
    has_bz = solar_wind.bz is not None
    has_cloud = weather.cloud_cover_pct is not None
    if has_kp and has_speed and has_bz and has_cloud:
        confidence += 25

    # Strong / clear-cut readings are easier to have confidence in than
    # borderline ones.
    if has_kp and (kp >= 6 or kp <= 1):
        confidence += 10
    if has_bz and solar_wind.bz <= -8:
        confidence += 10

    # Equinox months — aurora visibility is seasonally better then, so
    # predictions in that window are more reliable.
    if now.month in (2, 3, 4, 9, 10, 11):
        confidence += 10

    # Hour of day — dark-sky hours are more predictable than daylight hours,
    # when there's nothing to see regardless of the score.
    hour = now.hour
    if hour >= 22 or hour <= 2:
        confidence += 5
    elif 6 <= hour <= 18:
        confidence -= 10

    return max(MIN_CONFIDENCE, min(MAX_CONFIDENCE, round(confidence)))


def get_key_factors(kp: float | None, solar_wind: SolarWind, weather: Weather) -> list[KeyFactor]:
    """Turn raw conditions into a handful of UI factor chips — not everything,
    just the most relevant few.
    """
    factors: list[KeyFactor] = []

    if kp is not None:
        if kp >= 5:
            factors.append(KeyFactor(name="High Kp index", impact="positive", value=f"Kp {kp:.1f}"))
        elif kp < 3:
            factors.append(KeyFactor(name="Low Kp index", impact="negative", value=f"Kp {kp:.1f}"))

    bz = solar_wind.bz
    if bz is not None:
        if bz <= -5:
            factors.append(KeyFactor(name="Southward Bz", impact="positive", value=f"{bz:.1f} nT"))
        elif bz > 0:
            factors.append(KeyFactor(name="Northward Bz", impact="negative", value=f"{bz:.1f} nT"))

    cloud_cover = weather.cloud_cover_pct
    if cloud_cover is not None:
        if cloud_cover < 30:
            factors.append(KeyFactor(name="Clear skies", impact="positive", value=f"{cloud_cover}%"))
        elif cloud_cover > 70:
            factors.append(KeyFactor(name="Heavy cloud cover", impact="negative", value=f"{cloud_cover}%"))

    speed = solar_wind.speed
    if speed is not None and speed > 500:
        factors.append(KeyFactor(name="Fast solar wind", impact="positive", value=f"{round(speed)} km/s"))

    density = solar_wind.density
    if density is not None and density > 10:
        factors.append(
            KeyFactor(name="High solar wind density", impact="positive", value=f"{density:.1f} p/cm³")
        )

    return factors[:5]
