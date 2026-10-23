from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel

Plan = Literal["day", "3day", "week"]


class CheckoutRequest(BaseModel):
    plan: Plan
    # Trip start (Finnish date), up to 12 months ahead; omitted or today = start right away.
    start_date: date | None = None


class ChangeStartDateRequest(BaseModel):
    start_date: date


class PassResponse(BaseModel):
    id: int
    plan: str
    starts_at: datetime
    expires_at: datetime


class CheckoutResponse(BaseModel):
    checkout_url: str


class SessionStatusResponse(BaseModel):
    status: Literal["pending", "ready"]
    already_has_password: bool | None = None
    signup_token: str | None = None
