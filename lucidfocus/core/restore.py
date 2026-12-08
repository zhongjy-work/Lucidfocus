"""Detail-preserving optical deconvolution and output rendering."""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable

import cv2
import numpy as np

from .ai_restore import AIUnavailable, enhance as ai_enhance
from .models import AnalysisResult, LoadedImage, RestoreSettings, RestoredImage
from .utils import (clamp, gaussian_kernel_2d,
                    linear_to_srgb, luminance, motion_kernel,
                    resize_rgb, srgb_to_linear)

Progress = Callable[[str, float], None]
PREVIEW_LONG_EDGE = 2200
MIN_LONG_EDGE = 800
MAX_DECONV_SIGMA = 12.0
MAX_ITERATIONS = 30


def _notify(cb: Progress | None, key: str, value: float) -> None:
    if cb is not None:
        cb(key, float(value))


def output_scale_bounds(image: LoadedImage) -> tuple[float, float]:
    """Allowed output scale range (80 % floor, plus a hard 800 px long-edge floor)."""
    original = max(image.width, image.height)
    min_long = min(original, max(MIN_LONG_EDGE, int(round(original * 0.8))))
    min_scale = min_long / float(original)
    return float(clamp(min_scale, 0.0, 1.0)), 1.0


def constrained_scale(image: LoadedImage, requested: float) -> float:
    lo, hi = output_scale_bounds(image)
    return float(clamp(requested, lo, hi))


def output_dimensions(image: LoadedImage, scale: float) -> tuple[int, int]:
    scale = constrained_scale(image, scale)
    w = max(1, int(round(image.width * scale)))
    h = max(1, int(round(image.height * scale)))
    lo, _ = output_scale_bounds(image)
    min_long = int(round(max(image.width, image.height) * lo))
    # Rounding must never violate the promised minimum.
    if max(w, h) < min_long:
        if w >= h:
            w = min_long
            h = max(1, int(round(image.height * min_long / image.width)))
        else:
            h = min_long
            w = max(1, int(round(image.width * min_long / image.height)))
    return w, h


def _sigma_for_settings(analysis: AnalysisResult, settings: RestoreSettings) -> float:
    if settings.mode == "enhance":
        return 0.0
    if settings.mode == "motion":
        return 0.0
    if settings.mode == "defocus":
        if settings.sigma_override is not None:
            return float(clamp(settings.sigma_override, 0.0, MAX_DECONV_SIGMA))
        return float(clamp(analysis.blur_sigma_px, 0.0, MAX_DECONV_SIGMA))
    # auto
    if analysis.verdict == "sharp":
        return 0.0
    return float(clamp(analysis.blur_sigma_px, 0.0, MAX_DECONV_SIGMA))


