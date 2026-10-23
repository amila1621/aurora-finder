from datetime import UTC, date, datetime

import pytest

from app.modules.billing import pass_dates


class TestPassDates:
    def test_today_or_no_date_starts_now(self):
        now = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
        assert pass_dates.pass_starts_at(None, now) == now
        assert pass_dates.pass_starts_at(date(2026, 12, 1), now) == now

    def test_future_date_starts_at_noon_finnish_time(self):
        now = datetime(2026, 3, 1, 9, 0, tzinfo=UTC)
        # 12 Dec is winter time (UTC+2), so noon in Helsinki is 10:00 UTC
        assert pass_dates.pass_starts_at(date(2026, 12, 12), now) == datetime(2026, 12, 12, 10, 0, tzinfo=UTC)

    def test_booking_window_is_today_to_12_months(self):
        now = datetime(2026, 10, 23, 9, 0, tzinfo=UTC)
        pass_dates.validate_start_date(date(2026, 10, 23), now)
        pass_dates.validate_start_date(date(2027, 10, 23), now)
        with pytest.raises(ValueError):
            pass_dates.validate_start_date(date(2026, 10, 22), now)
        with pytest.raises(ValueError):
            pass_dates.validate_start_date(date(2027, 10, 24), now)

    def test_leap_day_window_end(self):
        assert pass_dates.latest_start_date(date(2028, 2, 29)) == date(2029, 2, 28)
