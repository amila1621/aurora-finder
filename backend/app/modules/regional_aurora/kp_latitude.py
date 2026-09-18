"""Kp -> aurora-visibility approximation for forecast hours ONLY.

NOAA's OVATION product (`ovation_client.py`) is a nowcast — it has no forecast horizon at
all. "Now" (offset 0 in `forecast_service.py`) keeps using OVATION's precise per-location
probability grid; this module exists purely to approximate that same signal for future hours,
where all we have is a single scalar Kp forecast value (see `space_weather/client.py`), not a
spatial grid.

The approximation: a standard, widely-published table of the aurora oval's approximate
equatorward boundary latitude per Kp level, then a linear ramp centered on that boundary — a
location north of the boundary scores above 50, south of it scores below 50. This uses
GEOGRAPHIC latitude as a stand-in for geomagnetic latitude (the app doesn't do geomagnetic
coordinate conversion anywhere else either, and at Lapland's regional scale the two are close
enough for a "should I look up tonight" approximation, not a precision instrument).

Never call `aurora_probability_from_kp_band` for offset=0 — use OVATION there instead.
"""

from __future__ import annotations

# Approximate equatorward boundary latitude (degrees N) of the visible aurora oval, per
# integer Kp level. Standard published table (e.g. used by most aurora-forecast sites).
KP_BOUNDARY_LATITUDE_DEG: dict[int, float] = {
    0: 66.5,
    1: 64.5,
    2: 62.4,
    3: 60.4,
    4: 58.3,
    5: 56.3,
    6: 54.2,
    7: 52.2,
    8: 50.1,
    9: 48.1,
}

# Half-width of the linear probability ramp, in degrees latitude, centered on the boundary.
# Chosen so Lapland's real location spread (~65.7-69.9N, ~4.2 degrees) sits inside one ramp
# width, giving a visible, non-saturated gradient across the region rather than every point
# pinned at 0 or 100.
RAMP_HALF_WIDTH_DEG = 6.0


def boundary_latitude_for_kp(kp: float) -> float:
    """Linearly interpolates `KP_BOUNDARY_LATITUDE_DEG` for a fractional Kp value
    (NOAA's forecast is fractional, e.g. 3.67). Clamps to the table's [0, 9] domain."""
    clamped = max(0.0, min(9.0, kp))
    lower = int(clamped)
    upper = min(lower + 1, 9)
    if lower == upper:
        return KP_BOUNDARY_LATITUDE_DEG[lower]

    fraction = clamped - lower
    lower_lat = KP_BOUNDARY_LATITUDE_DEG[lower]
    upper_lat = KP_BOUNDARY_LATITUDE_DEG[upper]
    return lower_lat + (upper_lat - lower_lat) * fraction


def aurora_probability_from_kp_band(location_lat: float, kp: float) -> int:
    """0-100 approximate visibility probability for a location, for a FORECAST hour only.

    50 exactly at the boundary latitude for this Kp; rises above it going north, falls
    below it going south; clamped to [0, 100].
    """
    boundary_lat = boundary_latitude_for_kp(kp)
    probability = 50 + (location_lat - boundary_lat) / RAMP_HALF_WIDTH_DEG * 50
    return round(max(0.0, min(100.0, probability)))
