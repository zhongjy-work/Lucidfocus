"""Headless smoke test used by CI and packaged-app verification."""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

from .core.analysis import analyze
from .core.image_io import export_image, load_image
from .core.models import ExportSettings, RestoreSettings
from .core.restore import output_dimensions, restore_image


def _emit(text: str) -> None:
    """Write to stdout when a console exists (windowed Windows apps have none)."""
    stream = sys.stdout
    if stream is None:
        return
    try:
        stream.write(text + "\n")
        stream.flush()
    except Exception:
        pass


def run(path: str, out_path: str | None = None) -> int:
    source = load_image(path)
    result = analyze(source)
    payload: dict
    code: int
    if not result.recoverable:
        payload = {
            "ok": False, "reason": "unrecoverable", "verdict": result.verdict,
            "blur_px": round(result.blur_sigma_px, 3),
            "limit_px": round(result.blur_limit_px, 3),
            "edges": result.edge_count,
        }
        code = 2
    else:
        settings = RestoreSettings(strength=result.recommended_strength, scale=0.9,
                                   ai_enabled=True, ai_strength=0.40)
        restored = restore_image(source, result, settings, preview=False)
        w, h = output_dimensions(source, 0.9)
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td) / "selftest.jpg"
            export_image(restored, source, ExportSettings(format="JPEG", quality=90), dest)
            size = dest.stat().st_size
        payload = {
            "ok": restored.width == w and restored.height == h and size > 1024,
            "input": [source.width, source.height],
            "raw": source.is_raw,
            "format": source.format_name,
            "verdict": result.verdict,
            "blur_px": round(result.blur_sigma_px, 3),
            "output": [restored.width, restored.height],
            "bytes": size,
            "seconds": round(restored.elapsed_seconds, 2),
            "ai": restored.ai_applied,
            "ai_faces": restored.ai_face_count,
            "ai_seconds": round(restored.ai_seconds, 2),
        }
        code = 0 if payload["ok"] else 3
    text = json.dumps(payload, ensure_ascii=False)
    if out_path:
        Path(out_path).write_text(text + "\n", encoding="utf-8")
    _emit(text)
    return code


if __name__ == "__main__":
    raise SystemExit(run(sys.argv[1]))
