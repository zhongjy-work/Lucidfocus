"""Image decoding, camera RAW development and metadata-aware export."""
from __future__ import annotations

import io
import os
import time
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image, ImageCms, ImageFile, ImageOps

from .models import CaptureInfo, ExportSettings, LoadedImage, RestoredImage
from .utils import format_exposure, human_bytes

# Register HEIF/AVIF support once.  Failure is non-fatal: other formats still work.
try:
    from pillow_heif import register_heif_opener

    register_heif_opener()
except Exception:  # pragma: no cover - packaging safety
    pass

ImageFile.LOAD_TRUNCATED_IMAGES = False
Image.MAX_IMAGE_PIXELS = None  # We enforce a stricter, explicit limit below.

MAX_PIXELS = 110_000_000
RAW_EXTENSIONS = {
    "3fr", "ari", "arw", "bay", "cr2", "cr3", "crw", "dcr", "dng", "erf",
    "fff", "iiq", "k25", "kdc", "mdc", "mef", "mos", "mrw", "nef", "nrw",
    "orf", "pef", "raf", "raw", "rw2", "rwl", "sap", "srf", "srw", "x3f",
}
COMMON_EXTENSIONS = {
    "jpg", "jpeg", "jpe", "png", "tif", "tiff", "webp", "bmp", "gif",
    "heic", "heif", "avif",
}
SUPPORTED_EXTENSIONS = COMMON_EXTENSIONS | RAW_EXTENSIONS

RAW_FILTER = " ".join(f"*.{e}" for e in sorted(RAW_EXTENSIONS))
COMMON_FILTER = " ".join(f"*.{e}" for e in sorted(COMMON_EXTENSIONS))
FILE_DIALOG_FILTER = (
    f"Images ({COMMON_FILTER} {RAW_FILTER});;"
    f"Camera RAW ({RAW_FILTER});;"
    f"Common images ({COMMON_FILTER});;"
    "All files (*)"
)

_FORMAT_NAMES = {
    "jpg": "JPEG", "jpeg": "JPEG", "jpe": "JPEG", "png": "PNG",
    "tif": "TIFF", "tiff": "TIFF", "webp": "WebP", "bmp": "BMP",
    "gif": "GIF", "heic": "HEIC", "heif": "HEIF", "avif": "AVIF",
}

Progress = Callable[[str, float], None]


class ImageLoadError(Exception):
    def __init__(self, code: str, detail: str = "", **params: object) -> None:
        super().__init__(detail or code)
        self.code = code
        self.detail = detail
        self.params = params


def _notify(cb: Progress | None, key: str, value: float) -> None:
    if cb is not None:
        cb(key, float(value))


def is_supported(path: str | Path) -> bool:
    return Path(path).suffix.lower().lstrip(".") in SUPPORTED_EXTENSIONS


def _srgb_profile_bytes() -> bytes | None:
    try:
        profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB"))
        return profile.tobytes()
    except Exception:
        return None


_SRGB_ICC = _srgb_profile_bytes()


def _exif_bytes_sanitized(exif: Image.Exif | None) -> bytes | None:
    if exif is None:
        return None
    try:
        exif[0x0112] = 1  # Orientation: after transposing pixels the image is upright.
        return exif.tobytes()
    except Exception:
        return None


def _read_exif_summary(path: Path, exif: Image.Exif | None = None) -> CaptureInfo:
    """Extract a compact capture summary. Works for JPEG/TIFF and most RAW files."""
    tags: dict[str, str] = {}
    # ExifRead emits a warning for PNG/HEIC containers without an EXIF chunk;
    # Pillow's own parser (below) covers those containers cleanly.
    if path.suffix.lower() not in {".png", ".heic", ".heif", ".avif"}:
        try:
            import exifread

            with open(path, "rb") as fh:
                raw_tags = exifread.process_file(fh, details=False, strict=False)
            for key, tag in raw_tags.items():
                if key in {"EXIF ExposureTime", "EXIF FNumber", "EXIF ISOSpeedRatings",
                           "EXIF PhotographicSensitivity", "EXIF FocalLength",
                           "Image Make", "Image Model", "EXIF LensModel",
                           "EXIF DateTimeOriginal", "Image DateTime"}:
                    tags[key] = str(tag)
        except Exception:
            pass

    def first(*keys: str) -> str:
        for key in keys:
            value = tags.get(key, "").strip()
            if value and value not in {"None", "0", "Unknown"}:
                return value
        return ""

    camera_make = first("Image Make")
    camera_model = first("Image Model")
    camera = " ".join(x for x in (camera_make, camera_model) if x)
    # Avoid "Canon Canon EOS ...".
    parts = camera.split()
    if len(parts) > 2 and parts[0].lower() == parts[1].lower():
        camera = " ".join(parts[1:])
    lens = first("EXIF LensModel")
    exposure = format_exposure(first("EXIF ExposureTime"))
    fnum = first("EXIF FNumber")
    aperture = f"f/{fnum}" if fnum else ""
    iso = first("EXIF PhotographicSensitivity", "EXIF ISOSpeedRatings")
    focal = first("EXIF FocalLength")
    if focal:
        focal = focal.replace(" mm", "mm")
        if "mm" not in focal:
            focal += " mm"
    date = first("EXIF DateTimeOriginal", "Image DateTime")

    if not any((camera, lens, exposure, aperture, iso, focal)) and exif is not None:
        # Fall back to Pillow's parsed EXIF (HEIC, PNG, etc.).
        try:
            make = exif.get(0x010F, "") or ""
            model = exif.get(0x0110, "") or ""
            camera = f"{make} {model}".strip()
            lens = str(exif.get(0xA434, "") or "")
            exposure = format_exposure(str(exif.get(0x829A, "") or ""))
            fnum = exif.get(0x829D, None)
            aperture = f"f/{float(fnum):g}" if fnum else ""
            iso = str(exif.get(0x8827, "") or "")
            focal = exif.get(0x920A, None)
            focal = f"{float(focal):g} mm" if focal else ""
            date = str(exif.get(0x9003, "") or "")
        except Exception:
            pass
    return CaptureInfo(camera=camera, lens=lens, exposure=exposure,
                       aperture=aperture, iso=iso, focal=focal, date=date)


