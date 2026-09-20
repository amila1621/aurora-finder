"""POST /api/ai/chat — free-tier quota vs unlimited pass holders. Auth dependencies are overridden
(tier resolution is covered in the auth tests) and Claude is stubbed, so no DB or network is used."""

from types import SimpleNamespace

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.core.cache import cache
from app.core.config import settings
from app.main import app
from app.modules.ai_chat.service import _build_system_prompt
from app.modules.dashboard import location_service
from app.modules.dashboard.fixture import build_fixture_snapshot
from app.modules.dashboard.location_service import LocationWeatherCache
from app.modules.dashboard.schemas import Weather
from app.modules.ai_chat.quota import WINDOW_SECONDS, ChatQuota, chat_quota
from app.modules.auth.dependencies import get_current_account, get_current_tier

pytestmark = pytest.mark.asyncio


@pytest_asyncio.fixture
async def http_client(monkeypatch):
    async def fake_reply(message, snapshot):
        return f"echo: {message}"

    monkeypatch.setattr("app.modules.ai_chat.router.get_chat_reply", fake_reply)
    monkeypatch.setattr(settings, "AI_CHAT_FREE_DAILY_LIMIT", 3)
    monkeypatch.setattr(settings, "AI_CHAT_FREE_GLOBAL_DAILY_LIMIT", 100)
    chat_quota.reset()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()
    chat_quota.reset()


def _as(tier: str, account_id: int | None = None):
    app.dependency_overrides[get_current_tier] = lambda: tier
    app.dependency_overrides[get_current_account] = lambda: SimpleNamespace(id=account_id) if account_id else None


class TestFreeTier:
    async def test_allows_up_to_limit_then_429(self, http_client):
        _as("free")
        remaining = []
        for _ in range(3):
            res = await http_client.post("/api/ai/chat", json={"message": "hi"})
            assert res.status_code == 200
            remaining.append(res.json()["remaining"])
        assert remaining == [2, 1, 0]

        res = await http_client.post("/api/ai/chat", json={"message": "hi"})
        assert res.status_code == 429
        assert "pass" in res.json()["detail"].lower()

    async def test_blocked_request_does_not_call_claude(self, http_client, monkeypatch):
        calls = []

        async def counting_reply(message, snapshot):
            calls.append(message)
            return "ok"

        monkeypatch.setattr("app.modules.ai_chat.router.get_chat_reply", counting_reply)
        monkeypatch.setattr(settings, "AI_CHAT_FREE_DAILY_LIMIT", 1)
        _as("free")
        await http_client.post("/api/ai/chat", json={"message": "one"})
        res = await http_client.post("/api/ai/chat", json={"message": "two"})
        assert res.status_code == 429
        assert calls == ["one"]

    async def test_logged_in_free_accounts_are_counted_separately(self, http_client):
        _as("free", account_id=1)
        for _ in range(3):
            assert (await http_client.post("/api/ai/chat", json={"message": "hi"})).status_code == 200
        assert (await http_client.post("/api/ai/chat", json={"message": "hi"})).status_code == 429

        _as("free", account_id=2)
        assert (await http_client.post("/api/ai/chat", json={"message": "hi"})).status_code == 200

    async def test_global_ceiling_blocks_even_fresh_clients(self, http_client, monkeypatch):
        monkeypatch.setattr(settings, "AI_CHAT_FREE_GLOBAL_DAILY_LIMIT", 2)
        _as("free", account_id=1)
        await http_client.post("/api/ai/chat", json={"message": "hi"})
        _as("free", account_id=2)
        await http_client.post("/api/ai/chat", json={"message": "hi"})
        _as("free", account_id=3)
        assert (await http_client.post("/api/ai/chat", json={"message": "hi"})).status_code == 429

    async def test_zero_limit_disables_free_chat(self, http_client, monkeypatch):
        monkeypatch.setattr(settings, "AI_CHAT_FREE_DAILY_LIMIT", 0)
        _as("free")
        assert (await http_client.post("/api/ai/chat", json={"message": "hi"})).status_code == 429


class TestPassHolders:
    async def test_premium_is_unlimited_and_not_metered(self, http_client):
        _as("premium", account_id=9)
        for _ in range(10):  # well past the free limit of 3
            res = await http_client.post("/api/ai/chat", json={"message": "hi"})
            assert res.status_code == 200
            assert res.json()["remaining"] is None

    async def test_premium_use_does_not_eat_free_ceiling(self, http_client, monkeypatch):
        monkeypatch.setattr(settings, "AI_CHAT_FREE_GLOBAL_DAILY_LIMIT", 1)
        _as("premium", account_id=9)
        for _ in range(5):
            await http_client.post("/api/ai/chat", json={"message": "hi"})
        _as("free")
        assert (await http_client.post("/api/ai/chat", json={"message": "hi"})).status_code == 200


