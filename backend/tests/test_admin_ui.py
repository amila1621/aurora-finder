"""Server-rendered admin UI: gate, login/session/throttle, CSRF, pages, and every mutation flow,
driven through the real app via an in-process ASGI transport against the local Postgres."""

import re
from datetime import UTC, datetime, timedelta

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, select

from app.core.config import settings
from app.core.db import async_session_factory, engine
from app.main import app
from app.modules.admin import service as admin_service
from app.modules.admin import ui_auth, users
from app.modules.admin.models import AdminUser
from app.modules.auth import security
from app.modules.auth import service as auth_service
from app.modules.auth.models import Account, Entitlement
from app.modules.embed import service as embed_service
from app.modules.embed.models import EmbedKey

pytestmark = pytest.mark.asyncio

ADMIN = "ui-test-admin"
PASSWORD = "correct-horse-battery"
EMAILS = {
    "premium": "ui-test-premium@example.com",
    "company": "ui-test-company@example.com",
    "nopass": "ui-test-nopass@example.com",
    "haspass": "ui-test-haspass@example.com",
    "paid": "ui-test-paid@example.com",
}
FORM = {"content-type": "application/x-www-form-urlencoded"}


def _future(days: int) -> str:
    return (datetime.now(UTC) + timedelta(days=days)).strftime("%Y-%m-%dT%H:%M")


def _secret_key(html: str) -> str:
    return re.search(r'class="secret">(aik_[\w\-]+)<', html).group(1)


def _csrf(html: str) -> str:
    return re.search(r'name="csrf" value="([^"]+)"', html).group(1)


@pytest.fixture(autouse=True)
def ui_enabled(monkeypatch):
    monkeypatch.setattr(settings, "ADMIN_UI_ENABLED", True)
    monkeypatch.setattr(settings, "ADMIN_ALLOWED_IPS", "")
    monkeypatch.setattr(settings, "ADMIN_COOKIE_SECURE", True)
    ui_auth.login_throttle.reset()


@pytest_asyncio.fixture
async def db():
    await engine.dispose()
    async with async_session_factory() as s:
        yield s
    await engine.dispose()


@pytest_asyncio.fixture(autouse=True)
async def cleanup():
    yield
    await engine.dispose()
    async with async_session_factory() as s:
        ids = select(Account.id).where(Account.email.like("ui-test-%@example.com"))
        ent_ids = select(Entitlement.id).where(Entitlement.account_id.in_(ids))
        await s.execute(delete(EmbedKey).where(EmbedKey.entitlement_id.in_(ent_ids)))
        await s.execute(delete(Entitlement).where(Entitlement.account_id.in_(ids)))
        await s.execute(delete(Account).where(Account.email.like("ui-test-%@example.com")))
        await s.execute(delete(AdminUser).where(AdminUser.username.like("ui-test-%")))
        await s.commit()
    await engine.dispose()


@pytest_asyncio.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="https://test") as c:
        yield c


@pytest_asyncio.fixture
async def admin_user(db):
    return await users.create_admin_user(db, ADMIN, PASSWORD)


@pytest_asyncio.fixture
async def logged_in(client, admin_user):
    res = await client.post("/admin/login", data={"username": ADMIN, "password": PASSWORD})
    assert res.status_code == 303, res.text
    page = await client.get("/admin/")
    assert page.status_code == 200
    return _csrf(page.text)


async def _post(client, path, csrf, **fields):
    return await client.post(path, data={"csrf": csrf, **fields})


# ------------------------------------------------------------------ gate