def _convert_to_srgb(im: Image.Image) -> tuple[Image.Image, bytes | None]:
    """Convert an arbitrary Pillow image to 8-bit sRGB, colour-managing if possible."""
    icc = im.info.get("icc_profile")
    if icc and im.mode in {"RGB", "CMYK"}:
        try:
            src = ImageCms.ImageCmsProfile(io.BytesIO(icc))
            dst = ImageCms.createProfile("sRGB")
            im = ImageCms.profileToProfile(im, src, dst, outputMode="RGB",
                                           renderingIntent=ImageCms.Intent.PERCEPTUAL)
            return im, _SRGB_ICC
        except Exception:
            pass
    if im.mode == "RGB":
        return im, (_SRGB_ICC if icc else None)
    if im.mode in {"I;16", "I;16B", "I;16L", "I"}:
        arr = np.asarray(im)
        if arr.dtype == np.uint16:
            arr = arr.astype(np.float32) / 65535.0
        else:
            maxv = float(arr.max()) if arr.size else 1.0
            arr = arr.astype(np.float32) / max(maxv, 1.0)
        rgb = np.repeat(np.clip(arr, 0, 1)[..., None], 3, axis=2)
        return Image.fromarray((rgb * 255.0 + 0.5).astype(np.uint8)), None
    if im.mode in {"F", "RGBX"}:
        arr = np.asarray(im, dtype=np.float32)
        if im.mode == "F":
            arr = np.repeat(np.clip(arr, 0, 1)[..., None], 3, axis=2)
        else:
            arr = arr[..., :3]
        return Image.fromarray((np.clip(arr, 0, 1) * 255.0 + 0.5).astype(np.uint8)), None
    if im.mode == "L":
        return im.convert("RGB"), None
    if im.mode == "LA":
        return im.convert("RGBA").convert("RGB"), None
    if im.mode in {"RGBA", "P", "PA"}:
        return im.convert("RGBA").convert("RGB"), None
    return im.convert("RGB"), None


def _alpha_from(im: Image.Image) -> np.ndarray | None:
    if im.mode in {"RGBA", "LA", "PA"} or (im.mode == "P" and "transparency" in im.info):
        alpha = im.convert("RGBA").getchannel("A")
        return np.asarray(alpha, dtype=np.float32) / 255.0
    return None


def _build_raw_exif(capture: CaptureInfo) -> bytes | None:
    """Recreate the useful capture tags for RAW files, which rawpy does not expose."""
    try:
        from PIL.TiffImagePlugin import IFDRational

        exif = Image.Exif()
        exif[0x0112] = 1
        if capture.camera:
            exif[0x0110] = capture.camera
        if capture.lens:
            exif[0xA434] = capture.lens
        if capture.date:
            exif[0x0132] = capture.date
            exif[0x9003] = capture.date
        if capture.exposure:
            value = capture.exposure.replace(" s", "").strip()
            if "/" in value:
                num, den = value.split("/", 1)
                exif[0x829A] = IFDRational(int(num), int(den))
            else:
                exif[0x829A] = IFDRational(float(value) * 1000, 1000)
        if capture.aperture:
            value = capture.aperture.replace("f/", "").strip()
            exif[0x829D] = IFDRational(float(value) * 10, 10)
        if capture.iso:
            digits = "".join(ch for ch in capture.iso if ch.isdigit())
            if digits:
                exif[0x8827] = int(digits)
        if capture.focal:
            value = capture.focal.replace(" mm", "").strip()
            exif[0x920A] = IFDRational(float(value) * 10, 10)
        return exif.tobytes()
    except Exception:
        return None


