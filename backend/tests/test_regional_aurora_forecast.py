"""Unit tests for the regional map's forecast assembly. Pure/async logic, no DB, no network —
`get_regional_forecast` takes the cloud-cover series as plain arguments (the caller,
`scheduler_job.py`, fetches it once and shares it with both the "now" score and the
forecast — see forecast_service.py's module docstring), so tests just pass fixture data
directly rather than mocking an HTTP call."""

from datetime import UTC, datetime, timedelta

import pytest

from app.modules.astronomy.solar_position import is_astronomical_night
from app.modules.dashboard.schemas import KpForecastPoint
from app.modules.regional_aurora.forecast_service import FORECAST_OFFSETS_HOURS, get_regional_forecast
from app.modules.regional_aurora.schemas import RegionalAuroraMap, RegionalAuroraPoint
from app.modules.regional_aurora.site_score import compute_site_score

pytestmark = pytest.mark.asyncio


def _fake_now_map() -> RegionalAuroraMap:
    return RegionalAuroraMap(
        generated_at=datetime.now(UTC),
        kp=3.0,
        points=[
            RegionalAuroraPoint(city="Rovaniemi, Finland", lat=66.5, lon=25.7, score=42, aurora_probability=60, cloud_cover_pct=40, light_pollution=0.3),
            RegionalAuroraPoint(city="Utsjoki, Finland", lat=69.9, lon=27.0, score=70, aurora_probability=90, cloud_cover_pct=10, light_pollution=0.1),
        ],
    )


def _fake_cloud_series():
    """Matches LOCATIONS' length (30 real places) — 48 hourly points, fixed 30% cover."""
    from app.modules.regional_aurora.locations import LOCATIONS

    now = datetime.now(UTC)
    hourly_time_tags = [(now + timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M") for h in range(48)]
    per_location = [[30.0 for _ in hourly_time_tags] for _ in LOCATIONS]
    return hourly_time_tags, per_location


class TestGetRegionalForecast:
    async def test_returns_all_configured_offsets_in_order(self):
        now_map = _fake_now_map()
        hourly_time_tags, per_location_clouds = _fake_cloud_series()

        forecast = await get_regional_forecast(now_map, [], 3.0, hourly_time_tags, per_location_clouds)

        assert [s.hours_ahead for s in forecast.snapshots] == FORECAST_OFFSETS_HOURS

    async def test_offset_zero_reuses_now_map_unchanged(self):
        now_map = _fake_now_map()
        hourly_time_tags, per_location_clouds = _fake_cloud_series()

        forecast = await get_regional_forecast(now_map, [], 3.0, hourly_time_tags, per_location_clouds)

        zero = forecast.snapshots[0]
        assert zero.hours_ahead == 0
        assert zero.is_approximate is False
        assert zero.kp == now_map.kp
        assert zero.points == now_map.points

    async def test_every_other_offset_is_marked_approximate(self):
        now_map = _fake_now_map()
        hourly_time_tags, per_location_clouds = _fake_cloud_series()

        forecast = await get_regional_forecast(now_map, [], 3.0, hourly_time_tags, per_location_clouds)

        for snapshot in forecast.snapshots[1:]:
            assert snapshot.is_approximate is True

    async def test_forecast_points_use_real_scoring_formula(self):
        now_map = _fake_now_map()
        hourly_time_tags, per_location_clouds = _fake_cloud_series()

        forecast = await get_regional_forecast(now_map, [], 3.0, hourly_time_tags, per_location_clouds)

        snapshot_3h = next(s for s in forecast.snapshots if s.hours_ahead == 3)
        point = snapshot_3h.points[0]
        # Cross-check by hand: same score() must come from compute_site_score with this
        # point's own (probability, cloud, light_pollution, is_dark) — proves forecast points
        # aren't bypassing the shared scoring formula. `is_dark` is recomputed the same way
        # (rather than asserted as a fixed True/False) since the test's "+3h" is a moving
        # target relative to `datetime.now(UTC)` and may or may not be dark depending on when
        # the suite runs.
        expected_is_dark = is_astronomical_night(point.lat, point.lon, datetime.now(UTC) + timedelta(hours=3))
        expected_score = compute_site_score(
            point.aurora_probability, point.cloud_cover_pct, point.light_pollution, expected_is_dark
        )
        assert point.is_dark == expected_is_dark
        assert point.score == expected_score

    async def test_falls_back_to_fallback_kp_when_forecast_is_empty(self):
        now_map = _fake_now_map()
        hourly_time_tags, per_location_clouds = _fake_cloud_series()

        forecast = await get_regional_forecast(now_map, [], 7.0, hourly_time_tags, per_location_clouds)

        for snapshot in forecast.snapshots[1:]:
            assert snapshot.kp == 7.0

    async def test_picks_nearest_kp_forecast_point(self):
        now_map = _fake_now_map()
        hourly_time_tags, per_location_clouds = _fake_cloud_series()
        now = datetime.now(UTC)
        kp_forecast = [
            KpForecastPoint(time_tag=(now + timedelta(hours=2)).strftime("%Y-%m-%d %H:%M:%S"), kp=2.0),
            KpForecastPoint(time_tag=(now + timedelta(hours=9)).strftime("%Y-%m-%d %H:%M:%S"), kp=6.0),
        ]

        forecast = await get_regional_forecast(now_map, kp_forecast, 0.0, hourly_time_tags, per_location_clouds)

        # offset=3 is closer to the hour-2 point than the hour-9 point.
        snapshot_3h = next(s for s in forecast.snapshots if s.hours_ahead == 3)
        assert snapshot_3h.kp == 2.0
        # offset=9 exactly matches the hour-9 point.
        snapshot_9h = next(s for s in forecast.snapshots if s.hours_ahead == 9)
        assert snapshot_9h.kp == 6.0

    async def test_never_raises_when_cloud_series_is_empty(self):
        """The upstream Open-Meteo fetch degraded to empty (see get_regional_scores) —
        forecast assembly must still complete, just with null cloud cover."""
        now_map = _fake_now_map()
        from app.modules.regional_aurora.locations import LOCATIONS

        forecast = await get_regional_forecast(now_map, [], 3.0, [], [[] for _ in LOCATIONS])

        assert len(forecast.snapshots) == len(FORECAST_OFFSETS_HOURS)
        for snapshot in forecast.snapshots[1:]:
            for point in snapshot.points:
                assert point.cloud_cover_pct is None
