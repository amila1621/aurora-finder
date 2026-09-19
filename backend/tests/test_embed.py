"""Company tier: grant/key logic (service) and the iframe widget endpoint, against the local
Postgres via an in-process ASGI transport."""

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete, select

from app.core.cache import cache
from app.core.db import async_session_factory, engine
from app.main import app
from app.modules.auth.models import Account, Entitlement
from app.modules.dashboard.fixture import build_fixture_snapshot
from app.modules.embed import service, widget
from app.modules.embed.models import EmbedKey

pytestmark = pytest.mark.asyncio

EMAIL = "embed-test-company@example.com"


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


@pytest_asyncio.fixture(autouse=True)
async def cleanup(session):
    yield
    account_ids = select(Account.id).where(Account.email == EMAIL)
    entitlement_ids = select(Entitlement.id).where(Entitlement.account_id.in_(account_ids))
    await session.execute(delete(EmbedKey).where(EmbedKey.entitlement_id.in_(entitlement_ids)))
    await session.execute(delete(Entitlement).where(Entitlement.account_id.in_(account_ids)))
    await session.execute(delete(Account).where(Account.email == EMAIL))
    await session.commit()
    await cache.set(None)


class TestNormalizeDomains:
    async def test_lowercases_and_dedupes(self):
        assert service.normalize_domains(["Example.COM", "example.com", "*.example.com"]) == [
            "example.com",
            "*.example.com",
        ]

    async def test_allows_localhost(self):
        assert service.normalize_domains(["localhost"]) == ["localhost"]

    @pytest.mark.parametrize(
        "bad",
        ["https://example.com", "example.com/path", "exa mple.com", "example.com;", "a.com\r\nX: y", "*", "*example.com", "com", ""],
    )
    async def test_rejects_values_that_could_break_the_csp_header(self, bad):
        with pytest.raises(ValueError):
            service.normalize_domains([bad])

    async def test_requires_at_least_one(self):
        with pytest.raises(ValueError):
            service.normalize_domains([])


class TestHelpers:
    async def test_add_months_clamps_to_month_end(self):
        assert service.add_months(datetime(2026, 1, 31, tzinfo=UTC), 1) == datetime(2026, 2, 28, tzinfo=UTC)

    async def test_add_months_crosses_year(self):
        assert service.add_months(datetime(2026, 11, 15, tzinfo=UTC), 3) == datetime(2027, 2, 15, tzinfo=UTC)

    async def test_frame_ancestors(self):
        assert service.frame_ancestors_for(["example.com", "*.example.com"]) == (
            "https://example.com https://*.example.com"
        )
        assert "http://localhost:*" in service.frame_ancestors_for(["localhost"])

    async def test_hash_is_stable_and_not_the_key(self):
        assert service.hash_key("k") == service.hash_key("k") != "k"


class TestGrant:
    async def test_creates_company_account_entitlement_and_hashed_key(self, session):
        grant = await service.grant_company(session, EMAIL, 3, ["example.com"], "Example Tours")
        assert grant.account.account_type == "company"
        assert grant.entitlement.plan == "company" and grant.entitlement.source == "admin_grant"
        assert grant.entitlement.expires_at > service.add_months(datetime.now(UTC), 2)
        assert grant.raw_key.startswith(service.KEY_PREFIX)
        assert grant.embed_key.key_hash == service.hash_key(grant.raw_key)
        assert grant.raw_key not in (grant.embed_key.key_hash, grant.embed_key.key_prefix)

    async def test_resolve_and_status(self, session):
        grant = await service.grant_company(session, EMAIL, 1, ["example.com"])
        resolved = await service.resolve_key(session, grant.raw_key)
        assert resolved is not None
        key, entitlement = resolved
        assert service.key_status(key, entitlement) == "active"
        assert service.key_status(key, entitlement, datetime.now(UTC) + timedelta(days=400)) == "expired"
        assert service.key_status(key, entitlement, datetime.now(UTC) - timedelta(days=1)) == "not_started"
        assert await service.resolve_key(session, "aik_nope") is None

    async def test_revoke(self, session):
        grant = await service.grant_company(session, EMAIL, 1, ["example.com"])
        assert await service.revoke_key(session, grant.embed_key.id) is True
        key, entitlement = await service.resolve_key(session, grant.raw_key)
        assert service.key_status(key, entitlement) == "revoked"
        assert await service.revoke_key(session, 999999999) is False


