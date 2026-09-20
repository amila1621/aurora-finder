"""POST /api/ai/chat — free-tier quota vs unlimited pass holders. Auth dependencies are overridden
(tier resolution is covered in the auth tests) and Claude is stubbed, so no DB or network is used."""

from types import SimpleNamespace

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.core.config import settings
from app.main import app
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
