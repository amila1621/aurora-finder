import pytest

from app.modules.aurora.scorer import compute_aurora_score, score_base, tiered
from app.modules.dashboard.schemas import SolarWind, Weather


class TestTiered:
    def test_returns_default_when_none(self):
        assert tiered(None, {5: 10, 1: 2}, default=99) == 99

    def test_returns_default_when_below_all_thresholds(self):
        assert tiered(0.5, {5: 10, 1: 2}, default=3) == 3

    def test_boundary_value_matches_exact_threshold(self):
        assert tiered(5, {7: 50, 5: 42, 4: 34}, default=3) == 42

    def test_value_between_thresholds_picks_lower(self):
        assert tiered(4.5, {7: 50, 5: 42, 4: 34}, default=3) == 34

    def test_value_above_highest_threshold(self):
        assert tiered(9, {7: 50, 5: 42}, default=3) == 50

    def test_unsorted_tiers_dict_still_works(self):
        # thresholds intentionally out of order in the dict literal
        assert tiered(6, {1: 8, 7: 50, 4: 34, 5: 42}, default=3) == 42


class TestScoreBase:
    def test_score_in_valid_range(self):
        score = score_base(kp=5, solar_wind_speed=500, solar_wind_bz=-6, solar_wind_density=8, cloud_cover_pct=30)
        assert 0 <= score <= 100

    def test_higher_kp_increases_score_all_else_equal(self):
        low = score_base(kp=2, solar_wind_speed=400, solar_wind_bz=-3, solar_wind_density=5, cloud_cover_pct=20)
        high = score_base(kp=7, solar_wind_speed=400, solar_wind_bz=-3, solar_wind_density=5, cloud_cover_pct=20)
        assert high > low

    def test_more_clouds_decreases_score_all_else_equal(self):
        clear = score_base(kp=4, solar_wind_speed=450, solar_wind_bz=-5, solar_wind_density=6, cloud_cover_pct=10)
        cloudy = score_base(kp=4, solar_wind_speed=450, solar_wind_bz=-5, solar_wind_density=6, cloud_cover_pct=90)
        assert clear > cloudy

    def test_faster_solar_wind_increases_score(self):
        slow = score_base(kp=4, solar_wind_speed=300, solar_wind_bz=-3, solar_wind_density=5, cloud_cover_pct=30)
        fast = score_base(kp=4, solar_wind_speed=650, solar_wind_bz=-3, solar_wind_density=5, cloud_cover_pct=30)
        assert fast > slow

    def test_more_southward_bz_increases_score(self):
        weak = score_base(kp=4, solar_wind_speed=450, solar_wind_bz=1, solar_wind_density=5, cloud_cover_pct=30)
        strong = score_base(kp=4, solar_wind_speed=450, solar_wind_bz=-12, solar_wind_density=5, cloud_cover_pct=30)
        assert strong > weak

    def test_missing_solar_wind_fields_dont_crash(self):
        score = score_base(kp=3, solar_wind_speed=None, solar_wind_bz=None, solar_wind_density=None, cloud_cover_pct=50)
        assert 0 <= score <= 100

    def test_extreme_storm_caps_at_100(self):
        score = score_base(kp=9, solar_wind_speed=900, solar_wind_bz=-30, solar_wind_density=30, cloud_cover_pct=0)
        assert score == 100

    def test_worst_case_conditions_score_low(self):
        score = score_base(kp=0, solar_wind_speed=None, solar_wind_bz=None, solar_wind_density=None, cloud_cover_pct=100)
        assert score < 20


@pytest.mark.asyncio
class TestComputeAuroraScore:
    async def test_degrades_gracefully_without_api_key(self, monkeypatch):
        # Simulate CLAUDE_API_KEY unset by making get_ai_client() return None,
        # regardless of whatever is actually configured in this environment.
        monkeypatch.setattr("app.modules.aurora.ai_enhancer.get_ai_client", lambda: None)

        solar_wind = SolarWind(speed=512.3, density=6.1, temperature=123456, bz=-6.2, bt=8.9)
        weather = Weather(source="fmi", cloud_cover_pct=35)

        result = await compute_aurora_score(kp=4.33, solar_wind=solar_wind, weather=weather)

        assert result.ai_available is False
        assert result.ai_adjustment == 0
        assert result.ai_rationale is None
        assert result.score == result.base_score
        assert 0 <= result.score <= 100
        assert 10 <= result.confidence <= 95
        assert isinstance(result.key_factors, list)

    async def test_score_matches_base_plus_adjustment(self, monkeypatch):
        async def fake_adjustment(*_args, **_kwargs):
            return 7, "Southward Bz and fast solar wind favor visibility tonight."

        monkeypatch.setattr("app.modules.aurora.scorer.get_ai_adjustment", fake_adjustment)

        solar_wind = SolarWind(speed=512.3, density=6.1, temperature=123456, bz=-6.2, bt=8.9)
        weather = Weather(source="fmi", cloud_cover_pct=35)

        result = await compute_aurora_score(kp=4.33, solar_wind=solar_wind, weather=weather)

        assert result.ai_available is True
        assert result.ai_adjustment == 7
        assert result.score == max(0, min(100, result.base_score + 7))


@pytest.mark.asyncio
class TestAiAdjustmentThrottle:
    """The Claude call is shared by all viewers, so it runs at most once per interval."""

    @pytest.fixture(autouse=True)
    def _fresh_cache(self):
        from app.modules.aurora import ai_enhancer

        ai_enhancer.reset_cache()
        yield
        ai_enhancer.reset_cache()

    def _inputs(self):
        return (
            50, 60, 4.0,
            SolarWind(speed=450, density=5, bz=-3, bt=5),
            Weather(source="fmi", temperature_c=-5, cloud_cover_pct=20),
        )

    async def test_reuses_last_adjustment_within_interval_then_refreshes(self, monkeypatch):
        from app.modules.aurora import ai_enhancer

        now = [1000.0]
        calls = []

        async def fake_request(*args):
            calls.append(now[0])
            return 4, "looks good"

        monkeypatch.setattr(ai_enhancer.time, "monotonic", lambda: now[0])
        monkeypatch.setattr(ai_enhancer, "_request_adjustment", fake_request)
        interval = ai_enhancer.settings.AI_ADJUSTMENT_INTERVAL_SECONDS

        for _ in range(3):  # ticks 50s apart, all inside one interval
            assert await ai_enhancer.get_ai_adjustment(*self._inputs()) == (4, "looks good")
            now[0] += 50
        assert len(calls) == 1

        now[0] += interval
        await ai_enhancer.get_ai_adjustment(*self._inputs())
        assert len(calls) == 2

    async def test_failure_is_not_cached_and_retries_next_tick(self, monkeypatch):
        from app.modules.aurora import ai_enhancer

        calls = []

        async def failing_request(*args):
            calls.append(1)
            return 0, None

        monkeypatch.setattr(ai_enhancer, "_request_adjustment", failing_request)
        assert await ai_enhancer.get_ai_adjustment(*self._inputs()) == (0, None)
        assert await ai_enhancer.get_ai_adjustment(*self._inputs()) == (0, None)
        assert len(calls) == 2
