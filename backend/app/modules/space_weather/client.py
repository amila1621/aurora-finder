"""Low-level fetch + parse functions for NOAA SWPC space-weather products.

Each `fetch_*` function is independently resilient: on any failure it logs a
warning and returns `None` (or `[]` for list-shaped results) rather than
raising, so a partial NOAA outage never takes down the whole space-weather
snapshot. `service.py` runs all of these concurrently via `asyncio.gather`.

Ported from the NOAA proxy routes that used to live in
`ArcticDashboard/backend/app.py` and the client-side parsing in
`ArcticDashboard/src/hooks/useWeatherData.js` / `src/services/solarDataService.js`.
"""

import logging
from datetime import UTC, datetime, timedelta
from statistics import fmean
from typing import Any

import httpx

from app.modules.dashboard.schemas import (
    FlareEvent,
    KpForecastPoint,
    KpReading,
    XrayReading,
)

logger = logging.getLogger(__name__)

TIMEOUT_SECONDS = 10.0
ACTIVE_SOURCE_MAX_LAG = timedelta(minutes=10)
BZ_AVERAGE_WINDOW = timedelta(minutes=10)
KP_ESTIMATE_MAX_AGE = timedelta(minutes=30)
KP_BLOCK_WARMUP = timedelta(hours=1)

SOLAR_WIND_MAG_URL = "https://services.swpc.noaa.gov/json/rtsw/rtsw_mag_1m.json"
SOLAR_WIND_PLASMA_URL = "https://services.swpc.noaa.gov/json/rtsw/rtsw_wind_1m.json"
KP_ESTIMATE_URL = "https://services.swpc.noaa.gov/json/planetary_k_index_1m.json"
KP_INDEX_URL = "https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json"
KP_FORECAST_URL = "https://services.swpc.noaa.gov/products/noaa-planetary-k-index-forecast.json"
XRAY_URL = "https://services.swpc.noaa.gov/json/goes/primary/xrays-6-hour.json"
FLARES_URL = "https://services.swpc.noaa.gov/json/goes/primary/suvi-primary-flares.json"


async def _get_json(client: httpx.AsyncClient, url: str) -> Any:
    resp = await client.get(url, timeout=TIMEOUT_SECONDS)
    resp.raise_for_status()
    return resp.json()


def _recent_solar_wind_rows(rows: list[dict], field: str) -> list[dict]:
    """Rows with a reading for `field` from the last BZ_AVERAGE_WINDOW, oldest first, all from the
    spacecraft NOAA marks `active`.

    The RTSW feeds mix several spacecraft (SOLAR1, ACE, IMAP...) whose readings differ, sometimes even in
    the sign of Bz; `active` marks NOAA's official source. Another spacecraft is used only when the active
    one is more than ACTIVE_SOURCE_MAX_LAG behind the feed."""
    usable = sorted((r for r in rows if r.get("time_tag") and r.get(field) is not None), key=_row_time)
    if not usable:
        return []
    newest = usable[-1]
    chosen = [r for r in usable if r.get("active")]
    if not chosen or _row_time(newest) - _row_time(chosen[-1]) > ACTIVE_SOURCE_MAX_LAG:
        logger.info("no recent %s from NOAA's active spacecraft, using %s", field, newest.get("source"))
        chosen = [r for r in usable if r.get("source") == newest.get("source")]
    cutoff = _row_time(chosen[-1]) - BZ_AVERAGE_WINDOW
    return [r for r in chosen if _row_time(r) > cutoff]


def _row_time(row: dict) -> datetime:
    return datetime.fromisoformat(row["time_tag"])


def summarize_mag(rows: list[dict]) -> dict | None:
    """Bz/Bt averaged over the last BZ_AVERAGE_WINDOW, plus the newest one-minute Bz."""
    recent = _recent_solar_wind_rows(rows, "bz_gsm")
    if not recent:
        return None
    bt = [r["bt"] for r in recent if r.get("bt") is not None]
    return {
        "bz": round(fmean(r["bz_gsm"] for r in recent), 2),
        "bt": round(fmean(bt), 2) if bt else None,
        "bz_latest": recent[-1]["bz_gsm"],
        "bz_time": recent[-1]["time_tag"],
    }


def summarize_plasma(rows: list[dict]) -> dict | None:
    """The newest speed/density/temperature reading."""
    recent = _recent_solar_wind_rows(rows, "proton_speed")
    if not recent:
        return None
    latest = recent[-1]
    return {
        "speed": latest.get("proton_speed"),
        "density": latest.get("proton_density"),
        "temperature": latest.get("proton_temperature"),
    }


async def fetch_solar_wind_mag(client: httpx.AsyncClient) -> dict | None:
    """GSM Bz/Bt from the real-time solar wind magnetometer feed."""
    try:
        return summarize_mag(await _get_json(client, SOLAR_WIND_MAG_URL))
    except Exception as e:
        logger.warning("NOAA solar wind magnetometer fetch failed: %s", e)
        return None


async def fetch_solar_wind_plasma(client: httpx.AsyncClient) -> dict | None:
    """Latest speed/density/temperature from the real-time solar wind plasma feed."""
    try:
        return summarize_plasma(await _get_json(client, SOLAR_WIND_PLASMA_URL))
    except Exception as e:
        logger.warning("NOAA solar wind plasma fetch failed: %s", e)
        return None


