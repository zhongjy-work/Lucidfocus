"""Shared numeric, colour and formatting helpers."""
from __future__ import annotations

import math
import os
import sys
from pathlib import Path

import cv2
import numpy as np

# Rec. 709 luma weights, applied to display-referred RGB.
LUMA = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
SRGB_PROFILE_NAME = "sRGB"


def srgb_to_linear(x: np.ndarray) -> np.ndarray:
    """Convert display sRGB values in [0, 1] to linear light."""
    x = np.asarray(x, dtype=np.float32)
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(x: np.ndarray) -> np.ndarray:
    """Convert linear light values to display sRGB in [0, 1]."""
    x = np.clip(np.asarray(x, dtype=np.float32), 0.0, 1.0)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def luminance(rgb: np.ndarray) -> np.ndarray:
    """Rec. 709 luma of an RGB array in [0, 1]."""
    return np.asarray(rgb, dtype=np.float32) @ LUMA


def resize_rgb(rgb: np.ndarray, width: int, height: int, *, linear: bool = False) -> np.ndarray:
    """High-quality Lanczos resize.

    Resizing in linear light avoids the darkening halos that can occur when
    Lanczos is applied to gamma-encoded values at high contrast edges.
    """
    src = np.asarray(rgb, dtype=np.float32)
    if src.shape[1] == width and src.shape[0] == height:
        return src.copy()
    if linear:
        src = srgb_to_linear(src)
    out = cv2.resize(src, (int(width), int(height)), interpolation=cv2.INTER_LANCZOS4)
    if linear:
        out = linear_to_srgb(out)
    return np.clip(out, 0.0, 1.0).astype(np.float32)


def resize_long_edge(rgb: np.ndarray, long_edge: int, *, linear: bool = False) -> np.ndarray:
    h, w = rgb.shape[:2]
    if max(h, w) <= long_edge:
        return np.asarray(rgb, dtype=np.float32)
    scale = long_edge / max(h, w)
    return resize_rgb(rgb, max(1, round(w * scale)), max(1, round(h * scale)), linear=linear)


def fit_within(rgb: np.ndarray, max_w: int, max_h: int) -> np.ndarray:
    h, w = rgb.shape[:2]
    scale = min(max_w / w, max_h / h, 1.0)
    if scale >= 1.0:
        return rgb
    return resize_rgb(rgb, max(1, round(w * scale)), max(1, round(h * scale)))


def gaussian_kernel_1d(sigma: float, radius_sigma: float = 3.2) -> np.ndarray:
    sigma = float(max(0.0, sigma))
    if sigma < 0.05:
        return np.ones(1, dtype=np.float32)
    radius = max(1, int(math.ceil(sigma * radius_sigma)))
    x = np.arange(-radius, radius + 1, dtype=np.float32)
    k = np.exp(-(x * x) / (2.0 * sigma * sigma))
    k /= float(k.sum())
    return k.astype(np.float32)


def gaussian_kernel_2d(sigma: float) -> np.ndarray:
    k = gaussian_kernel_1d(sigma)
    return np.outer(k, k).astype(np.float32)


def motion_kernel(length: float, angle_deg: float) -> np.ndarray:
    """Build a normalised, anti-aliased linear motion PSF."""
    length = float(max(1.0, length))
    radius = max(1, int(math.ceil(length / 2.0)) + 2)
    size = radius * 2 + 1
    # Supersample for a smooth line at arbitrary angles.
    ss = 5
    canvas = np.zeros((size * ss, size * ss), dtype=np.float32)
    cx = cy = (size * ss - 1) / 2.0
    theta = math.radians(angle_deg)
    dx, dy = math.cos(theta), math.sin(theta)
    p0 = (cx - dx * (length - 1) * ss / 2, cy - dy * (length - 1) * ss / 2)
    p1 = (cx + dx * (length - 1) * ss / 2, cy + dy * (length - 1) * ss / 2)
    cv2.line(canvas, (int(round(p0[0])), int(round(p0[1]))),
             (int(round(p1[0])), int(round(p1[1]))), 1.0,
             thickness=max(1, ss), lineType=cv2.LINE_AA)
    # Slight perpendicular softening resembles a real shutter path.
    canvas = cv2.GaussianBlur(canvas, (0, 0), 0.65 * ss)
    kernel = cv2.resize(canvas, (size, size), interpolation=cv2.INTER_AREA)
    total = float(kernel.sum())
    if total <= 1e-8:
        kernel = np.zeros((3, 3), np.float32)
        kernel[1, :] = 1 / 3.0
    else:
        kernel /= total
    return kernel.astype(np.float32)


def convolve(image: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    """Reflect-padded spatial convolution for float images."""
    kh, kw = kernel.shape
    if kh == 1 and kw == 1:
        return image.astype(np.float32, copy=True)
    pad_y, pad_x = kh // 2, kw // 2
    padded = cv2.copyMakeBorder(image, pad_y, pad_y, pad_x, pad_x, cv2.BORDER_REFLECT)
    out = cv2.filter2D(padded, cv2.CV_32F, kernel, borderType=cv2.BORDER_REPLICATE)
    return out[pad_y:pad_y + image.shape[0], pad_x:pad_x + image.shape[1]]


def human_bytes(size: int) -> str:
    if size < 1024:
        return f"{size} B"
    value = float(size)
    for unit in ("KB", "MB", "GB"):
        value /= 1024.0
        if value < 1024 or unit == "GB":
            return f"{value:.1f} {unit}"
    return f"{value:.1f} GB"


def clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def smoothstep(edge0: float, edge1: float, x: np.ndarray | float) -> np.ndarray | float:
    if edge0 == edge1:
        return np.zeros_like(x) if isinstance(x, np.ndarray) else 0.0
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def unique_path(path: Path) -> Path:
    """Return *path* if free, otherwise name (2).ext, name (3).ext …"""
    if not path.exists():
        return path
    stem, suffix, parent = path.stem, path.suffix, path.parent
    for i in range(2, 1000):
        candidate = parent / f"{stem} ({i}){suffix}"
        if not candidate.exists():
            return candidate
    return path


def app_root() -> Path:
    """Directory containing the package, also works from a frozen bundle."""
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS)  # type: ignore[attr-defined]
    # lucidfocus/core/utils.py -> project root
    return Path(__file__).resolve().parents[2]


def resource_path(*parts: str) -> Path:
    return app_root().joinpath(*parts)


def open_in_file_manager(path: Path) -> None:
    """Reveal a file using the host OS file manager (best effort)."""
    import subprocess

    try:
        if sys.platform == "darwin":
            subprocess.Popen(["open", "-R", str(path)])
        elif os.name == "nt":
            subprocess.Popen(["explorer", "/select,", str(path)])
        else:
            subprocess.Popen(["xdg-open", str(path.parent)])
    except Exception:
        pass


def format_exposure(exposure: str | None) -> str:
    if not exposure:
        return ""
    try:
        value = float(exposure)
    except (TypeError, ValueError):
        return str(exposure)
    if value <= 0:
        return str(exposure)
    if value >= 1:
        return f"{value:g} s"
    denom = 1.0 / value
    if abs(denom - round(denom)) < 0.08:
        return f"1/{int(round(denom))} s"
    return f"{value:.2f} s"