class TestGate:
    async def test_disabled_ui_is_404_everywhere(self, client, monkeypatch):
        monkeypatch.setattr(settings, "ADMIN_UI_ENABLED", False)
        for path in ("/admin/login", "/admin/", "/admin/accounts"):
            assert (await client.get(path)).status_code == 404
        assert (await client.post("/admin/login", data={"username": "x", "password": "y"})).status_code == 404

    async def test_ip_allowlist(self, client, monkeypatch):
        monkeypatch.setattr(settings, "ADMIN_ALLOWED_IPS", "10.0.0.0/8, 192.168.1.5")
        assert (await client.get("/admin/login")).status_code == 404
        monkeypatch.setattr(settings, "ADMIN_ALLOWED_IPS", "127.0.0.0/8")
        assert (await client.get("/admin/login")).status_code == 200

    async def test_unauthenticated_requests_redirect_to_login(self, client):
        for path in ("/admin/", "/admin/accounts", "/admin/entitlements", "/admin/embed-keys", "/admin/grants/premium"):
            res = await client.get(path)
            assert res.status_code == 303 and res.headers["location"] == "/admin/login", path

    async def test_pages_send_hardening_headers(self, client):
        res = await client.get("/admin/login")
        assert "frame-ancestors 'none'" in res.headers["content-security-policy"]
        assert "script" not in res.headers["content-security-policy"]
        assert res.headers["cache-control"] == "no-store"
        assert "noindex" in res.text


# ------------------------------------------------------------------ login / session


class TestLogin:
    async def test_success_sets_hardened_cookie(self, client, admin_user):
        res = await client.post("/admin/login", data={"username": ADMIN, "password": PASSWORD})
        assert res.status_code == 303 and res.headers["location"] == "/admin/"
        cookie = res.headers["set-cookie"].lower()
        assert "httponly" in cookie and "samesite=strict" in cookie and "secure" in cookie and "path=/admin" in cookie

    async def test_wrong_password_and_unknown_user_look_identical(self, client, admin_user):
        bad_pw = await client.post("/admin/login", data={"username": ADMIN, "password": "nope-nope-nope"})
        unknown = await client.post("/admin/login", data={"username": "ui-test-ghost", "password": "nope-nope-nope"})
        assert bad_pw.status_code == unknown.status_code == 401
        assert "Invalid username or password." in bad_pw.text and "Invalid username or password." in unknown.text
        assert "set-cookie" not in bad_pw.headers

    async def test_username_is_case_insensitive(self, client, admin_user):
        res = await client.post("/admin/login", data={"username": ADMIN.upper(), "password": PASSWORD})
        assert res.status_code == 303

    async def test_throttle_blocks_even_the_correct_password(self, client, admin_user):
        for _ in range(ui_auth.LoginThrottle.MAX_PER_USER):
            assert (await client.post("/admin/login", data={"username": ADMIN, "password": "wrong-wrong-wrong"})).status_code == 401
        blocked = await client.post("/admin/login", data={"username": ADMIN, "password": PASSWORD})
        assert blocked.status_code == 429

    async def test_disabled_admin_cannot_log_in_and_live_session_dies(self, client, db, logged_in):
        assert (await client.get("/admin/accounts")).status_code == 200
        await users.set_disabled(db, ADMIN, True)
        res = await client.get("/admin/accounts")
        assert res.status_code == 303 and res.headers["location"] == "/admin/login"
        ui_auth.login_throttle.reset()
        assert (await client.post("/admin/login", data={"username": ADMIN, "password": PASSWORD})).status_code == 401

    async def test_customer_access_token_is_not_an_admin_session(self, client, admin_user):
        client.cookies.set(ui_auth.COOKIE_NAME, security.create_access_token(admin_user.id, "x@example.com"), path="/admin")
        assert (await client.get("/admin/accounts")).status_code == 303

    async def test_admin_session_is_not_a_customer_token(self, admin_user):
        token = security.create_admin_session_token(admin_user.id, "csrf", 1)
        assert security.decode_access_token(token) is None and security.decode_ws_ticket(token) is None

    async def test_tampered_cookie_is_rejected(self, client, logged_in):
        good = client.cookies.get(ui_auth.COOKIE_NAME, path="/admin")
        client.cookies.set(ui_auth.COOKIE_NAME, good[:-3] + ("aaa" if good[-3:] != "aaa" else "bbb"), path="/admin")
        assert (await client.get("/admin/accounts")).status_code == 303

    async def test_logout_needs_csrf_then_clears_session(self, client, logged_in):
        assert (await client.post("/admin/logout", data={"junk": "1"})).status_code == 403
        res = await _post(client, "/admin/logout", logged_in)
        assert res.status_code == 303 and res.headers["location"].startswith("/admin/login")
        assert (await client.get("/admin/accounts")).status_code == 303


