"""/api/admin/* — shared-secret gate, company grant/revoke, and comped premium grant/end endpoints."""

from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, select

from app.core.config import settings
from app.core.db import async_session_factory, engine
from app.main import app
from app.modules.auth import security
from app.modules.auth.models import Account, Entitlement
from app.modules.embed import service
from app.modules.embed.models import EmbedKey

pytestmark = pytest.mark.asyncio

EMAIL = "admin-test-company@example.com"
PREMIUM_EMAIL = "admin-test-comped@example.com"
ALL_EMAILS = [EMAIL, PREMIUM_EMAIL]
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
        account_ids = select(Account.id).where(Account.email.in_(ALL_EMAILS))
        entitlement_ids = select(Entitlement.id).where(Entitlement.account_id.in_(account_ids))
        await s.execute(delete(EmbedKey).where(EmbedKey.entitlement_id.in_(entitlement_ids)))
        await s.execute(delete(Entitlement).where(Entitlement.account_id.in_(account_ids)))
        await s.execute(delete(Account).where(Account.email.in_(ALL_EMAILS)))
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


def _future(days: int) -> str:
    return (datetime.now(UTC) + timedelta(days=days)).isoformat()


def _token_from(signup_url: str) -> str:
    assert "#token=" in signup_url and "?" not in signup_url  # fragment only, never a query string
    return parse_qs(signup_url.split("#", 1)[1])["token"][0]


class TestPremiumGrant:
    H = {"X-Admin-Key": ADMIN_KEY}

    async def test_requires_admin_key(self, http_client, admin_enabled):
        res = await http_client.post("/api/admin/premium-grants", json={"email": PREMIUM_EMAIL, "expires_at": _future(7)})
        assert res.status_code == 401

    async def test_new_user_gets_signup_link_then_is_premium_until_expiry(self, http_client, admin_enabled):
        expires = _future(30)
        res = await http_client.post(
            "/api/admin/premium-grants", json={"email": PREMIUM_EMAIL, "expires_at": expires}, headers=self.H
        )
        assert res.status_code == 200
        data = res.json()
        assert data["has_password"] is False
        claims = security.decode_signup_token(_token_from(data["signup_url"]))
        assert claims is not None and claims["email"] == PREMIUM_EMAIL

        login = await http_client.post(
            "/api/auth/set-password", json={"token": _token_from(data["signup_url"]), "password": "a-good-password"}
        )
        assert login.status_code == 200
        me = await http_client.get("/api/auth/me", headers={"Authorization": f"Bearer {login.json()['access_token']}"})
        assert me.json()["tier"] == "premium"
        assert datetime.fromisoformat(me.json()["entitlement_expires_at"]) == datetime.fromisoformat(expires)

    async def test_existing_user_with_password_gets_no_signup_link(self, http_client, admin_enabled):
        first = await http_client.post(
            "/api/admin/premium-grants", json={"email": PREMIUM_EMAIL, "expires_at": _future(5)}, headers=self.H
        )
        await http_client.post(
            "/api/auth/set-password", json={"token": _token_from(first.json()["signup_url"]), "password": "a-good-password"}
        )
        second = await http_client.post(
            "/api/admin/premium-grants", json={"email": PREMIUM_EMAIL, "expires_at": _future(10)}, headers=self.H
        )
        assert second.json()["has_password"] is True and second.json()["signup_url"] is None
        assert second.json()["account_id"] == first.json()["account_id"]

    async def test_rejects_bad_windows(self, http_client, admin_enabled):
        async def post(**body):
            return await http_client.post(
                "/api/admin/premium-grants", json={"email": PREMIUM_EMAIL, **body}, headers=self.H
            )

        assert (await post(expires_at=_future(-1))).status_code == 422  # already over
        assert (await post(starts_at=_future(10), expires_at=_future(5))).status_code == 422  # ends before it starts
        assert (await post(expires_at=_future(365 * 6))).status_code == 422  # > 5 years
        assert (await post(expires_at="2030-01-01T00:00:00")).status_code == 422  # naive datetime

    async def test_end_makes_user_free_again(self, http_client, admin_enabled):
        grant = (
            await http_client.post(
                "/api/admin/premium-grants", json={"email": PREMIUM_EMAIL, "expires_at": _future(30)}, headers=self.H
            )
        ).json()
        login = await http_client.post(
            "/api/auth/set-password", json={"token": _token_from(grant["signup_url"]), "password": "a-good-password"}
        )
        auth = {"Authorization": f"Bearer {login.json()['access_token']}"}
        assert (await http_client.get("/api/auth/me", headers=auth)).json()["tier"] == "premium"

        end = await http_client.post(f"/api/admin/entitlements/{grant['entitlement_id']}/end", headers=self.H)
        assert end.status_code == 200 and end.json() == {"ended": True}
        assert (await http_client.get("/api/auth/me", headers=auth)).json()["tier"] == "free"
        again = await http_client.post(f"/api/admin/entitlements/{grant['entitlement_id']}/end", headers=self.H)
        assert again.status_code == 200  # idempotent

    async def test_end_unknown_is_404_and_stripe_purchase_is_refused(self, http_client, admin_enabled):
        assert (await http_client.post("/api/admin/entitlements/999999999/end", headers=self.H)).status_code == 404

        await engine.dispose()
        async with async_session_factory() as s:
            account = Account(email=PREMIUM_EMAIL)
            s.add(account)
            await s.flush()
            now = datetime.now(UTC)
            paid = Entitlement(
                account_id=account.id, plan="day", source="stripe", starts_at=now, expires_at=now + timedelta(days=1)
            )
            s.add(paid)
            await s.commit()
            paid_id = paid.id
        res = await http_client.post(f"/api/admin/entitlements/{paid_id}/end", headers=self.H)
        assert res.status_code == 409
