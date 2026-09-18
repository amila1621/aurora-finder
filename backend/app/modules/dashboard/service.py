"""Tier-based trimming of a `DashboardSnapshot` payload.

Free tier keeps the full live score/weather/current-moment map (the shareability engine);
paid tier additionally gets forward-looking data: the Kp forecast, flare alerts, and the
optimal viewing window.
"""

from __future__ import annotations


def build_free_snapshot_dict(full: dict) -> dict:
    """Returns a new dict — never mutates `full`, which may be the shared cached/broadcast payload."""
    return {
        **full,
        "space_weather": {**full["space_weather"], "kp_forecast": [], "flares": []},
        "astronomy": {**full["astronomy"], "optimal_viewing_window": {"start": None, "end": None}},
    }