# ------------------------------------------------------------------ CSRF / form handling


class TestCsrfAndForms:
    async def test_every_mutation_rejects_missing_or_wrong_csrf(self, client, logged_in):
        for path in ("/admin/grants/premium", "/admin/grants/company", "/admin/entitlements/1/end", "/admin/embed-keys/1/revoke", "/admin/accounts/1/signup-link"):
            assert (await client.post(path, data={"email": "a@b.co"})).status_code == 403, path
            assert (await client.post(path, data={"csrf": "wrong"})).status_code == 403, path

    async def test_csrf_token_is_bound_to_the_session(self, client, logged_in, admin_user):
        other = security.create_admin_session_token(admin_user.id, "someone-elses-token", 1)
        client.cookies.set(ui_auth.COOKIE_NAME, other, path="/admin")
        assert (await _post(client, "/admin/grants/premium", logged_in, email="a@b.co", expires_at=_future(3))).status_code == 403

    async def test_non_form_content_type_rejected(self, client, logged_in):
        res = await client.post("/admin/grants/premium", json={"csrf": logged_in})
        assert res.status_code == 415

    async def test_oversized_form_rejected(self, client, logged_in):
        res = await client.post("/admin/grants/company", content=b"csrf=" + b"a" * 40_000, headers=FORM)
        assert res.status_code == 413


# ------------------------------------------------------------------ comped premium


class TestPremiumGrantUi:
    async def test_grant_creates_entitlement_and_shows_signup_link_once(self, client, db, logged_in):
        res = await _post(client, "/admin/grants/premium", logged_in, email=EMAILS["premium"], expires_at=_future(10))
        assert res.status_code == 200 and "Comped premium granted" in res.text
        token = re.search(r"#token=([\w.\-]+)", res.text).group(1)
        assert security.decode_signup_token(token)["email"] == EMAILS["premium"]
        assert "shown only once" in res.text

        account = (await db.execute(select(Account).where(Account.email == EMAILS["premium"]))).scalar_one()
        assert await auth_service.get_tier_for_account(account, db) == "premium"

    async def test_existing_password_holder_gets_no_link(self, client, db, logged_in):
        db.add(Account(email=EMAILS["haspass"], password_hash=security.hash_password("whatever-long")))
        await db.commit()
        res = await _post(client, "/admin/grants/premium", logged_in, email=EMAILS["haspass"], expires_at=_future(10))
        assert res.status_code == 200 and "#token=" not in res.text and "already has a password" in res.text

    async def test_future_start_does_not_grant_access_yet(self, client, db, logged_in):
        await _post(client, "/admin/grants/premium", logged_in, email=EMAILS["premium"], starts_at=_future(5), expires_at=_future(20))
        account = (await db.execute(select(Account).where(Account.email == EMAILS["premium"]))).scalar_one()
        assert await auth_service.get_tier_for_account(account, db) == "free"

    async def test_validation_errors_rerender_the_form_with_values(self, client, logged_in):
        bad_email = await _post(client, "/admin/grants/premium", logged_in, email="not-an-email", expires_at=_future(3))
        assert bad_email.status_code == 422 and "valid email" in bad_email.text and 'value="not-an-email"' in bad_email.text
        assert (await _post(client, "/admin/grants/premium", logged_in, email=EMAILS["premium"], expires_at="")).status_code == 422
        assert (await _post(client, "/admin/grants/premium", logged_in, email=EMAILS["premium"], expires_at=_future(-2))).status_code == 422
        assert (await _post(client, "/admin/grants/premium", logged_in, email=EMAILS["premium"], expires_at="garbage")).status_code == 422


