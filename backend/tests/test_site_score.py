from app.modules.regional_aurora.site_score import compute_site_score


class TestComputeSiteScore:
    def test_high_inputs_score_high_when_dark(self):
        score = compute_site_score(aurora_probability_pct=90, cloud_cover_pct=5, light_pollution=0.1, is_dark=True)
        assert score >= 70

    def test_daylight_forces_score_to_zero_regardless_of_inputs(self):
        # Same "excellent" inputs that scored high above — daylight must still zero it out,
        # since visibility, not underlying geomagnetic activity, is what "score" represents.
        score = compute_site_score(aurora_probability_pct=90, cloud_cover_pct=5, light_pollution=0.1, is_dark=False)
        assert score == 0

    def test_daylight_zeroes_even_with_missing_data(self):
        score = compute_site_score(aurora_probability_pct=None, cloud_cover_pct=None, light_pollution=None, is_dark=False)
        assert score == 0

    def test_is_dark_defaults_to_true(self):
        with_default = compute_site_score(aurora_probability_pct=60, cloud_cover_pct=40, light_pollution=0.3)
        explicit_dark = compute_site_score(aurora_probability_pct=60, cloud_cover_pct=40, light_pollution=0.3, is_dark=True)
        assert with_default == explicit_dark

    def test_missing_inputs_fall_back_to_neutral_midpoint_when_dark(self):
        score = compute_site_score(aurora_probability_pct=None, cloud_cover_pct=None, light_pollution=None, is_dark=True)
        assert 0 < score < 100

    def test_score_in_valid_range(self):
        for probability in (0, 50, 100):
            for cloud in (0, 50, 100):
                for pollution in (0.0, 0.5, 1.0):
                    score = compute_site_score(probability, cloud, pollution, is_dark=True)
                    assert 0 <= score <= 100
