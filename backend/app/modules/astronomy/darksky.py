"""Dark-sky / Bortle-scale visibility estimate — pure logic, no network calls.
Ported from the dark-sky heuristics implicit in the old ArcticDashboard
project's v1 scope (Kp -> required darkness). Local Bortle now comes from
real VIIRS-derived light-pollution data (see `_bortle_from_light_pollution`)
for any city in `regional_aurora/data/light_pollution.json`; only falls back
to a name-based guess for places outside that dataset.
"""

from app.modules.dashboard.schemas import DarkSkyInfo
from app.modules.regional_aurora.light_pollution import LIGHT_POLLUTION

# Kp -> maximum Bortle class under which the aurora is still expected to be
# visible. Higher Kp pushes aurora activity further south and brighter, so it
# tolerates worse (higher-numbered, brighter) sky conditions. Checked in
# descending Kp order, first match wins.
_KP_REQUIRED_BORTLE_THRESHOLDS: list[tuple[float, int]] = [
    (7.0, 9),
    (6.0, 8),
    (5.0, 7),
    (4.0, 6),
    (3.0, 5),
    (2.0, 4),
    (0.0, 3),
]


def _required_bortle_for_kp(kp: float | None) -> int:
    effective_kp = kp if kp is not None else 0.0
    for threshold, bortle in _KP_REQUIRED_BORTLE_THRESHOLDS:
        if effective_kp >= threshold:
            return bortle
    return 3


# Rescales this app's own relative light-pollution score (0 = darkest, 1 =
# brightest among the Finnish Lapland towns in `regional_aurora/data/places.json`,
# derived from real VIIRS nighttime-lights radiance — see
# `scripts/build_light_pollution.py`) onto a small, defensible Bortle range:
# 3 (genuinely dark rural/wilderness sky) for the darkest candidate up to 6
# (bright suburban/small-city sky) for the brightest. None of these towns are
# true urban cores, so this deliberately doesn't stretch to Bortle 7-9 — it's
# a relative rescaling of one region's data, not a universally-calibrated
# absolute Bortle conversion.
_LIGHT_POLLUTION_BORTLE_MIN = 3
_LIGHT_POLLUTION_BORTLE_MAX = 6


def _bortle_from_light_pollution(normalized: float) -> int:
    span = _LIGHT_POLLUTION_BORTLE_MAX - _LIGHT_POLLUTION_BORTLE_MIN
    return round(_LIGHT_POLLUTION_BORTLE_MIN + normalized * span)


def _guess_local_bortle(city: str) -> int:
    """Real data first (any city in `LIGHT_POLLUTION`); a crude name-based
    guess only as a last resort for places outside that dataset — e.g. if
    `DEFAULT_CITY` ever moves off Rovaniemi to somewhere not yet curated."""
    if city in LIGHT_POLLUTION:
        return _bortle_from_light_pollution(LIGHT_POLLUTION[city])

    name = (city or "").lower()
    if "helsinki" in name:
        return 7  # bright urban sky
    return 4  # default: small-town/suburban approximation, no real data


def get_dark_sky_info(kp: float | None, city: str) -> DarkSkyInfo:
    required_bortle = _required_bortle_for_kp(kp)
    local_bortle = _guess_local_bortle(city)
    return DarkSkyInfo(
        local_bortle=local_bortle,
        required_bortle=required_bortle,
        is_visible=local_bortle <= required_bortle,
    )
