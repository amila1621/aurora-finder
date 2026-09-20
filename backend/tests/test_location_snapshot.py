"""Per-viewer locations: `GET /api/places` and `GET /api/dashboard/at`, plus the weather cache.
Weather is stubbed — nothing here touches the network."""

import asyncio

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.core.cache import cache
from app.main import app
from app.modules.dashboard import location_service
from app.modules.dashboard.fixture import build_fixture_snapshot
from app.modules.dashboard.location_service import LocationBusy, LocationWeatherCache
from app.modules.dashboard.places import PLACES, list_places, nearest_place, place_id, snap_to_grid
from app.modules.dashboard.schemas import Weather

pytestmark = pytest.mark.asyncio


def _weather(temp: float | None = -3.0, cloud: int = 20) -> Weather:
    return Weather(source="open_meteo", temperature_c=temp, cloud_cover_pct=cloud)


@pytest_asyncio.fixture
async def client(monkeypatch):
    calls: list[tuple[float, float]] = []

    async def fake_weather(lat: float, lon: float) -> Weather:
        calls.append((lat, lon))
        return _weather()

    monkeypatch.setattr(location_service, "get_weather_for_point", fake_weather)
    monkeypatch.setattr(
        location_service,
        "location_weather_cache",
        LocationWeatherCache(ttl_seconds=300, fetches_per_minute=30),
    )
    await cache.set(build_fixture_snapshot().model_dump(mode="json"))
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        c.calls = calls
        yield c
    await cache.set(None)


class TestPlaces:
    async def test_ids_are_ascii_slugs(self):
        assert place_id("Sodankylä, Finland") == "sodankyla"
        assert place_id("Äkäslompolo, Finland") == "akaslompolo"
        assert place_id("Rovaniemi, Finland") == "rovaniemi"

    async def test_every_place_has_a_unique_id(self):
        assert len(PLACES) == len(list_places())
        assert "rovaniemi" in PLACES

    async def test_snap_to_grid_buckets_nearby_points(self):
        assert snap_to_grid(48.21, 16.37) == snap_to_grid(48.30, 16.30) == (48.25, 16.25)

    async def test_nearest_place_finds_the_town_itself(self):
        place, km = nearest_place(67.4167, 26.6)
        assert place["city"] == "Sodankylä, Finland"
        assert km < 1


class TestPlacesEndpoint:
    async def test_lists_places(self, client):
        resp = await client.get("/api/places")
        assert resp.status_code == 200
        ids = {p["id"] for p in resp.json()}
        assert {"rovaniemi", "sodankyla"} <= ids


