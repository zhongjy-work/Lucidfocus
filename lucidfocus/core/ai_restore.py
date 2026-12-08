"""Offline AI detail reconstruction for LucidFocus.

The shipped AI model is Real-ESRGAN ``realesr-general-x4v3`` (BSD-3-Clause),
a compact 4x restoration network.  It is used as a detail generator at a
reduced working scale, then blended back under the original image with a
clamped detail residual.  YuNet (Apache-2.0) supplies face boxes so portraits
get a stronger, local blend without replacing the face.

Everything runs on ONNX Runtime.  On Apple Silicon CoreML is preferred; other
platforms fall back to the CPU provider automatically.
"""
from __future__ import annotations

import math
import os
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import cv2
import numpy as np

from .utils import clamp, luminance, resource_path

Progress = Callable[[str, float], None]
CancelCheck = Callable[[], None]

SR_MODEL_NAME = "realesrgan_x4v3.onnx"
FACE_MODEL_NAME = "yunet_face.onnx"
TILE = 256
OVERLAP = 16
MAX_FACE_BOOST = 0.25
MAX_TEXT_BOOST = 0.10
MAX_AI_BLEND = 0.92
MAX_DELTA = 0.18
AI_STRUCTURE_MIX = 0.12

_SESSIONS: dict[str, object] = {}
_LOCK = threading.Lock()


class AIUnavailable(RuntimeError):
    """Raised when the offline model bundle cannot be loaded."""


@dataclass(slots=True)
class AIReport:
    applied: bool = False
    strength: float = 0.0
    scale: float = 0.0
    face_count: int = 0
    seconds: float = 0.0
    model: str = ""


def model_path(name: str) -> Path:
    return resource_path("assets", "models", name)


def models_available() -> bool:
    try:
        return (model_path(SR_MODEL_NAME).is_file()
                and model_path(SR_MODEL_NAME).stat().st_size > 1_000_000
                and model_path(FACE_MODEL_NAME).is_file()
                and model_path(FACE_MODEL_NAME).stat().st_size > 50_000)
    except OSError:
        return False


def _session(path: Path):
    key = str(path)
    with _LOCK:
        cached = _SESSIONS.get(key)
        if cached is not None:
            return cached
        if not path.is_file():
            raise AIUnavailable(f"missing model: {path.name}")
        try:
            import onnxruntime as ort
        except Exception as exc:  # pragma: no cover - packaging failure
            raise AIUnavailable("ONNX Runtime is unavailable") from exc
        try:
            ort.set_default_logger_severity(3)
        except Exception:
            pass
        options = ort.SessionOptions()
        options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        options.intra_op_num_threads = max(1, min(6, (os.cpu_count() or 4)))
        options.inter_op_num_threads = 1
        providers: list[str] = []
        available = set(ort.get_available_providers())
        if "CoreMLExecutionProvider" in available:
            providers.append("CoreMLExecutionProvider")
        providers.append("CPUExecutionProvider")
        try:
            session = ort.InferenceSession(str(path), sess_options=options,
                                           providers=providers)
        except Exception:
            session = ort.InferenceSession(
                str(path), sess_options=options, providers=["CPUExecutionProvider"])
        _SESSIONS[key] = session
        return session


def _run_tile(session, tile: np.ndarray) -> np.ndarray:
    """Run one 4x SR tile.  Input/output are RGB float32 [0,1]."""
    inp = np.ascontiguousarray(tile.transpose(2, 0, 1)[None].astype(np.float32))
    input_name = session.get_inputs()[0].name
    output_name = session.get_outputs()[0].name
    out = session.run([output_name], {input_name: inp})[0]
    arr = out[0].transpose(1, 2, 0)
    return np.clip(arr, 0.0, 1.0).astype(np.float32)


