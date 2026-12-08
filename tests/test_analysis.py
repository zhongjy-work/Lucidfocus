from __future__ import annotations

import unittest
from pathlib import Path

import cv2
import numpy as np

from lucidfocus.core.analysis import analyze, safe_blur_limit
from lucidfocus.core.models import LoadedImage


def _detail_image(width: int = 1400, height: int = 900, seed: int = 7) -> np.ndarray:
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    base = np.stack([
        0.32 + 0.28 * xx / width,
        0.34 + 0.22 * yy / height,
        0.30 + 0.18 * (1 - xx / width),
    ], axis=2)
    # Architectural lines, checker blocks and readable-looking forms.
    for i in range(12):
        x = int((i + 0.5) * width / 12)
        cv2.line(base, (x, 0), (x - 120, height), (0.86, 0.86, 0.82), 2, cv2.LINE_AA)
    for i in range(8):
        y = int((i + 0.5) * height / 8)
        cv2.line(base, (0, y), (width, y - 40), (0.10, 0.10, 0.11), 2, cv2.LINE_AA)
    for i in range(26):
        x = int(rng.integers(40, width - 120))
        y = int(rng.integers(40, height - 90))
        w = int(rng.integers(14, 70))
        h = int(rng.integers(10, 55))
        color = tuple(float(v) for v in rng.uniform(0.04, 0.95, 3))
        cv2.rectangle(base, (x, y), (x + w, y + h), color, -1)
    cv2.putText(base, "LucidFocus 1234", (80, height - 110),
                cv2.FONT_HERSHEY_SIMPLEX, 2.0, (0.95, 0.95, 0.9), 4, cv2.LINE_AA)
    base += rng.normal(0, 0.006, base.shape).astype(np.float32)
    return np.clip(base, 0, 1).astype(np.float32)


def _image(rgb: np.ndarray) -> LoadedImage:
    h, w = rgb.shape[:2]
    return LoadedImage(path=Path("synthetic.png"), rgb=rgb, width=w, height=h,
                       format_name="PNG", is_raw=False, file_size=0)


class AnalysisTests(unittest.TestCase):
    def setUp(self) -> None:
        self.rgb = _detail_image()

    def test_sharp_image_scores_high(self) -> None:
        result = analyze(_image(self.rgb))
        self.assertIn(result.verdict, {"sharp", "recoverable"})
        self.assertGreater(result.focus_score, 75)
        self.assertGreater(result.edge_count, 10)
        self.assertTrue(result.recoverable)

    def test_blur_is_ordered_and_measured(self) -> None:
        sharp = analyze(_image(self.rgb))
        blurred_rgb = cv2.GaussianBlur(self.rgb, (0, 0), 2.4)
        blurred = analyze(_image(blurred_rgb))
        self.assertLess(blurred.focus_score, sharp.focus_score)
        self.assertGreater(blurred.blur_sigma_px, 1.4)
        self.assertIn(blurred.verdict, {"recoverable", "borderline"})
        self.assertTrue(blurred.recoverable)

    def test_extreme_blur_is_rejected(self) -> None:
        very_blurred = cv2.GaussianBlur(self.rgb, (0, 0), 12)
        result = analyze(_image(very_blurred))
        self.assertEqual(result.verdict, "unrecoverable")
        self.assertFalse(result.recoverable)
        self.assertIn("too_blurred", result.reasons)

    def test_flat_image_is_not_assessable(self) -> None:
        yy, xx = np.mgrid[0:900, 0:1400].astype(np.float32)
        flat = np.dstack([xx / 1400 * 0.2 + 0.4,
                          yy / 900 * 0.2 + 0.4,
                          np.full_like(xx, 0.55)]).astype(np.float32)
        result = analyze(_image(flat))
        self.assertFalse(result.recoverable)
        self.assertEqual(result.verdict, "low_detail")

    def test_safe_limit_scales_with_resolution(self) -> None:
        self.assertLess(safe_blur_limit(512), safe_blur_limit(2400))
        self.assertLessEqual(safe_blur_limit(6000), 12.0)


if __name__ == "__main__":
    unittest.main()
