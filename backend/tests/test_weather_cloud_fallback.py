"""`get_weather` keeps cloud cover populated when FMI's manual-observation value is missing."""

from datetime import UTC, datetime, timedelta

import pytest

from app.modules.weather import service
from app.modules.weather.fmi_client import WeatherReading

pytestmark = pytest.mark.asyncio


@pytest.fixture(autouse=True)
def reset_last_known(monkeypatch):
    monkeypatch.setattr(service, "_last_known_cloud", None)


def _patch_sources(monkeypatch, fmi_cloud, om_cloud):
    calls = {"open_meteo": 0}

    async def fake_fmi(lat, lon, city):
        return WeatherReading(temperature_c=-3.0, humidity_pct=80, cloud_cover_pct=fmi_cloud)

    async def fake_open_meteo(lat, lon, tz):
        calls["open_meteo"] += 1
        return WeatherReading(temperature_c=-2.0, cloud_cover_pct=om_cloud)

    monkeypatch.setattr(service, "fetch_fmi", fake_fmi)
    monkeypatch.setattr(service, "fetch_open_meteo", fake_open_meteo)
    return calls


async def _get():
    return await service.get_weather(66.5, 25.7, "Rovaniemi, Finland", "Europe/Helsinki")


async def test_fmi_cloud_used_as_is_without_calling_open_meteo(monkeypatch):
    calls = _patch_sources(monkeypatch, fmi_cloud=50.0, om_cloud=99.0)
    weather = await _get()
    assert weather.cloud_cover_pct == 50 and weather.source == "fmi"
    assert calls["open_meteo"] == 0


async def test_missing_fmi_cloud_falls_back_to_open_meteo_but_keeps_fmi_source(monkeypatch):
    _patch_sources(monkeypatch, fmi_cloud=None, om_cloud=88.0)
    weather = await _get()
    assert weather.cloud_cover_pct == 88
    assert weather.source == "fmi" and weather.temperature_c == -3.0


async def test_reuses_last_known_when_every_source_is_missing(monkeypatch):
    _patch_sources(monkeypatch, fmi_cloud=75.0, om_cloud=None)
    await _get()  # records 75
    _patch_sources(monkeypatch, fmi_cloud=None, om_cloud=None)
    assert (await _get()).cloud_cover_pct == 75


async def test_last_known_expires_after_three_hours(monkeypatch):
    _patch_sources(monkeypatch, fmi_cloud=None, om_cloud=None)
    monkeypatch.setattr(service, "_last_known_cloud", (datetime.now(UTC) - timedelta(hours=3, minutes=1), 75.0))
    assert (await _get()).cloud_cover_pct is None


async def test_none_when_nothing_ever_known(monkeypatch):
    _patch_sources(monkeypatch, fmi_cloud=None, om_cloud=None)
    assert (await _get()).cloud_cover_pct is None