def _load_common(path: Path, progress: Progress | None) -> LoadedImage:
    started = time.perf_counter()
    _notify(progress, "analysis.step_read", 0.15)
    try:
        with Image.open(path) as im:
            im.seek(0)
            # Pillow logs a warning for PNGs without an eXIf chunk, so only ask
            # for EXIF when the container actually advertises it.
            exif = None
            if im.format != "PNG" or "exif" in im.info:
                exif = im.getexif()
            orientation = int(exif.get(0x0112, 1) or 1) if exif is not None else 1
            if orientation != 1:
                im = ImageOps.exif_transpose(im)
                exif[0x0112] = 1
            alpha = _alpha_from(im)
            if alpha is not None and im.mode != "RGBA":
                im = im.convert("RGBA")
            _notify(progress, "analysis.step_read", 0.45)
            im, icc = _convert_to_srgb(im)
            rgb = np.asarray(im.convert("RGB"), dtype=np.float32) / 255.0
            dpi = im.info.get("dpi") or (72.0, 72.0)
            try:
                dpi = (float(dpi[0]), float(dpi[1]))
            except Exception:
                dpi = (72.0, 72.0)
            exif_bytes = _exif_bytes_sanitized(exif)
    except ImageLoadError:
        raise
    except Image.DecompressionBombError as exc:
        raise ImageLoadError("too_large", str(exc), mp=0, limit=MAX_PIXELS // 1_000_000) from exc
    except MemoryError as exc:
        raise ImageLoadError("memory", str(exc)) from exc
    except Exception as exc:
        raise ImageLoadError("decode", str(exc)) from exc

    h, w = rgb.shape[:2]
    if w * h > MAX_PIXELS:
        raise ImageLoadError("too_large", mp=w * h / 1e6,
                             limit=MAX_PIXELS // 1_000_000)
    ext = path.suffix.lower().lstrip(".")
    format_name = _FORMAT_NAMES.get(ext, ext.upper() or "IMAGE")
    _notify(progress, "analysis.step_read", 0.60)
    return LoadedImage(
        path=path, rgb=rgb, width=w, height=h,
        format_name=format_name, is_raw=False,
        file_size=path.stat().st_size,
        alpha=alpha, capture=_read_exif_summary(path, exif),
        exif_bytes=exif_bytes, icc_profile=icc, dpi=dpi,
        loaded_seconds=time.perf_counter() - started,
    )


def _load_raw(path: Path, progress: Progress | None) -> LoadedImage:
    started = time.perf_counter()
    _notify(progress, "analysis.step_read", 0.10)
    try:
        import rawpy
    except Exception as exc:
        raise ImageLoadError("raw", "rawpy unavailable") from exc
    try:
        with rawpy.imread(str(path)) as raw:
            _notify(progress, "analysis.step_read", 0.30)
            rgb16 = raw.postprocess(
                use_camera_wb=True,
                half_size=False,
                no_auto_bright=False,
                output_bps=16,
                output_color=rawpy.ColorSpace.sRGB,
                gamma=(2.222, 4.5),
                demosaic_algorithm=rawpy.DemosaicAlgorithm.AHD,
                fbdd_noise_reduction=rawpy.FBDDNoiseReductionMode.Off,
                user_flip=None,
            )
            _notify(progress, "analysis.step_read", 0.58)
    except Exception as exc:
        raise ImageLoadError("raw", str(exc)) from exc
    # 16 -> 8 bit with a tiny ordered dither to avoid banding in smooth skies.
    arr = rgb16.astype(np.float32) / 257.0
    h, w = arr.shape[:2]
    if w * h > MAX_PIXELS:
        raise ImageLoadError("too_large", mp=w * h / 1e6,
                             limit=MAX_PIXELS // 1_000_000)
    # 4×4 Bayer-style dither, scaled to less than half a code value.
    tile = np.array([[0, 8, 2, 10], [12, 4, 14, 6],
                     [3, 11, 1, 9], [15, 7, 13, 5]], dtype=np.float32)
    dither = np.tile(tile, (h // 4 + 1, w // 4 + 1))[:h, :w]
    arr = np.clip((arr + (dither[..., None] - 7.5) / 16.0) / 255.0, 0.0, 1.0)
    ext = path.suffix.lower().lstrip(".")
    _notify(progress, "analysis.step_read", 0.65)
    capture = _read_exif_summary(path)
    return LoadedImage(
        path=path, rgb=arr.astype(np.float32), width=w, height=h,
        format_name=f"{ext.upper()} · RAW", is_raw=True,
        file_size=path.stat().st_size,
        alpha=None, capture=capture,
        exif_bytes=_build_raw_exif(capture), icc_profile=_SRGB_ICC,
        dpi=(300.0, 300.0),
        loaded_seconds=time.perf_counter() - started,
    )


def load_image(path: str | Path, progress: Progress | None = None) -> LoadedImage:
    """Load a common image or camera RAW file into display-referred sRGB float32."""
    p = Path(path).expanduser()
    if not p.exists():
        raise ImageLoadError("missing", str(p))
    ext = p.suffix.lower().lstrip(".")
    if ext not in SUPPORTED_EXTENSIONS:
        raise ImageLoadError("unsupported", ext)
    try:
        if ext in RAW_EXTENSIONS:
            return _load_raw(p, progress)
        return _load_common(p, progress)
    except ImageLoadError:
        raise
    except MemoryError as exc:
        raise ImageLoadError("memory", str(exc)) from exc
    except Exception as exc:
        raise ImageLoadError("unknown", str(exc)) from exc


def _compose_alpha(rgb: np.ndarray, alpha: np.ndarray | None,
                   background: tuple[float, float, float] = (1, 1, 1)) -> np.ndarray:
    if alpha is None:
        return rgb
    a = alpha[..., None]
    bg = np.array(background, dtype=np.float32)
    return rgb * a + bg * (1.0 - a)


def export_image(restored: RestoredImage, source: LoadedImage,
                 settings: ExportSettings, destination: str | Path) -> Path:
    """Write the restored image, preserving metadata and ICC profile where possible."""
    dest = Path(destination)
    fmt = settings.format.upper()
    ext_map = {"JPEG": ".jpg", "PNG": ".png", "TIFF": ".tif", "WEBP": ".webp"}
    if dest.suffix.lower() not in {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp"}:
        dest = dest.with_suffix(ext_map.get(fmt, ".jpg"))
    dest.parent.mkdir(parents=True, exist_ok=True)

    rgb8 = np.clip(restored.rgb * 255.0 + 0.5, 0, 255).astype(np.uint8)
    alpha = restored.alpha
    if fmt == "JPEG":
        rgb8 = np.clip(_compose_alpha(restored.rgb, alpha) * 255.0 + 0.5, 0, 255).astype(np.uint8)
        im = Image.fromarray(rgb8)
    elif alpha is not None:
        a8 = np.clip(alpha * 255.0 + 0.5, 0, 255).astype(np.uint8)
        im = Image.fromarray(np.dstack([rgb8, a8]))
    else:
        im = Image.fromarray(rgb8)

    exif = source.exif_bytes if settings.keep_metadata else None
    icc = source.icc_profile if settings.keep_metadata else None
    save_kwargs: dict[str, object] = {"dpi": source.dpi}
    if exif:
        save_kwargs["exif"] = exif
    if icc:
        save_kwargs["icc_profile"] = icc
    if fmt == "JPEG":
        save_kwargs.update(quality=int(np.clip(settings.quality, 40, 100)),
                           subsampling=0, optimize=True, progressive=True)
    elif fmt == "PNG":
        save_kwargs.update(compress_level=6, optimize=True)
    elif fmt == "TIFF":
        save_kwargs.update(compression="tiff_lzw", photometric="RGB")
        if im.mode == "RGBA":
            save_kwargs.pop("photometric", None)
    elif fmt == "WEBP":
        save_kwargs.update(quality=int(np.clip(settings.quality, 40, 100)), method=6)

    tmp = dest.with_name(f".{dest.stem}.tmp{dest.suffix}")
    try:
        im.save(tmp, format=fmt, **save_kwargs)
        os.replace(tmp, dest)
    finally:
        if tmp.exists():
            try:
                tmp.unlink()
            except OSError:
                pass
    return dest


def estimated_export_bytes(restored: RestoredImage, settings: ExportSettings) -> str:
    """Rough output size estimate, for UI feedback only."""
    pixels = restored.width * restored.height
    fmt = settings.format.upper()
    if fmt == "PNG":
        bpp = 2.1
    elif fmt == "TIFF":
        bpp = 3.0
    elif fmt == "WEBP":
        bpp = 0.55 * (settings.quality / 90.0) ** 2
    else:
        bpp = 0.9 * (settings.quality / 95.0) ** 1.8
    return human_bytes(int(pixels * bpp))


def suggest_output_path(source: LoadedImage, fmt: str) -> Path:
    ext = {"JPEG": ".jpg", "PNG": ".png", "TIFF": ".tif", "WEBP": ".webp"}.get(fmt.upper(), ".jpg")
    return source.path.with_name(f"{source.path.stem}_clear{ext}")
