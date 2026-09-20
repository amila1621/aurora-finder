import io
from datetime import UTC, datetime

import numpy as np
import pytest
from PIL import Image

from app.modules.vision.analyzer import analyze_frame
from app.modules.vision.service import get_webcam_observations


def _image_bytes(rgb: tuple[int, int, int], size: tuple[int, int] = (16, 16)) -> bytes:
    image = Image.new("RGB", size, rgb)
    buf = io.BytesIO()
    image.save(buf, format="JPEG")
    return buf.getvalue()


class TestAnalyzeFrame:
    def test_all_green_image_scores_high(self):
        result = analyze_frame(_image_bytes((0, 255, 0)))
        assert result["score"] > 0.5
        assert "Green" in result["detected_colors"]

    def test_all_black_image_scores_near_zero(self):
        result = analyze_frame(_image_bytes((0, 0, 0)))
        assert result["score"] == pytest.approx(0.0, abs=1e-6)
        assert result["detected_colors"] == []

    def test_all_white_image_scores_near_zero(self):
        # Bright white blows the (r+g+b) < 600 green guard and the ratio
        # guards for purple/blue — should not be misclassified as aurora.
        result = analyze_frame(_image_bytes((255, 255, 255)))
        assert result["score"] == pytest.approx(0.0, abs=1e-6)
        assert result["detected_colors"] == []

    def test_deep_blue_image_detected(self):
        result = analyze_frame(_image_bytes((10, 20, 180)))
        assert "Blue" in result["detected_colors"]
        assert result["score"] > 0

    def test_score_capped_at_one(self):
        result = analyze_frame(_image_bytes((0, 255, 0)))
        assert result["score"] <= 1.0

    def test_confidence_within_bounds(self):
        result = analyze_frame(_image_bytes((0, 255, 0)))
        assert 0.0 <= result["confidence"] <= 0.98

    def test_confidence_bonus_for_multiple_colors(self):
        # Build a half-green, half-blue image to trigger the multi-color bonus.
        arr = np.zeros((16, 16, 3), dtype=np.uint8)
        arr[:8, :, :] = (0, 255, 0)  # green half
        arr[8:, :, :] = (10, 20, 180)  # deep-blue half
        image = Image.fromarray(arr, mode="RGB")
        buf = io.BytesIO()
        image.save(buf, format="JPEG")

        result = analyze_frame(buf.getvalue())
        assert len(result["detected_colors"]) > 1
        assert result["confidence"] > 0.7


@pytest.mark.asyncio
class TestGetWebcamObservations:
    async def test_skips_iframe_webcams(self):
        webcams = [{"id": "embed-cam", "url": "https://example.com/embed", "type": "iframe"}]
        observations = await get_webcam_observations(webcams)
        assert observations == []

    async def test_unreachable_webcam_returns_null_observation(self, monkeypatch):
        async def fake_fetch(_url):
            return None

        monkeypatch.setattr("app.modules.vision.service.fetch_webcam_frame", fake_fetch)

        webcams = [{"id": "dead-cam", "url": "https://example.com/dead.jpg", "type": "image"}]
        observations = await get_webcam_observations(webcams)

        assert len(observations) == 1
        obs = observations[0]
        assert obs.id == "dead-cam"
        assert obs.aurora_probability is None
        assert obs.detected_colors == []
        assert obs.confidence is None

    async def test_reachable_webcam_returns_analysis(self, monkeypatch):
        async def fake_fetch(_url):
            return _image_bytes((0, 255, 0))

        monkeypatch.setattr("app.modules.vision.service.fetch_webcam_frame", fake_fetch)

        webcams = [{"id": "live-cam", "url": "https://example.com/live.jpg", "type": "image"}]
        observations = await get_webcam_observations(webcams)

        assert len(observations) == 1
        obs = observations[0]
        assert obs.id == "live-cam"
        assert obs.aurora_probability is not None
        assert "Green" in obs.detected_colors
        assert obs.confidence is not None

    async def test_concurrent_webcams_all_present_in_order(self, monkeypatch):
        async def fake_fetch(url):
            return _image_bytes((0, 255, 0)) if url.endswith("/a.jpg") else None

        monkeypatch.setattr("app.modules.vision.service.fetch_webcam_frame", fake_fetch)

        webcams = [
            {"id": "cam-a", "url": "https://example.com/a.jpg", "type": "image"},
            {"id": "cam-b", "url": "https://example.com/b.jpg", "type": "image"},
            {"id": "cam-embed", "url": "https://example.com/embed", "type": "iframe"},
        ]
        observations = await get_webcam_observations(webcams)

        assert [o.id for o in observations] == ["cam-a", "cam-b"]
        assert observations[0].aurora_probability is not None
        assert observations[1].aurora_probability is None

    async def test_bright_sky_skips_analysis_without_fetching(self, monkeypatch):
        async def fake_fetch(_url):
            raise AssertionError("must not fetch while the sun is up")

        monkeypatch.setattr("app.modules.vision.service.fetch_webcam_frame", fake_fetch)

        webcams = [{"id": "day-cam", "url": "https://example.com/a.jpg", "type": "image", "lat": 67.4, "lon": 26.6}]
        midsummer_noon = datetime(2026, 6, 21, 10, 0, tzinfo=UTC)
        observations = await get_webcam_observations(webcams, now=midsummer_noon)

        assert len(observations) == 1
        assert observations[0].id == "day-cam"
        assert observations[0].aurora_probability is None

    async def test_dark_sky_is_analyzed(self, monkeypatch):
        async def fake_fetch(_url):
            return _image_bytes((0, 255, 0))

        monkeypatch.setattr("app.modules.vision.service.fetch_webcam_frame", fake_fetch)

        webcams = [{"id": "night-cam", "url": "https://example.com/a.jpg", "type": "image", "lat": 67.4, "lon": 26.6}]
        midwinter_midnight = datetime(2026, 12, 21, 22, 0, tzinfo=UTC)
        observations = await get_webcam_observations(webcams, now=midwinter_midnight)

        assert observations[0].aurora_probability is not None
