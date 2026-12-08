#!/usr/bin/env bash
# Build a portable LucidFocus directory on Linux (x86_64/arm64).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
PYTHON_BIN="${PYTHON_BIN:-python3.12}"
VERSION="$("$PYTHON_BIN" -c 'import pathlib,re; print(re.search(r"__version__ = \"([^\"]+)\"", pathlib.Path("lucidfocus/__init__.py").read_text()).group(1))')"
ARCH="$(uname -m)"

if [[ ! -x .venv/bin/python ]]; then
  "$PYTHON_BIN" -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install --upgrade pip wheel
python -m pip install -r requirements-build.txt

export QT_QPA_PLATFORM=offscreen
python tools/make_icon.py
unset QT_QPA_PLATFORM

mkdir -p .pyinstaller .tmp dist
export PYINSTALLER_CONFIG_DIR="$ROOT/.pyinstaller"
export TMPDIR="$ROOT/.tmp"
pyinstaller --noconfirm --clean LucidFocus.spec

BUNDLE="dist/LucidFocus"
if [[ ! -x "$BUNDLE/LucidFocus" ]]; then
  echo "Build failed: $BUNDLE/LucidFocus not found" >&2
  exit 1
fi
cp LICENSE THIRD_PARTY_NOTICES.md "$BUNDLE/"
[Desktop Entry]
Type=Application
Name=LucidFocus
Name[zh_CN]=明焦
Comment=Recover detail from softly focused photographs
Comment[zh_CN]=修复轻微失焦照片
Exec=sh -c '\$(dirname "\$0")/LucidFocus %F'
Icon=lucidfocus
Terminal=false
Categories=Graphics;Photography;
MimeType=image/jpeg;image/png;image/tiff;image/webp;image/heic;image/x-canon-cr2;image/x-canon-cr3;image/x-nikon-nef;image/x-sony-arw;image/x-adobe-dng;
EOF
cp assets/lucidfocus_icon.png "$BUNDLE/lucidfocus.png"

TAR="dist/LucidFocus-${VERSION}-linux-${ARCH}.tar.gz"
rm -f "$TAR"
tar -C dist -czf "$TAR" LucidFocus
echo
echo "Built:"
ls -lh "$BUNDLE/LucidFocus" "$TAR"
