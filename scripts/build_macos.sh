#!/usr/bin/env bash
# Build a self-contained LucidFocus.app on macOS.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
PYTHON_BIN="${PYTHON_BIN:-python3.12}"
VERSION="$("$PYTHON_BIN" -c 'import pathlib,re; print(re.search(r"__version__ = \"([^\"]+)\"", pathlib.Path("lucidfocus/__init__.py").read_text()).group(1))')"
ARCH="$(uname -m)"
case "$ARCH" in
  arm64) ARCH_LABEL="arm64" ;;
  x86_64) ARCH_LABEL="x64" ;;
  *) ARCH_LABEL="$ARCH" ;;
esac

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

APP="dist/LucidFocus.app"
if [[ ! -d "$APP" ]]; then
  echo "Build failed: $APP not found" >&2
  exit 1
fi
# Ad-hoc signing is enough for local use; set CODESIGN_IDENTITY for Developer ID.
if [[ -n "${CODESIGN_IDENTITY:-}" ]]; then
  codesign --force --deep --options runtime --timestamp \
    --sign "$CODESIGN_IDENTITY" "$APP"
else
  codesign --force --deep --sign - "$APP"
fi
xattr -cr "$APP" 2>/dev/null || true

ZIP="dist/LucidFocus-${VERSION}-macOS-${ARCH_LABEL}.zip"
rm -f "$ZIP"
ditto -c -k --norsrc --keepParent "$APP" "$ZIP"

# A simple drag-to-Applications DMG.
DMG="dist/LucidFocus-${VERSION}-macOS-${ARCH_LABEL}.dmg"
rm -f "$DMG"
rm -rf .tmp/dmg
mkdir -p .tmp/dmg
cp -R "$APP" .tmp/dmg/
ln -s /Applications .tmp/dmg/Applications
if hdiutil create -volname "LucidFocus" -srcfolder .tmp/dmg -ov -format UDZO "$DMG" >/dev/null; then
  :
else
  echo "Note: DMG creation is unavailable here; the ZIP is ready to distribute." >&2
  rm -f "$DMG"
fi

echo
echo "Built:"
ls -lh "$APP" "$ZIP"
[[ -f "$DMG" ]] && ls -lh "$DMG" || true
