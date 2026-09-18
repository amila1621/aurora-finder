"""Integration tests for `app.modules.auth.service` against the real local Postgres
database (same convention as test_history_repository.py — insert, assert, delete).
"""

from datetime import UTC, datetime, timedelta

import pytest
import pytest_asyncio
from sqlalchemy import delete

from app.core.db import async_session_factory, engine
from app.modules.auth import security, service
from app.modules.auth.models import Account, Entitlement

pytestmark = pytest.mark.asyncio


@pytest_asyncio.fixture
async def session():
    async with async_session_factory() as s:
        yield s
    await engine.dispose()


async def _cleanup_account(session, email: str) -> None:
    result = await session.execute(delete(Account).where(Account.email == email).returning(Account.id))
    await session.commit()


class TestGetOrCreateAccountByEmail:
    async def test_creates_new_account(self, session):
        email = "new-buyer@example.com"
        try:
            account = await service.get_or_create_account_by_email(session, email, stripe_customer_id="cus_1")
            await session.commit()
            assert account.email == email
            assert account.stripe_customer_id == "cus_1"
            assert account.password_hash is None
            assert account.account_type == "individual"
        finally:
            await _cleanup_account(session, email)

    async def test_normalizes_email_case_and_whitespace(self, session):
        try:
            account = await service.get_or_create_account_by_email(
                session, "  Mixed-Case@Example.com  ", stripe_customer_id=None
            )
            await session.commit()
            assert account.email == "mixed-case@example.com"
        finally:
            await _cleanup_account(session, "mixed-case@example.com")

    async def test_returns_existing_account_on_repeat_call(self, session):
        email = "repeat-buyer@example.com"
        try:
            first = await service.get_or_create_account_by_email(session, email, stripe_customer_id="cus_1")
            await session.commit()
            second = await service.get_or_create_account_by_email(session, email, stripe_customer_id="cus_2")
            await session.commit()
            assert first.id == second.id
            # Does not overwrite an already-set stripe_customer_id with a different one.
            assert second.stripe_customer_id == "cus_1"
        finally:
            await _cleanup_account(session, email)

    async def test_backfills_stripe_customer_id_when_previously_null(self, session):
        email = "backfill-buyer@example.com"
        try:
            first = await service.get_or_create_account_by_email(session, email, stripe_customer_id=None)
            await session.commit()
            assert first.stripe_customer_id is None

            second = await service.get_or_create_account_by_email(session, email, stripe_customer_id="cus_new")
            await session.commit()
            assert second.stripe_customer_id == "cus_new"
        finally:
            await _cleanup_account(session, email)


class TestGetAccountByRawToken:
    async def test_returns_none_for_missing_token(self, session):
        assert await service.get_account_by_raw_token(None, session) is None

    async def test_returns_none_for_invalid_token(self, session):
        assert await service.get_account_by_raw_token("garbage", session) is None

    async def test_resolves_valid_access_token(self, session):
        email = "token-holder@example.com"
        try:
            account = await service.get_or_create_account_by_email(session, email, stripe_customer_id=None)
            await session.commit()
            token = security.create_access_token(account.id, account.email)

            resolved = await service.get_account_by_raw_token(token, session)
            assert resolved is not None
            assert resolved.id == account.id
        finally:
            await _cleanup_account(session, email)

    async def test_does_not_resolve_a_ws_ticket(self, session):
        """A ws_ticket must never work as a REST bearer token — see auth/security.py."""
        email = "ws-ticket-holder@example.com"
        try:
            account = await service.get_or_create_account_by_email(session, email, stripe_customer_id=None)
            await session.commit()
            ticket = security.create_ws_ticket(account.id, account.email)

            assert await service.get_account_by_raw_token(ticket, session) is None
        finally:
            await _cleanup_account(session, email)