# ------------------------------------------------------------------ company


class TestCompanyGrantUi:
    async def test_grant_shows_key_and_all_snippets(self, client, db, logged_in):
        res = await _post(
            client, "/admin/grants/company", logged_in,
            email=EMAILS["company"], months="2", domains="example.com, *.example.com\nshop.example.org", label="Acme Tours",
        )
        assert res.status_code == 200 and "Company access granted" in res.text
        key = _secret_key(res.text)
        assert res.text.count("<iframe") >= 3 or res.text.count("&lt;iframe") >= 3  # one snippet per widget, escaped
        assert "widget=forecast" in res.text and "widget=weather" in res.text
        resolved = await embed_service.resolve_key(db, key)
        assert resolved is not None
        assert resolved[0].allowed_domains == ["example.com", "*.example.com", "shop.example.org"]
        assert resolved[0].label == "Acme Tours"

    async def test_bad_input_rerenders_form(self, client, logged_in):
        base = dict(email=EMAILS["company"], months="2", domains="example.com")
        for override, needle in (
            ({"domains": "https://evil.com"}, "invalid domain"),
            ({"domains": ""}, "at least one domain"),
            ({"months": "0"}, "between 1 and 36"),
            ({"months": "abc"}, "whole number"),
            ({"email": "nope"}, "valid email"),
        ):
            res = await _post(client, "/admin/grants/company", logged_in, **{**base, **override})
            assert res.status_code == 422 and needle in res.text, override

    async def test_html_in_label_is_escaped_everywhere(self, client, logged_in):
        payload = "<script>alert(1)</script>"
        res = await _post(client, "/admin/grants/company", logged_in, email=EMAILS["company"], months="1", domains="example.com", label=payload)
        assert payload not in res.text and "&lt;script&gt;" in res.text
        listing = await client.get("/admin/embed-keys")
        assert payload not in listing.text and "&lt;script&gt;" in listing.text


# ------------------------------------------------------------------ company detail + issue key


async def _company_id(db, email):
    return (await db.execute(select(Account.id).where(Account.email == email))).scalar_one()


class TestCompanyDetailUi:
    async def test_list_and_detail_show_company_info(self, client, db, logged_in):
        await _post(client, "/admin/grants/company", logged_in, email=EMAILS["company"], months="2", domains="example.com", label="Acme Tours")
        listing = await client.get("/admin/companies")
        account_id = await _company_id(db, EMAILS["company"])
        assert EMAILS["company"] in listing.text and f"/admin/companies/{account_id}" in listing.text

        detail = await client.get(f"/admin/companies/{account_id}")
        assert detail.status_code == 200
        assert "Acme Tours" in detail.text and "example.com" in detail.text and "aik_" in detail.text
        assert "YOUR_EMBED_KEY" in detail.text  # placeholder snippets only, never a real key
        assert "widget=forecast" in detail.text and "widget=weather" in detail.text

    async def test_grant_result_links_to_detail(self, client, db, logged_in):
        res = await _post(client, "/admin/grants/company", logged_in, email=EMAILS["company"], months="1", domains="example.com")
        assert f"/admin/companies/{await _company_id(db, EMAILS['company'])}" in res.text

    async def test_non_company_account_redirects(self, client, db, logged_in):
        await _post(client, "/admin/grants/premium", logged_in, email=EMAILS["premium"], expires_at=_future(10))
        account_id = await _company_id(db, EMAILS["premium"])
        res = await client.get(f"/admin/companies/{account_id}")
        assert res.status_code == 303 and res.headers["location"].endswith("done=not_company")
        assert (await client.get("/admin/companies/999999999")).status_code == 303

    async def test_issue_key_shows_new_working_code_once(self, client, db, logged_in):
        first = await _post(client, "/admin/grants/company", logged_in, email=EMAILS["company"], months="1", domains="example.com")
        old_key = _secret_key(first.text)
        account_id = await _company_id(db, EMAILS["company"])

        res = await _post(client, f"/admin/companies/{account_id}/keys", logged_in, domains="new.example.com", label="Second site")
        assert res.status_code == 200 and "New embed key issued" in res.text
        new_key = _secret_key(res.text)
        assert new_key != old_key
        assert res.text.count("widget=forecast") >= 1
        resolved = await embed_service.resolve_key(db, new_key)
        assert resolved is not None and resolved[0].allowed_domains == ["new.example.com"] and resolved[0].label == "Second site"
        assert await embed_service.resolve_key(db, old_key) is not None  # old key untouched

        detail = await client.get(f"/admin/companies/{account_id}")
        assert new_key not in detail.text and old_key not in detail.text

    async def test_issue_key_bad_domain_rerenders(self, client, db, logged_in):
        await _post(client, "/admin/grants/company", logged_in, email=EMAILS["company"], months="1", domains="example.com")
        account_id = await _company_id(db, EMAILS["company"])
        res = await _post(client, f"/admin/companies/{account_id}/keys", logged_in, domains="https://evil.com")
        assert res.status_code == 422 and "invalid domain" in res.text

    async def test_issue_key_requires_csrf(self, client, db, logged_in):
        await _post(client, "/admin/grants/company", logged_in, email=EMAILS["company"], months="1", domains="example.com")
        account_id = await _company_id(db, EMAILS["company"])
        res = await client.post(f"/admin/companies/{account_id}/keys", data={"csrf": "wrong", "domains": "example.com"})
        assert res.status_code in (400, 403)


