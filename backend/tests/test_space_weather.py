import httpx
import pytest

from app.modules.ai_chat.service import _build_system_prompt
from app.modules.aurora.ai_enhancer import _build_prompt
from app.modules.dashboard.fixture import build_fixture_snapshot
from app.modules.dashboard.schemas import SolarWind
from app.modules.space_weather.bz import describe_bz
from app.modules.space_weather.client import (
    classify_xray_flux,
    fetch_solar_wind_mag,
    fetch_solar_wind_plasma,
)


def test_classify_xray_flux_x_class():
    assert classify_xray_flux(1e-4) == "X"
    assert classify_xray_flux(5e-4) == "X"


def test_classify_xray_flux_m_class():
    assert classify_xray_flux(1e-5) == "M"
    assert classify_xray_flux(9.9e-5) == "M"


def test_classify_xray_flux_c_class():
    assert classify_xray_flux(1e-6) == "C"
    assert classify_xray_flux(9.9e-6) == "C"


def test_classify_xray_flux_b_class():
    assert classify_xray_flux(1e-7) == "B"
    assert classify_xray_flux(9.9e-7) == "B"


def test_classify_xray_flux_below_b_class():
    assert classify_xray_flux(1e-9) == "A"


def _mag(minute: int, source: str, active: bool, bz: float | None) -> dict:
    return {"time_tag": f"2026-12-22T15:{minute:02}:00", "source": source, "active": active, "bz_gsm": bz, "bt": 5.0}


async def _fetch(fetch, rows):
    transport = httpx.MockTransport(lambda request: httpx.Response(200, json=rows))
    async with httpx.AsyncClient(transport=transport) as client:
        return await fetch(client)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("rows", "expected"),
    [
        pytest.param([_mag(24, "IMAP", False, 2.0), _mag(24, "SOLAR1", True, -3.0)], -3.0, id="same-minute"),
        pytest.param([_mag(25, "ACE", False, 2.0), _mag(24, "SOLAR1", True, -3.0)], -3.0, id="active-slightly-behind"),
        pytest.param([_mag(25, "SOLAR1", True, None), _mag(24, "SOLAR1", True, -3.0)], -3.0, id="skips-empty-reading"),
        pytest.param([_mag(20, "SOLAR1", True, 1.0), _mag(24, "SOLAR1", True, -3.0)], -3.0, id="any-row-order"),
        pytest.param([_mag(25, "ACE", False, 2.0), _mag(14, "SOLAR1", True, -3.0)], 2.0, id="active-stale"),
        pytest.param([_mag(24, "IMAP", False, 1.0), _mag(25, "ACE", False, 2.0)], 2.0, id="no-active"),
    ],
)
async def test_bz_comes_from_noaas_active_spacecraft(rows, expected):
    assert await _fetch(fetch_solar_wind_mag, rows) == {"bz": expected, "bt": 5.0}


@pytest.mark.asyncio
async def test_no_usable_solar_wind_rows_gives_none():
    assert await _fetch(fetch_solar_wind_mag, []) is None
    assert await _fetch(fetch_solar_wind_mag, [_mag(24, "SOLAR1", True, None)]) is None


@pytest.mark.asyncio
async def test_plasma_comes_from_noaas_active_spacecraft():
    def row(source, active, speed, density):
        return {
            "time_tag": "2026-12-22T15:24:00",
            "source": source,
            "active": active,
            "proton_speed": speed,
            "proton_density": density,
            "proton_temperature": 20000,
        }

    rows = [row("ACE", False, 318.0, 7.1), row("SOLAR1", True, 309.0, 1.0)]
    assert await _fetch(fetch_solar_wind_plasma, rows) == {"speed": 309.0, "density": 1.0, "temperature": 20000}


def test_describe_bz_states_the_direction():
    assert "northward" in describe_bz(1.12)
    assert "southward" in describe_bz(-1.12)
    assert describe_bz(None) == "unavailable"


def test_ai_prompts_state_the_bz_direction():
    assert "-4.0 nT (southward" in _build_prompt(50, 70, 3.0, SolarWind(bz=-4.0), build_fixture_snapshot().weather)
    assert "4.0 nT (northward" in _build_system_prompt({"space_weather": {"solar_wind": {"bz": 4.0}}})
