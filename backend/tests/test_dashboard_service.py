from app.modules.dashboard.service import build_free_snapshot_dict


def _full_snapshot_dict(**aurora_overrides) -> dict:
    aurora = {
        "score": 47,
        "base_score": 40,
        "ai_adjustment": 7,
        "ai_available": True,
        "ai_rationale": "Southward Bz strengthening.",
        "confidence": 80,
        "key_factors": [],
        **aurora_overrides,
    }
    return {
        "space_weather": {"kp_forecast": [{"kp": 4}], "flares": [{"flare_class": "M1.2"}]},
        "astronomy": {"optimal_viewing_window": {"start": "2026-09-18T21:30:00+00:00", "end": "2026-09-19T01:00:00+00:00"}},
        "aurora": aurora,
    }


class TestBuildFreeSnapshotDict:
    def test_trims_forecast_and_window_regardless_of_ai_window(self):
        full = _full_snapshot_dict()
        free = build_free_snapshot_dict(full, ai_window_active=True)
        assert free["space_weather"]["kp_forecast"] == []
        assert free["space_weather"]["flares"] == []
        assert free["astronomy"]["optimal_viewing_window"] == {"start": None, "end": None}

    def test_keeps_ai_adjustment_when_window_active(self):
        full = _full_snapshot_dict()
        free = build_free_snapshot_dict(full, ai_window_active=True)
        assert free["aurora"] == full["aurora"]

    def test_knocks_ai_adjustment_back_to_base_when_window_inactive(self):
        full = _full_snapshot_dict()
        free = build_free_snapshot_dict(full, ai_window_active=False)
        assert free["aurora"]["score"] == full["aurora"]["base_score"]
        assert free["aurora"]["ai_adjustment"] == 0
        assert free["aurora"]["ai_available"] is False
        assert free["aurora"]["ai_rationale"] is None
        # base_score/confidence/key_factors pass through untouched
        assert free["aurora"]["base_score"] == full["aurora"]["base_score"]
        assert free["aurora"]["confidence"] == full["aurora"]["confidence"]

    def test_does_not_mutate_input(self):
        full = _full_snapshot_dict()
        build_free_snapshot_dict(full, ai_window_active=False)
        assert full["aurora"]["ai_adjustment"] == 7
        assert full["space_weather"]["kp_forecast"] == [{"kp": 4}]

    def test_tonight_keeps_the_outlook_but_not_the_numbers_behind_it(self):
        full = {**_full_snapshot_dict(), "tonight": {"outlook": "go_out", "kp_max": 5.0, "cloud_cover_pct": 10}}
        free = build_free_snapshot_dict(full, ai_window_active=True)
        assert free["tonight"] == {"outlook": "go_out", "kp_max": None, "cloud_cover_pct": None}
        assert full["tonight"]["kp_max"] == 5.0
