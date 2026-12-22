"""Assembles the `SpaceWeather` schema object from the individual NOAA fetches
in `client.py`. This is the only function other modules/agents should call."""

import asyncio
import logging

import httpx

from app.modules.dashboard.schemas import KpReading, SolarWind, SpaceWeather, XrayReading
from app.modules.space_weather import client

logger = logging.getLogger(__name__)


def _unwrap(result: object, default: object, label: str) -> object:
    """`asyncio.gather(..., return_exceptions=True)` hands back exception objects
    in place of results for tasks that raised unexpectedly (the individual
    `fetch_*` functions already catch their own errors, so this is a second,
    belt-and-suspenders safety net)."""
    if isinstance(result, BaseException):
        logger.error("space_weather fetch task '%s' raised unexpectedly: %s", label, result)
        return default
    return result


async def get_space_weather() -> SpaceWeather:
    """Fetch every NOAA space-weather source concurrently and assemble a single
    `SpaceWeather` snapshot. Never raises — any individual source that fails
    degrades to `None`/`[]` for that piece only."""
    async with httpx.AsyncClient() as http_client:
        raw_results = await asyncio.gather(
            client.fetch_solar_wind_mag(http_client),
            client.fetch_solar_wind_plasma(http_client),
            client.fetch_kp(http_client),
            client.fetch_kp_forecast(http_client),
            client.fetch_xray(http_client),
            client.fetch_flares(http_client),
            client.fetch_kp_estimate(http_client),
            return_exceptions=True,
        )

    mag = _unwrap(raw_results[0], None, "solar_wind_mag")
    plasma = _unwrap(raw_results[1], None, "solar_wind_plasma")
    kp = _unwrap(raw_results[2], None, "kp")
    kp_forecast = _unwrap(raw_results[3], [], "kp_forecast")
    xray = _unwrap(raw_results[4], None, "xray")
    flares = _unwrap(raw_results[5], [], "flares")
    kp_estimate = _unwrap(raw_results[6], None, "kp_estimate")

    solar_wind = SolarWind(
        speed=(plasma or {}).get("speed"),
        density=(plasma or {}).get("density"),
        temperature=(plasma or {}).get("temperature"),
        bz=(mag or {}).get("bz"),
        bt=(mag or {}).get("bt"),
        bz_latest=(mag or {}).get("bz_latest"),
        bz_time=(mag or {}).get("bz_time"),
    )

    return SpaceWeather(
        kp=kp_estimate or kp or KpReading(),
        kp_forecast=kp_forecast or [],
        solar_wind=solar_wind,
        xray=xray or XrayReading(),
        flares=flares or [],
    )
