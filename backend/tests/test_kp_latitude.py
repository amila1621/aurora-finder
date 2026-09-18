"""Unit tests for the regional map's forecast-hour Kp->visibility approximation. Pure
functions, no DB, no network — see kp_latitude.py's module docstring for why this
approximation exists at all (OVATION, the "now" data source, has no forecast horizon)."""

import pytest

from app.modules.regional_aurora.kp_latitude import (
    RAMP_HALF_WIDTH_DEG,
    aurora_probability_from_kp_band,
    boundary_latitude_for_kp,
)
from app.modules.regional_aurora.locations import LOCATIONS


class TestBoundaryLatitudeForKp:
    def test_exact_table_values(self):
        assert boundary_latitude_for_kp(0) == 66.5
        assert boundary_latitude_for_kp(9) == 48.1
        assert boundary_latitude_for_kp(5) == 56.3

    def test_interpolates_fractional_kp(self):
        # Halfway between Kp 4 (58.3) and Kp 5 (56.3) is 57.3.
        assert boundary_latitude_for_kp(4.5) == pytest.approx(57.3)

    def test_clamps_below_zero(self):
        assert boundary_latitude_for_kp(-3) == boundary_latitude_for_kp(0)

    def test_clamps_above_nine(self):
        assert boundary_latitude_for_kp(15) == boundary_latitude_for_kp(9)


class TestAuroraProbabilityFromKpBand:
    def test_fifty_percent_exactly_at_boundary(self):
        boundary = boundary_latitude_for_kp(5)
        assert aurora_probability_from_kp_band(boundary, 5) == 50

    def test_monotonic_increase_going_north(self):
        boundary = boundary_latitude_for_kp(3)
        below = aurora_probability_from_kp_band(boundary - 2, 3)
        at = aurora_probability_from_kp_band(boundary, 3)
        above = aurora_probability_from_kp_band(boundary + 2, 3)
        assert below < at < above

    def test_clamped_to_zero_and_hundred_for_extreme_latitudes(self):
        boundary = boundary_latitude_for_kp(3)
        assert aurora_probability_from_kp_band(boundary - 90, 3) == 0
        assert aurora_probability_from_kp_band(boundary + 90, 3) == 100

    def test_ramp_half_width_matches_documented_constant(self):
        boundary = boundary_latitude_for_kp(3)
        edge_probability = aurora_probability_from_kp_band(boundary + RAMP_HALF_WIDTH_DEG, 3)
        assert edge_probability == 100

    def test_real_lapland_gradient_at_low_kp(self):
        """Sanity check against the real curated location list: at a quiet-but-active Kp
        (1), the northernmost real town should score higher than the southernmost — the
        gradient this whole approximation exists to produce. (At higher Kp the entire
        region legitimately saturates toward 100, which is physically correct, not a bug
        — so this check deliberately uses a low Kp where the gradient is visible.)"""
        sorted_locations = sorted(LOCATIONS, key=lambda loc: loc["lat"])
        south, north = sorted_locations[0], sorted_locations[-1]

        south_probability = aurora_probability_from_kp_band(south["lat"], 1)
        north_probability = aurora_probability_from_kp_band(north["lat"], 1)

        assert north_probability > south_probability
