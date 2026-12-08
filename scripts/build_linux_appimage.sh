#!/usr/bin/env bash
# Optional: wrap the PyInstaller directory into an AppImage.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
if ! command -v appimagetool >/dev/null 2>&1; then
  echo "appimagetool is required: https://github.com/AppImage/AppImageKit/releases" >&2
  exit 1
fi
[[ -x dist/LucidFocus/LucidFocus ]] || { echo "Run scripts/build_linux.sh first" >&2; exit 1; }
APPDIR=".tmp/LucidFocus.AppDir"
rm -rf "$APPDIR"
mkdir -p "$APPDIR/usr/bin" "$APPDIR/usr/share/applications" "$APPDIR/usr/share/icons/hicolor/256x256/apps"
cp -R dist/LucidFocus/* "$APPDIR/usr/bin/"
cp assets/lucidfocus_icon.png "$APPDIR/usr/share/icons/hicolor/256x256/apps/lucidfocus.png"
cat > "$APPDIR/LucidFocus.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=LucidFocus
Name[zh_CN]=明焦
Comment=Recover detail from softly focused photographs
Comment[zh_CN]=修复轻微失焦照片
Exec=LucidFocus %F
Icon=lucidfocus
Terminal=false
Categories=Graphics;Photography;
EOF
cp "$APPDIR/LucidFocus.desktop" "$APPDIR/usr/share/applications/"
ln -sf usr/bin/LucidFocus "$APPDIR/AppRun"
ln -sf usr/share/icons/hicolor/256x256/apps/lucidfocus.png "$APPDIR/lucidfocus.png"
ARCH=x86_64 appimagetool "$APPDIR" "dist/LucidFocus-1.2.2-linux-x86_64.AppImage"
