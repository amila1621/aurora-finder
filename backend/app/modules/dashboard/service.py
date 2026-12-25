"""Tier-based trimming of a `DashboardSnapshot` payload.

Free tier keeps the full live score/weather/current-moment map (the shareability engine);
paid tier additionally gets forward-looking data: the Kp forecast, flare alerts, and the
optimal viewing window and the numbers behind tonight's outlook — and, unlike free, keeps its aurora-score AI adjustment around the
clock rather than only during the optimal viewing window (see `ai_window_active` below).
"""

from __future__ import annotations


def build_free_snapshot_dict(full: dict, ai_window_active: bool) -> dict:
    """Returns a new dict — never mutates `full`, which may be the shared cached/broadcast payload.

    `scheduler_job.py` always attempts the aurora AI adjustment now (premium gets it 24/7);
    `ai_window_active` tells us whether *this* tick falls inside the astronomical optimal-viewing
    window, so free-tier snapshots can be knocked back down to the base score outside it — the
    same "AI unavailable" shape free users saw before premium got round-the-clock access.
    """
    aurora = full["aurora"]
    if not ai_window_active:
        aurora = {
            **aurora,
            "score": aurora["base_score"],
            "ai_adjustment": 0,
            "ai_available": False,
            "ai_rationale": None,
        }
    # Everyone gets tonight's outlook; the forecast numbers behind it are premium.
    tonight = full.get("tonight")
    if tonight is not None:
        tonight = {"outlook": tonight["outlook"], "kp_max": None, "cloud_cover_pct": None}
    return {
        **full,
        "space_weather": {**full["space_weather"], "kp_forecast": [], "flares": []},
        "astronomy": {**full["astronomy"], "optimal_viewing_window": {"start": None, "end": None}},
        "aurora": aurora,
        "tonight": tonight,
    }
