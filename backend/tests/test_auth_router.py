"""API-level tests for the `auth` router (and `require_entitlement` wired onto a real
route) via an in-process ASGI transport — no real network, real local Postgres DB.
"""

from datetime import UTC, datetime, timedelta

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete

from app.core.config import settings
from app.core.db import async_session_factory, engine
from app.main import app
from app.modules.auth import security
from app.modules.auth.models import Account, Entitlement

pytestmark = pytest.mark.asyncio


@pytest_asyncio.fixture
async def session():
    # Dispose before AND after: this file mixes a direct DB session with requests through
    # ASGITransport (which drives the app's own `Depends(get_session)` on the same shared
    # `engine`) — stale pooled asyncpg connections left bound to a previous test's event
    # loop otherwise surface as "Future attached to a different loop" errors.
    await engine.dispose()
    async with async_session_factory() as s:
        yield s
    await engine.dispose()


@pytest_asyncio.fixture
async def http_client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def _make_account(session, email: str, password: str | None = None) -> Account:
    account = Account(email=email, password_hash=security.hash_password(password) if password else None)
    session.add(account)
    await session.commit()
    await session.refresh(account)
    return account


async def _grant_entitlement(session, account_id: int, session_id: str) -> None:
    now = datetime.now(UTC)
    session.add(
        Entitlement(
            account_id=account_id,
            plan="day",
            source="stripe",
            starts_at=now,
            expires_at=now + timedelta(days=1),
            stripe_checkout_session_id=session_id,
        )
    )
    await session.commit()


async def _cleanup(session, *, emails: list[str] = (), session_ids: list[str] = ()):
    if session_ids:
        await session.execute(delete(Entitlement).where(Entitlement.stripe_checkout_session_id.in_(session_ids)))
    if emails:
        await session.execute(delete(Account).where(Account.email.in_(emails)))
    await session.commit()


class TestLogin:
    async def test_rejects_unknown_email(self, http_client):
        res = await http_client.post("/api/auth/login", json={"email": "nobody@example.com", "password": "x"})
        assert res.status_code == 401

    async def test_rejects_wrong_password(self, session, http_client):
        email = "login-wrongpass@example.com"
        try:
            await _make_account(session, email, password="correctpassword")
            res = await http_client.post("/api/auth/login", json={"email": email, "password": "wrongpassword"})
            assert res.status_code == 401
        finally:
            await _cleanup(session, emails=[email])

    async def test_rejects_account_with_no_password_set_yet(self, session, http_client):
        """An account created by the Stripe webhook but never completed via set-password —
        must not be loginable with an empty/guessed password."""
        email = "login-nopassword@example.com"
        try:
            await _make_account(session, email, password=None)
            res = await http_client.post("/api/auth/login", json={"email": email, "password": "anything"})
            assert res.status_code == 401
        finally:
            await _cleanup(session, emails=[email])

    async def test_succeeds_with_correct_credentials(self, session, http_client):
        email = "login-ok@example.com"
        try:
            await _make_account(session, email, password="correctpassword")
            res = await http_client.post("/api/auth/login", json={"email": email, "password": "correctpassword"})
            assert res.status_code == 200
            body = res.json()
            assert body["token_type"] == "bearer"
            assert security.decode_access_token(body["access_token"]) is not None
        finally:
            await _cleanup(session, emails=[email])


class TestMe:
    async def test_requires_auth(self, http_client):
        res = await http_client.get("/api/auth/me")
        assert res.status_code == 401

    async def test_reports_free_tier_with_no_entitlement(self, session, http_client):
        email = "me-free@example.com"
        try:
            account = await _make_account(session, email, password="pw")
            token = security.create_access_token(account.id, account.email)
            res = await http_client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
            assert res.status_code == 200
            assert res.json()["tier"] == "free"
        finally:
            await _cleanup(session, emails=[email])

    async def test_reports_premium_tier_with_active_entitlement(self, session, http_client):
        email = "me-premium@example.com"
        try:
            account = await _make_account(session, email, password="pw")
            await _grant_entitlement(session, account.id, "cs_test_me_premium")
            token = security.create_access_token(account.id, account.email)
            res = await http_client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
            assert res.status_code == 200
            body = res.json()
            assert body["tier"] == "premium"
            assert body["entitlement_expires_at"] is not None
        finally:
            await _cleanup(session, emails=[email], session_ids=["cs_test_me_premium"])


