"""Data-access layer for the `history` module.

All functions take an `AsyncSession` (see `app.core.db.get_session`) and commit their
own work — callers don't need to manage transactions beyond providing the session.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import insert, inspect, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.modules.dashboard.schemas import DashboardSnapshot, WebcamObservation
from app.modules.history.models import Snapshot, SnapshotHourly, WebcamObservationRow

# If a requested range spans more than this, auto-serve from the hourly rollup table
# instead of raw per-tick snapshots (unless the caller explicitly pins `use_hourly`).
_AUTO_HOURLY_THRESHOLD = timedelta(hours=48)


def _model_to_dict(obj) -> dict:
    """Flatten a mapped ORM instance into a plain dict (column attrs only)."""
    return {attr.key: getattr(obj, attr.key) for attr in inspect(obj).mapper.column_attrs}


async def insert_snapshot(session: AsyncSession, snapshot: DashboardSnapshot) -> None:
    """Flatten a `DashboardSnapshot` into a `snapshots` row and persist it.

    The full snapshot is also stored verbatim in the `raw` JSONB column so future
    fields can be read back without a migration.
    """
    kp_forecast = [point.model_dump(mode="json") for point in snapshot.space_weather.kp_forecast]

    row = Snapshot(
        captured_at=snapshot.generated_at,
        kp_index=snapshot.space_weather.kp.value,
        kp_forecast=kp_forecast or None,
        solar_wind_speed_kms=snapshot.space_weather.solar_wind.speed,
        solar_wind_density=snapshot.space_weather.solar_wind.density,
        solar_wind_temperature_k=snapshot.space_weather.solar_wind.temperature,
        bz_gsm=snapshot.space_weather.solar_wind.bz,
        bt=snapshot.space_weather.solar_wind.bt,
        xray_flux_wm2=snapshot.space_weather.xray.flux,
        xray_class=snapshot.space_weather.xray.xray_class,
        weather_source=snapshot.weather.source,
        temperature_c=snapshot.weather.temperature_c,
        feels_like_c=snapshot.weather.feels_like_c,
        cloud_cover_pct=snapshot.weather.cloud_cover_pct,
        humidity_pct=snapshot.weather.humidity_pct,
        wind_speed_kmh=snapshot.weather.wind_speed_kmh,
        wind_direction_deg=snapshot.weather.wind_direction_deg,
        pressure_hpa=snapshot.weather.pressure_hpa,
        visibility_m=snapshot.weather.visibility_m,
        aurora_score=snapshot.aurora.score,
        aurora_score_base=snapshot.aurora.base_score,
        aurora_ai_adjustment=snapshot.aurora.ai_adjustment,
        aurora_confidence=snapshot.aurora.confidence,
        location_lat=snapshot.location.lat,
        location_lon=snapshot.location.lon,
        location_city=snapshot.location.city,
        moon_illumination_pct=snapshot.astronomy.moon.illumination_pct,
        sun_elevation_deg=snapshot.astronomy.sun_elevation_deg,
        raw=snapshot.model_dump(mode="json"),
    )
    session.add(row)
    await session.commit()


def _pick_table(from_ts: datetime, to_ts: datetime, use_hourly: bool):
    if use_hourly:
        return SnapshotHourly
    if (to_ts - from_ts) > _AUTO_HOURLY_THRESHOLD:
        return SnapshotHourly
    # Raw rows this old have been pruned.
    if from_ts < datetime.now(from_ts.tzinfo) - timedelta(days=settings.HISTORY_RAW_RETENTION_DAYS):
        return SnapshotHourly
    return Snapshot


async def query_range(
    session: AsyncSession, from_ts: datetime, to_ts: datetime, use_hourly: bool = False
) -> list[dict]:
    """Return persisted snapshots/rollups in `[from_ts, to_ts]`, ordered by time.

    Picks `snapshots_hourly` automatically for wide ranges (> 48h), to avoid returning
    an unbounded number of raw rows, and for ranges starting before the raw retention cutoff; pass `use_hourly=True`/`False` to force a table.
    """
    table = _pick_table(from_ts, to_ts, use_hourly)
    stmt = (
        select(table)
        .where(table.captured_at >= from_ts, table.captured_at <= to_ts)
        .order_by(table.captured_at)
    )
    result = await session.execute(stmt)
    return [_model_to_dict(row) for row in result.scalars().all()]


async def rollup_hour(session: AsyncSession, hour_start: datetime) -> None:
    """Aggregate all `snapshots` rows in `[hour_start, hour_start + 1h)` into one
    `snapshots_hourly` row (AVG for numeric columns). No-op if no rows exist in the
    window. Idempotency is the caller's responsibility (e.g. delete-then-insert or
    only call this once per hour from the scheduler).
    """
    hour_end = hour_start + timedelta(hours=1)
    stmt = text(
        """
        INSERT INTO snapshots_hourly (
            captured_at, kp_index, kp_forecast, solar_wind_speed_kms, solar_wind_density,
            solar_wind_temperature_k, bz_gsm, bt, xray_flux_wm2, xray_class,
            weather_source, temperature_c, feels_like_c, cloud_cover_pct, humidity_pct,
            wind_speed_kmh, wind_direction_deg, pressure_hpa, visibility_m,
            aurora_score, aurora_score_base, aurora_ai_adjustment, aurora_confidence,
            location_lat, location_lon, location_city,
            moon_illumination_pct, sun_elevation_deg, raw
        )
        SELECT
            :hour_start ::timestamptz AS captured_at,
            AVG(kp_index),
            NULL,  -- kp_forecast is a point-in-time array; not meaningful to average
            AVG(solar_wind_speed_kms),
            AVG(solar_wind_density),
            AVG(solar_wind_temperature_k),
            AVG(bz_gsm),
            AVG(bt),
            AVG(xray_flux_wm2),
            MODE() WITHIN GROUP (ORDER BY xray_class),
            MODE() WITHIN GROUP (ORDER BY weather_source),
            AVG(temperature_c),
            AVG(feels_like_c),
            ROUND(AVG(cloud_cover_pct))::smallint,
            ROUND(AVG(humidity_pct))::smallint,
            AVG(wind_speed_kmh),
            -- Circular mean: a plain average of 350 and 10 degrees would say south, not north.
            (ROUND(DEGREES(ATAN2(
                AVG(SIN(RADIANS(wind_direction_deg))), AVG(COS(RADIANS(wind_direction_deg)))
            )))::integer + 360) % 360,
            AVG(pressure_hpa),
            ROUND(AVG(visibility_m))::integer,
            ROUND(AVG(aurora_score))::smallint,
            ROUND(AVG(aurora_score_base))::smallint,
            ROUND(AVG(aurora_ai_adjustment))::smallint,
            ROUND(AVG(aurora_confidence))::smallint,
            AVG(location_lat),
            AVG(location_lon),
            MODE() WITHIN GROUP (ORDER BY location_city),
            ROUND(AVG(moon_illumination_pct))::smallint,
            AVG(sun_elevation_deg),
            jsonb_build_object(
                'rollup', true,
                'sample_count', COUNT(*),
                'hour_start', :hour_start_iso ::text,
                'hour_end', :hour_end_iso ::text
            )
        FROM snapshots
        WHERE captured_at >= :hour_start ::timestamptz AND captured_at < :hour_end ::timestamptz
        HAVING COUNT(*) > 0
        """
    )
    await session.execute(
        stmt,
        {
            "hour_start": hour_start,
            "hour_end": hour_end,
            "hour_start_iso": hour_start.isoformat(),
            "hour_end_iso": hour_end.isoformat(),
        },
    )
    await session.commit()


async def hours_to_roll_up(session: AsyncSession, before: datetime) -> list[datetime]:
    """Hours (UTC) that ended by `before` and have raw rows but no `snapshots_hourly` row, oldest first."""
    stmt = text(
        """
        SELECT DISTINCT date_trunc('hour', captured_at, 'UTC') AS hour
        FROM snapshots
        WHERE captured_at < date_trunc('hour', :before ::timestamptz, 'UTC')
        EXCEPT
        SELECT captured_at FROM snapshots_hourly
        ORDER BY hour
        """
    )
    return list((await session.execute(stmt, {"before": before})).scalars())


async def prune_raw_older_than(session: AsyncSession, days: int, batch_size: int = 5000) -> int:
    """Delete `snapshots` rows older than `days` days. Returns the number deleted.

    Rows whose hour has no `snapshots_hourly` row are kept, so nothing is lost if a rollup failed.
    Commits per batch, so a large backlog doesn't become one long transaction.
    """
    stmt = text(
        """
        DELETE FROM snapshots WHERE id IN (
            SELECT s.id FROM snapshots s
            WHERE s.captured_at < :cutoff ::timestamptz
              AND EXISTS (
                  SELECT 1 FROM snapshots_hourly h
                  WHERE h.captured_at = date_trunc('hour', s.captured_at, 'UTC')
              )
            LIMIT :batch_size
        )
        """
    )
    cutoff = datetime.now(UTC) - timedelta(days=days)
    deleted = 0
    while True:
        result = await session.execute(stmt, {"cutoff": cutoff, "batch_size": batch_size})
        await session.commit()
        deleted += result.rowcount
        if result.rowcount < batch_size:
            return deleted


async def insert_webcam_observations(
    session: AsyncSession, captured_at: datetime, observations: list[WebcamObservation]
) -> None:
    """Bulk insert one `webcam_observations` row per observation for this tick."""
    if not observations:
        return
    rows = [
        {
            "webcam_id": obs.id,
            "captured_at": captured_at,
            "aurora_probability": obs.aurora_probability,
            "detected_colors": obs.detected_colors or None,
            "confidence": obs.confidence,
        }
        for obs in observations
    ]
    await session.execute(insert(WebcamObservationRow), rows)
    await session.commit()
