"""Integration tests for `app.modules.history.repository` against the real local
`aurora_int` Postgres database (see docs/AGENT_CONTRACTS.md §3 for the schema).

Each test inserts its own rows (using far-past/fixed timestamps that won't collide
with other data) and deletes them again in a `finally` block, so tests are safe to
re-run and don't require wrapping in a rolled-back transaction.
"""

from datetime import UTC, datetime, timedelta

import pytest
import pytest_asyncio
from sqlalchemy import delete, select

from app.core.db import async_session_factory, engine
from app.modules.dashboard.fixture import build_fixture_snapshot
from app.modules.dashboard.schemas import WebcamObservation
from app.modules.history import repository
from app.modules.history.models import Snapshot, SnapshotHourly, WebcamObservationRow

pytestmark = pytest.mark.asyncio


@pytest_asyncio.fixture
async def session():
    """A fresh AsyncSession per test.

    Disposes the shared engine's connection pool after each test so a new pool is
    created lazily on next use, bound to whatever event loop that next test runs on
    (pytest-asyncio gives each test its own loop by default) — avoids
    "attached to a different loop" errors from reusing an asyncpg pool across loops.
    """
    async with async_session_factory() as s:
        yield s
    await engine.dispose()


async def test_insert_snapshot_and_query_range_round_trip(session):
    snapshot = build_fixture_snapshot()

    await repository.insert_snapshot(session, snapshot)
    try:
        from_ts = snapshot.generated_at - timedelta(minutes=1)
        to_ts = snapshot.generated_at + timedelta(minutes=1)

        rows = await repository.query_range(session, from_ts, to_ts)

        assert len(rows) == 1
        row = rows[0]
        assert float(row["kp_index"]) == pytest.approx(snapshot.space_weather.kp.value, rel=1e-2)
        assert float(row["solar_wind_speed_kms"]) == pytest.approx(snapshot.space_weather.solar_wind.speed, rel=1e-2)
        assert float(row["bz_gsm"]) == pytest.approx(snapshot.space_weather.solar_wind.bz, rel=1e-2)
        assert row["xray_class"] == snapshot.space_weather.xray.xray_class
        assert row["weather_source"] == snapshot.weather.source
        assert float(row["temperature_c"]) == pytest.approx(snapshot.weather.temperature_c, rel=1e-2)
        assert row["aurora_score"] == snapshot.aurora.score
        assert row["aurora_score_base"] == snapshot.aurora.base_score
        assert row["location_city"] == snapshot.location.city
        assert row["moon_illumination_pct"] == snapshot.astronomy.moon.illumination_pct

        # raw JSONB round-trip — forward-compat field, should hold the full snapshot
        assert row["raw"]["aurora"]["score"] == snapshot.aurora.score
        assert row["raw"]["location"]["city"] == snapshot.location.city
    finally:
        await session.execute(delete(Snapshot).where(Snapshot.captured_at == snapshot.generated_at))
        await session.commit()


async def test_prune_raw_older_than_deletes_backdated_rows(session):
    snapshot = build_fixture_snapshot()
    backdated_at = datetime.now(UTC) - timedelta(days=30)
    snapshot = snapshot.model_copy(update={"generated_at": backdated_at})

    await repository.insert_snapshot(session, snapshot)
    try:
        deleted_count = await repository.prune_raw_older_than(session, days=7)
        assert deleted_count >= 1

        result = await session.execute(select(Snapshot).where(Snapshot.captured_at == backdated_at))
        assert result.scalar_one_or_none() is None
    finally:
        # Best-effort cleanup in case the assertion above failed before pruning ran.
        await session.execute(delete(Snapshot).where(Snapshot.captured_at == backdated_at))
        await session.commit()


async def test_rollup_hour_averages_numeric_columns(session):
    hour_start = datetime(2020, 1, 1, 0, 0, tzinfo=UTC)
    scores = [50, 60, 70]

    inserted_ats = []
    for i, score in enumerate(scores):
        base = build_fixture_snapshot()
        variant = base.model_copy(
            update={
                "generated_at": hour_start + timedelta(minutes=i * 10),
                "aurora": base.aurora.model_copy(update={"score": score}),
            }
        )
        await repository.insert_snapshot(session, variant)
        inserted_ats.append(variant.generated_at)

    try:
        await repository.rollup_hour(session, hour_start)

        result = await session.execute(select(SnapshotHourly).where(SnapshotHourly.captured_at == hour_start))
        hourly_row = result.scalar_one()
        assert hourly_row.aurora_score == round(sum(scores) / len(scores))
        assert hourly_row.raw["sample_count"] == len(scores)
    finally:
        await session.execute(delete(SnapshotHourly).where(SnapshotHourly.captured_at == hour_start))
        for ts in inserted_ats:
            await session.execute(delete(Snapshot).where(Snapshot.captured_at == ts))
        await session.commit()


async def test_insert_webcam_observations(session):
    captured_at = datetime(2020, 1, 1, 0, 0, tzinfo=UTC)
    observations = [
        WebcamObservation(id="test-cam-1", aurora_probability=0.42, detected_colors=["Green"], confidence=0.9),
        WebcamObservation(id="test-cam-2", aurora_probability=None, detected_colors=[], confidence=None),
    ]

    await repository.insert_webcam_observations(session, captured_at, observations)
    try:
        result = await session.execute(
            select(WebcamObservationRow).where(WebcamObservationRow.captured_at == captured_at)
        )
        rows = result.scalars().all()
        assert len(rows) == 2
        by_id = {r.webcam_id: r for r in rows}
        assert by_id["test-cam-1"].aurora_probability == pytest.approx(0.42)
        assert by_id["test-cam-1"].detected_colors == ["Green"]
        assert by_id["test-cam-2"].aurora_probability is None
    finally:
        await session.execute(delete(WebcamObservationRow).where(WebcamObservationRow.captured_at == captured_at))
        await session.commit()
