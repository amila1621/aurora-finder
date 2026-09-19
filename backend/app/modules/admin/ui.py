"""Server-rendered admin UI (`/admin`) — separate admin accounts, cookie session, CSRF on every
POST, no JavaScript. Calls the same service functions as the JSON admin API and the CLIs."""

from __future__ import annotations

import logging
import re
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import get_session
from app.modules.admin import service as admin_service
from app.modules.admin import ui_auth, users
from app.modules.admin.ui_auth import AdminContext, check_csrf, read_form, require_admin_ui
from app.modules.auth.models import Account, Entitlement
from app.modules.embed import service as embed_service
from app.modules.embed.models import EmbedKey

logger = logging.getLogger(__name__)

PAGE_SIZE = 50
_email = TypeAdapter(EmailStr)

MESSAGES = {
    "ended": "Entitlement ended.",
    "revoked": "Embed key revoked.",
    "not_admin_grant": "Only admin-granted entitlements can be ended here (Stripe purchases go through Stripe).",
    "not_found": "That item no longer exists.",
    "not_company": "That account isn't a company account.",
    "already_has_password": "That account already has a password — no signup link needed.",
    "signed_out": "Signed out.",
}

_SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"
    ),
    "Cache-Control": "no-store",
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
}

router = APIRouter(prefix="/admin", dependencies=[Depends(ui_auth.ui_gate)], include_in_schema=False)
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))


def _fmt_dt(value: datetime | None) -> str:
    return value.astimezone(UTC).strftime("%Y-%m-%d %H:%M UTC") if value else "—"


templates.env.filters["dt"] = _fmt_dt


def render(
    request: Request, name: str, ctx: dict | None = None, admin: AdminContext | None = None, status_code: int = 200
) -> HTMLResponse:
    context = {"admin": admin, "csrf": admin.csrf if admin else "", "flash": MESSAGES.get(request.query_params.get("done", ""))}
    context.update(ctx or {})
    response = templates.TemplateResponse(request, name, context, status_code=status_code)
    response.headers.update(_SECURITY_HEADERS)
    return response


def _redirect(url: str) -> RedirectResponse:
    response = RedirectResponse(url, status_code=303)
    response.headers.update(_SECURITY_HEADERS)
    return response


def _page(request: Request) -> int:
    try:
        return max(1, int(request.query_params.get("page", "1")))
    except ValueError:
        return 1


def _pager(request: Request, page: int, has_next: bool, **extra: str) -> dict:
    def url(p: int) -> str:
        return f"{request.url.path}?{urlencode({**{k: v for k, v in extra.items() if v}, 'page': p})}"

    return {"page": page, "prev_url": url(page - 1) if page > 1 else None, "next_url": url(page + 1) if has_next else None}


def _audit(admin: AdminContext, action: str, **target: object) -> None:
    logger.info("admin_ui action=%s admin=%s %s", action, admin.user.username, " ".join(f"{k}={v}" for k, v in target.items()))


# ---------------------------------------------------------------- login / logout


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request) -> HTMLResponse:
    return render(request, "login.html")


@router.post("/login")
async def login(request: Request, session: AsyncSession = Depends(get_session)):
    form = await read_form(request)
    username = form.get("username", "").strip().lower()[:40]
    ip = ui_auth.client_ip(request)

    if ui_auth.login_throttle.blocked(ip, username):
        return render(request, "login.html", {"error": "Too many failed attempts. Try again in 15 minutes."}, status_code=429)

    user = await users.authenticate(session, username, form.get("password", ""))
    if user is None:
        ui_auth.login_throttle.record_failure(ip, username)
        logger.warning("admin_ui action=login_failed ip=%s username=%s", ip, username)
        return render(request, "login.html", {"error": "Invalid username or password."}, status_code=401)

    ui_auth.login_throttle.clear(ip, username)
    token, _ = ui_auth.start_session_cookie_value(user.id)
    response = _redirect("/admin/")
    response.set_cookie(
        ui_auth.COOKIE_NAME,
        token,
        max_age=settings.ADMIN_SESSION_HOURS * 3600,
        httponly=True,
        secure=settings.ADMIN_COOKIE_SECURE,
        samesite="strict",
        path="/admin",
    )
    logger.info("admin_ui action=login admin=%s ip=%s", user.username, ip)
    return response


