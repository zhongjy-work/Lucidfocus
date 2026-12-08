from __future__ import annotations

import unittest
from pathlib import Path

import cv2
import numpy as np

from lucidfocus.core.analysis import analyze
from lucidfocus.core.models import LoadedImage, RestoreSettings
from lucidfocus.core.restore import (constrained_scale, output_dimensions,
                                     output_scale_bounds, restore_image)


def _textured(width: int = 1200, height: int = 800) -> np.ndarray:
    rng = np.random.default_rng(3)
    img = np.zeros((height, width, 3), np.float32) + 0.35
    for i in range(0, width, 40):
        cv2.line(img, (i, 0), (i, height), (0.85, 0.85, 0.8), 2, cv2.LINE_AA)
    for i in range(0, height, 40):
        cv2.line(img, (0, i), (width, i), (0.12, 0.12, 0.14), 2, cv2.LINE_AA)
    for i in range(20):
        x, y = int(rng.integers(20, width - 80)), int(rng.integers(20, height - 80))
        cv2.circle(img, (x, y), int(rng.integers(5, 24)),
                   tuple(float(v) for v in rng.uniform(0.1, 0.9, 3)), -1, cv2.LINE_AA)
    return np.clip(img, 0, 1)


def _image(rgb: np.ndarray, w: int | None = None, h: int | None = None) -> LoadedImage:
    hh, ww = rgb.shape[:2]
    return LoadedImage(path=Path("synthetic.png"), rgb=rgb, width=w or ww,
                       height=h or hh, format_name="PNG", is_raw=False, file_size=0)


def _edge_energy(rgb: np.ndarray) -> float:
    y = cv2.cvtColor(rgb.astype(np.float32), cv2.COLOR_RGB2GRAY)
    gx = cv2.Scharr(y, cv2.CV_32F, 1, 0)
    gy = cv2.Scharr(y, cv2.CV_32F, 0, 1)
    return float(np.mean(gx * gx + gy * gy))


class RestoreTests(unittest.TestCase):
    def test_output_size_floor(self) -> None:
        image = _image(np.zeros((900, 2400, 3), np.float32))
        lo, hi = output_scale_bounds(image)
        self.assertAlmostEqual(lo, 0.8, places=6)
        self.assertEqual(hi, 1.0)
        self.assertEqual(output_dimensions(image, 0.1), (1920, 720))
        self.assertEqual(output_dimensions(image, 1.0), (2400, 900))
        self.assertEqual(constrained_scale(image, 0.1), 0.8)

    def test_small_image_never_downscaled(self) -> None:
        image = _image(np.zeros((400, 700, 3), np.float32))
        lo, _ = output_scale_bounds(image)
        self.assertAlmostEqual(lo, 1.0)
        self.assertEqual(output_dimensions(image, 0.5), (700, 400))

    def test_restoration_improves_acuity(self) -> None:
        sharp = _textured()
        blurred = cv2.GaussianBlur(sharp, (0, 0), 1.8)
        image = _image(blurred)
        analysis = analyze(image)
        self.assertTrue(analysis.recoverable)
        result = restore_image(image, analysis, RestoreSettings(
            mode="auto", strength=0.8, detail=0.2, denoise=0.05,
            ai_enabled=False), preview=True)
        before = _edge_energy(blurred)
        after = _edge_energy(result.rgb)
        self.assertGreater(after / before, 1.15)
        self.assertEqual(result.width, blurred.shape[1])

    def test_preview_scales_to_output(self) -> None:
        image = _image(np.zeros((900, 2400, 3), np.float32))
        analysis = analyze(_image(cv2.GaussianBlur(_textured(2400, 900), (0, 0), 1.5)))
        result = restore_image(image, analysis, RestoreSettings(scale=0.8, ai_enabled=False),
                               preview=True)
        self.assertLessEqual(max(result.width, result.height), 2200)
        self.assertAlmostEqual(result.width / result.height, 2400 / 900, places=2)


if __name__ == "__main__":
    unittest.main()
