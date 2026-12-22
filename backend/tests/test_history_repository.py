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
from app.modules.history.cleanup import clean_up_history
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


async def _insert_at(session, *times: datetime, **weather) -> None:
    base = build_fixture_snapshot()
    for t in times:
        update = {"generated_at": t, "weather": base.weather.model_copy(update=weather)}
        await repository.insert_snapshot(session, base.model_copy(update=update))


async def _delete_between(session, start: datetime, end: datetime) -> None:
    for table in (Snapshot, SnapshotHourly):
        await session.execute(delete(table).where(table.captured_at >= start, table.captured_at < end))
    await session.commit()


async def _raw_times(session, start: datetime, end: datetime) -> list[datetime]:
    stmt = select(Snapshot.captured_at).where(Snapshot.captured_at >= start, Snapshot.captured_at < end)
    return sorted((await session.execute(stmt)).scalars())


async def test_prune_deletes_only_old_rows_that_were_rolled_up(session):
    start = datetime(2020, 2, 1, 0, 0, tzinfo=UTC)
    end = start + timedelta(hours=2)
    rolled_up = [start + timedelta(minutes=m) for m in (0, 20, 59)]
    not_rolled_up = start + timedelta(minutes=60)
    try:
        await _insert_at(session, *rolled_up, not_rolled_up)
        await repository.rollup_hour(session, start)

        # Smaller than the backlog, so it takes more than one batch.
        assert await repository.prune_raw_older_than(session, days=7, batch_size=2) >= 3
        assert await _raw_times(session, start, end) == [not_rolled_up]
    finally:
        await _delete_between(session, start, end)


async def test_hours_to_roll_up_skips_done_and_unfinished_hours(session):
    start = datetime(2020, 3, 1, 0, 0, tzinfo=UTC)
    end = start + timedelta(hours=3)
    try:
        await _insert_at(session, *(start + timedelta(hours=h, minutes=30) for h in range(3)))
        await repository.rollup_hour(session, start)

        hours = await repository.hours_to_roll_up(session, before=start + timedelta(hours=2, minutes=50))
        assert [h for h in hours if h >= start] == [start + timedelta(hours=1)]
    finally:
        await _delete_between(session, start, end)


async def test_cleanup_rolls_up_then_prunes_and_can_run_twice(session):
    start = datetime(2020, 4, 1, 0, 0, tzinfo=UTC)
    end = start + timedelta(hours=1)
    try:
        await _insert_at(session, start, start + timedelta(minutes=30))
        await clean_up_history()
        await clean_up_history()

        assert await _raw_times(session, start, end) == []
        rows = await repository.query_range(session, start, end)
        assert [(r["captured_at"], r["raw"]["sample_count"]) for r in rows] == [(start, 2)]
    finally:
        await _delete_between(session, start, end)


@pytest.mark.parametrize(("directions", "expected"), [((350, 10), 0), ((340, 350), 345), ((80, 100), 90)])
async def test_rollup_averages_wind_direction_around_the_compass(session, directions, expected):
    start = datetime(2020, 5, 1, 0, 0, tzinfo=UTC)
    end = start + timedelta(hours=1)
    try:
        for i, degrees in enumerate(directions):
            await _insert_at(session, start + timedelta(minutes=i), wind_direction_deg=degrees)
        await repository.rollup_hour(session, start)
        (row,) = await repository.query_range(session, start, end)
        assert row["wind_direction_deg"] == expected
    finally:
        await _delete_between(session, start, end)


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
