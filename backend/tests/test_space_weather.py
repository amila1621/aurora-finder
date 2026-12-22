from datetime import UTC, datetime, timedelta

import httpx
import pytest

from app.modules.ai_chat.service import _build_system_prompt
from app.modules.aurora.ai_enhancer import _build_prompt
from app.modules.dashboard.fixture import build_fixture_snapshot
from app.modules.dashboard.schemas import SolarWind
from app.modules.history.backfill_solar_wind import _Feed, corrected_values
from app.modules.space_weather.bz import describe_bz
from app.modules.space_weather.client import (
    classify_xray_flux,
    fetch_kp_estimate,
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
        pytest.param([_mag(5, "SOLAR1", True, 1.0), _mag(24, "SOLAR1", True, -3.0)], -3.0, id="any-row-order"),
        pytest.param([_mag(25, "ACE", False, 2.0), _mag(14, "SOLAR1", True, -3.0)], 2.0, id="active-stale"),
        pytest.param([_mag(24, "IMAP", False, 1.0), _mag(25, "ACE", False, 2.0)], 2.0, id="no-active"),
    ],
)
async def test_bz_comes_from_noaas_active_spacecraft(rows, expected):
    mag = await _fetch(fetch_solar_wind_mag, rows)
    assert (mag["bz"], mag["bt"]) == (expected, 5.0)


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


@pytest.mark.asyncio
async def test_bz_is_averaged_over_ten_minutes_and_keeps_the_latest_reading():
    rows = [_mag(m, "SOLAR1", True, 1.0) for m in range(15, 24)] + [_mag(24, "SOLAR1", True, -9.0)]
    rows += [_mag(14, "SOLAR1", True, 50.0), _mag(20, "ACE", False, 50.0)]  # too old / not active
    assert await _fetch(fetch_solar_wind_mag, rows) == {
        "bz": 0.0,
        "bt": 5.0,
        "bz_latest": -9.0,
        "bz_time": "2026-12-22T15:24:00",
    }


def _kp(hour: int, minute: int, kp: float) -> dict:
    return {"time_tag": f"2026-12-22T{hour:02}:{minute:02}:00", "kp_index": round(kp), "estimated_kp": kp}


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("rows", "expected"),
    [
        pytest.param([_kp(14, 59, 5.0), _kp(15, 5, 0.0)], 5.0, id="new-block-keeps-previous-level"),
        pytest.param([_kp(14, 59, 2.0), _kp(15, 5, 4.33)], 4.33, id="new-block-already-higher"),
        pytest.param([_kp(14, 59, 5.0), _kp(16, 0, 1.0)], 1.0, id="after-warmup"),
        pytest.param([_kp(15, 0, 1.33)], 1.33, id="no-previous-block"),
    ],
)
async def test_kp_estimate(rows, expected):
    now = datetime.fromisoformat(rows[-1]["time_tag"]).replace(tzinfo=UTC) + timedelta(minutes=5)
    reading = await _fetch(lambda client: fetch_kp_estimate(client, now), rows)
    assert (reading.value, reading.estimated, reading.time_tag) == (expected, True, rows[-1]["time_tag"])


@pytest.mark.asyncio
async def test_stale_or_missing_kp_estimate_gives_none():
    now = datetime(2026, 12, 22, 16, 0, tzinfo=UTC)
    assert await _fetch(lambda client: fetch_kp_estimate(client, now), [_kp(15, 20, 3.0)]) is None
    assert await _fetch(lambda client: fetch_kp_estimate(client, now), []) is None


def test_backfill_uses_only_readings_from_before_the_snapshot():
    mag = _Feed([_mag(m, "SOLAR1", True, -2.0 if m <= 40 else 9.0) for m in range(60)])
    plasma = _Feed(
        [
            {"time_tag": f"2026-12-22T15:{m:02}:00", "source": "SOLAR1", "active": True, "proton_speed": 300.0 + m}
            for m in range(60)
        ]
    )
    values = corrected_values(mag, plasma, datetime(2026, 12, 22, 15, 40, 30, tzinfo=UTC))
    assert (values["bz"], values["speed"]) == (-2.0, 340.0)
    # The feed doesn't reach back far enough to know this one.
    assert corrected_values(mag, plasma, datetime(2026, 12, 22, 15, 10, tzinfo=UTC)) is None
