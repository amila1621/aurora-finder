from app.modules.weather.service import feels_like_c


def test_wind_chill_makes_cold_windy_weather_feel_colder():
    actual = -5.0
    result = feels_like_c(temp_c=actual, wind_speed_kmh=30.0, humidity_pct=70.0)
    assert result < actual


def test_wind_chill_effect_grows_with_wind_speed():
    light_wind = feels_like_c(temp_c=-10.0, wind_speed_kmh=10.0, humidity_pct=50.0)
    strong_wind = feels_like_c(temp_c=-10.0, wind_speed_kmh=50.0, humidity_pct=50.0)
    assert strong_wind < light_wind


def test_heat_index_makes_hot_humid_weather_feel_hotter():
    actual = 32.0
    result = feels_like_c(temp_c=actual, wind_speed_kmh=5.0, humidity_pct=80.0)
    assert result > actual


def test_heat_index_effect_grows_with_humidity():
    low_humidity = feels_like_c(temp_c=33.0, wind_speed_kmh=5.0, humidity_pct=40.0)
    high_humidity = feels_like_c(temp_c=33.0, wind_speed_kmh=5.0, humidity_pct=90.0)
    assert high_humidity > low_humidity


def test_moderate_conditions_stay_close_to_actual_temperature():
    actual = 15.0
    result = feels_like_c(temp_c=actual, wind_speed_kmh=10.0, humidity_pct=50.0)
    assert abs(result - actual) <= 3


def test_calm_cold_weather_does_not_trigger_wind_chill():
    # Below the ~4.8 km/h wind-chill threshold, temp should be returned near as-is.
    actual = 0.0
    result = feels_like_c(temp_c=actual, wind_speed_kmh=2.0, humidity_pct=60.0)
    assert abs(result - actual) < 1
