"""Unit tests for the Open-Meteo cloud-cover forecast series and its stale-fallback cache.
HTTP is stubbed via monkeypatch (no network) — matches this repo's established pattern of
monkeypatching the client call rather than hitting real external services in tests."""

import httpx
import pytest

import app.modules.weather.open_meteo_client as open_meteo_client
from app.modules.weather.open_meteo_client import fetch_cloud_cover_forecast_series

pytestmark = pytest.mark.asyncio


class _FakeResponse:
    def __init__(self, json_data, status_code=200):
        self._json_data = json_data
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            request = httpx.Request("GET", "https://api.open-meteo.com/v1/forecast")
            response = httpx.Response(self.status_code, request=request)
            raise httpx.HTTPStatusError("error", request=request, response=response)

    def json(self):
        return self._json_data


class _FakeAsyncClient:
    def __init__(self, response=None, exc=None):
        self._response = response
        self._exc = exc

    def __call__(self, *args, **kwargs):
        return self

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc_info):
        return False

    async def get(self, *args, **kwargs):
        if self._exc is not None:
            raise self._exc
        return self._response


def _ok_payload(locations, time_tags, cloud_values):
    return [
        {"hourly": {"time": time_tags, "cloud_cover": cloud_values}} for _ in locations
    ]


@pytest.fixture(autouse=True)
def _reset_cache():
    """The fallback cache is module-level state shared across ticks in production — reset it
    between tests so one test's success doesn't leak into another's failure-path assertions."""
    open_meteo_client._last_good_cloud_series = None
    yield
    open_meteo_client._last_good_cloud_series = None


class TestFetchCloudCoverForecastSeries:
    async def test_returns_empty_for_no_locations(self):
        tags, per_location = await fetch_cloud_cover_forecast_series([])
        assert tags == []
        assert per_location == []

    async def test_returns_parsed_series_on_success(self, monkeypatch):
        locations = [(66.5, 25.7)]
        payload = _ok_payload(locations, ["2026-09-18T20:00"], [30.0])
        monkeypatch.setattr(open_meteo_client.httpx, "AsyncClient", _FakeAsyncClient(_FakeResponse(payload)))

        tags, per_location = await fetch_cloud_cover_forecast_series(locations)

        assert tags == ["2026-09-18T20:00"]
        assert per_location == [[30.0]]

    async def test_returns_empty_on_failure_with_no_prior_success(self, monkeypatch):
        locations = [(66.5, 25.7), (67.0, 26.0)]
        monkeypatch.setattr(
            open_meteo_client.httpx, "AsyncClient", _FakeAsyncClient(_FakeResponse({}, status_code=429))
        )

        tags, per_location = await fetch_cloud_cover_forecast_series(locations)

        assert tags == []
        assert per_location == [[], []]

    async def test_falls_back_to_last_good_series_on_failure(self, monkeypatch):
        from datetime import UTC, datetime, timedelta

        locations = [(66.5, 25.7)]
        payload = _ok_payload(locations, ["2026-09-18T20:00"], [42.0])
        monkeypatch.setattr(open_meteo_client.httpx, "AsyncClient", _FakeAsyncClient(_FakeResponse(payload)))
        good_tags, good_series = await fetch_cloud_cover_forecast_series(locations)

        # Backdate the cached fetch past the refetch-throttle window so the next call actually
        # attempts (and fails) a network request, instead of short-circuiting to the cached
        # value via the throttle before ever reaching the failure path this test targets.
        fetched_at, tags, series = open_meteo_client._last_good_cloud_series
        open_meteo_client._last_good_cloud_series = (fetched_at - timedelta(minutes=30), tags, series)

        monkeypatch.setattr(
            open_meteo_client.httpx, "AsyncClient", _FakeAsyncClient(_FakeResponse({}, status_code=429))
        )
        tags, per_location = await fetch_cloud_cover_forecast_series(locations)

        assert tags == good_tags
        assert per_location == good_series

    async def test_throttles_to_one_fetch_per_refetch_interval(self, monkeypatch):
        locations = [(66.5, 25.7)]
        payload = _ok_payload(locations, ["2026-09-18T20:00"], [42.0])
        fake_client = _FakeAsyncClient(_FakeResponse(payload))
        monkeypatch.setattr(open_meteo_client.httpx, "AsyncClient", fake_client)
        calls = []
        real_get = fake_client.get

        async def counting_get(*args, **kwargs):
            calls.append(1)
            return await real_get(*args, **kwargs)

        fake_client.get = counting_get

        await fetch_cloud_cover_forecast_series(locations)
        await fetch_cloud_cover_forecast_series(locations)

        assert len(calls) == 1

    async def test_does_not_fall_back_to_a_stale_cached_series(self, monkeypatch):
        from datetime import UTC, datetime, timedelta

        locations = [(66.5, 25.7)]
        open_meteo_client._last_good_cloud_series = (
            datetime.now(UTC) - timedelta(hours=4),
            ["2026-09-18T12:00"],
            [[10.0]],
        )
        monkeypatch.setattr(
            open_meteo_client.httpx, "AsyncClient", _FakeAsyncClient(_FakeResponse({}, status_code=429))
        )

        tags, per_location = await fetch_cloud_cover_forecast_series(locations)

        assert tags == []
        assert per_location == [[]]
