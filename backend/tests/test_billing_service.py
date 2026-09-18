"""Integration tests for `app.modules.billing.service` against the real local Postgres
database. Stripe network calls are stubbed via `monkeypatch` (matching this repo's existing
convention — see test_vision.py/test_aurora_scorer.py) rather than hitting the real API.
"""

from types import SimpleNamespace

import pytest
import pytest_asyncio
from sqlalchemy import delete, func, select

from app.core.db import async_session_factory, engine
from app.modules.auth.models import Account, Entitlement
from app.modules.billing import service
from app.modules.billing.client import client

pytestmark = pytest.mark.asyncio


@pytest_asyncio.fixture
async def session():
    async with async_session_factory() as s:
        yield s
    await engine.dispose()


def _fake_checkout_session(
    session_id: str,
    email: str | None = "buyer@example.com",
    plan: str = "day",
    payment_status: str = "paid",
    payment_intent: str = "pi_test",
    customer: str = "cus_test",
) -> SimpleNamespace:
    return SimpleNamespace(
        id=session_id,
        customer=customer,
        customer_details=SimpleNamespace(email=email) if email is not None else None,
        metadata={"plan": plan},
        payment_intent=payment_intent,
        payment_status=payment_status,
    )


async def _cleanup(session, *, emails: list[str] = (), session_ids: list[str] = ()):
    if session_ids:
        await session.execute(
            delete(Entitlement).where(Entitlement.stripe_checkout_session_id.in_(session_ids))
        )
    if emails:
        await session.execute(delete(Account).where(Account.email.in_(emails)))
    await session.commit()


class TestFulfillCheckoutSession:
    async def test_grants_entitlement_for_a_paid_session(self, session):
        stripe_session = _fake_checkout_session("cs_test_fulfill_1", email="fulfill1@example.com", plan="week")
        try:
            await service.fulfill_checkout_session(session, stripe_session)

            result = await session.execute(
                delete(Entitlement)
                .where(Entitlement.stripe_checkout_session_id == "cs_test_fulfill_1")
                .returning(Entitlement.plan, Entitlement.source)
            )
            row = result.first()
            await session.commit()
            assert row is not None
            assert row.plan == "week"
            assert row.source == "stripe"
        finally:
            await _cleanup(session, emails=["fulfill1@example.com"], session_ids=["cs_test_fulfill_1"])

    async def test_does_not_fulfill_an_unpaid_session(self, session):
        """The webhook can fire with payment_status != 'paid' for delayed payment methods —
        must not grant an entitlement until it's actually paid (see service.py docstring)."""
        stripe_session = _fake_checkout_session(
            "cs_test_unpaid", email="unpaid@example.com", payment_status="unpaid"
        )
        try:
            await service.fulfill_checkout_session(session, stripe_session)

            result = await session.execute(
                select(Entitlement.id).where(Entitlement.stripe_checkout_session_id == "cs_test_unpaid")
            )
            assert result.scalar_one_or_none() is None
        finally:
            await _cleanup(session, emails=["unpaid@example.com"], session_ids=["cs_test_unpaid"])

    async def test_is_idempotent_on_duplicate_webhook_delivery(self, session):
        stripe_session = _fake_checkout_session("cs_test_dup", email="dup@example.com")
        try:
            await service.fulfill_checkout_session(session, stripe_session)
            await service.fulfill_checkout_session(session, stripe_session)  # replay

            result = await session.execute(
                select(func.count())
                .select_from(Entitlement)
                .where(Entitlement.stripe_checkout_session_id == "cs_test_dup")
            )
            assert result.scalar_one() == 1
        finally:
            await _cleanup(session, emails=["dup@example.com"], session_ids=["cs_test_dup"])

    async def test_does_not_raise_when_email_missing(self, session):
        """Shouldn't happen per Stripe's own Checkout requirements, but a webhook handler
        must never 500 over something it can't recover from anyway."""
        stripe_session = _fake_checkout_session("cs_test_noemail", email=None)
        try:
            await service.fulfill_checkout_session(session, stripe_session)  # must not raise

            result = await session.execute(
                select(Entitlement.id).where(Entitlement.stripe_checkout_session_id == "cs_test_noemail")
            )
            assert result.scalar_one_or_none() is None
        finally:
            await _cleanup(session, session_ids=["cs_test_noemail"])


class TestGetSessionStatus:
    async def test_pending_when_no_entitlement_exists_yet(self, session):
        result = await service.get_session_status(session, "cs_test_never_existed", checkout_nonce="anything")
        assert result.status == "pending"

    async def test_ready_with_already_has_password_when_account_is_set_up(self, session):
        stripe_session = _fake_checkout_session("cs_test_already_setup", email="already@example.com")
        try:
            await service.fulfill_checkout_session(session, stripe_session)
            result = await session.execute(select(Account).where(Account.email == "already@example.com"))
            account = result.scalar_one()
            account.password_hash = "irrelevant-hash-value"
            await session.commit()

            status = await service.get_session_status(session, "cs_test_already_setup", checkout_nonce=None)
            assert status.status == "ready"
            assert status.already_has_password is True
            assert status.signup_token is None
        finally:
            await _cleanup(session, emails=["already@example.com"], session_ids=["cs_test_already_setup"])

    async def test_pending_without_a_nonce_cookie(self, session, monkeypatch):
        stripe_session = _fake_checkout_session("cs_test_no_nonce", email="nononce@example.com")
        try:
            await service.fulfill_checkout_session(session, stripe_session)

            status = await service.get_session_status(session, "cs_test_no_nonce", checkout_nonce=None)
            assert status.status == "pending"
            assert status.signup_token is None
        finally:
            await _cleanup(session, emails=["nononce@example.com"], session_ids=["cs_test_no_nonce"])

    async def test_pending_when_nonce_does_not_match_stripe_client_reference_id(self, session, monkeypatch):
        """The core of the account-takeover fix: a session_id alone (or a guessed cookie
        value) must never be enough to mint a signup token."""
        stripe_session = _fake_checkout_session("cs_test_wrong_nonce", email="wrongnonce@example.com")
        try:
            await service.fulfill_checkout_session(session, stripe_session)

            monkeypatch.setattr(
                client.checkout.sessions,
                "retrieve",
                lambda session_id: SimpleNamespace(client_reference_id="the-real-nonce"),
            )

            status = await service.get_session_status(
                session, "cs_test_wrong_nonce", checkout_nonce="an-attackers-guess"
            )
            assert status.status == "pending"
            assert status.signup_token is None
        finally:
            await _cleanup(session, emails=["wrongnonce@example.com"], session_ids=["cs_test_wrong_nonce"])

    async def test_ready_with_signup_token_when_nonce_matches(self, session, monkeypatch):
        stripe_session = _fake_checkout_session("cs_test_right_nonce", email="rightnonce@example.com")
        try:
            await service.fulfill_checkout_session(session, stripe_session)

            monkeypatch.setattr(
                client.checkout.sessions,
                "retrieve",
                lambda session_id: SimpleNamespace(client_reference_id="the-real-nonce"),
            )

            status = await service.get_session_status(
                session, "cs_test_right_nonce", checkout_nonce="the-real-nonce"
            )
            assert status.status == "ready"
            assert status.already_has_password is False
            assert status.signup_token is not None
        finally:
            await _cleanup(session, emails=["rightnonce@example.com"], session_ids=["cs_test_right_nonce"])
