"""API-level tests for the `billing` router — checkout, webhook (real HMAC signatures, no
mocked signature verification), and session-status's cookie-bound nonce check. Stripe network
calls are stubbed via `monkeypatch`; webhook signatures are computed for real (Stripe's
documented scheme) so the signature-verification code path itself is genuinely exercised.
"""

import hashlib
import hmac
import json
import time
from types import SimpleNamespace

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, func, select

from app.core.config import settings
from app.core.db import async_session_factory, engine
from app.main import app
from app.modules.auth.models import Account, Entitlement
from app.modules.billing.client import client

pytestmark = pytest.mark.asyncio


@pytest_asyncio.fixture
async def session():
    await engine.dispose()
    async with async_session_factory() as s:
        yield s
    await engine.dispose()


@pytest_asyncio.fixture
async def http_client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def _cleanup(session, *, emails: list[str] = (), session_ids: list[str] = ()):
    if session_ids:
        await session.execute(delete(Entitlement).where(Entitlement.stripe_checkout_session_id.in_(session_ids)))
    if emails:
        await session.execute(delete(Account).where(Account.email.in_(emails)))
    await session.commit()


def _sign(payload: bytes, secret: str) -> str:
    """Stripe's documented webhook signature scheme: t=<ts>,v1=<hmac_sha256(secret, ts.payload)>."""
    timestamp = str(int(time.time()))
    signed_payload = f"{timestamp}.{payload.decode()}"
    signature = hmac.new(secret.encode(), signed_payload.encode(), hashlib.sha256).hexdigest()
    return f"t={timestamp},v1={signature}"


def _checkout_completed_event(session_id: str, email: str, plan: str = "day") -> bytes:
    return json.dumps(
        {
            "id": "evt_test",
            "object": "event",
            "type": "checkout.session.completed",
            "data": {
                "object": {
                    "id": session_id,
                    "object": "checkout.session",
                    "payment_status": "paid",
                    "payment_intent": "pi_test",
                    "customer": "cus_test",
                    "metadata": {"plan": plan},
                    "customer_details": {"email": email},
                }
            },
        }
    ).encode()


class TestCheckout:
    async def test_creates_session_and_sets_nonce_cookie(self, http_client, monkeypatch):
        monkeypatch.setattr(
            client.checkout.sessions,
            "create",
            lambda params: SimpleNamespace(url="https://checkout.stripe.com/c/pay/cs_test_fake", id="cs_test_fake"),
        )

        res = await http_client.post("/api/billing/checkout", json={"plan": "week"})
        assert res.status_code == 200
        assert res.json()["checkout_url"] == "https://checkout.stripe.com/c/pay/cs_test_fake"

        set_cookie = res.headers.get("set-cookie", "")
        assert "auroraint_checkout_nonce=" in set_cookie
        assert "HttpOnly" in set_cookie
        assert "Secure" in set_cookie
        assert "samesite=none" in set_cookie.lower()


class TestWebhook:
    async def test_rejects_bad_signature(self, http_client):
        payload = _checkout_completed_event("cs_test_badsig", "badsig@example.com")
        res = await http_client.post(
            "/api/billing/webhook", content=payload, headers={"Stripe-Signature": "t=1,v1=not-a-real-signature"}
        )
        assert res.status_code == 400

    async def test_rejects_missing_signature_header(self, http_client):
        payload = _checkout_completed_event("cs_test_nosig", "nosig@example.com")
        res = await http_client.post("/api/billing/webhook", content=payload)
        assert res.status_code == 422  # FastAPI rejects the missing required header

    async def test_accepts_valid_signature_and_grants_entitlement(self, session, http_client):
        email = "webhook-valid@example.com"
        session_id = "cs_test_webhook_valid"
        try:
            payload = _checkout_completed_event(session_id, email, plan="month")
            signature = _sign(payload, settings.STRIPE_WEBHOOK_SECRET)

            res = await http_client.post(
                "/api/billing/webhook", content=payload, headers={"Stripe-Signature": signature}
            )
            assert res.status_code == 200
            assert res.json() == {"received": True}

            result = await session.execute(
                select(Entitlement.plan).where(Entitlement.stripe_checkout_session_id == session_id)
            )
            assert result.scalar_one() == "month"
        finally:
            await _cleanup(session, emails=[email], session_ids=[session_id])

    async def test_duplicate_delivery_does_not_double_grant(self, session, http_client):
        email = "webhook-dup@example.com"
        session_id = "cs_test_webhook_dup"
        try:
            payload = _checkout_completed_event(session_id, email)
            signature = _sign(payload, settings.STRIPE_WEBHOOK_SECRET)

            first = await http_client.post(
                "/api/billing/webhook", content=payload, headers={"Stripe-Signature": signature}
            )
            assert first.status_code == 200
            # Stripe re-signs each delivery attempt with a fresh timestamp — recompute.
            second_signature = _sign(payload, settings.STRIPE_WEBHOOK_SECRET)
            second = await http_client.post(
                "/api/billing/webhook", content=payload, headers={"Stripe-Signature": second_signature}
            )
            assert second.status_code == 200

            result = await session.execute(
                select(func.count()).select_from(Entitlement).where(Entitlement.stripe_checkout_session_id == session_id)
            )
            assert result.scalar_one() == 1
        finally:
            await _cleanup(session, emails=[email], session_ids=[session_id])


class TestSessionStatus:
    async def test_pending_for_unknown_session(self, http_client):
        res = await http_client.get("/api/billing/session-status", params={"session_id": "cs_test_never_existed"})
        assert res.status_code == 200
        assert res.json()["status"] == "pending"

    async def test_pending_without_matching_nonce_cookie(self, session, http_client, monkeypatch):
        email = "status-nocookie@example.com"
        session_id = "cs_test_status_nocookie"
        try:
            payload = _checkout_completed_event(session_id, email)
            signature = _sign(payload, settings.STRIPE_WEBHOOK_SECRET)
            await http_client.post("/api/billing/webhook", content=payload, headers={"Stripe-Signature": signature})

            monkeypatch.setattr(
                client.checkout.sessions,
                "retrieve",
                lambda sid: SimpleNamespace(client_reference_id="the-real-nonce"),
            )

            # No cookie sent at all — an attacker who only has the session_id from a URL.
            res = await http_client.get("/api/billing/session-status", params={"session_id": session_id})
            body = res.json()
            assert body["status"] == "pending"
            assert body["signup_token"] is None
        finally:
            await _cleanup(session, emails=[email], session_ids=[session_id])

    async def test_ready_with_matching_nonce_cookie(self, session, http_client, monkeypatch):
        email = "status-cookie@example.com"
        session_id = "cs_test_status_cookie"
        try:
            payload = _checkout_completed_event(session_id, email)
            signature = _sign(payload, settings.STRIPE_WEBHOOK_SECRET)
            await http_client.post("/api/billing/webhook", content=payload, headers={"Stripe-Signature": signature})

            monkeypatch.setattr(
                client.checkout.sessions,
                "retrieve",
                lambda sid: SimpleNamespace(client_reference_id="the-real-nonce"),
            )

            http_client.cookies.set("auroraint_checkout_nonce", "the-real-nonce")
            res = await http_client.get("/api/billing/session-status", params={"session_id": session_id})
            body = res.json()
            assert body["status"] == "ready"
            assert body["signup_token"] is not None
        finally:
            await _cleanup(session, emails=[email], session_ids=[session_id])
