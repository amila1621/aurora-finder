"""Stripe checkout + webhook endpoints for one-time day/week/month passes.

POST /api/billing/checkout        — anonymous-ok, creates a Stripe Checkout Session
POST /api/billing/webhook         — Stripe-only, verified via signature (not auth-gated)
GET  /api/billing/session-status  — polled by the frontend post-checkout redirect
POST /api/billing/passes/{id}/start-date — owner moves a bought pass that hasn't started yet
"""

from __future__ import annotations

import logging

import stripe
from fastapi import APIRouter, Cookie, Depends, Header, HTTPException, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import get_session
from app.modules.auth.dependencies import get_current_account
from app.modules.auth.models import Account
from app.modules.billing.client import client
from app.modules.billing.pass_dates import validate_start_date
from app.modules.billing.schemas import (
    ChangeStartDateRequest,
    CheckoutRequest,
    CheckoutResponse,
    PassResponse,
    SessionStatusResponse,
)
from app.modules.billing.service import (
    PassNotChangeable,
    PassNotFound,
    change_pass_start_date,
    create_checkout_session,
    fulfill_checkout_session,
    get_session_status,
)

logger = logging.getLogger(__name__)

router = APIRouter()

# Scoped to /api/billing so it's only ever sent back to session-status, not every request.
NONCE_COOKIE_NAME = "auroraint_checkout_nonce"
NONCE_COOKIE_MAX_AGE_SECONDS = 3600


@router.post("/api/billing/checkout")
async def checkout(body: CheckoutRequest, response: Response) -> CheckoutResponse:
    if body.start_date is not None:
        try:
            validate_start_date(body.start_date)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc))
    checkout_url, nonce = create_checkout_session(body.plan, body.start_date)
    response.set_cookie(
        key=NONCE_COOKIE_NAME,
        value=nonce,
        max_age=NONCE_COOKIE_MAX_AGE_SECONDS,
        httponly=True,
        secure=True,
        samesite="none",  # frontend/backend are different origins even in dev (different ports)
        path="/api/billing",
    )
    return CheckoutResponse(checkout_url=checkout_url)


@router.post("/api/billing/webhook")
async def webhook(
    request: Request,
    stripe_signature: str = Header(alias="Stripe-Signature"),
    session: AsyncSession = Depends(get_session),
) -> dict:
    payload = await request.body()
    try:
        event = client.construct_event(payload, stripe_signature, settings.STRIPE_WEBHOOK_SECRET)
    except (ValueError, stripe.SignatureVerificationError):
        raise HTTPException(status_code=400, detail="Invalid webhook signature")

    # Both events can carry a fulfillable session — `completed` is the common
    # synchronous-payment-method case, `async_payment_succeeded` covers delayed methods
    # (see billing/service.py's module docstring). fulfill_checkout_session itself gates on
    # `payment_status == "paid"` and de-dupes, so routing both here is safe.
    if event.type in ("checkout.session.completed", "checkout.session.async_payment_succeeded"):
        stripe_session = event.data.object
        await fulfill_checkout_session(session, stripe_session)
    else:
        logger.debug("Ignoring unhandled Stripe event type: %s", event.type)

    return {"received": True}


@router.get("/api/billing/session-status")
async def session_status(
    session_id: str,
    session: AsyncSession = Depends(get_session),
    checkout_nonce: str | None = Cookie(default=None, alias=NONCE_COOKIE_NAME),
) -> SessionStatusResponse:
    return await get_session_status(session, session_id, checkout_nonce)


@router.post("/api/billing/passes/{entitlement_id}/start-date")
async def change_start_date(
    entitlement_id: int,
    body: ChangeStartDateRequest,
    account: Account | None = Depends(get_current_account),
    session: AsyncSession = Depends(get_session),
) -> PassResponse:
    if account is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        entitlement = await change_pass_start_date(session, account.id, entitlement_id, body.start_date)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except PassNotFound:
        raise HTTPException(status_code=404, detail="Pass not found")
    except PassNotChangeable:
        raise HTTPException(status_code=409, detail="This pass has already started, so its date can't be changed")
    return PassResponse(
        id=entitlement.id, plan=entitlement.plan, starts_at=entitlement.starts_at, expires_at=entitlement.expires_at
    )