class TestSetPassword:
    async def test_rejects_invalid_token(self, http_client):
        res = await http_client.post("/api/auth/set-password", json={"token": "garbage", "password": "newpassword123"})
        assert res.status_code == 401

    async def test_sets_password_and_returns_working_access_token(self, session, http_client):
        email = "setpw-fresh@example.com"
        try:
            account = await _make_account(session, email, password=None)
            signup_token = security.create_signup_token(account.id, account.email)

            res = await http_client.post(
                "/api/auth/set-password", json={"token": signup_token, "password": "newpassword123"}
            )
            assert res.status_code == 200
            access_token = res.json()["access_token"]

            me = await http_client.get("/api/auth/me", headers={"Authorization": f"Bearer {access_token}"})
            assert me.status_code == 200
            assert me.json()["email"] == email
        finally:
            await _cleanup(session, emails=[email])

    async def test_rejects_replay_once_password_already_set(self, session, http_client):
        email = "setpw-replay@example.com"
        try:
            account = await _make_account(session, email, password=None)
            signup_token = security.create_signup_token(account.id, account.email)

            first = await http_client.post(
                "/api/auth/set-password", json={"token": signup_token, "password": "firstpassword123"}
            )
            assert first.status_code == 200

            replay = await http_client.post(
                "/api/auth/set-password", json={"token": signup_token, "password": "secondpassword123"}
            )
            assert replay.status_code == 409
        finally:
            await _cleanup(session, emails=[email])


class TestWsTicket:
    async def test_requires_auth(self, http_client):
        res = await http_client.post("/api/auth/ws-ticket")
        assert res.status_code == 401

    async def test_issues_a_ticket_for_an_authenticated_account(self, session, http_client):
        email = "wsticket-issue@example.com"
        try:
            account = await _make_account(session, email, password="pw")
            access_token = security.create_access_token(account.id, account.email)

            res = await http_client.post("/api/auth/ws-ticket", headers={"Authorization": f"Bearer {access_token}"})
            assert res.status_code == 200
            ticket = res.json()["ws_ticket"]
            assert security.decode_ws_ticket(ticket) is not None
        finally:
            await _cleanup(session, emails=[email])

    async def test_minted_ticket_does_not_work_as_a_bearer_token(self, session, http_client):
        """The whole point of ws_ticket: it must be useless against ordinary REST
        endpoints, confined to the WS connect query param only."""
        email = "wsticket-confined@example.com"
        try:
            account = await _make_account(session, email, password="pw")
            access_token = security.create_access_token(account.id, account.email)
            ticket_res = await http_client.post(
                "/api/auth/ws-ticket", headers={"Authorization": f"Bearer {access_token}"}
            )
            ticket = ticket_res.json()["ws_ticket"]

            res = await http_client.get("/api/auth/me", headers={"Authorization": f"Bearer {ticket}"})
            assert res.status_code == 401
        finally:
            await _cleanup(session, emails=[email])


