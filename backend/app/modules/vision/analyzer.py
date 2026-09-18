"""Server-side port of ArcticDashboard's `src/services/visionService.js`
pixel-level spectral classification, vectorized with numpy.

Deliberately does NOT implement any "AI model" inference path: the old
project's TF.js model-blend (`runModelInference`) was dead code — the model
was never actually loaded (`this.model` was always `null`) — so the spectral
heuristic alone is the whole implementation here, matching what actually ran
in production.
"""

import io

import numpy as np
from PIL import Image

COLOR_DETECTION_THRESHOLD = 0.05
BASE_CONFIDENCE = 0.7
MULTI_COLOR_BONUS = 0.15
STRONG_SCORE_BONUS = 0.1
STRONG_SCORE_THRESHOLD = 0.3
MAX_CONFIDENCE = 0.98


def analyze_frame(image_bytes: bytes) -> dict:
    """Classify aurora-like spectral signatures in a single webcam frame.

    Returns `{"score": float in [0, 1], "detected_colors": list[str],
    "confidence": float in [0, 0.98]}`.
    """
    image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    arr = np.asarray(image, dtype=np.int32)
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    total_pixels = arr.shape[0] * arr.shape[1]
    if total_pixels == 0:
        return {"score": 0.0, "detected_colors": [], "confidence": BASE_CONFIDENCE}

    # Green aurora — oxygen 557.7nm signature
    green_mask = (g > 80) & (g > 1.3 * r) & (g > 1.2 * b) & ((r + g + b) < 600)

    # Purple/pink aurora — nitrogen ionization
    purple_mask = (r > 70) & (b > 80) & (r > 1.1 * g) & (b > 1.1 * g)

    # Deep blue — high-altitude nitrogen
    blue_mask = (b > 100) & (b > 1.4 * g) & (b > 1.4 * r)

    green_score = float(np.count_nonzero(green_mask)) / total_pixels
    purple_score = float(np.count_nonzero(purple_mask)) / total_pixels
    blue_score = float(np.count_nonzero(blue_mask)) / total_pixels

    detected_colors: list[str] = []
    if green_score > COLOR_DETECTION_THRESHOLD:
        detected_colors.append("Green")
    if purple_score > COLOR_DETECTION_THRESHOLD:
        detected_colors.append("Purple")
    if blue_score > COLOR_DETECTION_THRESHOLD:
        detected_colors.append("Blue")

    score = min(1.0, green_score + purple_score + blue_score)

    confidence = BASE_CONFIDENCE
    if len(detected_colors) > 1:
        confidence += MULTI_COLOR_BONUS
    if score > STRONG_SCORE_THRESHOLD:
        confidence += STRONG_SCORE_BONUS
    confidence = min(MAX_CONFIDENCE, confidence)

    return {"score": score, "detected_colors": detected_colors, "confidence": confidence}
