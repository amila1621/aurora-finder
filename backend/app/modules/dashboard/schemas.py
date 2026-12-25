"""The DashboardSnapshot schema — THE shared contract every module builds against.

Every module's own schemas.py should define its sub-model here (or import it here)
so this file stays the single source of truth for the WebSocket/REST payload shape.
Do not change field names/types without updating docs/AGENT_CONTRACTS.md first.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class KpReading(BaseModel):
    value: float | None = None
    time_tag: str | None = None
    # True: NOAA's minute-by-minute estimate. False: the official 3-hour index, used when there is no estimate.
    estimated: bool = False


class KpForecastPoint(BaseModel):
    time_tag: str
    kp: float


class SolarWind(BaseModel):
    speed: float | None = None  # km/s
    density: float | None = None  # p/cm3
    temperature: float | None = None  # K
    bz: float | None = None  # nT, GSM, 10-minute average
    bt: float | None = None  # nT, 10-minute average
    bz_latest: float | None = None  # nT, GSM, newest one-minute reading (display only)
    bz_time: str | None = None  # when bz_latest was measured (UTC)


class XrayReading(BaseModel):
    flux: float | None = None  # W/m^2
    xray_class: str | None = None  # e.g. "C", "M", "X"
    trend: Literal["rising", "falling", "stable"] | None = None


class FlareEvent(BaseModel):
    flare_class: str
    peak_time: str | None = None
    estimated_arrival: str | None = None  # peak_time + 48h heuristic


class SpaceWeather(BaseModel):
    kp: KpReading
    kp_forecast: list[KpForecastPoint] = []
    solar_wind: SolarWind
    xray: XrayReading
    flares: list[FlareEvent] = []


class Weather(BaseModel):
    source: Literal["fmi", "open_meteo"]
    temperature_c: float | None = None
    feels_like_c: float | None = None
    cloud_cover_pct: int | None = None
    humidity_pct: int | None = None
    wind_speed_kmh: float | None = None
    wind_direction_deg: int | None = None
    pressure_hpa: float | None = None
    visibility_m: int | None = None


class MoonInfo(BaseModel):
    phase_name: str
    illumination_pct: int
    phase: float  # 0-1 synodic fraction


class ViewingWindow(BaseModel):
    start: str | None = None
    end: str | None = None


class DarkSkyInfo(BaseModel):
    local_bortle: int
    required_bortle: int
    is_visible: bool
    # Only set for a browser-supplied location, whose Bortle is borrowed from the nearest curated
    # place: `nearest_place`/`nearest_distance_km` say which, `estimated` means none was close enough.
    nearest_place: str | None = None
    nearest_distance_km: int | None = None
    estimated: bool = False


class Astronomy(BaseModel):
    moon: MoonInfo
    sun_elevation_deg: float
    twilight_type: Literal["Daylight", "Civil", "Nautical", "Astronomical Night"]
    is_astronomical_night: bool
    magnetic_midnight_local: str
    optimal_viewing_window: ViewingWindow
    dark_sky: DarkSkyInfo


class KeyFactor(BaseModel):
    name: str
    impact: Literal["positive", "negative"]
    value: str


class AuroraScore(BaseModel):
    score: int  # base_score + ai_adjustment, clamped 0-100 — the number the UI displays
    base_score: int  # deterministic heuristic, always authoritative
    ai_adjustment: int  # bounded [-10, 10], 0 if AI unavailable
    ai_available: bool
    ai_rationale: str | None = None
    confidence: int  # 10-95
    key_factors: list[KeyFactor] = []


class WebcamObservation(BaseModel):
    id: str
    aurora_probability: float | None = None  # None if webcam unreachable this tick
    detected_colors: list[str] = []
    confidence: float | None = None


class Location(BaseModel):
    lat: float
    lon: float
    city: str


TonightOutlook = Literal[
    "go_out", "worth_a_look", "low_chance", "stay_in", "hidden_by_cloud", "far_south", "no_dark_hours"
]


class TonightForecast(BaseModel):
    outlook: TonightOutlook  # free for everyone; the two numbers behind it are premium
    kp_max: float | None = None  # highest forecast Kp during the viewing window
    cloud_cover_pct: int | None = None  # average forecast cloud during the viewing window


class DashboardSnapshot(BaseModel):
    type: Literal["dashboard.snapshot"] = "dashboard.snapshot"
    generated_at: datetime
    space_weather: SpaceWeather
    weather: Weather
    astronomy: Astronomy
    aurora: AuroraScore
    webcams: list[WebcamObservation] = []
    location: Location
    tonight: TonightForecast | None = None  # None when the Kp or cloud forecast is missing
