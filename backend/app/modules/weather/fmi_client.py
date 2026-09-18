"""Primary weather source: the Finnish Meteorological Institute (FMI) WFS XML API.

Two queries are tried, matching the old ArcticDashboard client-side logic
(`src/hooks/useWeatherData.js`):
  1. `fmi::observations::weather::multipointcoverage`, keyed by place name.
     The station this resolves to for "Rovaniemi" only reports temperature,
     humidity, and cloud cover — wind, pressure, and visibility are always NaN.
  2. `fmi::observations::weather::simple`, keyed by a hardcoded Rovaniemi station
     id (`fmisid=101794`) — a fuller sensor station. Used both as a fallback
     when (1) fails entirely, and to fill in whatever fields (1) left blank.

Returns `None` if both fail; `service.py` then falls back to Open-Meteo.
"""

import logging
import math
import xml.etree.ElementTree as ET
from dataclasses import dataclass, fields
from datetime import UTC, datetime, timedelta

import defusedxml.ElementTree as DET
import httpx

logger = logging.getLogger(__name__)

TIMEOUT_SECONDS = 10.0
FMI_WFS_BASE_URL = "https://opendata.fmi.fi/wfs"

# Rovaniemi FMI observation station — used for the backup "simple" query, which
# is keyed by station id rather than a free-text place name.
BACKUP_FMISID = "101794"

FMI_PARAMETERS = "temperature,humidity,windspeedms,winddirection,pressure,visibility,n_man"


@dataclass
class WeatherReading:
    """Normalized raw weather observation, before `service.py` adds `source` /
    `feels_like_c` and wraps it in the shared `Weather` schema. Shared by both
    `fmi_client` and `open_meteo_client`."""

    temperature_c: float | None = None
    humidity_pct: float | None = None
    wind_speed_kmh: float | None = None
    wind_direction_deg: float | None = None
    pressure_hpa: float | None = None
    cloud_cover_pct: float | None = None
    visibility_m: float | None = None


def _localname(tag: str) -> str:
    """Strip the XML namespace prefix (`{uri}tag` -> `tag`) so parsing doesn't
    have to hardcode FMI's exact namespace URIs."""
    return tag.rpartition("}")[2]


def _safe_float(text: str | None) -> float | None:
    if text is None:
        return None
    try:
        value = float(text)
    except ValueError:
        return None
    return None if math.isnan(value) else value


def _cloud_pct_from_oktas(n_man: float | None) -> float | None:
    """FMI reports cloud cover on the WMO okta scale (0-8, with 9 meaning sky
    obscured e.g. by fog). Convert to a 0-100 percentage."""
    if n_man is None:
        return None
    return min(n_man, 8) / 8 * 100


def _fill_gaps(primary: WeatherReading, backup: WeatherReading) -> WeatherReading:
    """Fill any `None` fields on `primary` with `backup`'s value for that field."""
    filled = {f.name: getattr(primary, f.name) for f in fields(WeatherReading)}
    for f in fields(WeatherReading):
        if filled[f.name] is None:
            filled[f.name] = getattr(backup, f.name)
    return WeatherReading(**filled)


async def fetch_fmi(lat: float, lon: float, city: str) -> WeatherReading | None:
    """Try the primary place-keyed FMI query, then the backup station-keyed
    query — either as a full fallback if the primary fails outright, or to
    fill in fields (wind/pressure/visibility) the primary station never reports.
    Returns `None` if both fail (caller should fall back to Open-Meteo)."""
    reading = await _fetch_multipointcoverage(city)
    if reading is None:
        logger.warning("FMI primary (multipointcoverage) query failed for %s, trying backup station query", city)
        return await _fetch_simple()

    if any(getattr(reading, f.name) is None for f in fields(WeatherReading)):
        backup = await _fetch_simple()
        if backup is not None:
            reading = _fill_gaps(reading, backup)

    return reading