# ------------------------------------------------------------------ lists and actions


class TestListsAndActions:
    async def test_lists_render_and_search_filters(self, client, db, logged_in):
        await _post(client, "/admin/grants/premium", logged_in, email=EMAILS["premium"], expires_at=_future(10))
        await _post(client, "/admin/grants/company", logged_in, email=EMAILS["company"], months="1", domains="example.com")
        accounts = await client.get("/admin/accounts", params={"q": "ui-test-premium"})
        assert EMAILS["premium"] in accounts.text and EMAILS["company"] not in accounts.text
        assert EMAILS["company"] in (await client.get("/admin/accounts", params={"q": "ui-test-comp"})).text
        # LIKE wildcards in the search box are literal, not patterns
        assert EMAILS["premium"] not in (await client.get("/admin/accounts", params={"q": "%"})).text
        ents = await client.get("/admin/entitlements")
        assert EMAILS["premium"] in ents.text and "comped" in ents.text and "company" in ents.text
        assert "example.com" in (await client.get("/admin/embed-keys")).text
        overview = await client.get("/admin/")
        assert "Live embed keys" in overview.text

    async def test_end_flow_confirm_then_post(self, client, db, logged_in):
        await _post(client, "/admin/grants/premium", logged_in, email=EMAILS["premium"], expires_at=_future(10))
        ent = (await db.execute(select(Entitlement).join(Account).where(Account.email == EMAILS["premium"]))).scalar_one()

        confirm = await client.get(f"/admin/entitlements/{ent.id}/end")
        assert confirm.status_code == 200 and "End this entitlement now?" in confirm.text
        assert (await _post(client, f"/admin/entitlements/{ent.id}/end", _csrf(confirm.text))).headers["location"] == "/admin/entitlements?done=ended"

        await db.refresh(ent)
        assert ent.expires_at <= datetime.now(UTC)
        assert "Entitlement ended." in (await client.get("/admin/entitlements?done=ended")).text
        assert "flash" not in (await client.get("/admin/entitlements?done=<script>")).text.split("<main>")[1].split("<table")[0]

    async def test_stripe_purchases_cannot_be_ended_from_the_ui(self, client, db, logged_in):
        acct = Account(email=EMAILS["paid"])
        db.add(acct)
        await db.flush()
        now = datetime.now(UTC)
        paid = Entitlement(account_id=acct.id, plan="day", source="stripe", starts_at=now, expires_at=now + timedelta(days=1))
        db.add(paid)
        await db.commit()
        res = await _post(client, f"/admin/entitlements/{paid.id}/end", logged_in)
        assert res.headers["location"] == "/admin/entitlements?done=not_admin_grant"
        await db.refresh(paid)
        assert paid.expires_at > now + timedelta(hours=23)
        assert 'href="/admin/entitlements/%d/end"' % paid.id not in (await client.get("/admin/entitlements")).text

    async def test_revoke_flow(self, client, db, logged_in):
        res = await _post(client, "/admin/grants/company", logged_in, email=EMAILS["company"], months="1", domains="example.com")
        key = _secret_key(res.text)
        key_row, ent = await embed_service.resolve_key(db, key)

        confirm = await client.get(f"/admin/embed-keys/{key_row.id}/revoke")
        assert confirm.status_code == 200 and "Revoke this embed key?" in confirm.text
        assert (await _post(client, f"/admin/embed-keys/{key_row.id}/revoke", _csrf(confirm.text))).headers["location"] == "/admin/embed-keys?done=revoked"
        db.expire_all()  # this session cached the row before the request revoked it in another one
        key_row, ent = await embed_service.resolve_key(db, key)
        assert embed_service.key_status(key_row, ent) == "revoked"

    async def test_unknown_ids_redirect_with_not_found(self, client, logged_in):
        assert (await client.get("/admin/entitlements/999999999/end")).headers["location"].endswith("done=not_found")
        assert (await client.get("/admin/embed-keys/999999999/revoke")).headers["location"].endswith("done=not_found")

    async def test_signup_link_only_for_accounts_without_password(self, client, db, logged_in):
        nopass = Account(email=EMAILS["nopass"])
        haspass = Account(email=EMAILS["haspass"], password_hash=security.hash_password("whatever-long"))
        db.add_all([nopass, haspass])
        await db.commit()

        ok = await _post(client, f"/admin/accounts/{nopass.id}/signup-link", logged_in)
        assert ok.status_code == 200 and "#token=" in ok.text
        refused = await _post(client, f"/admin/accounts/{haspass.id}/signup-link", logged_in)
        assert refused.headers["location"] == "/admin/accounts?done=already_has_password"


