"""Company tier: grant/key logic (service) and the iframe widget endpoint, against the local
Postgres via an in-process ASGI transport."""

from datetime import UTC, datetime, timedelta

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, select

from app.core.cache import cache
from app.core.db import async_session_factory, engine
from app.main import app
from app.modules.auth.models import Account, Entitlement
from app.modules.dashboard.fixture import build_fixture_snapshot
from app.modules.embed import service
from app.modules.embed.models import EmbedKey

pytestmark = pytest.mark.asyncio

EMAIL = "embed-test-company@example.com"


@pytest_asyncio.fixture
async def session():
    await engine.dispose()
    async with async_session_factory() as s:
        yield s
    await engine.dispose()


@pytest_asyncio.fixture
async def http_client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


@pytest_asyncio.fixture(autouse=True)
async def cleanup(session):
    yield
    account_ids = select(Account.id).where(Account.email == EMAIL)
    entitlement_ids = select(Entitlement.id).where(Entitlement.account_id.in_(account_ids))
    await session.execute(delete(EmbedKey).where(EmbedKey.entitlement_id.in_(entitlement_ids)))
    await session.execute(delete(Entitlement).where(Entitlement.account_id.in_(account_ids)))
    await session.execute(delete(Account).where(Account.email == EMAIL))
    await session.commit()
    await cache.set(None)


class TestNormalizeDomains:
    async def test_lowercases_and_dedupes(self):
        assert service.normalize_domains(["Example.COM", "example.com", "*.example.com"]) == [
            "example.com",
            "*.example.com",
        ]

    async def test_allows_localhost(self):
        assert service.normalize_domains(["localhost"]) == ["localhost"]

    @pytest.mark.parametrize(
        "bad",
        ["https://example.com", "example.com/path", "exa mple.com", "example.com;", "a.com\r\nX: y", "*", "*example.com", "com", ""],
    )
    async def test_rejects_values_that_could_break_the_csp_header(self, bad):
        with pytest.raises(ValueError):
            service.normalize_domains([bad])

    async def test_requires_at_least_one(self):
        with pytest.raises(ValueError):
            service.normalize_domains([])


class TestHelpers:
    async def test_add_months_clamps_to_month_end(self):
        assert service.add_months(datetime(2026, 1, 31, tzinfo=UTC), 1) == datetime(2026, 2, 28, tzinfo=UTC)

    async def test_add_months_crosses_year(self):
        assert service.add_months(datetime(2026, 11, 15, tzinfo=UTC), 3) == datetime(2027, 2, 15, tzinfo=UTC)

    async def test_frame_ancestors(self):
        assert service.frame_ancestors_for(["example.com", "*.example.com"]) == (
            "https://example.com https://*.example.com"
        )
        assert "http://localhost:*" in service.frame_ancestors_for(["localhost"])

    async def test_hash_is_stable_and_not_the_key(self):
        assert service.hash_key("k") == service.hash_key("k") != "k"


class TestGrant:
    async def test_creates_company_account_entitlement_and_hashed_key(self, session):
        grant = await service.grant_company(session, EMAIL, 3, ["example.com"], "Example Tours")
        assert grant.account.account_type == "company"
        assert grant.entitlement.plan == "company" and grant.entitlement.source == "admin_grant"
        assert grant.entitlement.expires_at > service.add_months(datetime.now(UTC), 2)
        assert grant.raw_key.startswith(service.KEY_PREFIX)
        assert grant.embed_key.key_hash == service.hash_key(grant.raw_key)
        assert grant.raw_key not in (grant.embed_key.key_hash, grant.embed_key.key_prefix)

    async def test_resolve_and_status(self, session):
        grant = await service.grant_company(session, EMAIL, 1, ["example.com"])
        resolved = await service.resolve_key(session, grant.raw_key)
        assert resolved is not None
        key, entitlement = resolved
        assert service.key_status(key, entitlement) == "active"
        assert service.key_status(key, entitlement, datetime.now(UTC) + timedelta(days=400)) == "expired"
        assert service.key_status(key, entitlement, datetime.now(UTC) - timedelta(days=1)) == "not_started"
        assert await service.resolve_key(session, "aik_nope") is None

    async def test_revoke(self, session):
        grant = await service.grant_company(session, EMAIL, 1, ["example.com"])
        assert await service.revoke_key(session, grant.embed_key.id) is True
        key, entitlement = await service.resolve_key(session, grant.raw_key)
        assert service.key_status(key, entitlement) == "revoked"
        assert await service.revoke_key(session, 999999999) is False


class TestWidgetEndpoint:
    async def _grant(self, session, domains=("example.com",)):
        await cache.set(build_fixture_snapshot().model_dump(mode="json"))
        return await service.grant_company(session, EMAIL, 1, list(domains))

    async def test_active_key_renders_card_with_frame_ancestors(self, session, http_client):
        grant = await self._grant(session, ("example.com", "*.example.com"))
        res = await http_client.get("/embed/widget", params={"key": grant.raw_key})
        assert res.status_code == 200
        csp = res.headers["content-security-policy"]
        assert "frame-ancestors https://example.com https://*.example.com" in csp
        assert "x-frame-options" not in res.headers
        assert res.headers["referrer-policy"] == "no-referrer"
        assert "Aurora visibility now" in res.text and "Kp index" in res.text
        assert grant.raw_key not in res.text

    async def test_unknown_or_missing_key_is_404_and_unframeable(self, http_client):
        for params in ({"key": "aik_doesnotexist"}, {}):
            res = await http_client.get("/embed/widget", params=params)
            assert res.status_code == 404
            assert "frame-ancestors 'none'" in res.headers["content-security-policy"]

    async def test_revoked_key_is_403(self, session, http_client):
        grant = await self._grant(session)
        await service.revoke_key(session, grant.embed_key.id)
        res = await http_client.get("/embed/widget", params={"key": grant.raw_key})
        assert res.status_code == 403 and "disabled" in res.text

    async def test_expired_key_is_403(self, session, http_client):
        grant = await self._grant(session)
        grant.entitlement.expires_at = datetime.now(UTC) - timedelta(seconds=1)
        session.add(grant.entitlement)
        await session.commit()
        res = await http_client.get("/embed/widget", params={"key": grant.raw_key})
        assert res.status_code == 403 and "expired" in res.text

    async def test_no_snapshot_yet_is_503_never_fixture_data(self, session, http_client):
        grant = await service.grant_company(session, EMAIL, 1, ["example.com"])
        await cache.set(None)
        res = await http_client.get("/embed/widget", params={"key": grant.raw_key})
        assert res.status_code == 503 and "warming up" in res.text

    async def test_city_is_html_escaped(self, session, http_client):
        grant = await self._grant(session)
        snap = build_fixture_snapshot().model_dump(mode="json")
        snap["location"]["city"] = "<script>alert(1)</script>"
        await cache.set(snap)
        res = await http_client.get("/embed/widget", params={"key": grant.raw_key})
        assert "<script>alert(1)" not in res.text and "&lt;script&gt;" in res.text