class TestWidgetEndpoint:
    async def _grant(self, session, domains=("example.com",)):
        await cache.set(build_fixture_snapshot().model_dump(mode="json"))
        return await service.grant_company(session, EMAIL, 1, list(domains))

    async def test_active_key_renders_card_with_frame_ancestors(self, session, http_client):
        grant = await self._grant(session, ("example.com", "*.example.com"))
        res = await http_client.get("/embed/widget", params={"key": grant.raw_key})
        assert res.status_code == 200
        csp = res.headers["content-security-policy"]
        assert "frame-ancestors https://example.com https://*.example.com" in csp
        assert "x-frame-options" not in res.headers
        assert res.headers["referrer-policy"] == "no-referrer"
        assert "Aurora visibility now" in res.text and "Kp index" in res.text
        assert grant.raw_key not in res.text

    async def test_unknown_or_missing_key_is_404_and_unframeable(self, http_client):
        for params in ({"key": "aik_doesnotexist"}, {}):
            res = await http_client.get("/embed/widget", params=params)
            assert res.status_code == 404
            assert "frame-ancestors 'none'" in res.headers["content-security-policy"]

    async def test_revoked_key_is_403(self, session, http_client):
        grant = await self._grant(session)
        await service.revoke_key(session, grant.embed_key.id)
        res = await http_client.get("/embed/widget", params={"key": grant.raw_key})
        assert res.status_code == 403 and "disabled" in res.text

    async def test_expired_key_is_403(self, session, http_client):
        grant = await self._grant(session)
        grant.entitlement.expires_at = datetime.now(UTC) - timedelta(seconds=1)
        session.add(grant.entitlement)
        await session.commit()
        res = await http_client.get("/embed/widget", params={"key": grant.raw_key})
        assert res.status_code == 403 and "expired" in res.text

    async def test_no_snapshot_yet_is_503_never_fixture_data(self, session, http_client):
        grant = await service.grant_company(session, EMAIL, 1, ["example.com"])
        await cache.set(None)
        res = await http_client.get("/embed/widget", params={"key": grant.raw_key})
        assert res.status_code == 503 and "warming up" in res.text

    async def test_city_is_html_escaped(self, session, http_client):
        grant = await self._grant(session)
        snap = build_fixture_snapshot().model_dump(mode="json")
        snap["location"]["city"] = "<script>alert(1)</script>"
        await cache.set(snap)
        res = await http_client.get("/embed/widget", params={"key": grant.raw_key})
        assert "<script>alert(1)" not in res.text and "&lt;script&gt;" in res.text


def _forecast_snapshot(now: datetime, kps: list[float]) -> dict:
    snap = build_fixture_snapshot().model_dump(mode="json")
    snap["space_weather"]["kp_forecast"] = [
        {"time_tag": (now + timedelta(hours=3 * i)).astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "kp": kp}
        for i, kp in enumerate(kps)
    ]
    return snap