class TestSnapshotAt:
    async def test_named_place_gets_its_own_weather_and_location(self, client):
        resp = await client.get("/api/dashboard/at", params={"place": "sodankyla"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["location"]["city"] == "Sodankylä, Finland"
        assert body["weather"]["source"] == "open_meteo"
        assert body["weather"]["temperature_c"] == -3.0
        assert client.calls == [(67.41667, 26.6)]

    async def test_other_places_never_get_the_ai_adjustment(self, client):
        body = (await client.get("/api/dashboard/at", params={"place": "kemi"})).json()
        assert body["aurora"]["ai_adjustment"] == 0
        assert body["aurora"]["ai_available"] is False
        assert body["aurora"]["ai_rationale"] is None
        assert body["aurora"]["score"] == body["aurora"]["base_score"]

    async def test_named_place_uses_its_own_light_pollution(self, client):
        rovaniemi = (await client.get("/api/dashboard/at", params={"place": "rovaniemi"})).json()
        kilpisjarvi = (await client.get("/api/dashboard/at", params={"place": "kilpisjarvi"})).json()
        assert kilpisjarvi["astronomy"]["dark_sky"]["local_bortle"] < rovaniemi["astronomy"]["dark_sky"]["local_bortle"]
        assert kilpisjarvi["astronomy"]["dark_sky"]["nearest_place"] is None

    async def test_default_place_is_the_ticks_snapshot_and_fetches_nothing(self, client):
        body = (await client.get("/api/dashboard/at", params={"place": "rovaniemi"})).json()
        assert body["location"]["city"] == "Rovaniemi, Finland"
        assert client.calls == []

    async def test_weather_is_cached_per_place(self, client):
        for _ in range(3):
            await client.get("/api/dashboard/at", params={"place": "kemi"})
        assert len(client.calls) == 1

    async def test_device_location_near_a_place_borrows_its_light_data(self, client):
        resp = await client.get("/api/dashboard/at", params={"lat": 67.5, "lon": 26.5})
        assert resp.status_code == 200
        body = resp.json()
        assert body["location"]["city"] == "Your location"
        dark_sky = body["astronomy"]["dark_sky"]
        assert dark_sky["nearest_place"] == "Sodankylä"
        assert dark_sky["nearest_distance_km"] <= 100
        assert dark_sky["estimated"] is False

    async def test_device_location_far_from_any_place_is_flagged_as_an_estimate(self, client):
        resp = await client.get("/api/dashboard/at", params={"lat": 40.4, "lon": -3.7})
        assert resp.status_code == 200
        dark_sky = resp.json()["astronomy"]["dark_sky"]
        assert dark_sky["estimated"] is True
        assert dark_sky["nearest_place"] is None
        factors = [f["name"] for f in resp.json()["aurora"]["key_factors"]]
        assert "Far from the aurora oval" in factors

    async def test_nearby_device_locations_share_one_weather_fetch(self, client):
        await client.get("/api/dashboard/at", params={"lat": 48.21, "lon": 16.37})
        await client.get("/api/dashboard/at", params={"lat": 48.30, "lon": 16.30})
        assert len(client.calls) == 1

    @pytest.mark.parametrize(
        "params",
        [{}, {"place": "kemi", "lat": 65.7, "lon": 24.5}, {"lat": 65.7}, {"lon": 24.5}],
    )
    async def test_needs_exactly_a_place_or_both_coordinates(self, client, params):
        assert (await client.get("/api/dashboard/at", params=params)).status_code == 422

    async def test_rejects_out_of_range_coordinates(self, client):
        assert (await client.get("/api/dashboard/at", params={"lat": 91, "lon": 0})).status_code == 422
        assert (await client.get("/api/dashboard/at", params={"lat": 0, "lon": 181})).status_code == 422

    async def test_unknown_place_is_404(self, client):
        assert (await client.get("/api/dashboard/at", params={"place": "atlantis"})).status_code == 404

    async def test_503_before_the_first_tick(self, client):
        await cache.set(None)
        assert (await client.get("/api/dashboard/at", params={"place": "kemi"})).status_code == 503

    async def test_free_tier_is_trimmed_like_the_default_snapshot(self, client):
        body = (await client.get("/api/dashboard/at", params={"place": "kemi"})).json()
        assert body["space_weather"]["kp_forecast"] == []
        assert body["astronomy"]["optimal_viewing_window"] == {"start": None, "end": None}

    async def test_429_when_upstream_fetch_budget_is_spent(self, client, monkeypatch):
        monkeypatch.setattr(
            location_service, "location_weather_cache", LocationWeatherCache(ttl_seconds=300, fetches_per_minute=1)
        )
        assert (await client.get("/api/dashboard/at", params={"place": "kemi"})).status_code == 200
        resp = await client.get("/api/dashboard/at", params={"place": "tornio"})
        assert resp.status_code == 429
        assert resp.headers["Retry-After"]
        # A cached cell still answers while the budget is spent.
        assert (await client.get("/api/dashboard/at", params={"place": "kemi"})).status_code == 200


class TestLocationWeatherCache:
    async def test_concurrent_requests_for_one_cell_fetch_once(self, monkeypatch):
        calls = 0

        async def slow_weather(lat, lon):
            nonlocal calls
            calls += 1
            await asyncio.sleep(0.05)
            return _weather()

        monkeypatch.setattr(location_service, "get_weather_for_point", slow_weather)
        weather_cache = LocationWeatherCache(ttl_seconds=300, fetches_per_minute=30)
        await asyncio.gather(*(weather_cache.get(65.0, 25.0) for _ in range(5)))
        assert calls == 1

    async def test_failed_fetch_is_not_cached(self, monkeypatch):
        calls = 0

        async def failing_weather(lat, lon):
            nonlocal calls
            calls += 1
            return _weather(temp=None)

        monkeypatch.setattr(location_service, "get_weather_for_point", failing_weather)
        weather_cache = LocationWeatherCache(ttl_seconds=300, fetches_per_minute=30)
        await weather_cache.get(65.0, 25.0)
        await weather_cache.get(65.0, 25.0)
        assert calls == 2

    async def test_expired_entry_is_refetched(self, monkeypatch):
        calls = 0

        async def weather(lat, lon):
            nonlocal calls
            calls += 1
            return _weather()

        monkeypatch.setattr(location_service, "get_weather_for_point", weather)
        weather_cache = LocationWeatherCache(ttl_seconds=0, fetches_per_minute=30)
        await weather_cache.get(65.0, 25.0)
        await weather_cache.get(65.0, 25.0)
        assert calls == 2

    async def test_oldest_cell_is_evicted_past_the_cap(self, monkeypatch):
        async def weather(lat, lon):
            return _weather()

        monkeypatch.setattr(location_service, "get_weather_for_point", weather)
        weather_cache = LocationWeatherCache(ttl_seconds=300, fetches_per_minute=100, max_cells=2)
        for lat in (60.0, 61.0, 62.0):
            await weather_cache.get(lat, 25.0)
        assert list(weather_cache._entries) == [(61.0, 25.0), (62.0, 25.0)]

    async def test_fetch_budget_raises_location_busy(self, monkeypatch):
        async def weather(lat, lon):
            return _weather()

        monkeypatch.setattr(location_service, "get_weather_for_point", weather)
        weather_cache = LocationWeatherCache(ttl_seconds=300, fetches_per_minute=1)
        await weather_cache.get(60.0, 25.0)
        with pytest.raises(LocationBusy):
            await weather_cache.get(61.0, 25.0)
