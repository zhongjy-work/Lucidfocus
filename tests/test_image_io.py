from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from lucidfocus.core.analysis import analyze
from lucidfocus.core.image_io import export_image, load_image
from lucidfocus.core.models import ExportSettings, LoadedImage, RestoreSettings
from lucidfocus.core.restore import restore_image


class ImageIOTests(unittest.TestCase):
    def test_roundtrip_jpeg_with_exif(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "source.jpg"
            rgb = (np.random.default_rng(1).random((240, 360, 3)) * 255).astype(np.uint8)
            im = Image.fromarray(rgb, "RGB")
            exif = Image.Exif()
            exif[0x0112] = 1
            exif[0x013B] = "Test Artist"
            exif[0x0132] = "2026:01:02 03:04:05"
            im.save(src, quality=92, exif=exif)
            loaded = load_image(src)
            self.assertEqual((loaded.width, loaded.height), (360, 240))
            self.assertFalse(loaded.is_raw)
            self.assertIsNotNone(loaded.exif_bytes)
            analysis = analyze(loaded)
            self.assertIsNotNone(analysis.verdict)
            restored = restore_image(loaded, analysis, RestoreSettings(scale=1.0, ai_enabled=False),
                                     preview=True)
            out = Path(td) / "out.png"
            export_image(restored, loaded, ExportSettings(format="PNG", quality=95), out)
            with Image.open(out) as result:
                self.assertEqual(result.size, (360, 240))
                self.assertEqual(result.getexif().get(0x013B), "Test Artist")

    def test_alpha_is_preserved_in_png(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "alpha.png"
            h, w = 160, 220
            rgba = np.zeros((h, w, 4), np.uint8)
            rgba[..., :3] = np.dstack([
                np.tile(np.linspace(0, 255, w, dtype=np.uint8), (h, 1)),
                np.tile(np.linspace(0, 255, h, dtype=np.uint8)[:, None], (1, w)),
                np.full((h, w), 128, np.uint8),
            ])
            rgba[..., 3] = np.tile(np.linspace(0, 255, w, dtype=np.uint8), (h, 1))
            Image.fromarray(rgba, "RGBA").save(src)
            loaded = load_image(src)
            self.assertIsNotNone(loaded.alpha)
            analysis = analyze(loaded)
            restored = restore_image(loaded, analysis, RestoreSettings(ai_enabled=False), preview=True)
            out = Path(td) / "out.png"
            export_image(restored, loaded, ExportSettings(format="PNG"), out)
            with Image.open(out) as result:
                self.assertEqual(result.mode, "RGBA")
                alpha = np.asarray(result.getchannel("A"))
                self.assertGreater(int(alpha.max()), 250)

    def test_16bit_grayscale_is_supported(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "gray16.tif"
            arr = (np.linspace(0, 65535, 200 * 300, dtype=np.uint16)).reshape(200, 300)
            Image.fromarray(arr, "I;16").save(src)
            loaded = load_image(src)
            self.assertEqual(loaded.rgb.shape, (200, 300, 3))
            self.assertGreater(float(loaded.rgb.max()), 0.9)
            self.assertLess(float(loaded.rgb.min()), 0.1)

    def test_unsupported_extension_raises(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "not-image.xyz"
            p.write_text("nope")
            with self.assertRaises(Exception) as ctx:
                load_image(p)
            self.assertEqual(getattr(ctx.exception, "code", ""), "unsupported")


if __name__ == "__main__":
    unittest.main()
