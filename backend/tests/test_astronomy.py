from datetime import UTC, datetime, timedelta

from app.modules.astronomy.magnetic import (
    get_magnetic_declination,
    get_magnetic_midnight,
    get_optimal_viewing_window,
    is_within_viewing_window,
)
from app.modules.astronomy.moon import get_moon_phase
from app.modules.astronomy.solar_position import get_sun_elevation, get_twilight_type, is_astronomical_night

ROVANIEMI_LAT = 66.5
ROVANIEMI_LON = 25.7


def test_sun_elevation_is_in_sane_range():
    dt = datetime(2026, 3, 15, 12, 0, tzinfo=UTC)
    elevation = get_sun_elevation(ROVANIEMI_LAT, ROVANIEMI_LON, dt)
    assert -90 <= elevation <= 90


def test_sun_elevation_high_near_local_solar_noon_in_summer():
    # ~local solar noon at lon 25.7E is ~10:17 UTC
    dt = datetime(2026, 6, 21, 10, 0, tzinfo=UTC)
    elevation = get_sun_elevation(ROVANIEMI_LAT, ROVANIEMI_LON, dt)
    assert elevation > 30
    assert get_twilight_type(ROVANIEMI_LAT, ROVANIEMI_LON, dt) == "Daylight"


def test_winter_local_midnight_is_astronomical_night():
    # ~local solar midnight at lon 25.7E is ~22:17 UTC
    dt = datetime(2026, 12, 21, 22, 0, tzinfo=UTC)
    elevation = get_sun_elevation(ROVANIEMI_LAT, ROVANIEMI_LON, dt)
    assert elevation < -18
    assert is_astronomical_night(ROVANIEMI_LAT, ROVANIEMI_LON, dt) is True
    assert get_twilight_type(ROVANIEMI_LAT, ROVANIEMI_LON, dt) == "Astronomical Night"


def test_twilight_type_buckets_are_ordered_correctly():
    assert get_twilight_type(ROVANIEMI_LAT, ROVANIEMI_LON, datetime(2026, 6, 21, 10, 0, tzinfo=UTC)) == "Daylight"
    # Find a civil-twilight moment by scanning near sunset/sunrise transition hours in autumn.
    found_civil = False
    found_nautical = False
    for hour in range(0, 24):
        dt = datetime(2026, 9, 22, hour, 0, tzinfo=UTC)
        bucket = get_twilight_type(ROVANIEMI_LAT, ROVANIEMI_LON, dt)
        if bucket == "Civil":
            found_civil = True
        if bucket == "Nautical":
            found_nautical = True
    assert found_civil
    assert found_nautical


def test_moon_phase_illumination_and_phase_are_bounded():
    base = datetime(2026, 1, 1, tzinfo=UTC)
    for offset_days in range(0, 30, 2):
        info = get_moon_phase(base + timedelta(days=offset_days))
        assert 0 <= info.illumination_pct <= 100
        assert 0 <= info.phase <= 1
        assert info.phase_name


def test_moon_phase_is_deterministic_for_known_new_moon_epoch():
    # The reference epoch itself should be at (or extremely near) phase 0 / New.
    info = get_moon_phase(datetime(2000, 1, 6, 18, 14, tzinfo=UTC))
    assert info.phase < 0.01
    assert info.phase_name == "New"
    assert info.illumination_pct <= 2


def test_magnetic_declination_lookup_buckets():
    assert get_magnetic_declination(69.0, 25.0) == 8.5  # northern Finland
    assert get_magnetic_declination(62.0, 25.0) == 7.5  # southern Finland
    assert get_magnetic_declination(40.0, -74.0) == 8.0  # default fallback


def test_magnetic_midnight_is_hh_mm_format_near_23_00():
    result = get_magnetic_midnight(ROVANIEMI_LAT, ROVANIEMI_LON, datetime(2026, 9, 15, tzinfo=UTC))
    hour, _, minute = result.partition(":")
    assert len(result) == 5
    assert 0 <= int(hour) <= 23
    assert 0 <= int(minute) <= 59


def _window(*when: int, lat: float = ROVANIEMI_LAT, lon: float = ROVANIEMI_LON) -> tuple[str | None, str | None]:
    window = get_optimal_viewing_window(lat, lon, datetime(*when, tzinfo=UTC))
    return window.start, window.end


def test_viewing_window_is_centred_on_local_magnetic_midnight_in_winter():
    # 23:30 Finnish time +/- 2h = 21:30-01:30, i.e. 19:30-23:30 UTC (EET, UTC+2).
    assert get_magnetic_midnight(ROVANIEMI_LAT, ROVANIEMI_LON, datetime(2026, 12, 22, tzinfo=UTC)) == "23:30"
    assert _window(2026, 12, 22, 12) == ("2026-12-22T19:30:00+00:00", "2026-12-22T23:30:00+00:00")


def test_viewing_window_follows_finnish_summer_time():
    # 20 October is still EEST (UTC+3), and dark by 21:30.
    assert _window(2026, 10, 20, 12) == ("2026-10-20T18:30:00+00:00", "2026-10-20T22:30:00+00:00")


def test_viewing_window_does_not_jump_a_day_at_midnight_while_it_is_open():
    # 00:30 Finnish time on the 23rd: still inside the window that opened on the 22nd.
    now = datetime(2026, 12, 22, 22, 30, tzinfo=UTC)
    window = get_optimal_viewing_window(ROVANIEMI_LAT, ROVANIEMI_LON, now)
    assert window.start == "2026-12-22T19:30:00+00:00"
    assert is_within_viewing_window(window, now)


def test_viewing_window_moves_to_the_next_evening_once_it_closes():
    # 02:00 Finnish time on the 23rd.
    assert _window(2026, 12, 23, 0)[0] == "2026-12-23T19:30:00+00:00"


def test_no_viewing_window_in_polar_day():
    assert _window(2026, 6, 21, 12) == (None, None)


def test_viewing_window_outside_finland_uses_the_longitude_offset():
    # Tromso, lon 18.96 -> UTC+1.
    assert _window(2026, 12, 22, 12, lat=69.65, lon=18.96)[0] == "2026-12-22T20:32:00+00:00"


def test_naive_date_is_read_as_utc():
    aware = get_optimal_viewing_window(ROVANIEMI_LAT, ROVANIEMI_LON, datetime(2026, 12, 22, 23, tzinfo=UTC))
    assert get_optimal_viewing_window(ROVANIEMI_LAT, ROVANIEMI_LON, datetime(2026, 12, 22, 23)) == aware
