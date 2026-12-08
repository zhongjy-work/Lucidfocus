"""No-reference focus analysis and optical blur estimation.

The analysis is deliberately conservative: it reports "unrecoverable" only when
the measured edge width exceeds a resolution-dependent safety bound, or when the
frame simply does not contain enough edges to make a judgement.  All measurement
is done in display-referred luma, matching perceived acutance, at a capped working
resolution for predictable latency on large camera files.
"""
from __future__ import annotations

import math
import time
from typing import Callable

import cv2
import numpy as np

from .models import AnalysisResult, LoadedImage
from .utils import clamp, luminance

ANALYSIS_MAX_PIXELS = 12_000_000
MAX_EDGES = 1400
Progress = Callable[[str, float], None]


def safe_blur_limit(short_edge: int) -> float:
    """Largest Gaussian-equivalent blur we are willing to attempt to recover.

    Small images cannot support large kernels without hallucinating structure;
    large camera files can tolerate a larger absolute PSF.  The cap keeps the
    deconvolution numerically well conditioned.
    """
    return float(clamp(short_edge * 0.006, 4.5, 12.0))


def _notify(cb: Progress | None, key: str, value: float) -> None:
    if cb is not None:
        cb(key, float(value))


def _working_gray(image: LoadedImage) -> tuple[np.ndarray, float]:
    h, w = image.height, image.width
    pixels = h * w
    scale = 1.0
    rgb = image.rgb
    if pixels > ANALYSIS_MAX_PIXELS:
        scale = math.sqrt(ANALYSIS_MAX_PIXELS / pixels)
        tw, th = max(16, round(w * scale)), max(16, round(h * scale))
        # Area averaging is the correct prefilter when reducing resolution.
        small = cv2.resize(rgb, (tw, th), interpolation=cv2.INTER_AREA)
        rgb = small
    gray = luminance(rgb).astype(np.float32)
    return np.clip(gray, 0.0, 1.0), scale


