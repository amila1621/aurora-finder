"""Weighted, deterministic site-comparison score for the regional aurora map.

Deliberately separate from `aurora/scorer.py::score_base()` — that formula
still governs the single Rovaniemi dashboard score (Kp + solar wind +
cloud). This one is specific to comparing many candidate sites against each
other on the map, fusing real per-location aurora probability, forecast
cloud cover, and light pollution. No AI involved.
"""

WEIGHT_AURORA_PROBABILITY = 0.5
WEIGHT_CLOUD_CLARITY = 0.35
WEIGHT_DARK_SKY = 0.15


def compute_site_score(
    aurora_probability_pct: float | None,
    cloud_cover_pct: float | None,
    light_pollution: float | None,
    is_dark: bool = True,
) -> int:
    """0-100. Missing inputs fall back to a neutral midpoint rather than
    zeroing out the whole score — matches `score_base()`'s existing
    "missing data degrades gracefully, never crashes or zeroes out" rule.

    `is_dark` is the one exception to that rule: it's not "missing data", it's a hard physical
    fact. `aurora_probability_pct` (OVATION/Kp-band) describes geomagnetic activity, not local
    visibility — the auroral oval can be very active directly overhead in broad daylight and
    still be completely invisible from the ground. So when `is_dark` is `False`, the site truly
    is not viewable right now regardless of how high probability/clarity/dark-sky scored, and
    the function short-circuits to 0 rather than blending it in as one more weighted factor.
    """
    if not is_dark:
        return 0

    probability_frac = (aurora_probability_pct if aurora_probability_pct is not None else 50) / 100
    cloud_clarity_frac = 1 - (cloud_cover_pct if cloud_cover_pct is not None else 50) / 100
    dark_sky_frac = 1 - (light_pollution if light_pollution is not None else 0.5)

    weighted = (
        WEIGHT_AURORA_PROBABILITY * probability_frac
        + WEIGHT_CLOUD_CLARITY * cloud_clarity_frac
        + WEIGHT_DARK_SKY * dark_sky_frac
    )
    total_weight = WEIGHT_AURORA_PROBABILITY + WEIGHT_CLOUD_CLARITY + WEIGHT_DARK_SKY

    return round(100 * weighted / total_weight)
