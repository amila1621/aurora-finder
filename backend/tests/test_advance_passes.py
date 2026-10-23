"""Buying a pass in advance (a start date up to 12 months ahead) and moving it before it starts."""

from datetime import UTC, date, datetime, timedelta
from types import SimpleNamespace

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, select

from app.core.db import async_session_factory, engine
from app.main import app
from app.modules.auth import security
from app.modules.auth.models import Account, Entitlement
from app.modules.billing import pass_dates, service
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
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


async def _account(session, email: str) -> Account:
    account = Account(email=email, password_hash=security.hash_password("pw"))
    session.add(account)
    await session.commit()
    await session.refresh(account)
    return account


async def _pass(session, account_id: int, *, starts_in: timedelta, source: str = "stripe", days: int = 3) -> Entitlement:
    starts_at = datetime.now(UTC) + starts_in
    entitlement = Entitlement(
        account_id=account_id, plan="3day", source=source, starts_at=starts_at, expires_at=starts_at + timedelta(days=days)
    )
    session.add(entitlement)
    await session.commit()
    await session.refresh(entitlement)
    return entitlement


async def _cleanup(session, emails: list[str]):
    ids = select(Account.id).where(Account.email.in_(emails))
    await session.execute(delete(Entitlement).where(Entitlement.account_id.in_(ids)))
    await session.execute(delete(Account).where(Account.email.in_(emails)))
    await session.commit()


def _auth(account: Account) -> dict:
    return {"Authorization": f"Bearer {security.create_access_token(account.id, account.email)}"}


def _in_days(n: int) -> date:
    return pass_dates.today_in_finland() + timedelta(days=n)


class TestCheckoutStartDate:
    @pytest.fixture
    def captured(self, monkeypatch):
        calls = []

        def fake_create(params):
            calls.append(params)
            return SimpleNamespace(url="https://checkout.stripe.com/c/pay/cs_test_fake", id="cs_test_fake")

        monkeypatch.setattr(client.checkout.sessions, "create", fake_create)
        return calls

    async def test_future_date_goes_into_stripe_metadata(self, http_client, captured):
        start = _in_days(60)
        res = await http_client.post("/api/billing/checkout", json={"plan": "3day", "start_date": start.isoformat()})
        assert res.status_code == 200
        assert captured[0]["metadata"] == {"plan": "3day", "start_date": start.isoformat()}
        assert "custom_text" in captured[0]

    async def test_today_is_a_normal_immediate_checkout(self, http_client, captured):
        res = await http_client.post("/api/billing/checkout", json={"plan": "day", "start_date": _in_days(0).isoformat()})
        assert res.status_code == 200
        assert captured[0]["metadata"] == {"plan": "day"}

    @pytest.mark.parametrize("offset", [-1, 400])
    async def test_rejects_dates_outside_the_window(self, http_client, captured, offset):
        res = await http_client.post("/api/billing/checkout", json={"plan": "day", "start_date": _in_days(offset).isoformat()})
        assert res.status_code == 422
        assert captured == []


class TestFulfillWithStartDate:
    async def test_webhook_starts_the_pass_on_the_chosen_date(self, session):
        email = "advance-fulfill@example.com"
        start = _in_days(90)
        stripe_session = SimpleNamespace(
            id="cs_test_advance_1",
            customer="cus_test",
            customer_details=SimpleNamespace(email=email),
            metadata={"plan": "3day", "start_date": start.isoformat()},
            payment_intent="pi_test",
            payment_status="paid",
        )
        try:
            await service.fulfill_checkout_session(session, stripe_session)
            entitlement = (
                await session.execute(select(Entitlement).where(Entitlement.stripe_checkout_session_id == "cs_test_advance_1"))
            ).scalar_one()
            assert entitlement.starts_at == pass_dates.pass_starts_at(start)
            assert entitlement.expires_at - entitlement.starts_at == timedelta(days=3)
        finally:
            await _cleanup(session, [email])