def _tile_focus(gray: np.ndarray) -> tuple[float, float, float, float]:
    h, w = gray.shape
    tile = int(clamp(min(h, w) // 18, 32, 64))
    ny, nx = h // tile, w // tile
    if ny < 2 or nx < 2:
        return 0.0, 0.0, float(np.std(gray)), 0.0
    lap = cv2.Laplacian(gray, cv2.CV_32F, ksize=3)
    gx = cv2.Scharr(gray, cv2.CV_32F, 1, 0)
    gy = cv2.Scharr(gray, cv2.CV_32F, 0, 1)
    ten = gx * gx + gy * gy
    rows = []
    for iy in range(ny):
        for ix in range(nx):
            ys, xs = iy * tile, ix * tile
            block = gray[ys:ys + tile, xs:xs + tile]
            lv = float(np.var(lap[ys:ys + tile, xs:xs + tile]))
            tv = float(np.mean(ten[ys:ys + tile, xs:xs + tile]))
            rows.append((lv, tv, float(np.std(block))))
    arr = np.asarray(rows, dtype=np.float32)
    order = np.argsort(arr[:, 1])
    keep = order[int(len(order) * 0.70):]
    sel = arr[keep]
    if sel.size == 0:
        sel = arr
    return (float(np.median(sel[:, 0])), float(np.median(sel[:, 1])),
            float(np.median(sel[:, 2])), float(np.mean(arr[:, 2])))


def _sample_profile(gray: np.ndarray, x: float, y: float, dx: float, dy: float,
                    radius: float = 20.0, step: float = 0.5) -> np.ndarray | None:
    ts = np.arange(-radius, radius + 0.001, step, dtype=np.float32)
    xs = x + ts * dx
    ys = y + ts * dy
    h, w = gray.shape
    if xs.min() < 2 or ys.min() < 2 or xs.max() >= w - 2 or ys.max() >= h - 2:
        return None
    mapx = xs.reshape(1, -1).astype(np.float32)
    mapy = ys.reshape(1, -1).astype(np.float32)
    return cv2.remap(gray, mapx, mapy, cv2.INTER_LINEAR,
                     borderMode=cv2.BORDER_REFLECT).ravel()


def _edge_sigmas(gray: np.ndarray) -> np.ndarray:
    """Estimate Gaussian edge width from the 25–75 % transition of strong edges."""
    g = cv2.GaussianBlur(gray, (0, 0), 0.45)
    gx = cv2.Scharr(g, cv2.CV_32F, 1, 0)
    gy = cv2.Scharr(g, cv2.CV_32F, 0, 1)
    mag = cv2.magnitude(gx, gy)
    valid = (g > 0.025) & (g < 0.975)
    vals = mag[valid]
    if vals.size < 1500:
        return np.empty(0, np.float32)
    threshold = max(0.045, float(np.quantile(vals, 0.965)))
    mask = (mag >= threshold) & valid
    ux = gx / (mag + 1e-8)
    uy = gy / (mag + 1e-8)
    ys, xs = np.nonzero(mask)
    if ys.size > MAX_EDGES:
        take = np.linspace(0, ys.size - 1, MAX_EDGES).astype(int)
        ys, xs = ys[take], xs[take]
    h, w = gray.shape
    sigmas: list[float] = []
    for y, x in zip(ys.tolist(), xs.tolist()):
        if not (22 <= x < w - 22 and 22 <= y < h - 22):
            continue
        uxx, uyy = float(ux[y, x]), float(uy[y, x])
        m = float(mag[y, x])
        if abs(uxx) >= abs(uyy):
            if m < float(mag[y, x - 1]) or m < float(mag[y, x + 1]):
                continue
        else:
            if m < float(mag[y - 1, x]) or m < float(mag[y + 1, x]):
                continue
        prof = _sample_profile(gray, float(x), float(y), uxx, uyy)
        if prof is None:
            continue
        n = prof.size
        edge = max(4, n // 8)
        lo = float(np.median(prof[:edge]))
        hi = float(np.median(prof[-edge:]))
        contrast = hi - lo
        if contrast < 0.07:
            continue
        if lo > hi:
            prof = prof[::-1]
            lo, hi = hi, lo
        p = cv2.GaussianBlur(prof.reshape(1, -1), (0, 0), 0.7).ravel()
        z = (p - lo) / contrast
        if z[:edge].mean() > 0.30 or z[-edge:].mean() < 0.70:
            continue
        dz = np.diff(z)
        if float(np.mean(dz >= -0.035)) < 0.72:
            continue
        peak_i = int(np.argmax(np.clip(dz, 0, None)))
        t = np.arange(-20.0, 20.0 + 0.001, 0.5, dtype=np.float32)

        def crossing(level: float, direction: int) -> float | None:
            i = peak_i
            while 0 < i < n - 1:
                j = i + direction
                if j < 0 or j >= n:
                    return None
                a, b = float(z[i]), float(z[j])
                if (a - level) * (b - level) <= 0 and a != b:
                    return float(t[i] + (level - a) / (b - a) * (t[j] - t[i]))
                i = j
            return None

        t25 = crossing(0.25, -1)
        t75 = crossing(0.75, 1)
        if t25 is None or t75 is None or t75 <= t25:
            continue
        sig = (t75 - t25) / 1.349
        if 0.35 < sig < 12.0:
            sigmas.append(sig)
    return np.asarray(sigmas, dtype=np.float32)


def _spectral_features(gray: np.ndarray) -> tuple[float, float]:
    h, w = gray.shape
    size = int(min(768, min(h, w)))
    if size < 64:
        return 0.0, 0.0
    cy, cx = h // 2, w // 2
    half = size // 2
    crop = gray[max(0, cy - half): min(h, cy + half),
                max(0, cx - half): min(w, cx + half)]
    crop = cv2.resize(crop, (size, size), interpolation=cv2.INTER_AREA)
    crop = crop - float(crop.mean())
    win = np.outer(np.hanning(size), np.hanning(size)).astype(np.float32)
    power = np.abs(np.fft.fftshift(np.fft.fft2(crop * win))) ** 2
    yy, xx = np.mgrid[-size // 2:size // 2, -size // 2:size // 2]
    radius = np.sqrt(xx ** 2 + yy ** 2) / (size / 2)
    total = float(power[radius < 0.9].sum()) + 1e-12
    hf = float(power[(radius > 0.22) & (radius < 0.6)].sum()) / total
    bins = np.linspace(0.06, 0.55, 28)
    index = np.digitize(radius.ravel(), bins)
    values = power.ravel()
    xs, ys = [], []
    for i in range(1, len(bins)):
        vals = values[index == i]
        if vals.size > 20:
            xs.append(math.log10((bins[i - 1] + bins[i]) / 2.0))
            ys.append(math.log10(float(vals.mean()) + 1e-12))
    slope = float(np.polyfit(xs, ys, 1)[0]) if len(xs) >= 4 else 0.0
    return hf, slope


def _noise_sigma(gray: np.ndarray) -> float:
    """Robust sensor-noise estimate from Haar diagonal detail."""
    h, w = gray.shape[0] // 2 * 2, gray.shape[1] // 2 * 2
    if h < 64 or w < 64:
        return 0.0
    g = gray[:h, :w]
    d = (g[0::2, 0::2] + g[1::2, 1::2] -
         g[0::2, 1::2] - g[1::2, 0::2]) * 0.5
    bh = bw = 32
    ny, nx = d.shape[0] // bh, d.shape[1] // bw
    if ny < 1 or nx < 1:
        return 0.0
    blocks = d[:ny * bh, :nx * bw].reshape(ny, bh, nx, bw).transpose(0, 2, 1, 3)
    blocks = blocks.reshape(ny * nx, bh * bw)
    med = np.median(blocks, axis=1, keepdims=True)
    mad = np.median(np.abs(blocks - med), axis=1) / 0.6745 / math.sqrt(2.0)
    return float(np.quantile(mad, 0.2))


def analyze(image: LoadedImage, progress: Progress | None = None) -> AnalysisResult:
    started = time.perf_counter()
    _notify(progress, "analysis.step_focus", 0.12)
    gray, scale = _working_gray(image)
    _notify(progress, "analysis.step_focus", 0.30)
    _lap_var, tenengrad, tile_contrast, _mean_contrast = _tile_focus(gray)
    _notify(progress, "analysis.step_focus", 0.48)
    sigmas = _edge_sigmas(gray)
    _notify(progress, "analysis.step_spectrum", 0.62)
    hf, slope = _spectral_features(gray)
    noise = _noise_sigma(gray)
    _notify(progress, "analysis.step_estimate", 0.82)

    edge_count = int(sigmas.size)
    if edge_count:
        edge_p25 = float(np.quantile(sigmas, 0.25))
        edge_p75 = float(np.quantile(sigmas, 0.75))
        edge_median = float(np.median(sigmas))
    else:
        edge_p25 = edge_p75 = edge_median = 0.0

    # Calibrated on synthetic Gaussian defocus over natural photographs.  The
    # 25th percentile tracks the sharpest optical edges and avoids content bias.
    sigma_work = max(0.45, (edge_p25 - 0.30) * 1.12) if edge_count >= 8 else 0.0
    sigma_full = sigma_work / max(scale, 1e-6)
    if sigma_full <= 0:
        # Fall back to spectral attenuation when too few step edges were found
        # for the spatial estimator.  This is deliberately conservative.
        if hf >= 0.32:
            sigma_full = 0.5
        else:
            sigma_full = float(clamp((0.32 - hf) * 12.0, 0.6, 8.0))

    safe_limit = safe_blur_limit(image.short_edge)
    focus_score = 100.0 * math.exp(-max(0.0, sigma_full - 0.55) / 2.6)
    focus_score = float(clamp(focus_score, 0.0, 100.0))
    noise_level = float(clamp(noise / 0.030, 0.0, 1.0))
    detail_score = float(clamp(tile_contrast / 0.085, 0.0, 1.0) *
                         clamp(math.sqrt(max(tenengrad, 0.0)) / 0.12, 0.0, 1.0))
    consistency = 0.0
    if edge_count >= 8:
        consistency = 1.0 - clamp((edge_p75 - edge_p25) / (edge_median + 1e-6), 0.0, 1.0)
    confidence = float(clamp(0.30 + 0.45 * clamp(edge_count / 220.0, 0.0, 1.0) +
                             0.25 * consistency, 0.0, 0.98))

    reasons: list[str] = []
    if image.long_edge < 480:
        verdict = "unrecoverable"
        reasons.append("too_small")
    elif edge_count < 5 and detail_score < 0.12:
        verdict = "low_detail"
        reasons.append("low_detail")
    elif sigma_full > safe_limit:
        verdict = "unrecoverable"
        reasons.append("too_blurred")
    elif sigma_full < 1.05 and focus_score > 78 and tile_contrast > 0.025:
        verdict = "sharp"
    elif sigma_full > safe_limit * 0.72:
        verdict = "borderline"
        reasons.append("borderline")
    else:
        verdict = "recoverable"

    if verdict in {"sharp", "recoverable", "borderline"}:
        blur_type = "sharp" if verdict == "sharp" else ("defocus" if sigma_full > 1.6 else "soft")
    else:
        blur_type = "unknown" if sigma_full <= 0 else "defocus"

    severity = clamp(sigma_full / max(safe_limit, 1e-3), 0.0, 1.0)
    recommended_strength = float(clamp(0.56 + 0.24 * severity - 0.10 * noise_level,
                                       0.45, 0.86))
    _notify(progress, "analysis.step_verdict", 0.97)

    return AnalysisResult(
        focus_score=focus_score,
        blur_sigma_px=float(sigma_full),
        blur_type=blur_type,
        verdict=verdict,
        recoverable=verdict in {"sharp", "recoverable", "borderline"},
        confidence=confidence if verdict != "low_detail" else min(confidence, 0.25),
        edge_width_px=float(edge_p25 / max(scale, 1e-6)),
        edge_count=edge_count,
        detail_score=detail_score,
        noise_level=noise_level,
        hf_ratio=float(hf),
        spectral_slope=float(slope),
        analysis_scale=float(scale),
        analysis_megapixels=float(gray.size / 1e6),
        source_long_edge=image.long_edge,
        source_short_edge=image.short_edge,
        blur_limit_px=safe_limit,
        reasons=tuple(reasons),
        recommended_strength=recommended_strength,
        recommended_scale=1.0,
        elapsed_seconds=time.perf_counter() - started,
    )
