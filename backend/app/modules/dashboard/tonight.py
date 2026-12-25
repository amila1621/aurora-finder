"""The outlook for tonight, shown before dark instead of the live verdict.

Fixed rules only, no AI: the highest forecast Kp and the average forecast cloud during tonight's viewing
window, scored with the same `score_base` as the live score. No network calls: the cloud series is the one
the regional map already fetched.
"""

from datetime import UTC, datetime, timedelta

from app.modules.aurora.scorer import score_base
from app.modules.dashboard.schemas import KpForecastPoint, TonightForecast, TonightOutlook, ViewingWindow
from app.modules.regional_aurora.kp_latitude import aurora_probability_from_kp_band
from app.modules.regional_aurora.locations import LOCATIONS
from app.modules.weather.open_meteo_client import average_cloud_cover_in_window_batch, cached_cloud_series

# Below this oval probability a location is too far south for the forecast Kp to matter.
LOW_LATITUDE_PROBABILITY = 25

_KP_SLOT = timedelta(hours=3)
_LOCATION_INDEX = {loc["city"]: i for i, loc in enumerate(LOCATIONS)}

# These match the live headline's thresholds (frontend `utils/conditions.js`), except `_GO_OUT`: solar wind
# can't be forecast this far ahead, so a forecast scores at most 77 and the live 70 would need a Kp 7 storm.
_GO_OUT = 65
_WORTH_A_LOOK = 45
_LOW_CHANCE = 20
_OVERCAST_PCT = 85


def _utc(value: str) -> datetime:
    """NOAA's times are UTC but don't say so."""
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _max_kp(kp_forecast: list[KpForecastPoint], start: datetime, end: datetime) -> float | None:
    return max((p.kp for p in kp_forecast if _utc(p.time_tag) < end and _utc(p.time_tag) + _KP_SLOT > start), default=None)


def _cloud_forecast(city: str | None, start: datetime, end: datetime) -> float | None:
    index = _LOCATION_INDEX.get(city)
    time_tags, clouds = cached_cloud_series()
    if index is None or index >= len(clouds):
        return None
    return average_cloud_cover_in_window_batch(time_tags, [clouds[index]], start, end)[0]


def _outlook(kp: float, cloud: float) -> TonightOutlook:
    score = score_base(kp, None, None, None, cloud)
    if score < _LOW_CHANCE:
        return "stay_in"
    if cloud >= _OVERCAST_PCT:
        return "hidden_by_cloud"
    if score >= _GO_OUT:
        return "go_out"
    return "worth_a_look" if score >= _WORTH_A_LOOK else "low_chance"


def build_tonight(
    kp_forecast: list[KpForecastPoint], window: ViewingWindow, lat: float, cloud_city: str | None
) -> TonightForecast | None:
    """`cloud_city` is the curated place whose cloud forecast to use. Returns `None` when the Kp or cloud
    forecast is missing: a guess without cloud could send people out under a covered sky."""
    if window.start is None or window.end is None:
        return TonightForecast(outlook="no_dark_hours")
    start, end = _utc(window.start), _utc(window.end)

    kp = _max_kp(kp_forecast, start, end)
    if kp is None:
        return None
    cloud = _cloud_forecast(cloud_city, start, end)
    cloud_pct = round(cloud) if cloud is not None else None
    if aurora_probability_from_kp_band(lat, kp) < LOW_LATITUDE_PROBABILITY:
        return TonightForecast(outlook="far_south", kp_max=kp, cloud_cover_pct=cloud_pct)
    if cloud is None:
        return None
    return TonightForecast(outlook=_outlook(kp, cloud), kp_max=kp, cloud_cover_pct=cloud_pct)