class TestChangeStartDate:
    async def test_owner_moves_a_future_pass_keeping_its_length(self, session, http_client):
        email = "advance-move@example.com"
        try:
            account = await _account(session, email)
            p = await _pass(session, account.id, starts_in=timedelta(days=30))
            new = _in_days(120)
            res = await http_client.post(
                f"/api/billing/passes/{p.id}/start-date", json={"start_date": new.isoformat()}, headers=_auth(account)
            )
            assert res.status_code == 200
            body = res.json()
            starts = datetime.fromisoformat(body["starts_at"])
            assert starts == pass_dates.pass_starts_at(new)
            assert datetime.fromisoformat(body["expires_at"]) - starts == timedelta(days=3)
        finally:
            await _cleanup(session, [email])

    async def test_moving_to_today_starts_it_now(self, session, http_client):
        email = "advance-today@example.com"
        try:
            account = await _account(session, email)
            p = await _pass(session, account.id, starts_in=timedelta(days=30))
            res = await http_client.post(
                f"/api/billing/passes/{p.id}/start-date", json={"start_date": _in_days(0).isoformat()}, headers=_auth(account)
            )
            assert res.status_code == 200
            me = (await http_client.get("/api/auth/me", headers=_auth(account))).json()
            assert me["tier"] == "premium"
            assert me["upcoming_passes"] == []
        finally:
            await _cleanup(session, [email])

    async def test_requires_login(self, http_client):
        res = await http_client.post("/api/billing/passes/1/start-date", json={"start_date": _in_days(5).isoformat()})
        assert res.status_code == 401

    async def test_someone_elses_pass_is_not_found(self, session, http_client):
        emails = ["advance-owner@example.com", "advance-other@example.com"]
        try:
            owner = await _account(session, emails[0])
            other = await _account(session, emails[1])
            p = await _pass(session, owner.id, starts_in=timedelta(days=30))
            res = await http_client.post(
                f"/api/billing/passes/{p.id}/start-date", json={"start_date": _in_days(40).isoformat()}, headers=_auth(other)
            )
            assert res.status_code == 404
        finally:
            await _cleanup(session, emails)

    @pytest.mark.parametrize("starts_in,source", [(timedelta(hours=-1), "stripe"), (timedelta(days=30), "admin_grant")])
    async def test_started_or_admin_granted_passes_cannot_move(self, session, http_client, starts_in, source):
        email = "advance-locked@example.com"
        try:
            account = await _account(session, email)
            p = await _pass(session, account.id, starts_in=starts_in, source=source)
            res = await http_client.post(
                f"/api/billing/passes/{p.id}/start-date", json={"start_date": _in_days(40).isoformat()}, headers=_auth(account)
            )
            assert res.status_code == 409
        finally:
            await _cleanup(session, [email])

    async def test_rejects_a_date_beyond_12_months(self, session, http_client):
        email = "advance-far@example.com"
        try:
            account = await _account(session, email)
            p = await _pass(session, account.id, starts_in=timedelta(days=30))
            res = await http_client.post(
                f"/api/billing/passes/{p.id}/start-date", json={"start_date": _in_days(400).isoformat()}, headers=_auth(account)
            )
            assert res.status_code == 422
        finally:
            await _cleanup(session, [email])


class TestMeUpcomingPasses:
    async def test_lists_future_passes_while_still_free(self, session, http_client):
        email = "advance-me@example.com"
        try:
            account = await _account(session, email)
            await _pass(session, account.id, starts_in=timedelta(days=30))
            await _pass(session, account.id, starts_in=timedelta(days=60), source="admin_grant")
            me = (await http_client.get("/api/auth/me", headers=_auth(account))).json()
            assert me["tier"] == "free"
            assert [p["can_change_date"] for p in me["upcoming_passes"]] == [True, False]
        finally:
            await _cleanup(session, [email])