class TestHistoryRangeEntitlementGate:
    """`/api/history/range` is the representative whole-endpoint `require_entitlement` gate."""

    async def test_anonymous_gets_402(self, http_client):
        res = await http_client.get(
            "/api/history/range", params={"from": "2020-01-01T00:00:00", "to": "2020-01-02T00:00:00"}
        )
        assert res.status_code == 402

    async def test_free_account_gets_402(self, session, http_client):
        email = "history-free@example.com"
        try:
            account = await _make_account(session, email, password="pw")
            token = security.create_access_token(account.id, account.email)
            res = await http_client.get(
                "/api/history/range",
                params={"from": "2020-01-01T00:00:00", "to": "2020-01-02T00:00:00"},
                headers={"Authorization": f"Bearer {token}"},
            )
            assert res.status_code == 402
        finally:
            await _cleanup(session, emails=[email])

    async def test_premium_account_passes_the_gate(self, session, http_client):
        email = "history-premium@example.com"
        try:
            account = await _make_account(session, email, password="pw")
            await _grant_entitlement(session, account.id, "cs_test_history_premium")
            token = security.create_access_token(account.id, account.email)
            res = await http_client.get(
                "/api/history/range",
                params={"from": "2020-01-01T00:00:00", "to": "2020-01-02T00:00:00"},
                headers={"Authorization": f"Bearer {token}"},
            )
            assert res.status_code == 200
        finally:
            await _cleanup(session, emails=[email], session_ids=["cs_test_history_premium"])


def _expired_preview_ticket() -> str:
    past = datetime.now(UTC) - timedelta(minutes=5)
    return security._encode({"typ": "preview", "iat": past, "exp": past + timedelta(seconds=50)})


class TestPremiumPreview:
    """A preview ticket (minted anonymously per page load) unlocks *viewing* premium data until it expires."""

    _range = {"from": "2020-01-01T00:00:00", "to": "2020-01-02T00:00:00"}

    async def test_issues_an_anonymous_ticket(self, http_client):
        res = await http_client.post("/api/auth/preview-ticket")
        assert res.status_code == 200
        body = res.json()
        assert body["expires_in"] == settings.PREMIUM_PREVIEW_SECONDS
        assert security.decode_preview_ticket(body["preview_ticket"]) is not None

    async def test_refresh_within_cooldown_gets_429(self, http_client):
        first = await http_client.post("/api/auth/preview-ticket")
        assert first.status_code == 200
        cookie = first.cookies.get("aurora_preview_used")
        assert cookie

        again = await http_client.post("/api/auth/preview-ticket", cookies={"aurora_preview_used": cookie})
        assert again.status_code == 429

    async def test_cooldown_cookie_outlives_the_preview_by_the_cooldown(self, http_client):
        res = await http_client.post("/api/auth/preview-ticket")
        set_cookie = res.headers["set-cookie"]
        lockout = settings.PREMIUM_PREVIEW_SECONDS + settings.PREMIUM_PREVIEW_COOLDOWN_SECONDS
        assert f"Max-Age={lockout}" in set_cookie
        assert "HttpOnly" in set_cookie and "Path=/api/auth/preview-ticket" in set_cookie

    async def test_disabled_when_seconds_is_zero(self, http_client, monkeypatch):
        monkeypatch.setattr(settings, "PREMIUM_PREVIEW_SECONDS", 0)
        res = await http_client.post("/api/auth/preview-ticket")
        assert res.status_code == 404

    async def test_live_ticket_passes_the_history_gate(self, session, http_client):
        ticket = security.create_preview_ticket()
        res = await http_client.get("/api/history/range", params=self._range, headers={"X-Aurora-Preview": ticket})
        assert res.status_code == 200

    async def test_expired_ticket_gets_402(self, http_client):
        res = await http_client.get(
            "/api/history/range", params=self._range, headers={"X-Aurora-Preview": _expired_preview_ticket()}
        )
        assert res.status_code == 402

    async def test_live_ticket_gets_the_premium_snapshot(self, http_client):
        free = (await http_client.get("/api/dashboard/latest")).json()
        preview = (
            await http_client.get("/api/dashboard/latest", headers={"X-Aurora-Preview": security.create_preview_ticket()})
        ).json()
        assert free["space_weather"]["kp_forecast"] == []
        assert preview["space_weather"]["kp_forecast"] != []

    async def test_ticket_is_not_a_bearer_token(self, http_client):
        res = await http_client.get(
            "/api/auth/me", headers={"Authorization": f"Bearer {security.create_preview_ticket()}"}
        )
        assert res.status_code == 401
