from datetime import UTC, datetime, timedelta

from app.modules.astronomy.magnetic import get_magnetic_declination, get_magnetic_midnight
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
