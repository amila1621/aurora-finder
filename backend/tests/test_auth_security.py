"""Unit tests for `app.modules.auth.security` — password hashing and the three JWT token
types (access/signup/ws_ticket). No DB, no network.
"""

from datetime import UTC, datetime, timedelta

import jwt
import pytest

from app.core.config import settings
from app.modules.auth import security


class TestPasswordHashing:
    def test_verify_password_accepts_correct_password(self):
        hashed = security.hash_password("correct horse battery staple")
        assert security.verify_password("correct horse battery staple", hashed)

    def test_verify_password_rejects_wrong_password(self):
        hashed = security.hash_password("correct horse battery staple")
        assert not security.verify_password("wrong password", hashed)

    def test_verify_password_returns_false_for_malformed_hash(self):
        # Never let a foreign/corrupt hash raise into a 500 on a login attempt.
        assert not security.verify_password("anything", "not-a-real-bcrypt-hash")

    def test_hash_password_is_salted(self):
        # Same input, two calls, must not produce identical hashes (bcrypt salts per-call).
        assert security.hash_password("same-password") != security.hash_password("same-password")


class TestAccessToken:
    def test_round_trip(self):
        token = security.create_access_token(42, "person@example.com")
        claims = security.decode_access_token(token)
        assert claims is not None
        assert claims["sub"] == "42"
        assert claims["email"] == "person@example.com"
        assert claims["typ"] == "access"

    def test_rejects_garbage_token(self):
        assert security.decode_access_token("not-a-jwt") is None

    def test_rejects_token_signed_with_wrong_secret(self):
        forged = jwt.encode(
            {"sub": "1", "email": "x@example.com", "typ": "access"},
            "wrong-secret",
            algorithm=settings.JWT_ALGORITHM,
        )
        assert security.decode_access_token(forged) is None

    def test_rejects_expired_token(self):
        now = datetime.now(UTC)
        expired = jwt.encode(
            {"sub": "1", "email": "x@example.com", "typ": "access", "iat": now - timedelta(days=2), "exp": now - timedelta(days=1)},
            settings.JWT_SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM,
        )
        assert security.decode_access_token(expired) is None


class TestSignupToken:
    def test_round_trip(self):
        token = security.create_signup_token(7, "buyer@example.com")
        claims = security.decode_signup_token(token)
        assert claims is not None
        assert claims["sub"] == "7"
        assert claims["typ"] == "signup"


class TestWsTicket:
    def test_round_trip(self):
        token = security.create_ws_ticket(3)
        claims = security.decode_ws_ticket(token)
        assert claims is not None
        assert claims["sub"] == "3"
        assert claims["typ"] == "ws_ticket"

    def test_carries_no_email(self):
        """The ticket is logged as part of the WS URL, so it must not carry PII."""
        claims = security.decode_ws_ticket(security.create_ws_ticket(3))
        assert "email" not in claims

    def test_expiry_matches_configured_short_window(self):
        token = security.create_ws_ticket(3)
        claims = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        lifetime = claims["exp"] - claims["iat"]
        assert lifetime == security.WS_TICKET_EXPIRE_SECONDS


class TestTokenTypeConfinement:
    """A token minted for one purpose must never validate as another — this is the property
    the two security-review fixes (signup-token binding, ws_ticket) rely on."""

    @pytest.mark.parametrize(
        "make_token,decode_own,other_decoders",
        [
            (
                lambda: security.create_access_token(1, "a@example.com"),
                security.decode_access_token,
                [security.decode_signup_token, security.decode_ws_ticket],
            ),
            (
                lambda: security.create_signup_token(1, "a@example.com"),
                security.decode_signup_token,
                [security.decode_access_token, security.decode_ws_ticket],
            ),
            (
                lambda: security.create_ws_ticket(1),
                security.decode_ws_ticket,
                [security.decode_access_token, security.decode_signup_token],
            ),
        ],
    )
    def test_token_only_decodes_as_its_own_type(self, make_token, decode_own, other_decoders):
        token = make_token()
        assert decode_own(token) is not None
        for other_decoder in other_decoders:
            assert other_decoder(token) is None
