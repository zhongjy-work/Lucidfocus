# LucidFocus · 明焦

**让失焦的瞬间，重新清晰。**  
A local, cross-platform tool for recovering detail from softly focused photographs.

[中文](#中文) · [English](#english)

![LucidFocus 中文界面](docs/screenshot-zh.png)

---

## 中文

### 这是什么

LucidFocus 是一个**完全离线**的桌面工具，面向轻微失焦、对焦不准、镜头偏软或轻度模糊的照片。它先判断模糊是否处于可修复范围，再用传统光学反卷积与可选的离线 AI 细节重建恢复清晰度；如果照片已经超出可靠修复范围，会明确拒绝，而不是无限制地生成不存在的纹理。

它不会上传图片，不需要联网，不依赖云端服务。

### 主要功能

- **多种输入格式**：JPEG、PNG、TIFF、WebP、BMP、GIF、HEIC/HEIF、AVIF，以及相机 RAW（CR2、CR3、NEF、ARW、DNG、RAF、ORF、RW2、PEF、SRW 等，取决于 LibRaw 支持范围）。
- **先分析，再修复**：输出清晰度评分、估算模糊半径、模糊类型、边缘细节、噪点与置信度。
- **可靠拒绝**：当估算模糊超过该分辨率的安全上限，或画面缺少足够边缘、无法判断对焦时，弹窗说明原因并禁用修复。
- **细节保护型反卷积**：在线性光下进行 Richardson–Lucy 反卷积，配合局部包络抑制光晕、边缘感知微对比度和自适应降噪。
- **AI 细节重建（v1.2 新增）**：内置 Real-ESRGAN x4v3（ONNX，约 5 MB），完全离线运行；使用 ONNX Runtime，macOS 优先 CoreML，其他平台自动回退 CPU。
- **人像优先**：YuNet 自动检测人脸，在脸部区域提高 AI 细节融合权重，但不替换五官、不做生成式换脸。
- **文字/通用细节**：对高密度边缘区域（文字、织物、树叶等）自适应提高 AI 融合权重。
- **AI 强度可调**：可完全关闭，或按 0–100% 控制 AI 与原始结构的比例；AI 结果经过高频残差提取、局部差值限幅和安全混合。
- **运动模糊模型（高级）**：可手动指定快门运动角度与长度，适用于轻度拖影。
- **修复前后对比**：分屏拖动对比、滚轮缩放、拖动平移、1:1 像素检查。
- **导出进度环**：保存时弹出绿色圆形进度环，显示 AI 重建、完整分辨率渲染和文件写入阶段。
- **macOS 原生退出**：顶部应用菜单提供“退出明焦”（⌘Q）。
- **更明确的参数应用**：AI 强度下方提示需点击底部“开始清晰化”；参数改动后按钮变为“应用更改”。
- **输出尺寸透明可控**：允许缩小到原图的 80%–100%，但长边绝不小于 800 px；输出尺寸、最小允许尺寸和缩小提示始终可见。
- **双语界面**：中文 / English 即时切换并记忆选择。
- **元数据**：JPEG/TIFF/PNG/WebP 输出会尽量保留 EXIF、ICC 和 DPI；RAW 会重建常用拍摄参数。
- **完全离线**：图片只在本机内存和磁盘中处理。

### 界面

| 分析结果 | 超范围拒绝 |
| --- | --- |
| ![中文界面](docs/screenshot-zh.png) | ![拒绝提示](docs/screenshot-reject-zh.png) |

English interface:

![English interface](docs/screenshot-en.png)

Demo portrait: Commodore Grace M. Hopper, U.S. Navy — public domain. The source
photo was softened deliberately to demonstrate restoration; no image shown in
the screenshots is bundled with the application.

演示人像：美国海军 Grace M. Hopper 准将，公有领域。原图经过刻意柔化以展示修复效果；
截图中的照片不会随应用程序分发。

### 快速开始（macOS）

1. 解压 `LucidFocus-1.2.2-macOS-arm64.zip`。
2. 将 `LucidFocus.app` 拖入“应用程序”文件夹（可选）。
3. 双击打开。首次打开若被 Gatekeeper 拦截，请右键点击 App → **打开**，或在终端执行：

   ```bash
   xattr -dr com.apple.quarantine /Applications/LucidFocus.app
   ```

当前随包提供的是 **Apple Silicon（arm64）** 版本，已在 macOS 15 上验证。v1.2 的 AI 功能需要 ONNX Runtime；模型权重已内置，不需要联网下载。Intel Mac、Windows 和 Linux 可通过下方构建脚本或 GitHub Actions 生成对应版本。

### 编译说明

完整编译步骤见 [BUILD.md](BUILD.md)。最短命令：

```bash
export PYTHON_BIN="$(command -v python3.12)"
bash scripts/build_macos.sh
```

### 从源码运行

要求 Python 3.11–3.12（推荐 3.12）。

```bash
python3.12 -m venv .venv
source .venv/bin/activate           # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

无界面自检：

```bash
python main.py --selftest path/to/photo.cr2
python main.py --version
```

### 构建免安装版本

```bash
# macOS (arm64 / x64)
bash scripts/build_macos.sh

# Linux x86_64
bash scripts/build_linux.sh

# Windows x64（PowerShell）
powershell -ExecutionPolicy Bypass -File scripts/build_windows.ps1
```

构建基于 PyInstaller，产物在 `dist/` 下：

- macOS：`dist/LucidFocus.app`、`.zip`（构建环境允许时另生成 `.dmg`）；v1.2 含 AI 模型，App 约 300 MB、下载包约 100–130 MB
- Windows：`dist/LucidFocus/LucidFocus.exe`、`.zip`
- Linux：`dist/LucidFocus/LucidFocus`、`.tar.gz`

PyInstaller 不能跨操作系统编译。Windows 和 Linux 包需要分别在对应系统上构建；仓库内已提供 GitHub Actions 矩阵工作流 `.github/workflows/build.yml`。

### 处理逻辑

1. **解码**：普通格式经 Pillow 解码并做 ICC → sRGB 色彩管理；RAW 由 LibRaw（rawpy）以相机白平衡、全分辨率显影。
2. **分析**（工作分辨率上限 12 MP）：
   - 对强边缘做非极大值抑制，采样边缘法向亮度剖面；
   - 用 25%–75% 过渡宽度估计高斯等效模糊半径；
   - 用多尺度频谱能量、Tenengrad、噪声和边缘密度交叉校验；
   - 无足够阶跃边缘时使用频谱衰减作为保守回退。
3. **安全阈值**：可修复模糊上限为 `clamp(短边 × 0.6%, 4.5 px, 12 px)`。超过上限标记为“无法可靠修复”，不执行反卷积。
4. **重建**：
   - 若缩小输出，先在线性光下用 Lanczos 重采样到目标尺寸，再按比例缩放 PSF；
   - **先运行 AI 细节重建**（可选）：按目标像素数把输入降到工作尺度，分块执行 Real-ESRGAN x4，再缩回原输出尺寸；YuNet 检测人脸，脸部与高密度边缘区域获得更高融合权重；
   - 只提取 AI 结果的高频细节，并以最大 ±0.18 的局部差值限幅融合，保留原始构图、曝光和肤色；
   - 对亮度通道执行迭代 Richardson–Lucy 反卷积；AI 开启时自动降低传统反卷积强度，避免“双重过锐”；
   - 用 3×3 局部包络限制过冲，抑制边缘光晕；
   - 以边缘/噪声掩膜叠加微对比度；
   - 通过亮度增益保留原始色度，最后回到 sRGB。
5. **尺寸约束**：输出长边最小值为 `max(800, 原图长边 × 80%)`，且不超过原图。界面会同时显示原图尺寸、输出尺寸、最小允许尺寸和缩小警示。

### 输出尺寸规则

| 原图长边 | 最小输出长边 | 说明 |
| ---: | ---: | --- |
| 6000 px | 4800 px | 80% |
| 2400 px | 1920 px | 80% |
| 900 px | 800 px | 800 px 下限生效（88.9%） |
| 600 px | 600 px | 不缩小 |

默认输出 100%，只有用户主动选择缩小时才会改变尺寸。工具不会放大图片来假装恢复细节。

### 适用与不适用

**适合**：轻微失焦、对焦略偏、镜头偏软、轻度手抖、压缩前细节尚存的照片。

**不适合**：严重失焦、主体完全糊成色块、长曝光拖影、极端噪点、严重过曝/死黑、低分辨率截图。此时工具会拒绝或提示只能部分恢复。

细节一旦在光学阶段丢失，就无法被“无损还原”。LucidFocus 的设计目标是**恢复仍可恢复的对比度与边缘结构**，而不是生成不存在的物体或纹理。

AI 模式会重建部分高频纹理，可能补出原图没有的细小纹理（尤其头发、织物、文字边缘）。因此它默认采用安全混合，可随时关闭；导出前请用 1:1 对比检查。

### 测试

```bash
python -m unittest discover -s tests -v
```

覆盖模糊分级、拒绝逻辑、输出尺寸下限、反卷积清晰度提升、AI 人脸检测与推理、AI 零强度旁路、alpha 通道、16 位灰度、EXIF 保留和导出回读。

### 隐私

- 不联网、不上传、不调用云 API。
- 不包含遥测。
- 设置仅保存在本机 `QSettings` 中（语言、最近目录、输出格式等）。

### 许可证

本项目以 **GNU GPL v3.0 or later** 发布，详见 [LICENSE](LICENSE)。选择 GPL 是因为分发包内含的 HEIC/HEIF 编解码链包含 GPL 组件；如果你需要在闭源产品中使用，请替换或另行授权相关编解码库。

第三方组件及许可证见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。本项目不提供任何担保。

---

## English

### What it is

LucidFocus is a fully offline desktop utility for photographs that are slightly out of focus, front/back focused, or softened by the lens. It measures blur first, refuses images that are beyond reliable recovery, and reconstructs detail with detail-preserving deconvolution instead of generative “detail invention”.

No uploads. No cloud. No telemetry.

### Features

- **Broad input support**: JPEG, PNG, TIFF, WebP, BMP, GIF, HEIC/HEIF, AVIF and camera RAW (CR2, CR3, NEF, ARW, DNG, RAF, ORF, RW2, PEF, SRW and more via LibRaw).
- **Analysis before restoration**: focus score, estimated blur radius, blur type, edge detail, noise and confidence.
- **Honest rejection**: if blur exceeds the resolution-dependent safe limit, or there are too few edges to make a judgement, LucidFocus explains why and disables restoration.
- **Detail-preserving restoration**: linear-light Richardson–Lucy deconvolution, local-envelope ringing suppression, edge-aware micro-contrast and adaptive noise control.
- **AI detail reconstruction (v1.2)**: bundled Real-ESRGAN x4v3 ONNX model (~5 MB), fully offline, ONNX Runtime with CoreML on macOS and CPU fallback elsewhere.
- **Portrait priority**: YuNet face detection raises the AI detail blend on faces without replacing facial identity.
- **Text and general detail**: dense-edge regions automatically receive a little more AI texture.
- **Adjustable AI strength**: 0–100%, fully disableable; high-frequency-only transfer with local difference clamping.
- **Motion model (advanced)**: manual shutter-path angle and length for mild motion blur.
- **Before/after comparison**: draggable split, wheel zoom, pan, and 1:1 inspection.
- **Export progress ring**: a mint circular progress dialog covers AI reconstruction, full-resolution rendering and file writing.
- **Native macOS quit**: “Quit LucidFocus” (⌘Q) in the application menu.
- **Transparent output sizing**: 80–100% output scale with a hard 800 px long-edge floor; original size, output size and minimum are always visible.
- **Bilingual UI**: Chinese / English, switchable at runtime and remembered.
- **Metadata**: EXIF, ICC and DPI are preserved where possible; common capture tags are rebuilt for RAW.
- **Offline by design**.

### Run

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

### Build a standalone app

```bash
bash scripts/build_macos.sh       # macOS
bash scripts/build_linux.sh       # Linux
powershell -File scripts/build_windows.ps1   # Windows
```

PyInstaller builds must be produced on their target operating system. The included GitHub Actions workflow builds macOS (arm64/x64), Windows x64 and Linux x64 artifacts.

### How it works

1. Decode with Pillow + LittleCMS (common formats) or LibRaw (RAW).
2. Estimate optical blur from the 25–75% width of strong edge profiles, cross-checked with spectral falloff, Tenengrad and noise.
3. Apply a safe limit of `clamp(short_edge × 0.6%, 4.5 px, 12 px)`. Above that, restoration is disabled.
4. Downsample first when requested. If AI is enabled, run tiled Real-ESRGAN x4 at a reduced working scale, use YuNet face boxes and an edge-density mask for local priority, then transfer only the high-frequency AI detail with a clamped residual. Finally run Richardson–Lucy deconvolution on luminance in linear light with reduced strength, limit overshoot, add edge-aware micro-contrast, and preserve chroma.
5. Enforce a minimum output long edge of `max(800, original_long_edge × 80%)`, never above the original.

### Limits

LucidFocus restores contrast and edge structure that still exist in the capture. The optional AI model can reconstruct plausible texture that was not present, especially around hair, fabric and text; it is blended conservatively and can be disabled. It never replaces faces or performs generative face swapping. Severe defocus, long motion trails, heavy noise, clipped highlights and low-resolution screenshots cannot be recovered reliably.

### License

GPL-3.0-or-later. See [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). The GPL choice is required by the bundled HEIC/HEIF codec chain; replace those libraries if you need a permissive or proprietary distribution.
