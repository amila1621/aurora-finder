from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)


class SetPasswordRequest(BaseModel):
    token: str
    password: str = Field(min_length=8, max_length=72)


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


class UpcomingPass(BaseModel):
    id: int
    plan: str
    starts_at: datetime
    expires_at: datetime
    can_change_date: bool  # bought passes only; admin grants are dated by the admin


class MeResponse(BaseModel):
    email: str
    tier: Literal["free", "premium"]
    entitlement_expires_at: datetime | None = None
    upcoming_passes: list[UpcomingPass] = []


class WsTicketResponse(BaseModel):
    ws_ticket: str


class PreviewTicketResponse(BaseModel):
    preview_ticket: str
    expires_in: int
