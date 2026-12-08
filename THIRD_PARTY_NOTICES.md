# Third-party notices

LucidFocus is distributed under GPL-3.0-or-later. It bundles or links the
following third-party components. Their licenses apply to those components.

| Component | Version | License | Project |
| --- | --- | --- | --- |
| Python | 3.12 | PSF License 2.0 | https://www.python.org/ |
| Qt / PySide6 | 6.10.x | LGPL-3.0 (or commercial) | https://www.qt.io/ ; https://doc.qt.io/qtforpython/ |
| OpenCV | 4.14.x | Apache-2.0 | https://opencv.org/ |
| NumPy | 2.5.x | BSD-3-Clause | https://numpy.org/ |
| Pillow | 11.x | HPND | https://python-pillow.org/ |
| rawpy | 0.25.x | MIT | https://github.com/letmaik/rawpy |
| LibRaw | bundled with rawpy | LGPL-2.1 or CDDL-1.0 | https://www.libraw.org/ |
| pillow-heif | 1.1.x | BSD-3-Clause | https://github.com/bigcat88/pillow_heif |
| libheif | bundled with pillow-heif | LGPL-3.0 | https://github.com/strukturag/libheif |
| libde265 | bundled with pillow-heif | LGPL-3.0 | https://github.com/strukturag/libde265 |
| x265 | bundled with pillow-heif | GPL-2.0 | https://www.videolan.org/developers/x265.html |
| ExifRead | 3.5.x | BSD-3-Clause | https://github.com/ianare/exif-py |
| ONNX Runtime | 1.24.x | MIT | https://github.com/microsoft/onnxruntime |
| Real-ESRGAN / realesr-general-x4v3 | x4v3 | BSD-3-Clause | https://github.com/xinntao/Real-ESRGAN |
| YuNet face detector | 2023mar | Apache-2.0 | https://github.com/opencv/opencv_zoo |
| PyInstaller (build only) | 6.22.x | GPL-2.0 with bootloader exception | https://pyinstaller.org/ |

Additional native libraries are carried inside the PyInstaller bundle by the
wheel packages above, including libjpeg, LittleCMS, JasPer, zlib, libaom/dav1d
where applicable, and their transitive dependencies. The corresponding license
files are available from the upstream projects and are included in the source
distribution metadata where the wheels provide them.

## Qt / PySide6 (LGPL-3.0)

The Qt libraries are dynamically linked. Users may replace the Qt shared
libraries in the application bundle with compatible versions. Source code for
LucidFocus is provided under GPL-3.0-or-later. Qt source is available at
https://code.qt.io/.

## LibRaw (LGPL-2.1 / CDDL-1.0)

LibRaw is used for camera RAW decoding. It is dynamically linked inside the
bundle (libraw_r). Source: https://www.libraw.org/download.

## AI model weights

- `assets/models/realesrgan_x4v3.onnx` is an ONNX export of Real-ESRGAN's
  `realesr-general-x4v3` model, redistributed under BSD-3-Clause. See
  `assets/models/LICENSE-RealESRGAN.txt`.
- `assets/models/yunet_face.onnx` is the OpenCV Zoo YuNet face detector,
  redistributed under Apache-2.0. See `assets/models/LICENSE-YuNet.txt`.
- ONNX Runtime is MIT-licensed. On macOS the CoreML execution provider may be
  used; it is part of ONNX Runtime.

AI output is blended and locally clamped. It can reconstruct plausible texture
that was not present in the original capture; users can disable AI entirely.

## HEIF/HEIC codec chain and GPL

`pillow-heif` wheels bundle libheif, libde265 and x265. x265 is GPL-2.0, which
is why the complete LucidFocus distribution is licensed GPL-3.0-or-later.
Without the bundled HEIF/HEVC codec, LucidFocus itself (the original source
files in this repository) is independent software; parties needing a different
license must replace the HEIF/HEVC codec chain with an appropriately licensed
implementation.

## No warranty

These components are provided “as is”, without warranty of any kind. See the
respective upstream licenses for the full terms.