class TestGetAccountByWsTicket:
    async def test_returns_none_for_missing_ticket(self, session):
        assert await service.get_account_by_ws_ticket(None, session) is None

    async def test_resolves_valid_ws_ticket(self, session):
        email = "ws-resolve@example.com"
        try:
            account = await service.get_or_create_account_by_email(session, email, stripe_customer_id=None)
            await session.commit()
            ticket = security.create_ws_ticket(account.id, account.email)

            resolved = await service.get_account_by_ws_ticket(ticket, session)
            assert resolved is not None
            assert resolved.id == account.id
        finally:
            await _cleanup_account(session, email)

    async def test_does_not_resolve_a_real_access_token(self, session):
        """The inverse of the property above — a real access token must not work as a WS
        ticket, otherwise the whole point of introducing ws_ticket is defeated."""
        email = "access-not-ws@example.com"
        try:
            account = await service.get_or_create_account_by_email(session, email, stripe_customer_id=None)
            await session.commit()
            access_token = security.create_access_token(account.id, account.email)

            assert await service.get_account_by_ws_ticket(access_token, session) is None
        finally:
            await _cleanup_account(session, email)


class TestTierResolution:
    async def test_free_for_anonymous(self, session):
        assert await service.get_tier_for_account(None, session) == "free"
        assert await service.get_active_entitlement(None, session) is None

    async def test_free_for_account_with_no_entitlement(self, session):
        email = "no-entitlement@example.com"
        try:
            account = await service.get_or_create_account_by_email(session, email, stripe_customer_id=None)
            await session.commit()
            assert await service.get_tier_for_account(account, session) == "free"
        finally:
            await _cleanup_account(session, email)

    async def test_premium_for_account_with_active_entitlement(self, session):
        email = "active-pass@example.com"
        try:
            account = await service.get_or_create_account_by_email(session, email, stripe_customer_id=None)
            await session.commit()
            now = datetime.now(UTC)
            session.add(
                Entitlement(
                    account_id=account.id,
                    plan="day",
                    source="stripe",
                    starts_at=now,
                    expires_at=now + timedelta(days=1),
                    stripe_checkout_session_id="cs_test_active",
                )
            )
            await session.commit()

            assert await service.get_tier_for_account(account, session) == "premium"
        finally:
            await session.execute(delete(Entitlement).where(Entitlement.stripe_checkout_session_id == "cs_test_active"))
            await session.commit()
            await _cleanup_account(session, email)

    async def test_free_for_account_with_only_expired_entitlement(self, session):
        email = "expired-pass@example.com"
        try:
            account = await service.get_or_create_account_by_email(session, email, stripe_customer_id=None)
            await session.commit()
            now = datetime.now(UTC)
            session.add(
                Entitlement(
                    account_id=account.id,
                    plan="day",
                    source="stripe",
                    starts_at=now - timedelta(days=2),
                    expires_at=now - timedelta(days=1),
                    stripe_checkout_session_id="cs_test_expired",
                )
            )
            await session.commit()

            assert await service.get_tier_for_account(account, session) == "free"
        finally:
            await session.execute(delete(Entitlement).where(Entitlement.stripe_checkout_session_id == "cs_test_expired"))
            await session.commit()
            await _cleanup_account(session, email)

    async def test_picks_the_furthest_future_expiry_when_multiple_active(self, session):
        email = "stacked-passes@example.com"
        try:
            account = await service.get_or_create_account_by_email(session, email, stripe_customer_id=None)
            await session.commit()
            now = datetime.now(UTC)
            session.add_all(
                [
                    Entitlement(
                        account_id=account.id,
                        plan="day",
                        source="stripe",
                        starts_at=now,
                        expires_at=now + timedelta(days=1),
                        stripe_checkout_session_id="cs_test_stack_1",
                    ),
                    Entitlement(
                        account_id=account.id,
                        plan="month",
                        source="stripe",
                        starts_at=now,
                        expires_at=now + timedelta(days=30),
                        stripe_checkout_session_id="cs_test_stack_2",
                    ),
                ]
            )
            await session.commit()

            entitlement = await service.get_active_entitlement(account, session)
            assert entitlement is not None
            assert entitlement.stripe_checkout_session_id == "cs_test_stack_2"
        finally:
            await session.execute(
                delete(Entitlement).where(
                    Entitlement.stripe_checkout_session_id.in_(["cs_test_stack_1", "cs_test_stack_2"])
                )
            )
            await session.commit()
            await _cleanup_account(session, email)
