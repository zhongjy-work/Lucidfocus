"""Immutable data structures shared by the pipeline and the UI."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np


@dataclass(slots=True)
class CaptureInfo:
    camera: str = ""
    lens: str = ""
    exposure: str = ""
    aperture: str = ""
    iso: str = ""
    focal: str = ""
    date: str = ""

    def is_empty(self) -> bool:
        return not any((self.camera, self.lens, self.exposure,
                        self.aperture, self.iso, self.focal))


@dataclass(slots=True)
class LoadedImage:
    path: Path
    rgb: np.ndarray                 # float32, H×W×3, display sRGB, 0..1
    width: int
    height: int
    format_name: str
    is_raw: bool
    file_size: int
    alpha: np.ndarray | None = None  # optional float32 H×W, 0..1
    capture: CaptureInfo = field(default_factory=CaptureInfo)
    exif_bytes: bytes | None = None
    icc_profile: bytes | None = None
    dpi: tuple[float, float] = (72.0, 72.0)
    loaded_seconds: float = 0.0

    @property
    def megapixels(self) -> float:
        return self.width * self.height / 1_000_000.0

    @property
    def long_edge(self) -> int:
        return max(self.width, self.height)

    @property
    def short_edge(self) -> int:
        return min(self.width, self.height)

    @property
    def display_name(self) -> str:
        return self.path.name


@dataclass(slots=True)
class AnalysisResult:
    focus_score: float              # 0..100
    blur_sigma_px: float            # estimated Gaussian-equivalent radius at source resolution
    blur_type: str                  # defocus | motion | soft | sharp | unknown
    verdict: str                    # sharp | recoverable | borderline | unrecoverable | low_detail
    recoverable: bool
    confidence: float               # 0..1
    edge_width_px: float            # 25th percentile edge transition width in working pixels
    edge_count: int
    detail_score: float             # 0..1
    noise_level: float              # 0..1
    hf_ratio: float
    spectral_slope: float
    analysis_scale: float
    analysis_megapixels: float
    source_long_edge: int = 0
    source_short_edge: int = 0
    blur_limit_px: float = 12.0
    reasons: tuple[str, ...] = ()
    recommended_strength: float = 0.65
    recommended_scale: float = 1.0
    elapsed_seconds: float = 0.0
    mask: np.ndarray | None = None



@dataclass(slots=True)
class RestoreSettings:
    mode: str = "auto"              # auto | defocus | motion | enhance
    strength: float = 0.68          # 0..1
    detail: float = 0.35            # 0..1
    denoise: float = 0.18           # 0..1
    scale: float = 1.0              # 0.8..1.0
    sigma_override: float | None = None
    motion_angle: float = 0.0
    motion_length: float = 4.0
    ai_enabled: bool = True
    ai_strength: float = 0.45

    def sanitized(self) -> "RestoreSettings":
        return RestoreSettings(
            mode=self.mode if self.mode in {"auto", "defocus", "motion", "enhance"} else "auto",
            strength=float(np.clip(self.strength, 0.0, 1.0)),
            detail=float(np.clip(self.detail, 0.0, 1.0)),
            denoise=float(np.clip(self.denoise, 0.0, 1.0)),
            scale=float(np.clip(self.scale, 0.5, 1.0)),
            sigma_override=self.sigma_override,
            motion_angle=float(self.motion_angle % 180.0),
            motion_length=float(np.clip(self.motion_length, 1.0, 40.0)),
            ai_enabled=bool(self.ai_enabled),
            ai_strength=float(np.clip(self.ai_strength, 0.0, 1.0)),
        )


@dataclass(slots=True)
class RestoredImage:
    rgb: np.ndarray
    width: int
    height: int
    applied_sigma: float
    mode: str
    elapsed_seconds: float
    preview: bool = False
    alpha: np.ndarray | None = None
    ai_applied: bool = False
    ai_face_count: int = 0
    ai_seconds: float = 0.0
    ai_scale: float = 0.0


@dataclass(slots=True)
class ExportSettings:
    format: str = "JPEG"             # JPEG | PNG | TIFF | WebP
    quality: int = 95
    keep_metadata: bool = True
