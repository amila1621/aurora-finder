"""/api/admin/* — shared-secret gate and company grant/revoke endpoints."""

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, select

from app.core.config import settings
from app.core.db import async_session_factory, engine
from app.main import app
from app.modules.auth.models import Account, Entitlement
from app.modules.embed import service
from app.modules.embed.models import EmbedKey

pytestmark = pytest.mark.asyncio

EMAIL = "admin-test-company@example.com"
ADMIN_KEY = "test-admin-key-123"
BODY = {"email": EMAIL, "months": 2, "domains": ["example.com"], "label": "Test Co"}


@pytest_asyncio.fixture
async def http_client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


@pytest_asyncio.fixture(autouse=True)
async def cleanup():
    yield
    await engine.dispose()
    async with async_session_factory() as s:
        account_ids = select(Account.id).where(Account.email == EMAIL)
        entitlement_ids = select(Entitlement.id).where(Entitlement.account_id.in_(account_ids))
        await s.execute(delete(EmbedKey).where(EmbedKey.entitlement_id.in_(entitlement_ids)))
        await s.execute(delete(Entitlement).where(Entitlement.account_id.in_(account_ids)))
        await s.execute(delete(Account).where(Account.email == EMAIL))
        await s.commit()
    await engine.dispose()


@pytest.fixture
def admin_enabled(monkeypatch):
    monkeypatch.setattr(settings, "ADMIN_API_KEY", ADMIN_KEY)


class TestGate:
    async def test_disabled_when_no_key_configured(self, http_client, monkeypatch):
        monkeypatch.setattr(settings, "ADMIN_API_KEY", "")
        res = await http_client.post("/api/admin/company-grants", json=BODY, headers={"X-Admin-Key": ""})
        assert res.status_code == 404

    async def test_rejects_missing_and_wrong_key(self, http_client, admin_enabled):
        assert (await http_client.post("/api/admin/company-grants", json=BODY)).status_code == 401
        res = await http_client.post("/api/admin/company-grants", json=BODY, headers={"X-Admin-Key": "wrong"})
        assert res.status_code == 401


class TestGrantAndRevoke:
    async def test_grant_returns_key_once_and_it_works(self, http_client, admin_enabled):
        res = await http_client.post("/api/admin/company-grants", json=BODY, headers={"X-Admin-Key": ADMIN_KEY})
        assert res.status_code == 200
        data = res.json()
        assert data["embed_key"].startswith(service.KEY_PREFIX)
        assert data["allowed_domains"] == ["example.com"]
        assert data["embed_key"] in data["embed_snippet"] and "/embed/widget?key=" in data["embed_snippet"]

        await engine.dispose()
        async with async_session_factory() as s:
            stored = await s.get(EmbedKey, data["embed_key_id"])
            assert stored.key_hash == service.hash_key(data["embed_key"])

        revoke = await http_client.post(
            f"/api/admin/embed-keys/{data['embed_key_id']}/revoke", headers={"X-Admin-Key": ADMIN_KEY}
        )
        assert revoke.status_code == 200 and revoke.json() == {"revoked": True}

    async def test_rejects_bad_domain_and_months(self, http_client, admin_enabled):
        h = {"X-Admin-Key": ADMIN_KEY}
        bad_domain = await http_client.post("/api/admin/company-grants", json={**BODY, "domains": ["https://x.com"]}, headers=h)
        assert bad_domain.status_code == 422
        bad_months = await http_client.post("/api/admin/company-grants", json={**BODY, "months": 0}, headers=h)
        assert bad_months.status_code == 422

    async def test_revoke_unknown_key_404(self, http_client, admin_enabled):
        res = await http_client.post("/api/admin/embed-keys/999999999/revoke", headers={"X-Admin-Key": ADMIN_KEY})
        assert res.status_code == 404
