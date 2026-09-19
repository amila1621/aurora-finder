"""Gate, login throttle, session and CSRF handling for the server-rendered admin UI.

Every /admin route is behind `ui_gate` (feature flag + optional IP allowlist, both answering a
plain 404 so a deployment that never enabled the UI doesn't advertise it). Authenticated routes
additionally need a valid `admin_session` cookie for an admin who is still enabled — re-checked
against the DB on every request, so disabling an admin takes effect immediately.
"""

from __future__ import annotations

import hmac
import ipaddress
import secrets
import time
from dataclasses import dataclass
from urllib.parse import parse_qs

from fastapi import Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import get_session
from app.modules.admin import users
from app.modules.admin.models import AdminUser
from app.modules.auth import security

COOKIE_NAME = "auroraint_admin"
MAX_FORM_BYTES = 32_768


def _allowed_networks() -> list[ipaddress.IPv4Network | ipaddress.IPv6Network]:
    return [
        ipaddress.ip_network(part.strip(), strict=False)
        for part in settings.ADMIN_ALLOWED_IPS.split(",")
        if part.strip()
    ]


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


async def ui_gate(request: Request) -> None:
    if not settings.ADMIN_UI_ENABLED:
        raise HTTPException(status_code=404, detail="Not Found")
    networks = _allowed_networks()
    if networks:
        try:
            addr = ipaddress.ip_address(client_ip(request))
        except ValueError:
            raise HTTPException(status_code=404, detail="Not Found")
        if not any(addr in net for net in networks):
            raise HTTPException(status_code=404, detail="Not Found")


class LoginThrottle:
    """In-memory failed-login limiter: 5 failures per (ip, username) or 20 per ip within 15
    minutes blocks further attempts. Per-process, so it resets on restart and isn't shared across
    workers — fine for a single-operator admin login, not a substitute for proxy-level limits."""

    WINDOW_SECONDS = 15 * 60
    MAX_PER_USER = 5
    MAX_PER_IP = 20

    def __init__(self) -> None:
        self._failures: dict[str, list[float]] = {}

    def _recent(self, key: str) -> list[float]:
        cutoff = time.monotonic() - self.WINDOW_SECONDS
        recent = [t for t in self._failures.get(key, []) if t > cutoff]
        if recent:
            self._failures[key] = recent
        else:
            self._failures.pop(key, None)
        return recent

    def blocked(self, ip: str, username: str) -> bool:
        return (
            len(self._recent(f"u:{ip}|{username}")) >= self.MAX_PER_USER
            or len(self._recent(f"i:{ip}")) >= self.MAX_PER_IP
        )

    def record_failure(self, ip: str, username: str) -> None:
        now = time.monotonic()
        for key in (f"u:{ip}|{username}", f"i:{ip}"):
            self._failures.setdefault(key, []).append(now)

    def clear(self, ip: str, username: str) -> None:
        self._failures.pop(f"u:{ip}|{username}", None)

    def reset(self) -> None:
        self._failures.clear()


login_throttle = LoginThrottle()


@dataclass(frozen=True)
class AdminContext:
    user: AdminUser
    csrf: str


def start_session_cookie_value(admin_id: int) -> tuple[str, str]:
    """Returns (cookie value, csrf token) for a fresh session."""
    csrf = secrets.token_urlsafe(24)
    return security.create_admin_session_token(admin_id, csrf, settings.ADMIN_SESSION_HOURS), csrf


async def require_admin_ui(
    request: Request, _: None = Depends(ui_gate), session: AsyncSession = Depends(get_session)
) -> AdminContext:
    login_redirect = HTTPException(status_code=303, headers={"Location": "/admin/login"})
    raw = request.cookies.get(COOKIE_NAME)
    claims = security.decode_admin_session_token(raw) if raw else None
    if claims is None:
        raise login_redirect
    try:
        admin_id = int(claims["sub"])
    except (KeyError, TypeError, ValueError):
        raise login_redirect
    user = await users.get_active_admin(session, admin_id)
    if user is None:
        raise login_redirect
    return AdminContext(user=user, csrf=str(claims.get("csrf", "")))


async def read_form(request: Request) -> dict[str, str]:
    """Parses an application/x-www-form-urlencoded body without python-multipart, with a size cap.
    Later duplicates are ignored; values are stripped of nothing (callers decide)."""
    if not request.headers.get("content-type", "").lower().startswith("application/x-www-form-urlencoded"):
        raise HTTPException(status_code=415, detail="Unsupported content type")
    body = bytearray()
    async for chunk in request.stream():
        body.extend(chunk)
        if len(body) > MAX_FORM_BYTES:
            raise HTTPException(status_code=413, detail="Form too large")
    try:
        parsed = parse_qs(body.decode("utf-8"), keep_blank_values=True)
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="Bad form encoding")
    return {k: v[0] for k, v in parsed.items()}


def check_csrf(ctx: AdminContext, form: dict[str, str]) -> None:
    submitted = form.get("csrf", "")
    if not ctx.csrf or not hmac.compare_digest(submitted.encode(), ctx.csrf.encode()):
        raise HTTPException(status_code=403, detail="Invalid or missing CSRF token")
