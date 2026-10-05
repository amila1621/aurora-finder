"""Deterministic aurora score heuristic — the ONE canonical formula.

ArcticDashboard (the predecessor project) had 3-4 independently-implemented,
numerically-different aurora scoring formulas scattered across its frontend
(`useWeatherData.js`, `claudeAI.js`, `dataCollectionService.js`,
`EnhancedAuroraPrediction.jsx`) — a heuristic score and an AI score that
disagreed with each other. This module is the replacement: `score_base()` is
always authoritative and deterministic; the optional AI call in
`ai_enhancer.py` only ever produces a small bounded *adjustment* on top of it,
never a second competing number.
"""

from app.modules.aurora import confidence as confidence_mod
from app.modules.aurora.ai_enhancer import get_ai_adjustment
from app.modules.dashboard.schemas import AuroraScore, SolarWind, Weather


def tiered(value: float | None, tiers: dict[float, int], default: int = 0) -> int:
    """Return the points for the highest threshold that `value` meets or exceeds.

    `tiers` maps threshold -> points. Thresholds are checked from highest to
    lowest (so callers can list them in any order). Returns `default` if
    `value` is `None` or doesn't meet/exceed any threshold.
    """
    if value is None:
        return default
    for threshold in sorted(tiers.keys(), reverse=True):
        if value >= threshold:
            return tiers[threshold]
    return default


def score_base(
    kp: float,
    solar_wind_speed: float | None,
    solar_wind_bz: float | None,
    solar_wind_density: float | None,
    cloud_cover_pct: float,
) -> int:
    """Deterministic 0-100 heuristic from Kp, solar wind, and cloud cover.

    Missing solar wind speed/density/bz are treated as zero contribution, not
    a crash — space weather feeds are flaky and this must never blow up a
    snapshot tick.
    """
    kp_component = tiered(kp, {7: 50, 5: 42, 4: 34, 3: 24, 2: 14, 1: 8}, default=3)  # max 50
    wind_component = (
        tiered(solar_wind_speed, {600: 8, 500: 6, 450: 4, 400: 2}, default=0)  # max 8
        # Southward Bz is the real short-term driver of dayside reconnection — weighted above
        # speed/density since it swings faster than Kp (a lagging 3h index) can track.
        + tiered(-(solar_wind_bz or 0), {10: 18, 5: 13, 0: 7}, default=0)  # southward Bz, max 18
        + tiered(solar_wind_density, {15: 4, 10: 3, 5: 1}, default=0)  # max 4
    )  # max 30
    cloud_component = max(0, (100 - cloud_cover_pct) * 0.2)  # max 20
    return round(min(100, kp_component + wind_component + cloud_component))


async def compute_aurora_score(
    kp: float, solar_wind: SolarWind, weather: Weather, ai_window_active: bool = True
) -> AuroraScore:
    """Top-level entry point for the aurora module: base heuristic + confidence
    + optional bounded AI adjustment, assembled into the canonical `AuroraScore`.

    `ai_window_active` just gates whether the AI call is attempted at all — this module has
    no notion of viewing windows or account tiers. `scheduler_job.py` now always passes the
    default `True` (premium accounts get the AI adjustment around the clock); the free/premium
    split happens downstream in `dashboard/service.py::build_free_snapshot_dict`, which knocks
    free-tier snapshots back to the base score outside the optimal viewing window. When the AI
    call isn't attempted (or fails/times out), this behaves like AI being unavailable:
    adjustment 0, no rationale.
    """
    cloud_cover = weather.cloud_cover_pct if weather.cloud_cover_pct is not None else 50

    base = score_base(
        kp=kp,
        solar_wind_speed=solar_wind.speed,
        solar_wind_bz=solar_wind.bz,
        solar_wind_density=solar_wind.density,
        cloud_cover_pct=cloud_cover,
    )
    conf = confidence_mod.calculate_confidence(kp, solar_wind, weather)
    factors = confidence_mod.get_key_factors(kp, solar_wind, weather)

    if ai_window_active:
        adjustment, rationale = await get_ai_adjustment(base, conf, kp, solar_wind, weather)
    else:
        adjustment, rationale = 0, None
    # A non-null rationale is only ever set alongside a successful AI call (see
    # ai_enhancer._parse_adjustment) — absence of the client, a timeout, an API
    # error, or an unparseable response all collapse to (0, None). That makes
    # "rationale is not None" an accurate proxy for "the AI adjustment actually
    # ran this tick", independent of whether the model happened to suggest 0.
    ai_available = rationale is not None

    final_score = max(0, min(100, base + adjustment))

    return AuroraScore(
        score=final_score,
        base_score=base,
        ai_adjustment=adjustment,
        ai_available=ai_available,
        ai_rationale=rationale,
        confidence=conf,
        key_factors=factors,
    )