async def fetch_kp_estimate(client: httpx.AsyncClient, now: datetime | None = None) -> KpReading | None:
    """NOAA's minute-by-minute Kp estimate, or None when it is missing or stale.

    The estimate builds up within each 3-hour block (00, 03, ... UTC) and drops back to about 0 when a new
    one starts, storm or not. So for a block's first KP_BLOCK_WARMUP the previous block's last estimate is
    a floor, otherwise the score would dip every three hours."""
    try:
        data = await _get_json(client, KP_ESTIMATE_URL)
        rows = sorted((r for r in data if r.get("time_tag") and r.get("estimated_kp") is not None), key=_row_time)
        if not rows:
            return None
        latest = rows[-1]
        at = _row_time(latest)
        if (now or datetime.now(UTC)).replace(tzinfo=None) - at > KP_ESTIMATE_MAX_AGE:
            logger.info("NOAA Kp estimate is stale (%s), using the 3-hour index", latest["time_tag"])
            return None
        value = float(latest["estimated_kp"])
        block_start = at.replace(hour=at.hour - at.hour % 3, minute=0, second=0, microsecond=0)
        if at - block_start < KP_BLOCK_WARMUP:
            previous = [r for r in rows if block_start - KP_BLOCK_WARMUP <= _row_time(r) < block_start]
            if previous:
                value = max(value, float(previous[-1]["estimated_kp"]))
        return KpReading(value=value, time_tag=latest["time_tag"], estimated=True)
    except Exception as e:
        logger.warning("NOAA Kp estimate fetch failed: %s", e)
        return None


async def fetch_kp(client: httpx.AsyncClient) -> KpReading | None:
    """Latest official (3-hour) planetary Kp index."""
    try:
        data = await _get_json(client, KP_INDEX_URL)
        rows = [r for r in data if isinstance(r, dict) and "Kp" in r]
        if not rows:
            return None
        latest = rows[-1]
        return KpReading(value=latest.get("Kp"), time_tag=latest.get("time_tag"))
    except Exception as e:
        logger.warning("NOAA Kp index fetch failed: %s", e)
        return None


async def fetch_kp_forecast(client: httpx.AsyncClient) -> list[KpForecastPoint]:
    """3-day Kp forecast, as a flat list of (time_tag, kp) points."""
    try:
        data = await _get_json(client, KP_FORECAST_URL)
        points: list[KpForecastPoint] = []
        for row in data:
            if not isinstance(row, dict):
                continue
            time_tag = row.get("time_tag")
            kp = row.get("kp")
            if time_tag is None or kp is None:
                continue
            points.append(KpForecastPoint(time_tag=time_tag, kp=float(kp)))
        return points
    except Exception as e:
        logger.warning("NOAA Kp forecast fetch failed: %s", e)
        return []


def classify_xray_flux(flux: float) -> str:
    """Classify GOES long-wavelength (0.1-0.8nm) X-ray flux (W/m^2) into the
    standard flare class letter."""
    if flux >= 1e-4:
        return "X"
    if flux >= 1e-5:
        return "M"
    if flux >= 1e-6:
        return "C"
    if flux >= 1e-7:
        return "B"
    return "A"


async def fetch_xray(client: httpx.AsyncClient) -> XrayReading | None:
    """Latest GOES X-ray flux reading, classified, with a simple two-point trend."""
    try:
        data = await _get_json(client, XRAY_URL)
        readings = [
            d
            for d in data
            if isinstance(d, dict) and d.get("energy") == "0.1-0.8nm" and d.get("flux") is not None
        ]
        if not readings:
            return None
        readings.sort(key=lambda d: d.get("time_tag", ""))
        latest = readings[-1]
        flux = float(latest["flux"])

        trend = "stable"
        if len(readings) >= 2:
            previous_flux = float(readings[-2]["flux"])
            if previous_flux:
                relative_change = (flux - previous_flux) / previous_flux
                if relative_change > 0.05:
                    trend = "rising"
                elif relative_change < -0.05:
                    trend = "falling"

        return XrayReading(flux=flux, xray_class=classify_xray_flux(flux), trend=trend)
    except Exception as e:
        logger.warning("NOAA X-ray flux fetch failed: %s", e)
        return None


async def fetch_flares(client: httpx.AsyncClient) -> list[FlareEvent]:
    """Recent solar flare events. This endpoint is known to be flaky (frequently
    404s) — any failure here is swallowed and returns `[]` rather than failing
    the whole space-weather snapshot."""
    try:
        data = await _get_json(client, FLARES_URL)
        flares: list[FlareEvent] = []
        for f in data[:5]:
            if not isinstance(f, dict):
                continue
            flare_class = f.get("class") or f.get("flare_class") or "C"
            peak_time = f.get("max_time") or f.get("peak_time") or f.get("end_time") or f.get("time_tag")
            estimated_arrival = None
            if peak_time:
                try:
                    peak_dt = datetime.fromisoformat(str(peak_time).replace("Z", "+00:00"))
                    estimated_arrival = (peak_dt + timedelta(hours=48)).isoformat()
                except ValueError:
                    estimated_arrival = None
            flares.append(
                FlareEvent(flare_class=flare_class, peak_time=peak_time, estimated_arrival=estimated_arrival)
            )
        return flares
    except Exception as e:
        # info, not warning — this endpoint 404s in practice; that's expected, not exceptional.
        logger.info("NOAA flare data unavailable (endpoint is known to be flaky): %s", e)
        return []
