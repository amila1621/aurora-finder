from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

Plan = Literal["day", "3day", "week"]


class CheckoutRequest(BaseModel):
    plan: Plan


class CheckoutResponse(BaseModel):
    checkout_url: str


class SessionStatusResponse(BaseModel):
    status: Literal["pending", "ready"]
    already_has_password: bool | None = None
    signup_token: str | None = None