@router.post("/logout")
async def logout(request: Request, ctx: AdminContext = Depends(require_admin_ui)):
    check_csrf(ctx, await read_form(request))
    response = _redirect("/admin/login?done=signed_out")
    response.delete_cookie(ui_auth.COOKIE_NAME, path="/admin")
    _audit(ctx, "logout")
    return response


# ---------------------------------------------------------------- overview and lists


def _active(now: datetime):
    return (Entitlement.starts_at <= now, Entitlement.expires_at > now)


@router.get("/", response_class=HTMLResponse)
async def dashboard(request: Request, ctx: AdminContext = Depends(require_admin_ui), session: AsyncSession = Depends(get_session)):
    now = datetime.now(UTC)
    accounts = (await session.execute(select(func.count()).select_from(Account))).scalar_one()
    by_plan = (
        await session.execute(select(Entitlement.plan, func.count()).where(*_active(now)).group_by(Entitlement.plan).order_by(Entitlement.plan))
    ).all()
    live_keys = (
        await session.execute(
            select(func.count())
            .select_from(EmbedKey)
            .join(Entitlement, Entitlement.id == EmbedKey.entitlement_id)
            .where(EmbedKey.revoked_at.is_(None), *_active(now))
        )
    ).scalar_one()
    return render(request, "dashboard.html", {"accounts": accounts, "by_plan": by_plan, "live_keys": live_keys}, ctx)


def _like_escape(text: str) -> str:
    return re.sub(r"([\\%_])", r"\\\1", text)


@router.get("/accounts", response_class=HTMLResponse)
async def accounts_page(request: Request, ctx: AdminContext = Depends(require_admin_ui), session: AsyncSession = Depends(get_session)):
    now = datetime.now(UTC)
    q = request.query_params.get("q", "").strip()[:100]
    page = _page(request)
    active_until = (
        select(Entitlement.account_id, func.max(Entitlement.expires_at).label("active_until"))
        .where(*_active(now))
        .group_by(Entitlement.account_id)
        .subquery()
    )
    stmt = select(Account, active_until.c.active_until).outerjoin(active_until, active_until.c.account_id == Account.id)
    if q:
        stmt = stmt.where(Account.email.ilike(f"%{_like_escape(q)}%", escape="\\"))
    rows = (await session.execute(stmt.order_by(Account.id.desc()).limit(PAGE_SIZE + 1).offset((page - 1) * PAGE_SIZE))).all()
    return render(
        request,
        "accounts.html",
        {"rows": rows[:PAGE_SIZE], "q": q, **_pager(request, page, len(rows) > PAGE_SIZE, q=q)},
        ctx,
    )


@router.get("/entitlements", response_class=HTMLResponse)
async def entitlements_page(request: Request, ctx: AdminContext = Depends(require_admin_ui), session: AsyncSession = Depends(get_session)):
    now = datetime.now(UTC)
    state = "all" if request.query_params.get("state") == "all" else "active"
    page = _page(request)
    stmt = select(Entitlement, Account.email).join(Account, Account.id == Entitlement.account_id)
    if state == "active":
        stmt = stmt.where(*_active(now))
    rows = (await session.execute(stmt.order_by(Entitlement.id.desc()).limit(PAGE_SIZE + 1).offset((page - 1) * PAGE_SIZE))).all()
    return render(
        request,
        "entitlements.html",
        {"rows": rows[:PAGE_SIZE], "state": state, "now": now, **_pager(request, page, len(rows) > PAGE_SIZE, state=state)},
        ctx,
    )


@router.get("/embed-keys", response_class=HTMLResponse)
async def embed_keys_page(request: Request, ctx: AdminContext = Depends(require_admin_ui), session: AsyncSession = Depends(get_session)):
    page = _page(request)
    stmt = (
        select(EmbedKey, Entitlement, Account.email)
        .join(Entitlement, Entitlement.id == EmbedKey.entitlement_id)
        .join(Account, Account.id == Entitlement.account_id)
        .order_by(EmbedKey.id.desc())
        .limit(PAGE_SIZE + 1)
        .offset((page - 1) * PAGE_SIZE)
    )
    rows = (await session.execute(stmt)).all()
    view = [(key, ent, email, embed_service.key_status(key, ent)) for key, ent, email in rows[:PAGE_SIZE]]
    return render(request, "embed_keys.html", {"rows": view, **_pager(request, page, len(rows) > PAGE_SIZE)}, ctx)


