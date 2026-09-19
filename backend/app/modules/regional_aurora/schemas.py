from datetime import datetime

from pydantic import BaseModel


class RegionalAuroraPoint(BaseModel):
    city: str
    lat: float
    lon: float
    score: int
    aurora_probability: int | None = None
    cloud_cover_pct: int | None = None
    light_pollution: float | None = None
    # Whether this location is astronomically dark enough (sun < -18deg) at this point's time
    # for the aurora to be visible at all — see site_score.py. `score` is already forced to 0
    # when this is False; carried separately so the frontend can show *why* (e.g. "Daylight")
    # rather than an unexplained 0.
    is_dark: bool = True


class RegionalAuroraMap(BaseModel):
    generated_at: datetime
    kp: float | None = None
    points: list[RegionalAuroraPoint]


class RegionalAuroraForecastSnapshot(BaseModel):
    hours_ahead: int
    generated_at: datetime
    kp: float | None = None
    # False only for hours_ahead=0 (OVATION's precise nowcast). True for every other offset,
    # which uses the coarser Kp-band approximation — see kp_latitude.py.
    is_approximate: bool
    points: list[RegionalAuroraPoint]


class RegionalAuroraForecast(BaseModel):
    generated_at: datetime
    snapshots: list[RegionalAuroraForecastSnapshot]
