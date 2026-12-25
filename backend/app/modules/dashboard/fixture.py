"""Hardcoded DashboardSnapshot fixture used by the router until scheduler_job.py
wires up real module services in Phase 2. Frontend/qa-medic agents can build and
test against this without a live backend data pipeline.
"""

from datetime import UTC, datetime

from app.modules.dashboard.schemas import (
    AuroraScore,
    Astronomy,
    DarkSkyInfo,
    DashboardSnapshot,
    FlareEvent,
    KeyFactor,
    KpForecastPoint,
    KpReading,
    Location,
    MoonInfo,
    SolarWind,
    SpaceWeather,
    TonightForecast,
    ViewingWindow,
    Weather,
    WebcamObservation,
    XrayReading,
)


def build_fixture_snapshot() -> DashboardSnapshot:
    return DashboardSnapshot(
        generated_at=datetime.now(UTC),
        space_weather=SpaceWeather(
            kp=KpReading(value=4.33, time_tag="2026-09-15T21:00:00Z"),
            kp_forecast=[
                KpForecastPoint(time_tag="2026-09-16T00:00:00Z", kp=4.0),
                KpForecastPoint(time_tag="2026-09-16T03:00:00Z", kp=5.0),
            ],
            solar_wind=SolarWind(speed=512.3, density=6.1, temperature=123456, bz=-6.2, bt=8.9, bz_latest=-7.1, bz_time="2026-09-15T21:32:00"),
            xray=XrayReading(flux=1.2e-6, xray_class="C", trend="stable"),
            flares=[FlareEvent(flare_class="M1.2", peak_time="2026-09-15T18:00:00Z", estimated_arrival="2026-09-17T18:00:00Z")],
        ),
        weather=Weather(
            source="fmi",
            temperature_c=-8.2,
            feels_like_c=-14.5,
            cloud_cover_pct=35,
            humidity_pct=80,
            wind_speed_kmh=12.4,
            wind_direction_deg=270,
            pressure_hpa=1005.2,
            visibility_m=10000,
        ),
        astronomy=Astronomy(
            moon=MoonInfo(phase_name="Waning Gibbous", illumination_pct=62, phase=0.61),
            sun_elevation_deg=-22.4,
            twilight_type="Astronomical Night",
            is_astronomical_night=True,
            magnetic_midnight_local="23:34",
            optimal_viewing_window=ViewingWindow(start="2026-09-15T21:34:00Z", end="2026-09-16T01:34:00Z"),
            dark_sky=DarkSkyInfo(local_bortle=5, required_bortle=6, is_visible=True),
        ),
        aurora=AuroraScore(
            score=62,
            base_score=55,
            ai_adjustment=7,
            ai_available=True,
            ai_rationale="Southward Bz and above-average solar wind speed favor visibility tonight.",
            confidence=71,
            key_factors=[
                KeyFactor(name="Southward Bz", impact="positive", value="-6.2 nT"),
                KeyFactor(name="Cloud cover", impact="negative", value="35%"),
            ],
        ),
        webcams=[
            WebcamObservation(id="muonio-allsky", aurora_probability=0.18, detected_colors=["Green"], confidence=0.8),
        ],
        location=Location(lat=66.5, lon=25.7, city="Rovaniemi, Finland"),
        tonight=TonightForecast(outlook="go_out", kp_max=5.0, cloud_cover_pct=20),
    )
