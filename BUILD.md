# 从源码编译 LucidFocus（macOS）

## 环境要求

- macOS 13 或更高版本
- Python **3.12**（Apple Silicon 用 arm64 版；Intel 用 x64 版）
- Xcode Command Line Tools：`xcode-select --install`
- 首次编译需要联网安装 Python 依赖

## 一条命令编译

在源码目录执行：

```bash
cd LucidFocus-1.2.2-source
export PYTHON_BIN="$(command -v python3.12)"
bash scripts/build_macos.sh
```

脚本会自动：

1. 创建 `.venv`
2. 安装 `requirements-build.txt`（含 ONNX Runtime、PySide6、OpenCV、LibRaw、HEIC 等）
3. 生成应用图标
4. 使用 PyInstaller 打包
5. 做 ad-hoc 签名
6. 生成 zip 包

产物：

```text
dist/LucidFocus.app
dist/LucidFocus-1.2.2-macOS-arm64.zip
```

如果构建环境允许创建磁盘映像，还会生成 `.dmg`；当前沙箱环境通常会跳过 DMG，只生成 zip。

## 手动编译（等价步骤）

```bash
cd LucidFocus-1.2.2-source
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip wheel
python -m pip install -r requirements-build.txt
QT_QPA_PLATFORM=offscreen python tools/make_icon.py
PYINSTALLER_CONFIG_DIR="$PWD/.pyinstaller" TMPDIR="$PWD/.tmp" \
  pyinstaller --noconfirm --clean LucidFocus.spec
codesign --force --deep --sign - dist/LucidFocus.app
ditto -c -k --norsrc --keepParent dist/LucidFocus.app \
  dist/LucidFocus-1.2.2-macOS-arm64.zip
```

## 运行与自检

```bash
dist/LucidFocus.app/Contents/MacOS/LucidFocus --version
dist/LucidFocus.app/Contents/MacOS/LucidFocus --selftest tests/data/face.jpg
```

预期输出包含：

```json
{"ok": true, "ai": true, "ai_faces": 1, ...}
```

## 常见问题

- `No module named onnxruntime`：确认装的是 Python 3.12，并重新执行 `pip install -r requirements-build.txt`。
- `codesign failed`：先执行 `xcode-select --install`，或确认当前用户有签名权限。
- `hdiutil: create failed`：只影响 DMG；zip 仍会生成。
- Apple Silicon 和 Intel 不能共用同一个 Python 构建；必须在目标架构上安装对应 Python。
- PyInstaller 不支持跨操作系统编译；Windows/Linux 请分别在对应系统执行 `scripts/build_windows.ps1` / `scripts/build_linux.sh`。