class TestValidation:
    @pytest.mark.parametrize("message", ["", "x" * (settings.AI_CHAT_MAX_MESSAGE_CHARS + 1)])
    async def test_rejects_empty_and_oversized_messages(self, http_client, message):
        _as("premium", account_id=9)
        res = await http_client.post("/api/ai/chat", json={"message": message})
        assert res.status_code == 422


class TestChatLocation:
    """The reply is about the location the viewer picked; a lookup that can't be served falls back to
    the default location rather than failing the chat."""

    @pytest_asyncio.fixture
    async def seen(self, http_client, monkeypatch):
        snapshots = []

        async def capturing_reply(message, snapshot):
            snapshots.append(snapshot)
            return "ok"

        async def fake_weather(lat, lon):
            return Weather(source="open_meteo", temperature_c=-7.0, cloud_cover_pct=10)

        monkeypatch.setattr("app.modules.ai_chat.router.get_chat_reply", capturing_reply)
        monkeypatch.setattr(location_service, "get_weather_for_point", fake_weather)
        monkeypatch.setattr(location_service, "location_weather_cache", LocationWeatherCache(300, 30))
        await cache.set(build_fixture_snapshot().model_dump(mode="json"))
        _as("premium", account_id=9)
        yield snapshots
        await cache.set(None)

    async def test_no_location_uses_the_default_snapshot(self, http_client, seen):
        await http_client.post("/api/ai/chat", json={"message": "hi"})
        assert seen[0]["location"]["city"] == "Rovaniemi, Finland"

    async def test_place_uses_that_places_conditions(self, http_client, seen):
        res = await http_client.post("/api/ai/chat", json={"message": "hi", "place": "sodankyla"})
        assert res.status_code == 200
        assert seen[0]["location"]["city"] == "Sodankylä, Finland"
        assert seen[0]["weather"]["temperature_c"] == -7.0

    async def test_browser_coordinates_use_that_location(self, http_client, seen):
        await http_client.post("/api/ai/chat", json={"message": "hi", "lat": 48.2, "lon": 16.4})
        assert seen[0]["location"]["city"] == "Your location"
        assert seen[0]["weather"]["temperature_c"] == -7.0

    async def test_unknown_place_falls_back_to_the_default(self, http_client, seen):
        res = await http_client.post("/api/ai/chat", json={"message": "hi", "place": "atlantis"})
        assert res.status_code == 200
        assert seen[0]["location"]["city"] == "Rovaniemi, Finland"

    async def test_busy_upstream_falls_back_to_the_default(self, http_client, seen, monkeypatch):
        monkeypatch.setattr(location_service, "location_weather_cache", LocationWeatherCache(300, 0))
        res = await http_client.post("/api/ai/chat", json={"message": "hi", "place": "kemi"})
        assert res.status_code == 200
        assert seen[0]["location"]["city"] == "Rovaniemi, Finland"

    @pytest.mark.parametrize(
        "extra",
        [{"lat": 48.2}, {"lon": 16.4}, {"place": "kemi", "lat": 65.7, "lon": 24.5}, {"lat": 95, "lon": 0}],
    )
    async def test_rejects_malformed_locations(self, http_client, seen, extra):
        res = await http_client.post("/api/ai/chat", json={"message": "hi", **extra})
        assert res.status_code == 422

    async def test_prompt_names_the_location_with_coordinates(self):
        prompt = _build_system_prompt(build_fixture_snapshot().model_dump(mode="json"))
        assert "Rovaniemi, Finland (lat 66.50, lon 25.70)" in prompt


class TestChatQuota:
    async def test_window_expires(self, monkeypatch):
        now = [1000.0]
        monkeypatch.setattr("app.modules.ai_chat.quota.time.monotonic", lambda: now[0])
        q = ChatQuota()
        assert q.try_consume("k", 1, 10).allowed
        assert not q.try_consume("k", 1, 10).allowed
        now[0] += WINDOW_SECONDS + 1
        assert q.try_consume("k", 1, 10).allowed

    async def test_global_rejection_creates_no_client_entries(self):
        q = ChatQuota()
        assert q.try_consume("a", 5, 1).allowed
        for i in range(50):
            assert not q.try_consume(f"spoofed-{i}", 5, 1).allowed
        assert list(q._hits) == ["a"]