# ------------------------------------------------------------------ admin users service


class TestAdminUsers:
    async def test_username_and_password_rules(self, db):
        for bad in ("ab", "Has Space", "-lead", "x" * 41, "semi;colon"):
            with pytest.raises(ValueError):
                users.normalize_username(bad)
        with pytest.raises(ValueError):
            users.validate_password("short")
        with pytest.raises(ValueError):
            users.validate_password("x" * 80)
        users.validate_password("a-perfectly-fine-passphrase")

    async def test_duplicate_username_rejected_and_password_is_hashed(self, db):
        user = await users.create_admin_user(db, "ui-test-dupe", PASSWORD)
        assert user.password_hash != PASSWORD and user.password_hash.startswith("$2")
        with pytest.raises(ValueError):
            await users.create_admin_user(db, "UI-TEST-DUPE", PASSWORD)

    async def test_authenticate_and_set_password(self, db):
        await users.create_admin_user(db, "ui-test-auth", PASSWORD)
        assert await users.authenticate(db, "ui-test-auth", PASSWORD) is not None
        assert await users.authenticate(db, "ui-test-auth", "wrong-wrong-wrong") is None
        assert await users.set_password(db, "ui-test-auth", "a-different-passphrase") is True
        assert await users.authenticate(db, "ui-test-auth", PASSWORD) is None
        await users.set_disabled(db, "ui-test-auth", True)
        assert await users.authenticate(db, "ui-test-auth", "a-different-passphrase") is None
        assert await users.set_password(db, "ui-test-ghost", "a-different-passphrase") is False
