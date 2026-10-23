"""Password hashing and JWT issuance/verification for the `auth` module.

Three token types, all stateless (no DB-backed token table):
  - "access"    — a login session, issued by /api/auth/login and /api/auth/set-password.
                  Sent as an `Authorization: Bearer` header — never put in a URL.
  - "signup"    — a short-lived, single-use-by-convention token minted by
                  GET /api/billing/session-status once a Stripe purchase has landed AND the
                  caller proves it's the same browser that started checkout (see
                  billing/service.py's `client_reference_id` cookie check — the session_id
                  alone is not a secret, it travels in a URL/browser history, so it must never
                  be sufficient on its own to obtain a bearer credential); "single use" is
                  enforced by checking `account.password_hash IS NULL` at redemption time
                  (see auth/router.py), not a used-flag in a table.
  - "ws_ticket" — a very short-lived (≤60s) credential exchanged for a real access token via
                  an authenticated REST call (POST /api/auth/ws-ticket), used ONLY as the
                  WebSocket connect query param in place of the real JWT — browser WebSocket
                  can't set custom headers, so *something* has to travel in the URL, but it
                  must not be the long-lived access token (URLs end up in history/proxy logs).
                  60s bounds the exposure window if it ever leaks.

Tier (free/premium) is deliberately never encoded in a token — it's always re-derived from
`entitlements` at request time (see auth/service.py::get_tier_for_account), because a
short pass must stop being "premium" well before a 30-day login session expires.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any, Literal

import bcrypt
import jwt

from app.core.config import settings

# bcrypt silently ignores input bytes beyond 72 — callers must enforce this at the schema
# level (see auth/schemas.py) rather than relying on bcrypt to reject or truncate safely.
_BCRYPT_MAX_PASSWORD_BYTES = 72

WS_TICKET_EXPIRE_SECONDS = 60


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        # Malformed/foreign hash — never let this raise into a 500 on a login attempt.
        return False


def _encode(claims: dict[str, Any]) -> str:
    return jwt.encode(claims, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def _decode(token: str, expected_typ: Literal["access", "signup", "ws_ticket", "preview", "admin_session"]) -> dict[str, Any] | None:
    try:
        claims = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except jwt.PyJWTError:
        return None
    if claims.get("typ") != expected_typ:
        return None
    return claims


def create_access_token(account_id: int, email: str) -> str:
    now = datetime.now(UTC)
    return _encode(
        {
            "sub": str(account_id),
            "email": email,
            "typ": "access",
            "iat": now,
            "exp": now + timedelta(days=settings.JWT_ACCESS_TOKEN_EXPIRE_DAYS),
        }
    )


def decode_access_token(token: str) -> dict[str, Any] | None:
    return _decode(token, "access")


def create_signup_token(account_id: int, email: str) -> str:
    now = datetime.now(UTC)
    return _encode(
        {
            "sub": str(account_id),
            "email": email,
            "typ": "signup",
            "iat": now,
            "exp": now + timedelta(hours=settings.SIGNUP_TOKEN_EXPIRE_HOURS),
        }
    )


def decode_signup_token(token: str) -> dict[str, Any] | None:
    return _decode(token, "signup")


def create_ws_ticket(account_id: int) -> str:
    # No email claim: the ticket travels in the WS URL, which access logs record verbatim, and
    # resolving the connection only needs `sub`.
    now = datetime.now(UTC)
    return _encode(
        {
            "sub": str(account_id),
            "typ": "ws_ticket",
            "iat": now,
            "exp": now + timedelta(seconds=WS_TICKET_EXPIRE_SECONDS),
        }
    )


def decode_ws_ticket(token: str) -> dict[str, Any] | None:
    return _decode(token, "ws_ticket")


def create_preview_ticket() -> str:
    """Anonymous, so anyone can mint one per page load — that's the intended preview (see
    PREMIUM_PREVIEW_SECONDS). It only ever unlocks *viewing* premium data, never anything metered."""
    now = datetime.now(UTC)
    return _encode({"typ": "preview", "iat": now, "exp": now + timedelta(seconds=settings.PREMIUM_PREVIEW_SECONDS)})


def decode_preview_ticket(token: str) -> dict[str, Any] | None:
    return _decode(token, "preview")


def create_admin_session_token(admin_id: int, csrf: str, hours: int) -> str:
    """Session for the server-rendered admin UI (see modules/admin/ui.py). Distinct `typ`, so an
    admin session can never authenticate as a user and vice versa. `csrf` is bound to the
    session: forms must echo it back, and only the holder of the HttpOnly cookie ever sees it."""
    now = datetime.now(UTC)
    return _encode(
        {"sub": str(admin_id), "csrf": csrf, "typ": "admin_session", "iat": now, "exp": now + timedelta(hours=hours)}
    )


def decode_admin_session_token(token: str) -> dict[str, Any] | None:
    return _decode(token, "admin_session")