def _ramp(length: int, feather: int, start_edge: bool, end_edge: bool) -> np.ndarray:
    w = np.ones(length, dtype=np.float32)
    f = max(1, min(feather, length // 2))
    if start_edge:
        w[:f] = np.linspace(0.0, 1.0, f, endpoint=False, dtype=np.float32)
    if end_edge:
        w[-f:] = np.linspace(1.0, 0.0, f, endpoint=False, dtype=np.float32)
    return w


def _sr_with_tiles(base: np.ndarray, scale: float, session,
                   progress: Progress | None,
                   should_cancel: CancelCheck | None) -> np.ndarray:
    h, w = base.shape[:2]
    lw = max(16, int(round(w * scale)))
    lh = max(16, int(round(h * scale)))
    low = cv2.resize(base, (lw, lh), interpolation=cv2.INTER_AREA)
    acc = np.zeros((h, w, 3), dtype=np.float32)
    weights = np.zeros((h, w, 1), dtype=np.float32)
    step = TILE - OVERLAP
    cols = list(range(0, lw, step))
    rows = list(range(0, lh, step))
    total = max(1, len(cols) * len(rows))
    done = 0
    feather = max(6, int(round(OVERLAP / max(scale, 1e-6))))
    for y0 in rows:
        for x0 in cols:
            if should_cancel is not None:
                should_cancel()
            valid_w = min(TILE, lw - x0)
            valid_h = min(TILE, lh - y0)
            tile = low[y0:y0 + valid_h, x0:x0 + valid_w]
            padded = cv2.copyMakeBorder(tile, 0, TILE - valid_h, 0, TILE - valid_w,
                                        cv2.BORDER_REFLECT)
            sr = _run_tile(session, padded)
            sr = sr[:valid_h * 4, :valid_w * 4]
            ox0 = int(clamp(round(x0 / scale), 0, w - 1))
            oy0 = int(clamp(round(y0 / scale), 0, h - 1))
            ox1 = int(clamp(round((x0 + valid_w) / scale), ox0 + 1, w))
            oy1 = int(clamp(round((y0 + valid_h) / scale), oy0 + 1, h))
            ow, oh = ox1 - ox0, oy1 - oy0
            crop = cv2.resize(sr, (ow, oh), interpolation=cv2.INTER_LANCZOS4)
            wx = _ramp(ow, feather, ox0 > 0, ox1 < w)
            wy = _ramp(oh, feather, oy0 > 0, oy1 < h)
            weight = np.outer(wy, wx)[..., None]
            acc[oy0:oy1, ox0:ox1] += crop * weight
            weights[oy0:oy1, ox0:ox1] += weight
            done += 1
            if progress is not None:
                progress("restore.ai_tiling", done / total)
    return np.clip(acc / np.maximum(weights, 1e-6), 0.0, 1.0).astype(np.float32)


def detect_faces(rgb: np.ndarray) -> list[tuple[int, int, int, int]]:
    """Return face boxes at source resolution using the bundled YuNet model."""
    h, w = rgb.shape[:2]
    max_side = 1600
    factor = min(1.0, max_side / max(h, w))
    small = rgb if factor >= 1.0 else cv2.resize(
        rgb, (max(1, round(w * factor)), max(1, round(h * factor))),
        interpolation=cv2.INTER_AREA)
    bgr = cv2.cvtColor(
        np.clip(small * 255.0 + 0.5, 0, 255).astype(np.uint8), cv2.COLOR_RGB2BGR)
    sh, sw = bgr.shape[:2]
    try:
        detector = cv2.FaceDetectorYN.create(
            str(model_path(FACE_MODEL_NAME)), "", (sw, sh), 0.60, 0.30, 5000)
        detector.setInputSize((sw, sh))
        _, faces = detector.detect(bgr)
    except Exception:
        return []
    if faces is None:
        return []
    result: list[tuple[int, int, int, int]] = []
    for row in faces:
        x, y, fw, fh = (float(row[0]), float(row[1]), float(row[2]), float(row[3]))
        x /= factor
        y /= factor
        fw /= factor
        fh /= factor
        x0 = max(0, int(math.floor(x)))
        y0 = max(0, int(math.floor(y)))
        x1 = min(w, int(math.ceil(x + fw)))
        y1 = min(h, int(math.ceil(y + fh)))
        if x1 - x0 >= 24 and y1 - y0 >= 24:
            result.append((x0, y0, x1 - x0, y1 - y0))
    result.sort(key=lambda b: b[2] * b[3], reverse=True)
    return result[:8]


def _face_mask(shape: tuple[int, int], boxes: list[tuple[int, int, int, int]]) -> np.ndarray:
    h, w = shape
    mask = np.zeros((h, w), dtype=np.float32)
    for x, y, fw, fh in boxes:
        cx = int(x + fw / 2)
        cy = int(y + fh * 0.52)
        ax = int(fw * 0.62)
        ay = int(fh * 0.72)
        cv2.ellipse(mask, (cx, cy), (max(2, ax), max(2, ay)), 0, 0, 360, 1.0, -1)
    sigma = max(2.0, min(h, w) * 0.008)
    mask = cv2.GaussianBlur(mask, (0, 0), sigma)
    return np.clip(mask, 0.0, 1.0)


def _text_mask(base: np.ndarray) -> np.ndarray:
    """Soft mask over high-density edge regions (text, foliage, fine texture)."""
    h, w = base.shape[:2]
    gray = luminance(base).astype(np.float32)
    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    mag = cv2.magnitude(gx, gy)
    density = cv2.GaussianBlur(mag, (0, 0), max(1.0, min(h, w) * 0.003))
    lo, hi = np.quantile(density, [0.70, 0.97])
    if hi <= lo + 1e-6:
        return np.zeros((h, w), dtype=np.float32)
    mask = np.clip((density - lo) / (hi - lo), 0.0, 1.0)
    mask = cv2.GaussianBlur(mask, (0, 0), max(1.0, min(h, w) * 0.002))
    return mask.astype(np.float32)


def _ai_scale(pixels: int, preview: bool) -> float:
    target = 850_000 if preview else 3_000_000
    return float(clamp(math.sqrt(target / max(pixels, 1)), 0.32, 1.0))


def enhance(base: np.ndarray, strength: float, *, preview: bool,
            progress: Progress | None = None,
            should_cancel: CancelCheck | None = None) -> tuple[np.ndarray, AIReport]:
    """Blend a restored AI detail layer into *base* (float32 sRGB, 0..1)."""
    started = time.perf_counter()
    reports = AIReport(strength=float(clamp(strength, 0.0, 1.0)),
                       model=SR_MODEL_NAME)
    if not models_available():
        raise AIUnavailable("AI model bundle is incomplete")
    if reports.strength <= 0.01:
        reports.applied = False
        return base, reports
    if progress is not None:
        progress("restore.ai_preparing", 0.0)
    session = _session(model_path(SR_MODEL_NAME))
    if should_cancel is not None:
        should_cancel()
    scale = _ai_scale(base.shape[0] * base.shape[1], preview)
    reports.scale = scale
    if progress is not None:
        progress("restore.ai_searching_faces", 0.02)
    faces = detect_faces(base)
    reports.face_count = len(faces)
    if should_cancel is not None:
        should_cancel()

    ai = _sr_with_tiles(base, scale, session, progress, should_cancel)
    if should_cancel is not None:
        should_cancel()
    if progress is not None:
        progress("restore.ai_blending", 0.96)

    # Transfer mostly the reconstructed high frequencies.  This keeps the
    # original geometry, exposure and colour intact while taking the AI's
    # recovered edges/texture; a small structural mix restores soft contours.
    fine = ai - cv2.GaussianBlur(ai, (0, 0), 1.6)
    low = cv2.GaussianBlur(ai, (0, 0), 1.6)
    mid = low - cv2.GaussianBlur(ai, (0, 0), 4.0)
    delta = (fine + 0.35 * mid + AI_STRUCTURE_MIX * (ai - base))
    delta = np.clip(delta, -MAX_DELTA, MAX_DELTA)
    face_mask = _face_mask(base.shape[:2], faces)
    text_mask = _text_mask(base)
    mask = reports.strength * (1.0 + MAX_FACE_BOOST * face_mask
                               + MAX_TEXT_BOOST * text_mask)
    mask = np.clip(mask, 0.0, MAX_AI_BLEND)[..., None]
    out = np.clip(base + delta * mask, 0.0, 1.0).astype(np.float32)
    reports.applied = True
    reports.seconds = time.perf_counter() - started
    if progress is not None:
        progress("restore.ai_done", 1.0)
    return out, reports