class TestForecastWidget:
    NOW = datetime(2026, 9, 19, 12, 0, tzinfo=ZoneInfo("Europe/Helsinki"))

    async def test_renders_bars_and_peak(self):
        html = widget.render_forecast(_forecast_snapshot(self.NOW, [2.0, 5.33, 3.0]), "http://x", now=self.NOW)
        assert html.count("<rect") == 3
        assert "Peak Kp (next 48h)" in html and "5.3 &middot; Sat 15:00" in html
        assert "#fb923c" in html  # kp 5.33 -> orange

    async def test_drops_past_slots_but_keeps_the_one_in_progress(self):
        # Slots at NOW-9h .. NOW+3h with distinct Kp values; only the NOW-3h slot (still in progress) and later survive.
        snap = _forecast_snapshot(self.NOW - timedelta(hours=9), [8.0, 7.0, 6.0, 1.0, 2.0])
        html = widget.render_forecast(snap, "http://x", now=self.NOW)
        assert html.count("<rect") == 3
        assert ">6.0<" in html and ">1.0<" in html and ">2.0<" in html
        assert ">8.0<" not in html and ">7.0<" not in html

    async def test_caps_bar_count(self):
        html = widget.render_forecast(_forecast_snapshot(self.NOW, [3.0] * 40), "http://x", now=self.NOW)
        assert html.count("<rect") == 16

    async def test_empty_forecast_shows_fallback(self):
        html = widget.render_forecast(_forecast_snapshot(self.NOW, []), "http://x", now=self.NOW)
        assert "Kp forecast unavailable" in html and "<rect" not in html

    async def test_bad_time_tag_is_skipped_not_fatal(self):
        snap = _forecast_snapshot(self.NOW, [3.0])
        snap["space_weather"]["kp_forecast"].append({"time_tag": "garbage", "kp": 9.0})
        assert widget.render_forecast(snap, "http://x", now=self.NOW).count("<rect") == 1


class TestWeatherWidget:
    async def test_renders_values(self):
        html = widget.render_weather(build_fixture_snapshot().model_dump(mode="json"), "http://x")
        assert "-8.2" in html and "Feels like -14.5" in html
        assert "35%" in html and "80%" in html and "1005 hPa" in html
        assert "12 km/h W" in html and "10.0 km" in html

    async def test_missing_values_show_na(self):
        snap = build_fixture_snapshot().model_dump(mode="json")
        snap["weather"].update({"temperature_c": None, "wind_speed_kmh": None, "visibility_m": None})
        html = widget.render_weather(snap, "http://x")
        assert html.count("n/a") >= 3

    async def test_compass(self):
        assert [widget._compass(d) for d in (0, 45, 270, 350, None)] == ["N", "NE", "W", "N", ""]


class TestWidgetParam:
    async def _grant(self, session):
        await cache.set(build_fixture_snapshot().model_dump(mode="json"))
        return await service.grant_company(session, EMAIL, 1, ["example.com"])

    async def test_each_widget_type_renders_with_same_csp(self, session, http_client):
        grant = await self._grant(session)
        expected = {"score": "Aurora visibility now", "forecast": "Kp forecast", "weather": "Current weather"}
        for kind, marker in expected.items():
            res = await http_client.get("/embed/widget", params={"key": grant.raw_key, "widget": kind})
            assert res.status_code == 200, kind
            assert marker in res.text
            assert "frame-ancestors https://example.com" in res.headers["content-security-policy"]

    async def test_default_is_score(self, session, http_client):
        grant = await self._grant(session)
        res = await http_client.get("/embed/widget", params={"key": grant.raw_key})
        assert "Aurora visibility now" in res.text

    async def test_unknown_widget_400_but_still_domain_locked(self, session, http_client):
        grant = await self._grant(session)
        res = await http_client.get("/embed/widget", params={"key": grant.raw_key, "widget": "nope"})
        assert res.status_code == 400
        assert "frame-ancestors https://example.com" in res.headers["content-security-policy"]

    async def test_key_check_still_applies_to_other_widgets(self, session, http_client):
        res = await http_client.get("/embed/widget", params={"key": "aik_bad", "widget": "weather"})
        assert res.status_code == 404

    async def test_snippets_cover_every_widget(self):
        for kind in service.WIDGET_SIZES:
            snippet = service.embed_snippet("aik_k", "http://h:8000/", kind)
            assert "http://h:8000/embed/widget?key=aik_k" in snippet
            assert ("widget=" in snippet) == (kind != "score")