@router.get("/companies", response_class=HTMLResponse)
async def companies_page(request: Request, ctx: AdminContext = Depends(require_admin_ui), session: AsyncSession = Depends(get_session)):
    now = datetime.now(UTC)
    page = _page(request)
    active_until = (
        select(Entitlement.account_id, func.max(Entitlement.expires_at).label("active_until"))
        .where(Entitlement.plan == "company", *_active(now))
        .group_by(Entitlement.account_id)
        .subquery()
    )
    key_counts = (
        select(Entitlement.account_id, func.count(EmbedKey.id).label("live_keys"))
        .join(EmbedKey, EmbedKey.entitlement_id == Entitlement.id)
        .where(EmbedKey.revoked_at.is_(None))
        .group_by(Entitlement.account_id)
        .subquery()
    )
    stmt = (
        select(Account, active_until.c.active_until, func.coalesce(key_counts.c.live_keys, 0))
        .outerjoin(active_until, active_until.c.account_id == Account.id)
        .outerjoin(key_counts, key_counts.c.account_id == Account.id)
        .where(Account.account_type == "company")
        .order_by(Account.id.desc())
        .limit(PAGE_SIZE + 1)
        .offset((page - 1) * PAGE_SIZE)
    )
    rows = (await session.execute(stmt)).all()
    return render(request, "companies.html", {"rows": rows[:PAGE_SIZE], **_pager(request, page, len(rows) > PAGE_SIZE)}, ctx)


async def _company_detail(session: AsyncSession, account_id: int):
    account = await session.get(Account, account_id)
    if account is None or account.account_type != "company":
        return None
    ents = (
        (
            await session.execute(
                select(Entitlement).where(Entitlement.account_id == account_id, Entitlement.plan == "company").order_by(Entitlement.id.desc())
            )
        )
        .scalars()
        .all()
    )
    keys = (
        await session.execute(
            select(EmbedKey, Entitlement)
            .join(Entitlement, Entitlement.id == EmbedKey.entitlement_id)
            .where(Entitlement.account_id == account_id)
            .order_by(EmbedKey.id.desc())
        )
    ).all()
    return account, ents, [(key, ent, embed_service.key_status(key, ent)) for key, ent in keys]


def _snippets(raw_key: str) -> list[tuple[str, str]]:
    return [
        (f"{widget} widget", embed_service.embed_snippet(raw_key, settings.BACKEND_PUBLIC_URL, widget))
        for widget in embed_service.WIDGET_SIZES
    ]


def _company_page(request: Request, ctx: AdminContext, detail: tuple, values: dict, **extra: object) -> HTMLResponse:
    account, ents, keys = detail
    context = {
        "account": account,
        "ents": ents,
        "keys": keys,
        "now": datetime.now(UTC),
        "snippets": _snippets("YOUR_EMBED_KEY"),
        "values": values,
        **extra,
    }
    return render(request, "company_detail.html", context, ctx, status_code=422 if "error" in extra else 200)


@router.get("/companies/{account_id}", response_class=HTMLResponse)
async def company_detail(account_id: int, request: Request, ctx: AdminContext = Depends(require_admin_ui), session: AsyncSession = Depends(get_session)):
    detail = await _company_detail(session, account_id)
    if detail is None:
        return _redirect("/admin/companies?done=not_company")
    keys = detail[2]
    latest = keys[0][0] if keys else None
    values = {"domains": "\n".join(latest.allowed_domains), "label": latest.label or ""} if latest else {}
    return _company_page(request, ctx, detail, values)


@router.post("/companies/{account_id}/keys", response_class=HTMLResponse)
async def company_issue_key(account_id: int, request: Request, ctx: AdminContext = Depends(require_admin_ui), session: AsyncSession = Depends(get_session)):
    form = await read_form(request)
    check_csrf(ctx, form)
    detail = await _company_detail(session, account_id)
    if detail is None:
        return _redirect("/admin/companies?done=not_company")
    account, ents, _ = detail
    domains = [d for d in re.split(r"[\s,]+", form.get("domains", "").strip()) if d]
    label = form.get("label", "").strip()[:120] or None
    try:
        if not ents:
            raise ValueError("This company has no company entitlement to attach a key to")
        issued = await embed_service.issue_key(session, ents[0].id, domains, label)
        if issued is None:
            raise ValueError("The company's latest entitlement isn't an admin-granted company plan")
    except ValueError as exc:
        return _company_page(request, ctx, detail, form, error=str(exc))
    embed_key, raw_key = issued
    _audit(ctx, "issue_embed_key", account=account.id, entitlement=ents[0].id, key=embed_key.id)
    return render(
        request,
        "result.html",
        {
            "title": "New embed key issued",
            "summary": [
                ("Company account", account.email),
                ("Label", label or "—"),
                ("Allowed domains", ", ".join(embed_key.allowed_domains)),
                ("Expires", _fmt_dt(ents[0].expires_at)),
                ("Embed key id", f"#{embed_key.id} ({embed_key.key_prefix}…)"),
            ],
            "secrets": [("Embed key", raw_key)] + _snippets(raw_key),
            "note": None,
            "back_url": f"/admin/companies/{account.id}",
        },
        ctx,
    )


