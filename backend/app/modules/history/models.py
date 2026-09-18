"""SQLAlchemy 2.0 declarative models for the `history` module.

Source of truth for the `aurora_int` history schema — see docs/AGENT_CONTRACTS.md §3.
Three tables:
  - `snapshots`         one row per scheduler tick, flattened DashboardSnapshot + raw JSONB
  - `snapshots_hourly`  same shape, one row/hour, AVG-aggregated by `rollup_hour()`
  - `webcam_observations` per-webcam-per-tick detection log
"""

from __future__ import annotations

from sqlalchemy import (
    ARRAY,
    BigInteger,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import DOUBLE_PRECISION, JSONB, REAL, TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base

# NOTE: `snapshots` and `snapshots_hourly` intentionally duplicate their column list
# (rather than sharing a declarative mixin) — both tables are simple enough that this
# is clearer than fighting SQLAlchemy mixin/PK plumbing, and it matches the spec's
# `CREATE TABLE snapshots_hourly (LIKE snapshots INCLUDING DEFAULTS)` shape 1:1.


class Snapshot(Base):
    __tablename__ = "snapshots"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    captured_at: Mapped[object] = mapped_column(TIMESTAMP(timezone=True), nullable=False)

    # space_weather
    kp_index: Mapped[float | None] = mapped_column(Numeric(3, 2))
    kp_forecast: Mapped[list | None] = mapped_column(JSONB)
    solar_wind_speed_kms: Mapped[float | None] = mapped_column(Numeric(6, 1))
    solar_wind_density: Mapped[float | None] = mapped_column(Numeric(6, 2))
    solar_wind_temperature_k: Mapped[float | None] = mapped_column(Numeric(10, 1))
    bz_gsm: Mapped[float | None] = mapped_column(Numeric(6, 2))
    bt: Mapped[float | None] = mapped_column(Numeric(6, 2))
    xray_flux_wm2: Mapped[float | None] = mapped_column(DOUBLE_PRECISION)
    xray_class: Mapped[str | None] = mapped_column(String(2))

    # weather
    weather_source: Mapped[str | None] = mapped_column(String(10))
    temperature_c: Mapped[float | None] = mapped_column(Numeric(5, 2))
    feels_like_c: Mapped[float | None] = mapped_column(Numeric(5, 2))
    cloud_cover_pct: Mapped[int | None] = mapped_column(SmallInteger)
    humidity_pct: Mapped[int | None] = mapped_column(SmallInteger)
    wind_speed_kmh: Mapped[float | None] = mapped_column(Numeric(5, 1))
    wind_direction_deg: Mapped[int | None] = mapped_column(SmallInteger)
    pressure_hpa: Mapped[float | None] = mapped_column(Numeric(6, 1))
    visibility_m: Mapped[int | None] = mapped_column(Integer)

    # aurora
    aurora_score: Mapped[int | None] = mapped_column(SmallInteger)
    aurora_score_base: Mapped[int | None] = mapped_column(SmallInteger)
    aurora_ai_adjustment: Mapped[int | None] = mapped_column(SmallInteger)
    aurora_confidence: Mapped[int | None] = mapped_column(SmallInteger)

    # location
    location_lat: Mapped[float | None] = mapped_column(Numeric(6, 3))
    location_lon: Mapped[float | None] = mapped_column(Numeric(6, 3))
    location_city: Mapped[str | None] = mapped_column(String(100))

    # astronomy
    moon_illumination_pct: Mapped[int | None] = mapped_column(SmallInteger)
    sun_elevation_deg: Mapped[float | None] = mapped_column(Numeric(5, 2))

    # full DashboardSnapshot, forward-compat without new migrations
    raw: Mapped[dict] = mapped_column(JSONB, nullable=False)

    __table_args__ = (Index("idx_snapshots_captured_at", "captured_at", postgresql_ops={"captured_at": "DESC"}),)


class SnapshotHourly(Base):
    __tablename__ = "snapshots_hourly"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    captured_at: Mapped[object] = mapped_column(TIMESTAMP(timezone=True), nullable=False)

    kp_index: Mapped[float | None] = mapped_column(Numeric(3, 2))
    kp_forecast: Mapped[list | None] = mapped_column(JSONB)
    solar_wind_speed_kms: Mapped[float | None] = mapped_column(Numeric(6, 1))
    solar_wind_density: Mapped[float | None] = mapped_column(Numeric(6, 2))
    solar_wind_temperature_k: Mapped[float | None] = mapped_column(Numeric(10, 1))
    bz_gsm: Mapped[float | None] = mapped_column(Numeric(6, 2))
    bt: Mapped[float | None] = mapped_column(Numeric(6, 2))
    xray_flux_wm2: Mapped[float | None] = mapped_column(DOUBLE_PRECISION)
    xray_class: Mapped[str | None] = mapped_column(String(2))

    weather_source: Mapped[str | None] = mapped_column(String(10))
    temperature_c: Mapped[float | None] = mapped_column(Numeric(5, 2))
    feels_like_c: Mapped[float | None] = mapped_column(Numeric(5, 2))
    cloud_cover_pct: Mapped[int | None] = mapped_column(SmallInteger)
    humidity_pct: Mapped[int | None] = mapped_column(SmallInteger)
    wind_speed_kmh: Mapped[float | None] = mapped_column(Numeric(5, 1))
    wind_direction_deg: Mapped[int | None] = mapped_column(SmallInteger)
    pressure_hpa: Mapped[float | None] = mapped_column(Numeric(6, 1))
    visibility_m: Mapped[int | None] = mapped_column(Integer)

    aurora_score: Mapped[int | None] = mapped_column(SmallInteger)
    aurora_score_base: Mapped[int | None] = mapped_column(SmallInteger)
    aurora_ai_adjustment: Mapped[int | None] = mapped_column(SmallInteger)
    aurora_confidence: Mapped[int | None] = mapped_column(SmallInteger)

    location_lat: Mapped[float | None] = mapped_column(Numeric(6, 3))
    location_lon: Mapped[float | None] = mapped_column(Numeric(6, 3))
    location_city: Mapped[str | None] = mapped_column(String(100))

    moon_illumination_pct: Mapped[int | None] = mapped_column(SmallInteger)
    sun_elevation_deg: Mapped[float | None] = mapped_column(Numeric(5, 2))

    raw: Mapped[dict] = mapped_column(JSONB, nullable=False)

    __table_args__ = (
        Index("idx_snapshots_hourly_captured_at", "captured_at", postgresql_ops={"captured_at": "DESC"}),
    )


class WebcamObservationRow(Base):
    __tablename__ = "webcam_observations"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    webcam_id: Mapped[str] = mapped_column(String(50), nullable=False)
    captured_at: Mapped[object] = mapped_column(TIMESTAMP(timezone=True), nullable=False)
    aurora_probability: Mapped[float | None] = mapped_column(REAL)
    detected_colors: Mapped[list[str] | None] = mapped_column(ARRAY(Text))
    confidence: Mapped[float | None] = mapped_column(REAL)

    __table_args__ = (
        Index("idx_webcam_obs_time", "webcam_id", "captured_at", postgresql_ops={"captured_at": "DESC"}),
    )
