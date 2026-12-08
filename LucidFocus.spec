# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller specification for the standalone LucidFocus application."""
from pathlib import Path
import sys

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

ROOT = Path(SPECPATH).resolve()
ICON_PNG = str(ROOT / "assets" / "lucidfocus_icon.png")
ICON_ICNS = str(ROOT / "assets" / "LucidFocus.icns")
ICON_ICO = str(ROOT / "assets" / "LucidFocus.ico")

datas = [
    (str(ROOT / "assets"), "assets"),
    (str(ROOT / "LICENSE"), "."),
    (str(ROOT / "THIRD_PARTY_NOTICES.md"), "."),
    (str(ROOT / "README.md"), "."),
]
# Wheels ship their native code under .dylibs/.libs; collect both data and libs.
for pkg in ("rawpy", "pillow_heif", "cv2"):
    try:
        datas += collect_data_files(pkg)
        datas += [d for d in collect_dynamic_libs(pkg) if d not in datas]
    except Exception:
        pass

hiddenimports = [
    "rawpy",
    "rawpy._rawpy",
    "pillow_heif",
    "pillow_heif.HeifImagePlugin",
    "PIL._imaging",
    "PIL.ImageCms",
    "PIL.ImageOps",
    "PIL.TiffImagePlugin",
    "exifread",
    "onnxruntime",
    "onnxruntime.capi",
    "onnxruntime.capi._pybind_state",
]

a = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter", "test", "unittest", "pydoc", "doctest",
        "PyQt5", "PyQt6", "PySide2",
        "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets",
        "PySide6.Qt3DCore", "PySide6.QtMultimedia", "PySide6.QtQuick",
        "PySide6.QtQml", "PySide6.QtCharts", "PySide6.QtDataVisualization",
        "onnx", "scipy", "skimage", "onnxruntime.tools",
    ],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="LucidFocus",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=(ICON_ICNS if sys.platform == "darwin"
          else ICON_ICO if sys.platform == "win32" else None),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="LucidFocus",
)

if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name="LucidFocus.app",
        icon=ICON_ICNS,
        bundle_identifier="app.lucidfocus.desktop",
        version="1.2.2",
        info_plist={
            "CFBundleName": "LucidFocus",
            "CFBundleDisplayName": "LucidFocus 明焦",
            "CFBundleShortVersionString": "1.2.2",
            "CFBundleVersion": "1.2.2",
            "CFBundleGetInfoString": "LucidFocus 1.2.2 — optical detail recovery",
            "LSMinimumSystemVersion": "11.0",
            "NSHighResolutionCapable": True,
            "NSSupportsAutomaticGraphicsSwitching": True,
            "LSApplicationCategoryType": "public.app-category.photography",
            "CFBundleDocumentTypes": [
                {
                    "CFBundleTypeName": "Image",
                    "CFBundleTypeRole": "Viewer",
                    "LSHandlerRank": "Alternate",
                    "LSItemContentTypes": ["public.image", "public.camera-raw-image"],
                }
            ],
        },
    )
