from __future__ import annotations

import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from lucidfocus.core.ai_restore import (AIUnavailable, detect_faces, enhance,
                                        models_available)


class AITests(unittest.TestCase):
    def setUp(self) -> None:
        if not models_available():
            self.skipTest("AI model bundle not present")

    def _face(self) -> np.ndarray:
        path = Path(__file__).parent / "data" / "face.jpg"
        return np.asarray(Image.open(path).convert("RGB"), dtype=np.float32) / 255.0

    def test_face_detection(self) -> None:
        faces = detect_faces(self._face())
        self.assertGreaterEqual(len(faces), 1)
        x, y, w, h = faces[0]
        self.assertGreater(w, 40)
        self.assertGreater(h, 40)

    def test_ai_enhancement_preserves_shape(self) -> None:
        rgb = self._face()
        out, report = enhance(rgb, 0.35, preview=True)
        self.assertEqual(out.shape, rgb.shape)
        self.assertTrue(report.applied)
        self.assertGreater(report.face_count, 0)
        self.assertGreater(float(np.mean(np.abs(out - rgb))), 0.0001)
        self.assertLess(float(np.max(np.abs(out - rgb))), 0.30)

    def test_zero_strength_is_a_noop(self) -> None:
        rgb = self._face()
        out, report = enhance(rgb, 0.0, preview=True)
        self.assertFalse(report.applied)
        np.testing.assert_array_equal(out, rgb)


if __name__ == "__main__":
    unittest.main()