async def _fetch_multipointcoverage(city: str) -> WeatherReading | None:
    place = (city or "").split(",")[0].strip() or "Rovaniemi"
    params = {
        "service": "WFS",
        "version": "2.0.0",
        "request": "getFeature",
        "storedquery_id": "fmi::observations::weather::multipointcoverage",
        "place": place,
        "maxlocations": "1",
        "timestep": "10",
        "parameters": FMI_PARAMETERS,
    }
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as http_client:
            resp = await http_client.get(FMI_WFS_BASE_URL, params=params)
            resp.raise_for_status()
        return _parse_multipointcoverage(resp.text)
    except Exception as e:
        logger.warning("FMI multipointcoverage fetch failed: %s", e)
        return None


def _parse_multipointcoverage(xml_text: str) -> WeatherReading | None:
    try:
        root = DET.fromstring(xml_text)
    except ET.ParseError as e:
        logger.warning("FMI multipointcoverage XML parse error: %s", e)
        return None

    field_names = [el.attrib.get("name", "") for el in root.iter() if _localname(el.tag) == "field"]

    values_el = next((el for el in root.iter() if _localname(el.tag) == "doubleOrNilReasonTupleList"), None)
    if values_el is None or not values_el.text or not field_names:
        return None

    lines = [line.strip() for line in values_el.text.strip().splitlines() if line.strip()]
    if not lines:
        return None
    latest_values = lines[-1].split()

    def value_for(param: str) -> float | None:
        try:
            idx = field_names.index(param)
        except ValueError:
            return None
        if idx >= len(latest_values):
            return None
        return _safe_float(latest_values[idx])

    wind_ms = value_for("windspeedms")
    return WeatherReading(
        temperature_c=value_for("temperature"),
        humidity_pct=value_for("humidity"),
        wind_speed_kmh=wind_ms * 3.6 if wind_ms is not None else None,
        wind_direction_deg=value_for("winddirection"),
        pressure_hpa=value_for("pressure"),
        cloud_cover_pct=_cloud_pct_from_oktas(value_for("n_man")),
        visibility_m=value_for("visibility"),
    )


async def _fetch_simple() -> WeatherReading | None:
    now = datetime.now(UTC)
    params = {
        "service": "WFS",
        "version": "2.0.0",
        "request": "getFeature",
        "storedquery_id": "fmi::observations::weather::simple",
        "fmisid": BACKUP_FMISID,
        "parameters": FMI_PARAMETERS,
        "starttime": (now - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "endtime": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as http_client:
            resp = await http_client.get(FMI_WFS_BASE_URL, params=params)
            resp.raise_for_status()
        return _parse_simple(resp.text)
    except Exception as e:
        logger.warning("FMI backup (simple/fmisid) fetch failed: %s", e)
        return None


def _parse_simple(xml_text: str) -> WeatherReading | None:
    try:
        root = DET.fromstring(xml_text)
    except ET.ParseError as e:
        logger.warning("FMI simple XML parse error: %s", e)
        return None

    observations = [el for el in root.iter() if _localname(el.tag) == "BsWfsElement"]
    if not observations:
        return None

    # Elements are ordered oldest -> newest, one element per (timestep, parameter).
    # Overwrite as we go so we end up with the latest *valid* (non-NaN) reading
    # per parameter — some parameters intermittently report NaN for a given
    # timestep even when others don't, so we don't want a single NaN reading at
    # the very end to blank out an otherwise-good series.
    values: dict[str, float] = {}
    for obs in observations:
        name = None
        value = None
        for child in obs:
            local = _localname(child.tag)
            if local == "ParameterName":
                name = child.text
            elif local == "ParameterValue":
                value = _safe_float(child.text)
        if name and value is not None:
            values[name] = value

    if not values:
        return None

    wind_ms = values.get("windspeedms")
    return WeatherReading(
        temperature_c=values.get("temperature"),
        humidity_pct=values.get("humidity"),
        wind_speed_kmh=wind_ms * 3.6 if wind_ms is not None else None,
        wind_direction_deg=values.get("winddirection"),
        pressure_hpa=values.get("pressure"),
        cloud_cover_pct=_cloud_pct_from_oktas(values.get("n_man")),
        visibility_m=values.get("visibility"),
    )
