from datetime import UTC, datetime, timedelta

from app.core.websocket_manager import ConnectionManager


def test_premium_always_sees_premium():
    assert ConnectionManager.sees_premium("premium", None)


def test_free_without_preview_sees_free():
    assert not ConnectionManager.sees_premium("free", None)


def test_free_sees_premium_only_until_the_preview_ends():
    now = datetime.now(UTC)
    assert ConnectionManager.sees_premium("free", now + timedelta(seconds=30))
    assert not ConnectionManager.sees_premium("free", now - timedelta(seconds=1))