def _rl_deconvolve(y: np.ndarray, kernel: np.ndarray, iterations: int,
                   damping: float = 1.0,
                   should_cancel: Callable[[], None] | None = None) -> np.ndarray:
    """Richardson–Lucy with a symmetric PSF and mild overshoot limiting."""
    if kernel.size <= 1 or iterations <= 0:
        return y.copy()
    eps = 1e-4
    est = np.clip(y.copy(), eps, 1.0)
    separable = False
    k1 = None
    if kernel.shape[0] == kernel.shape[1]:
        # A 2-D Gaussian is separable; detect it to save a lot of CPU time.
        col = kernel[:, kernel.shape[1] // 2]
        if np.allclose(np.outer(col, col), kernel, atol=1e-6):
            k1 = col.astype(np.float32)
            separable = True
    if separable and k1 is not None:
        for _ in range(iterations):
            if should_cancel is not None:
                should_cancel()
            conv = cv2.sepFilter2D(est, cv2.CV_32F, k1, k1, borderType=cv2.BORDER_REFLECT)
            ratio = np.clip(y / np.maximum(conv, eps), 0.0, 12.0)
            est *= cv2.sepFilter2D(ratio, cv2.CV_32F, k1, k1,
                                   borderType=cv2.BORDER_REFLECT)
            if damping < 1.0:
                est = y + (est - y) * damping
            est = np.clip(est, 0.0, 1.0)
    else:
        for _ in range(iterations):
            if should_cancel is not None:
                should_cancel()
            conv = cv2.filter2D(est, cv2.CV_32F, kernel, borderType=cv2.BORDER_REFLECT)
            ratio = np.clip(y / np.maximum(conv, eps), 0.0, 12.0)
            est *= cv2.filter2D(ratio, cv2.CV_32F, kernel,
                                borderType=cv2.BORDER_REFLECT)
            if damping < 1.0:
                est = y + (est - y) * damping
            est = np.clip(est, 0.0, 1.0)
    return est.astype(np.float32)


def _suppress_ringing(original: np.ndarray, restored: np.ndarray,
                      margin: float = 0.018) -> np.ndarray:
    """Limit overshoot to a small margin outside the local input range.

    RL can produce bright/dark rims next to high-contrast edges.  A 3×3 local
    envelope is a cheap and effective guard that leaves genuine recovered detail
    inside the envelope untouched.
    """
    k = np.ones((3, 3), np.uint8)
    lo = cv2.erode(original, k)
    hi = cv2.dilate(original, k)
    return np.clip(restored, lo - margin, hi + margin)


def _edge_aware_microcontrast(y: np.ndarray, amount: float,
                              noise_level: float) -> np.ndarray:
    if amount <= 0.001:
        return y
    fine = y - cv2.GaussianBlur(y, (0, 0), 1.0)
    mid = cv2.GaussianBlur(y, (0, 0), 1.0) - cv2.GaussianBlur(y, (0, 0), 3.6)
    # Protect smooth, noisy areas from crunchy texture.
    gx = cv2.Scharr(y, cv2.CV_32F, 1, 0)
    gy = cv2.Scharr(y, cv2.CV_32F, 0, 1)
    grad = cv2.magnitude(gx, gy)
    tau = 0.010 + 0.045 * noise_level
    mask = np.clip((grad - tau) / (tau * 2.5 + 1e-6), 0.0, 1.0)
    out = y + amount * (0.24 * fine + 0.13 * mid) * mask
    return np.clip(out, 0.0, 1.0)


def _denoise_luma(y: np.ndarray, amount: float, noise_level: float,
                  preview: bool) -> np.ndarray:
    if amount <= 0.02:
        return y
    # Only spend time when there is noise worth controlling.
    if noise_level < 0.10 and amount < 0.45:
        return y
    sigma_color = 0.012 + 0.06 * amount
    d = 5 if preview else 7
    out = cv2.bilateralFilter(y.astype(np.float32), d=d,
                              sigmaColor=sigma_color, sigmaSpace=2.5,
                              borderType=cv2.BORDER_REFLECT)
    mix = 0.35 + 0.55 * amount
    return (y * (1.0 - mix) + out * mix).astype(np.float32)


@dataclass(slots=True)
class _Plan:
    sigma: float
    kernel: np.ndarray
    iterations: int
    mode: str


def _build_plan(analysis: AnalysisResult, settings: RestoreSettings,
                preview_scale: float) -> _Plan:
    """Scale the PSF from source pixels to the working preview pixels."""
    sigma_source = _sigma_for_settings(analysis, settings)
    # PSF and motion length are expressed at original resolution, then scaled
    # to the dimensions actually being processed.
    factor = max(preview_scale, 1e-6)
    if settings.mode == "motion":
        length = settings.motion_length * factor
        kernel = motion_kernel(length, settings.motion_angle)
        sigma_eff = 0.0
        iterations = 12 if analysis.blur_sigma_px < 3 else 16
    else:
        sigma_eff = sigma_source * factor
        kernel = gaussian_kernel_2d(sigma_eff) if sigma_eff >= 0.35 else np.ones((1, 1), np.float32)
        if sigma_eff < 0.35:
            iterations = 0
        else:
            iterations = int(clamp(8 + sigma_eff * 4.0, 8, MAX_ITERATIONS))
    if settings.strength < 0.25:
        iterations = max(0, int(round(iterations * 0.5)))
    return _Plan(sigma=sigma_source, kernel=kernel,
                 iterations=iterations, mode=settings.mode)


def restore_image(image: LoadedImage, analysis: AnalysisResult,
                  settings: RestoreSettings, progress: Progress | None = None,
                  preview: bool = False,
                  should_cancel: Callable[[], None] | None = None) -> RestoredImage:
    """Run restoration and return display-referred sRGB float32.

    Processing order matters: downsample first (when requested), then estimate
    the scaled PSF, then deconvolve at the exact output resolution.  This avoids
    resampling after sharpening, which would soften the recovered edges again.
    """
    started = time.perf_counter()
    if should_cancel is not None:
        should_cancel()
    settings = settings.sanitized()
    _notify(progress, "restore.preparing", 0.03)
    out_w, out_h = output_dimensions(image, settings.scale)
    if preview:
        ratio = min(1.0, PREVIEW_LONG_EDGE / max(out_w, out_h))
    else:
        ratio = 1.0
    work_w = max(1, int(round(out_w * ratio)))
    work_h = max(1, int(round(out_h * ratio)))
    source_to_work = work_w / float(image.width)

    # One resampling step from the source straight to the working size.
    if work_w != image.width or work_h != image.height:
        _notify(progress, "restore.resizing", 0.08)
        rgb = resize_rgb(image.rgb, work_w, work_h, linear=True)
        alpha = (resize_rgb(np.repeat(image.alpha[..., None], 3, axis=2),
                             work_w, work_h)[..., 0]
                 if image.alpha is not None else None)
    else:
        rgb = image.rgb.astype(np.float32, copy=True)
        alpha = image.alpha

    plan = _build_plan(analysis, settings, source_to_work)

    ai_applied = False
    ai_faces = 0
    ai_seconds = 0.0
    ai_scale = 0.0
    if settings.ai_enabled and settings.ai_strength > 0.01:
        if should_cancel is not None:
            should_cancel()
        _notify(progress, "restore.ai_preparing", 0.10)
        try:
            rgb, report = ai_enhance(
                rgb, settings.ai_strength, preview=preview,
                progress=lambda key, v: _notify(progress, key, 0.10 + 0.48 * v),
                should_cancel=should_cancel)
        except AIUnavailable:
            raise
        ai_applied = report.applied
        ai_faces = report.face_count
        ai_seconds = report.seconds
        ai_scale = report.scale

    if should_cancel is not None:
        should_cancel()
    _notify(progress, "restore.denoising", 0.60)
    lin = srgb_to_linear(rgb)
    y = luminance(lin).astype(np.float32)
    y = _denoise_luma(y, settings.denoise, analysis.noise_level, preview)
    _notify(progress, "restore.deconvolving", 0.64)

    # AI already supplies high-frequency detail, so reduce the classical
    # deconvolution and micro-contrast rather than applying both at full force.
    classical_strength = settings.strength * (0.42 if ai_applied else 1.0)
    if plan.iterations > 0 and (plan.sigma > 0.35 or plan.mode == "motion"):
        restored_y = _rl_deconvolve(y, plan.kernel, plan.iterations,
                                    should_cancel=should_cancel)
        restored_y = _suppress_ringing(y, restored_y,
                                       margin=0.014 + 0.010 * classical_strength)
        delta = np.clip(restored_y - y, -0.20, 0.20)
        y = np.clip(y + delta * classical_strength, 0.0, 1.0)
    if should_cancel is not None:
        should_cancel()
    _notify(progress, "restore.refining", 0.84)

    # Slight clarity boost is useful even for "already sharp" images.
    clarity = settings.detail * (0.55 if ai_applied else 1.0)
    if plan.iterations == 0:
        clarity = max(clarity, (0.22 if ai_applied else 0.38)
                      if analysis.verdict == "sharp" else clarity)
    y = _edge_aware_microcontrast(y, clarity, analysis.noise_level)

    # Preserve chroma by transferring the luminance change as a smooth gain.
    y_orig = luminance(lin)
    gain = y / np.maximum(y_orig, 1e-4)
    gain = np.clip(gain, 0.45, 2.2)
    out_lin = lin * gain[..., None]
    out_lin = np.clip(out_lin, 0.0, 1.0)
    if should_cancel is not None:
        should_cancel()
    _notify(progress, "restore.refining", 0.92)
    out = linear_to_srgb(out_lin).astype(np.float32)
    _notify(progress, "restore.refining", 0.98)

    return RestoredImage(
        rgb=out, width=work_w, height=work_h,
        applied_sigma=plan.sigma, mode=plan.mode,
        elapsed_seconds=time.perf_counter() - started,
        preview=preview, alpha=alpha,
        ai_applied=ai_applied, ai_face_count=ai_faces,
        ai_seconds=ai_seconds, ai_scale=ai_scale,
    )