# ---------------------------------------------------------------- grants (results show secrets once)


def _parse_utc(value: str, field: str) -> datetime | None:
    value = value.strip()
    if not value:
        return None
    for fmt in ("%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(value, fmt).replace(tzinfo=UTC)
        except ValueError:
            continue
    raise ValueError(f"{field} is not a valid date/time")


def _valid_email(value: str) -> str:
    try:
        return _email.validate_python(value.strip())
    except ValidationError:
        raise ValueError("Enter a valid email address")


@router.get("/grants/premium", response_class=HTMLResponse)
async def premium_form(request: Request, ctx: AdminContext = Depends(require_admin_ui)):
    return render(request, "grant_premium.html", {"values": {}}, ctx)


@router.post("/grants/premium", response_class=HTMLResponse)
async def premium_submit(request: Request, ctx: AdminContext = Depends(require_admin_ui), session: AsyncSession = Depends(get_session)):
    form = await read_form(request)
    check_csrf(ctx, form)
    try:
        email = _valid_email(form.get("email", ""))
        starts_at = _parse_utc(form.get("starts_at", ""), "Start")
        expires_at = _parse_utc(form.get("expires_at", ""), "Expiry")
        if expires_at is None:
            raise ValueError("Expiry is required")
        account, entitlement = await admin_service.grant_premium(session, email, starts_at, expires_at)
    except ValueError as exc:
        return render(request, "grant_premium.html", {"values": form, "error": str(exc)}, ctx, status_code=422)

    _audit(ctx, "grant_premium", account=account.id, entitlement=entitlement.id, expires=entitlement.expires_at.isoformat())
    signup_url = admin_service.signup_url_for(account)
    return render(
        request,
        "result.html",
        {
            "title": "Comped premium granted",
            "summary": [
                ("Account", account.email),
                ("Entitlement", f"#{entitlement.id} (comped)"),
                ("Active from", _fmt_dt(entitlement.starts_at)),
                ("Expires", _fmt_dt(entitlement.expires_at)),
            ],
            "secrets": (
                [("Signup link (send this to the user — valid 48 hours)", signup_url)]
                if signup_url
                else []
            ),
            "note": None if signup_url else "This account already has a password, so no signup link is needed — they just log in.",
            "back_url": "/admin/entitlements",
        },
        ctx,
    )


@router.get("/grants/company", response_class=HTMLResponse)
async def company_form(request: Request, ctx: AdminContext = Depends(require_admin_ui)):
    return render(request, "grant_company.html", {"values": {}}, ctx)


@router.post("/grants/company", response_class=HTMLResponse)
async def company_submit(request: Request, ctx: AdminContext = Depends(require_admin_ui), session: AsyncSession = Depends(get_session)):
    form = await read_form(request)
    check_csrf(ctx, form)
    try:
        email = _valid_email(form.get("email", ""))
        try:
            months = int(form.get("months", ""))
        except ValueError:
            raise ValueError("Months must be a whole number")
        if not 1 <= months <= 36:
            raise ValueError("Months must be between 1 and 36")
        domains = [d for d in re.split(r"[\s,]+", form.get("domains", "").strip()) if d]
        label = form.get("label", "").strip()[:120] or None
        grant = await embed_service.grant_company(session, email, months, domains, label)
    except ValueError as exc:
        return render(request, "grant_company.html", {"values": form, "error": str(exc)}, ctx, status_code=422)

    _audit(ctx, "grant_company", account=grant.account.id, entitlement=grant.entitlement.id, key=grant.embed_key.id)
    snippets = _snippets(grant.raw_key)
    return render(
        request,
        "result.html",
        {
            "title": "Company access granted",
            "summary": [
                ("Company account", grant.account.email),
                ("Label", label or "—"),
                ("Allowed domains", ", ".join(grant.embed_key.allowed_domains)),
                ("Expires", _fmt_dt(grant.entitlement.expires_at)),
                ("Embed key id", f"#{grant.embed_key.id} ({grant.embed_key.key_prefix}…)"),
            ],
            "secrets": [("Embed key", grant.raw_key)] + snippets,
            "note": None,
            "back_url": f"/admin/companies/{grant.account.id}",
        },
        ctx,
    )


@router.post("/accounts/{account_id}/signup-link", response_class=HTMLResponse)
async def signup_link(account_id: int, request: Request, ctx: AdminContext = Depends(require_admin_ui), session: AsyncSession = Depends(get_session)):
    check_csrf(ctx, await read_form(request))
    account = await session.get(Account, account_id)
    if account is None:
        return _redirect("/admin/accounts?done=not_found")
    url = admin_service.signup_url_for(account)
    if url is None:
        return _redirect("/admin/accounts?done=already_has_password")
    _audit(ctx, "signup_link", account=account.id)
    return render(
        request,
        "result.html",
        {
            "title": "Signup link created",
            "summary": [("Account", account.email)],
            "secrets": [("Signup link (valid 48 hours)", url)],
            "note": None,
            "back_url": "/admin/accounts",
        },
        ctx,
    )


# ---------------------------------------------------------------- end / revoke (confirm page, then POST)


@router.get("/entitlements/{entitlement_id}/end", response_class=HTMLResponse)
async def end_confirm(entitlement_id: int, request: Request, ctx: AdminContext = Depends(require_admin_ui), session: AsyncSession = Depends(get_session)):
    row = (
        await session.execute(
            select(Entitlement, Account.email).join(Account, Account.id == Entitlement.account_id).where(Entitlement.id == entitlement_id)
        )
    ).first()
    if row is None:
        return _redirect("/admin/entitlements?done=not_found")
    ent, email = row
    return render(
        request,
        "confirm.html",
        {
            "heading": "End this entitlement now?",
            "details": [("Account", email), ("Plan", ent.plan), ("Source", ent.source), ("Expires", _fmt_dt(ent.expires_at))],
            "warning": "Access stops immediately. Any embed keys linked to it stop working too.",
            "action": f"/admin/entitlements/{ent.id}/end",
            "button": "End entitlement",
            "cancel_url": "/admin/entitlements",
        },
        ctx,
    )


@router.post("/entitlements/{entitlement_id}/end")
async def end_submit(entitlement_id: int, request: Request, ctx: AdminContext = Depends(require_admin_ui), session: AsyncSession = Depends(get_session)):
    check_csrf(ctx, await read_form(request))
    outcome = await admin_service.end_entitlement(session, entitlement_id)
    _audit(ctx, "end_entitlement", entitlement=entitlement_id, outcome=outcome)
    return _redirect(f"/admin/entitlements?done={'ended' if outcome == 'ended' else outcome}")


@router.get("/embed-keys/{key_id}/revoke", response_class=HTMLResponse)
async def revoke_confirm(key_id: int, request: Request, ctx: AdminContext = Depends(require_admin_ui), session: AsyncSession = Depends(get_session)):
    row = (
        await session.execute(
            select(EmbedKey, Entitlement, Account.email)
            .join(Entitlement, Entitlement.id == EmbedKey.entitlement_id)
            .join(Account, Account.id == Entitlement.account_id)
            .where(EmbedKey.id == key_id)
        )
    ).first()
    if row is None:
        return _redirect("/admin/embed-keys?done=not_found")
    key, _, email = row
    return render(
        request,
        "confirm.html",
        {
            "heading": "Revoke this embed key?",
            "details": [("Company", email), ("Label", key.label or "—"), ("Key", f"{key.key_prefix}…"), ("Domains", ", ".join(key.allowed_domains))],
            "warning": "The widget stops rendering immediately on every site using this key. This can't be undone (grant a new key instead).",
            "action": f"/admin/embed-keys/{key.id}/revoke",
            "button": "Revoke key",
            "cancel_url": "/admin/embed-keys",
        },
        ctx,
    )


@router.post("/embed-keys/{key_id}/revoke")
async def revoke_submit(key_id: int, request: Request, ctx: AdminContext = Depends(require_admin_ui), session: AsyncSession = Depends(get_session)):
    check_csrf(ctx, await read_form(request))
    found = await embed_service.revoke_key(session, key_id)
    _audit(ctx, "revoke_embed_key", key=key_id, found=found)
    return _redirect(f"/admin/embed-keys?done={'revoked' if found else 'not_found'}")
