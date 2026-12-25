"""Tonight's outlook. The cloud series is stubbed, so nothing here touches the network."""

import pytest

from app.modules.dashboard import tonight
from app.modules.dashboard.schemas import KpForecastPoint, ViewingWindow
from app.modules.regional_aurora.locations import LOCATIONS

CITY = "Rovaniemi, Finland"
LAT = 66.5
WINDOW = ViewingWindow(start="2026-12-25T19:30:00+00:00", end="2026-12-25T23:30:00+00:00")
HOURS = [f"2026-12-25T{h:02d}:00" for h in range(24)]


@pytest.fixture
def clouds(monkeypatch):
    def set_clouds(in_window, outside=0):
        series = [in_window if h >= 20 else outside for h in range(24)]
        monkeypatch.setattr(tonight, "cached_cloud_series", lambda: (HOURS, [series for _ in LOCATIONS]))

    return set_clouds


def _kp(value: float) -> list[KpForecastPoint]:
    return [KpForecastPoint(time_tag="2026-12-25T21:00:00", kp=value)]


@pytest.mark.parametrize(
    ("kp", "cloud", "outlook"),
    [
        (5, 10, "go_out"),
        (3.3, 10, "worth_a_look"),
        (2, 30, "low_chance"),
        (5, 100, "hidden_by_cloud"),
        (0.7, 100, "stay_in"),
    ],
)
def test_outlook_follows_kp_and_cloud(clouds, kp, cloud, outlook):
    clouds(cloud)
    result = tonight.build_tonight(_kp(kp), WINDOW, LAT, CITY)
    assert (result.outlook, result.kp_max, result.cloud_cover_pct) == (outlook, kp, cloud)


def test_only_the_viewing_window_counts(clouds):
    clouds(10, outside=100)
    forecast = [
        KpForecastPoint(time_tag="2026-12-25T15:00:00", kp=8),  # ends 18:00, before the window
        KpForecastPoint(time_tag="2026-12-25T18:00:00", kp=3),  # under way when it opens
        KpForecastPoint(time_tag="2026-12-25T21:00:00Z", kp=2),
        KpForecastPoint(time_tag="2026-12-26T00:00:00", kp=7),  # starts after it closes
    ]
    result = tonight.build_tonight(forecast, WINDOW, LAT, CITY)
    assert (result.kp_max, result.cloud_cover_pct) == (3, 10)


def test_no_outlook_without_a_kp_or_cloud_forecast(clouds, monkeypatch):
    clouds(10)
    assert tonight.build_tonight([], WINDOW, LAT, CITY) is None
    assert tonight.build_tonight(_kp(5), WINDOW, LAT, "Your location") is None
    monkeypatch.setattr(tonight, "cached_cloud_series", lambda: ([], []))
    assert tonight.build_tonight(_kp(5), WINDOW, LAT, CITY) is None


def test_summer_nights_have_no_dark_hours():
    assert tonight.build_tonight(_kp(5), ViewingWindow(), LAT, CITY).outlook == "no_dark_hours"


def test_far_south_needs_no_cloud_forecast():
    assert tonight.build_tonight(_kp(3), WINDOW, 40.5, None).outlook == "far_south"
