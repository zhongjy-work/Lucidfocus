"""Bilingual UI strings (English / Simplified Chinese)."""
from __future__ import annotations

from typing import Any

LANGUAGES = ("en", "zh")

STRINGS: dict[str, dict[str, str]] = {
    # ------------------------------------------------------------------ app
    "app.name": {"en": "LucidFocus", "zh": "LucidFocus"},
    "app.name_zh": {"en": "明焦", "zh": "明焦"},
    "app.tagline": {
        "en": "Bring soft moments back into focus.",
        "zh": "让失焦的瞬间，重新清晰。",
    },
    "app.version": {"en": "Version", "zh": "版本"},
    "app.language": {"en": "Language", "zh": "语言"},
    "app.about": {"en": "About", "zh": "关于"},
    "app.help": {"en": "Help", "zh": "帮助"},
    "app.close": {"en": "Close", "zh": "关闭"},
    "app.cancel": {"en": "Cancel", "zh": "取消"},
    "app.got_it": {"en": "Got it", "zh": "知道了"},
    "app.ok": {"en": "OK", "zh": "确定"},

    # --------------------------------------------------------------- import
    "import.title": {"en": "Source", "zh": "源图片"},
    "import.open": {"en": "Open image", "zh": "打开图片"},
    "import.open_another": {"en": "Choose another", "zh": "更换图片"},
    "import.drop_title": {"en": "Drop a photo here", "zh": "将照片拖到这里"},
    "import.drop_hint": {
        "en": "or click to browse. Your files never leave this computer.",
        "zh": "或点击选择文件。所有处理均在本机完成。",
    },
    "import.browse": {"en": "Browse files", "zh": "浏览文件"},
    "import.formats_common": {
        "en": "JPEG · PNG · TIFF · WebP · HEIC · AVIF",
        "zh": "JPEG · PNG · TIFF · WebP · HEIC · AVIF",
    },
    "import.formats_raw": {
        "en": "RAW · CR2/CR3 · NEF · ARW · DNG · RAF · ORF · RW2 · PEF · SRW",
        "zh": "RAW · CR2/CR3 · NEF · ARW · DNG · RAF · ORF · RW2 · PEF · SRW",
    },
    "import.raw": {"en": "RAW", "zh": "RAW"},
    "import.dimensions": {"en": "Dimensions", "zh": "尺寸"},
    "import.file_size": {"en": "File size", "zh": "文件大小"},
    "import.format": {"en": "Format", "zh": "格式"},
    "import.camera": {"en": "Camera", "zh": "相机"},
    "import.lens": {"en": "Lens", "zh": "镜头"},
    "import.exposure": {"en": "Exposure", "zh": "曝光"},
    "import.aperture": {"en": "Aperture", "zh": "光圈"},
    "import.iso": {"en": "ISO", "zh": "感光度"},
    "import.focal": {"en": "Focal length", "zh": "焦距"},
    "import.metadata": {"en": "Capture", "zh": "拍摄信息"},
    "import.no_metadata": {"en": "No capture data", "zh": "无拍摄信息"},
    "import.replace": {"en": "Replace image", "zh": "替换图片"},
    "import.supported_title": {"en": "Supported input", "zh": "支持的输入格式"},
    "import.raw_note": {
        "en": "RAW files are developed with camera white balance at full resolution.",
        "zh": "RAW 文件使用相机白平衡，以完整分辨率解码。",
    },

    # ------------------------------------------------------------- analysis
    "analysis.title": {"en": "Analysis", "zh": "图像分析"},
    "analysis.waiting": {"en": "Waiting for an image", "zh": "等待载入图片"},
    "analysis.analyzing": {"en": "Analysing focus…", "zh": "正在分析对焦…"},
    "analysis.step_read": {"en": "Reading image data", "zh": "读取图像数据"},
    "analysis.step_focus": {"en": "Measuring edge acutance", "zh": "测量边缘锐度"},
    "analysis.step_spectrum": {"en": "Reading spatial frequencies", "zh": "分析空间频率"},
    "analysis.step_estimate": {"en": "Estimating optical blur", "zh": "估算光学模糊"},
    "analysis.step_verdict": {"en": "Checking recoverability", "zh": "判断可修复性"},
    "analysis.focus_score": {"en": "Focus score", "zh": "清晰度评分"},
    "analysis.out_of_100": {"en": "out of 100", "zh": "满分 100"},
    "analysis.verdict": {"en": "Verdict", "zh": "判定"},
    "analysis.blur_radius": {"en": "Estimated blur", "zh": "估算模糊"},
    "analysis.blur_type": {"en": "Blur type", "zh": "模糊类型"},
    "analysis.edge_quality": {"en": "Edge detail", "zh": "边缘细节"},
    "analysis.noise": {"en": "Noise", "zh": "噪点"},
    "analysis.confidence": {"en": "Confidence", "zh": "置信度"},
    "analysis.detail": {"en": "Details", "zh": "分析详情"},
    "analysis.hf": {"en": "High-frequency energy", "zh": "高频能量"},
    "analysis.edges": {"en": "Edges sampled", "zh": "采样边缘"},
    "analysis.span": {"en": "Blur span", "zh": "模糊跨度"},
    "analysis.scale_note": {
        "en": "Measured at {mp:.1f} MP working resolution.",
        "zh": "在 {mp:.1f} MP 工作分辨率下测量。",
    },
    "analysis.px": {"en": "px", "zh": "像素"},
    "analysis.seconds": {"en": "{s:.1f} s", "zh": "{s:.1f} 秒"},

    "analysis.confidence_value": {"en": "{v}%", "zh": "{v}%"},
    "analysis.borderline_notice": {
        "en": "Fine texture is partly gone. Raise strength in small steps and check the result at 1:1.",
        "zh": "部分微细节已经丢失。请小步提高修复强度，并在 1:1 视图下检查结果。",
    },
    "analysis.sharp_notice": {
        "en": "No significant blur was found. Restoration will apply a subtle clarity pass only.",
        "zh": "未发现明显模糊。修复将只进行轻微的清晰度增强。",
    },
    "analysis.rejected_notice": {
        "en": "Restoration is disabled to avoid amplifying noise or inventing detail.",
        "zh": "为避免放大噪点或虚构细节，修复功能已禁用。",
    },
    "analysis.low_detail_short": {
        "en": "Not enough edge detail to judge focus.",
        "zh": "边缘细节不足，无法判断对焦状态。",
    },
    "analysis.too_blurred_short": {
        "en": "Blur exceeds the safe recovery limit for this resolution.",
        "zh": "模糊程度超过该分辨率下的安全修复上限。",
    },
    "analysis.too_small_short": {
        "en": "Image is too small for reliable deconvolution.",
        "zh": "图片尺寸过小，无法可靠反卷积。",
    },
    "source.no_image": {"en": "No image loaded", "zh": "尚未载入图片"},
    "source.open_hint": {
        "en": "Open a photo or drag it anywhere in this window.",
        "zh": "打开照片，或将照片拖到窗口任意位置。",
    },
    "source.meta_sep": {"en": " · ", "zh": " · "},
    "source.dimensions_value": {"en": "{w} × {h}", "zh": "{w} × {h}"},
    "view.fit_value": {"en": "Fit", "zh": "适应"},
    "toast.saved": {"en": "Saved {name}", "zh": "已保存 {name}"},
    "toast.show": {"en": "Show", "zh": "查看"},
    "dialog.quit_title": {"en": "Processing is still running", "zh": "仍在处理中"},
    "dialog.quit_body": {
        "en": "Quit anyway? The current operation will be cancelled.",
        "zh": "仍要退出吗？当前操作将被取消。",
    },
    "dialog.save_title": {"en": "Export restored image", "zh": "导出修复结果"},
    "dialog.open_title": {"en": "Open image", "zh": "打开图片"},
    "dialog.overwrite_title": {"en": "Replace file?", "zh": "替换文件？"},
    "dialog.overwrite_body": {
        "en": "{name} already exists. Replace it?",
        "zh": "{name} 已存在，是否替换？",
    },
    "status.analysing_short": {"en": "Analysing…", "zh": "分析中…"},

    "menu.file": {"en": "File", "zh": "文件"},
    "menu.help": {"en": "Help", "zh": "帮助"},
    "action.open": {"en": "Open…", "zh": "打开…"},
    "action.export": {"en": "Export…", "zh": "导出…"},
    "action.quit": {"en": "Quit LucidFocus", "zh": "退出明焦"},
    "action.about": {"en": "About LucidFocus", "zh": "关于明焦"},
    "privacy.short": {"en": "100% local · nothing uploaded", "zh": "完全本地 · 不上传任何内容"},
    "source.local_note": {"en": "Developed at full resolution", "zh": "以完整分辨率解码"},
    "source.common_note": {"en": "Colour-managed to sRGB", "zh": "色彩管理至 sRGB"},
    "analysis.focus_word": {"en": "FOCUS", "zh": "清晰度"},

    "ai.title": {"en": "AI enhancement", "zh": "AI 增强"},
    "ai.badge_offline": {"en": "OFFLINE", "zh": "离线"},
    "ai.enable": {"en": "Enable AI detail reconstruction", "zh": "启用 AI 细节重建"},
    "ai.strength": {"en": "AI strength", "zh": "AI 强度"},
    "ai.hint": {
        "en": "Real-ESRGAN x4v3 · portrait priority · runs entirely offline",
        "zh": "Real-ESRGAN x4v3 · 人像优先 · 完全离线",
    },
    "ai.ready": {
        "en": "AI model ready · faces will be prioritised automatically",
        "zh": "AI 模型已就绪 · 将自动优先增强人脸",
    },
    "ai.disabled": {
        "en": "AI is off. Only the classical optical pipeline will run.",
        "zh": "AI 已关闭，仅运行传统光学修复。",
    },
    "ai.applied": {
        "en": "AI detail rebuilt in {s:.1f} s · {n} face(s) prioritised",
        "zh": "AI 细节重建完成，用时 {s:.1f} 秒 · 优先增强 {n} 张人脸",
    },
    "ai.applied_one": {
        "en": "AI detail rebuilt in {s:.1f} s · 1 face prioritised",
        "zh": "AI 细节重建完成，用时 {s:.1f} 秒 · 优先增强 1 张人脸",
    },
    "ai.applied_no_face": {
        "en": "AI detail rebuilt in {s:.1f} s",
        "zh": "AI 细节重建完成，用时 {s:.1f} 秒",
    },
    "ai.unavailable": {
        "en": "AI model unavailable. Reinstall the app or disable AI.",
        "zh": "AI 模型不可用。请重新安装应用，或关闭 AI 增强。",
    },
    "ai.face_badge": {"en": "PORTRAIT PRIORITY", "zh": "人像优先"},
    "ai.apply_hint": {
        "en": "After adjusting, click “Restore focus” below.",
        "zh": "调整后请点击下方“开始清晰化”。",
    },
    "restore.button_apply": {"en": "Apply changes", "zh": "应用更改"},
    "output.actions_title": {"en": "Apply & export", "zh": "应用与导出"},
    "ai.offline_note": {
        "en": "No image leaves this computer. Model weights are bundled.",
        "zh": "图片不会离开本机，模型权重已内置。",
    },

    "restore.ai_preparing": {"en": "Preparing AI model…", "zh": "正在准备 AI 模型…"},
    "restore.ai_searching_faces": {"en": "Detecting faces for priority enhancement…", "zh": "检测人脸并优先增强…"},
    "restore.ai_tiling": {"en": "Reconstructing detail with AI…", "zh": "AI 正在重建细节…"},
    "restore.ai_blending": {"en": "Blending AI detail safely…", "zh": "安全融合 AI 细节…"},
    "restore.ai_done": {"en": "AI detail complete", "zh": "AI 细节重建完成"},

    "export.ring_label": {"en": "EXPORT", "zh": "导出"},
    "export.progress_title": {"en": "Saving image", "zh": "正在保存图片"},
    "export.progress_body": {
        "en": "Rendering the full-resolution result and writing it to disk.",
        "zh": "正在渲染完整分辨率结果并写入磁盘。",
    },
    "export.complete": {"en": "Saved", "zh": "保存完成"},
    "export.complete_body": {
        "en": "Your restored image is ready.",
        "zh": "修复后的图片已保存。",
    },
    "export.complete_stage": {"en": "File written successfully", "zh": "文件写入成功"},
    "export.progress_info": {
        "en": "{format} · {w} × {h}",
        "zh": "{format} · {w} × {h}",
    },
    "export.progress_hint": {
        "en": "Keep the app open while the file is being written.",
        "zh": "写入文件期间请保持应用开启。",
    },
    "export.writing": {"en": "Writing file…", "zh": "正在写入文件…"},

    "view.preview_ai": {"en": "AI · PREVIEW", "zh": "AI · 预览"},
    "error.ai_title": {"en": "AI enhancement failed", "zh": "AI 增强失败"},
    "error.ai": {
        "en": "The built-in AI model could not run. The classical restoration is still available if you turn AI off.",
        "zh": "内置 AI 模型无法运行。关闭 AI 后仍可使用传统修复。",
    },

    "verdict.sharp": {"en": "Already sharp", "zh": "已经很清晰"},
    "verdict.recoverable": {"en": "Recoverable", "zh": "可以修复"},
    "verdict.borderline": {"en": "Borderline", "zh": "临界状态"},
    "verdict.unrecoverable": {"en": "Beyond repair", "zh": "无法可靠修复"},
    "verdict.low_detail": {"en": "Not assessable", "zh": "无法判定"},

    "verdict.sharp.body": {
        "en": "Focus is good. Only a subtle clarity pass is recommended.",
        "zh": "对焦良好，建议只做轻微的清晰度增强。",
    },
    "verdict.recoverable.body": {
        "en": "Mild optical blur detected. Detail can be safely reconstructed.",
        "zh": "检测到轻度光学模糊，\n可安全重建细节。",
    },
    "verdict.borderline.body": {
        "en": "Noticeable blur. Restoration can help, but some fine texture is already lost.",
        "zh": "存在明显模糊。修复会有帮助，但部分微细节已有损失。",
    },
    "verdict.unrecoverable.body": {
        "en": "This image is too soft to restore reliably without invented detail.",
        "zh": "图像过度模糊，无法在不虚构细节的前提下可靠修复。",
    },
    "verdict.low_detail.body": {
        "en": "There is not enough edge detail to judge focus. Try a photo with more texture.",
        "zh": "画面中缺少足够的边缘细节，无法判断对焦状态。请换一张纹理更丰富的照片。",
    },

    "blur.defocus": {"en": "Defocus", "zh": "失焦"},
    "blur.motion": {"en": "Motion", "zh": "运动模糊"},
    "blur.soft": {"en": "Optical softness", "zh": "光学偏软"},
    "blur.sharp": {"en": "In focus", "zh": "对焦准确"},
    "blur.unknown": {"en": "Unknown", "zh": "未知"},
    "level.low": {"en": "Low", "zh": "低"},
    "level.medium": {"en": "Medium", "zh": "中"},
    "level.high": {"en": "High", "zh": "高"},
    "level.none": {"en": "None", "zh": "无"},

    "reject.too_blurred.title": {
        "en": "This photo is beyond reliable repair",
        "zh": "这张照片超出可靠修复范围",
    },
    "reject.too_blurred.body": {
        "en": "Estimated blur is {radius:.1f} px, above the safe limit for this resolution "
              "({limit:.1f} px). Sharpening it would mostly amplify noise and create halos, "
              "so no restoration has been applied.",
        "zh": "估算模糊约为 {radius:.1f} 像素，超过该分辨率下的安全上限"
              "（{limit:.1f} 像素）。继续锐化只会放大噪点并产生光晕，因此未执行修复。",
    },
    "reject.too_blurred.hint": {
        "en": "For the best result, retake the photo with focus locked on the subject.",
        "zh": "建议重新拍摄，并将焦点锁定在主体上。",
    },
    "reject.low_detail.title": {
        "en": "Focus cannot be assessed",
        "zh": "无法判断对焦状态",
    },
    "reject.low_detail.body": {
        "en": "Only {edges} usable edges were found across the frame. A low-detail subject "
              "(sky, mist, smooth skin) can look soft without being out of focus.",
        "zh": "全画面仅找到 {edges} 条可用边缘。天空、雾气或光滑皮肤等低细节主体"
              "看起来偏软，但并不代表失焦。",
    },
    "reject.low_detail.hint": {
        "en": "Choose a photo that contains sharper texture or clear edges.",
        "zh": "请选择包含更清晰纹理或明确边缘的照片。",
    },
    "reject.too_small.title": {"en": "Image is too small", "zh": "图片尺寸过小"},
    "reject.too_small.body": {
        "en": "Images smaller than {min} px on the long edge do not contain enough detail "
              "for reliable deconvolution.",
        "zh": "长边小于 {min} 像素的图片没有足够的细节进行可靠的反卷积修复。",
    },

    # ------------------------------------------------------------ restoration
    "restore.title": {"en": "Restoration", "zh": "清晰化处理"},
    "restore.mode": {"en": "Blur model", "zh": "模糊模型"},
    "restore.mode_auto": {"en": "Auto", "zh": "自动"},
    "restore.mode_defocus": {"en": "Defocus", "zh": "失焦"},
    "restore.mode_motion": {"en": "Motion", "zh": "运动"},
    "restore.mode_enhance": {"en": "Enhance", "zh": "增强"},
    "restore.mode_auto_hint": {
        "en": "Uses the blur measured during analysis.",
        "zh": "使用分析阶段测得的模糊参数。",
    },
    "restore.defocus_hint": {
        "en": "Symmetric optical blur. Fine-tune the radius if auto-detection missed.",
        "zh": "对称光学模糊。如果自动检测不准确，可微调模糊半径。",
    },
    "restore.motion_hint": {
        "en": "Set the shutter path angle and length, then restore.",
        "zh": "设定快门运动的角度与长度，然后开始修复。",
    },
    "restore.enhance_hint": {
        "en": "Skips deconvolution and applies edge-aware micro-contrast only.",
        "zh": "跳过反卷积，仅进行边缘感知的微对比度增强。",
    },
    "restore.strength": {"en": "Restoration strength", "zh": "修复强度"},
    "restore.strength_value": {"en": "{v}%", "zh": "{v}%"},
    "restore.strength_hint": {
        "en": "Higher values recover more detail, with a greater risk of halos.",
        "zh": "数值越高恢复的细节越多，但产生光晕的风险也越高。",
    },
    "restore.detail": {"en": "Micro-contrast", "zh": "微对比度"},
    "restore.denoise": {"en": "Noise control", "zh": "噪点控制"},
    "restore.denoise_hint": {
        "en": "Suppresses sensor noise before deconvolution.",
        "zh": "在反卷积前抑制传感器噪点。",
    },
    "restore.advanced": {"en": "Advanced", "zh": "高级"},
    "restore.sigma": {"en": "Blur radius", "zh": "模糊半径"},
    "restore.motion_angle": {"en": "Motion angle", "zh": "运动角度"},
    "restore.motion_length": {"en": "Motion length", "zh": "运动长度"},
    "restore.deg": {"en": "°", "zh": "°"},
    "restore.auto_value": {"en": "Auto · {v:.1f} px", "zh": "自动 · {v:.1f} 像素"},
    "restore.preparing": {"en": "Preparing restoration…", "zh": "正在准备修复…"},
    "restore.denoising": {"en": "Controlling noise", "zh": "处理噪点"},
    "restore.deconvolving": {"en": "Reconstructing optical detail", "zh": "重建光学细节"},
    "restore.refining": {"en": "Refining micro-contrast", "zh": "优化微对比度"},
    "restore.resizing": {"en": "Resampling output", "zh": "调整输出尺寸"},
    "restore.button": {"en": "Restore focus", "zh": "开始清晰化"},
    "restore.button_again": {"en": "Apply again", "zh": "重新处理"},
    "restore.cancel": {"en": "Stop", "zh": "停止"},
    "restore.up_to_date": {"en": "Preview is up to date", "zh": "预览已更新"},
    "restore.stale": {
        "en": "Settings changed — restore to update the preview.",
        "zh": "参数已更改，请重新处理以更新预览。",
    },
    "restore.not_available": {
        "en": "Restoration is disabled for this image.",
        "zh": "此图片已禁用修复。",
    },
    "restore.preview_note": {
        "en": "Preview is processed at screen resolution. Export runs the full pipeline "
              "at {w} × {h}.",
        "zh": "预览按屏幕分辨率处理；导出时将以 {w} × {h} 运行完整流程。",
    },

    # ----------------------------------------------------------------- output
    "output.title": {"en": "Output", "zh": "输出"},
    "output.scale": {"en": "Output size", "zh": "输出尺寸"},
    "output.scale_value": {"en": "{v}%", "zh": "{v}%"},
    "output.dimensions": {"en": "Output", "zh": "输出尺寸"},
    "output.original": {"en": "Original", "zh": "原始尺寸"},
    "output.minimum": {"en": "Minimum allowed", "zh": "最小允许尺寸"},
    "output.downscale_warning": {
        "en": "Output will be smaller than the original. Slight downsampling can make the "
              "result look crisper and is applied before restoration.",
        "zh": "输出尺寸将小于原图。适度缩小可让结果看起来更锐利，缩小会在修复前完成。",
    },
    "output.original_note": {
        "en": "Full original resolution. No downsampling.",
        "zh": "保持原始分辨率，不缩小。",
    },
    "output.min_note": {
        "en": "The output long edge will never go below {min} px ({pct}% of the original).",
        "zh": "输出长边不会低于 {min} 像素（原图的 {pct}%）。",
    },
    "output.export_title": {"en": "Export", "zh": "导出"},
    "output.export_ready_full": {
        "en": "Renders the full pipeline at {w} × {h}.",
        "zh": "将以 {w} × {h} 运行完整处理流程。",
    },
    "output.format": {"en": "File format", "zh": "文件格式"},
    "output.quality": {"en": "Quality", "zh": "质量"},
    "output.quality_lossless": {"en": "Lossless", "zh": "无损"},
    "output.metadata": {"en": "Keep capture metadata", "zh": "保留拍摄元数据"},
    "output.export": {"en": "Export result", "zh": "导出结果"},
    "output.exporting": {"en": "Exporting…", "zh": "正在导出…"},
    "output.export_ready": {"en": "Restore first, then export.", "zh": "请先修复，再导出。"},
    "output.estimated": {"en": "Estimated output", "zh": "预计输出"},
    "output.saved": {"en": "Saved to {path}", "zh": "已保存至 {path}"},
    "output.open_folder": {"en": "Show in folder", "zh": "在文件夹中显示"},
    "output.export_failed": {"en": "Could not export image", "zh": "导出图片失败"},
    "output.overwrite": {"en": "Replace existing file?", "zh": "替换已有文件？"},
    "output.overwrite_body": {
        "en": "{name} already exists. Replace it?",
        "zh": "{name} 已存在，是否替换？",
    },
    "output.suffix": {"en": "_clear", "zh": "_clear"},

    # --------------------------------------------------------------- compare
    "view.original": {"en": "Original", "zh": "原图"},
    "view.split": {"en": "Split", "zh": "对比"},
    "view.restored": {"en": "Restored", "zh": "修复后"},
    "view.fit": {"en": "Fit", "zh": "适应"},
    "view.actual": {"en": "1:1", "zh": "1:1"},
    "view.actual_tip": {
        "en": "Inspect preview pixels 1:1. Export is rendered at full output resolution.",
        "zh": "按预览像素 1:1 检查；导出时按完整输出分辨率处理。",
    },
    "view.zoom_in": {"en": "Zoom in", "zh": "放大"},
    "view.zoom_out": {"en": "Zoom out", "zh": "缩小"},
    "view.hint": {
        "en": "Drag the divider to compare · Scroll to zoom · Drag to pan",
        "zh": "拖动分隔线对比 · 滚轮缩放 · 拖动平移",
    },
    "view.preview_badge": {"en": "PREVIEW", "zh": "预览"},
    "view.restored_badge": {"en": "RESTORED", "zh": "修复后"},
    "view.original_badge": {"en": "ORIGINAL", "zh": "原图"},
    "view.no_image_title": {"en": "See what was almost lost.", "zh": "找回差点丢失的细节。"},
    "view.no_image_sub": {
        "en": "Open a softly focused photo to measure its blur and rebuild optical detail.",
        "zh": "打开一张轻微失焦的照片，测量模糊程度并重建光学细节。",
    },
    "view.drop_active": {"en": "Release to open", "zh": "松开以打开"},

    # ----------------------------------------------------------------- status
    "status.ready": {"en": "Ready", "zh": "就绪"},
    "status.loading": {"en": "Loading image…", "zh": "正在载入图片…"},
    "status.analyzing": {"en": "Analysing focus…", "zh": "正在分析对焦…"},
    "status.analysed": {"en": "Analysis complete", "zh": "分析完成"},
    "status.restoring": {"en": "Restoring detail…", "zh": "正在重建细节…"},
    "status.restored": {"en": "Restoration complete in {s:.1f} s", "zh": "修复完成，用时 {s:.1f} 秒"},
    "status.exporting": {"en": "Writing {format} file…", "zh": "正在写入 {format} 文件…"},
    "status.exported": {"en": "Exported successfully", "zh": "导出成功"},
    "status.cancelled": {"en": "Cancelled", "zh": "已取消"},
    "status.error": {"en": "Something went wrong", "zh": "发生错误"},
    "status.local": {"en": "100% local · nothing uploaded", "zh": "完全本地 · 不上传任何内容"},

    # ---------------------------------------------------------------- errors
    "error.title": {"en": "Could not open image", "zh": "无法打开图片"},
    "error.unsupported": {
        "en": "This file type is not supported. Try JPEG, PNG, TIFF, WebP, HEIC/AVIF or a "
              "camera RAW file.",
        "zh": "不支持此文件类型。请尝试 JPEG、PNG、TIFF、WebP、HEIC/AVIF 或相机 RAW 文件。",
    },
    "error.missing": {"en": "The file no longer exists.", "zh": "文件已不存在。"},
    "error.decode": {
        "en": "The image data could not be decoded. It may be damaged or use an unsupported "
              "variant.",
        "zh": "无法解码图像数据。文件可能已损坏，或使用了不受支持的变体。",
    },
    "error.raw": {
        "en": "This RAW file could not be developed. Make sure it is a complete, uncorrupted "
              "camera file.",
        "zh": "无法解码此 RAW 文件。请确认文件完整且未损坏。",
    },
    "error.too_large": {
        "en": "This image is too large to process safely ({mp:.0f} MP). The limit is {limit} MP.",
        "zh": "图片过大，无法安全处理（{mp:.0f} 百万像素）。上限为 {limit} 百万像素。",
    },
    "error.unknown": {"en": "Unexpected error: {detail}", "zh": "意外错误：{detail}"},
    "error.export": {"en": "The result could not be written to disk. Check the destination folder and available space.", "zh": "无法将结果写入磁盘。请检查目标文件夹及可用空间。"},
    "error.export_title": {"en": "Could not export image", "zh": "无法导出图片"},
    "error.memory": {
        "en": "Not enough memory for this image. Close other apps or try a smaller photo.",
        "zh": "内存不足。请关闭其他应用，或尝试较小的照片。",
    },

    # ------------------------------------------------------------------ about
    "about.title": {"en": "About LucidFocus", "zh": "关于明焦"},
    "about.headline": {"en": "Optical detail, recovered.", "zh": "重建光学细节。"},
    "about.body": {
        "en": "LucidFocus analyses edge acutance to estimate optical blur, then applies "
              "detail-preserving Richardson–Lucy deconvolution and edge-aware micro-contrast. "
              "Everything runs offline on your machine.",
        "zh": "LucidFocus 通过边缘锐度分析估算光学模糊，再使用细节保护型 Richardson–Lucy "
              "反卷积与边缘感知微对比度进行重建。所有处理均在您的电脑上离线完成。",
    },
    "about.raw": {
        "en": "RAW development by LibRaw · image processing by OpenCV · interface by Qt",
        "zh": "RAW 解码：LibRaw · 图像处理：OpenCV · 界面：Qt",
    },
    "about.license": {
        "en": "Third-party components retain their own licenses.",
        "zh": "第三方组件遵循其各自的开源许可。",
    },
    "about.close": {"en": "Close", "zh": "关闭"},
    "about.tagline": {
        "en": "Made for photographers who would rather recover a moment than retake it.",
        "zh": "为更愿意找回瞬间、而不是重拍一次的人而做。",
    },

    # ------------------------------------------------------------------ misc
    "common.on": {"en": "On", "zh": "开"},
    "common.off": {"en": "Off", "zh": "关"},
    "common.auto": {"en": "Auto", "zh": "自动"},
    "common.reset": {"en": "Reset", "zh": "重置"},
    "common.learn_more": {"en": "Learn more", "zh": "了解更多"},
    "common.processing": {"en": "Processing", "zh": "处理中"},
    "common.done": {"en": "Done", "zh": "完成"},
    "common.raw_short": {"en": "RAW", "zh": "RAW"},
    "common.system": {"en": "System", "zh": "跟随系统"},
    "common.zh": {"en": "中文", "zh": "中文"},
    "common.en": {"en": "EN", "zh": "EN"},

    # --------------------------------------------------------------- tooltips
    "tip.open": {"en": "Open an image (Ctrl/Cmd + O)", "zh": "打开图片（Ctrl/Cmd + O）"},
    "tip.export": {"en": "Export the restored image (Ctrl/Cmd + S)", "zh": "导出修复结果（Ctrl/Cmd + S）"},
    "tip.language": {"en": "Switch interface language", "zh": "切换界面语言"},
    "tip.split": {"en": "Drag the divider to compare original and restored", "zh": "拖动分隔线对比原图与修复结果"},
    "tip.restore": {"en": "Run restoration with the current settings", "zh": "使用当前参数执行修复"},
    "tip.scale": {"en": "The output is never allowed below the stated minimum", "zh": "输出尺寸不会低于所标明的最小值"},
}


def tr(key: str, lang: str = "en", **kwargs: Any) -> str:
    """Translate *key* into *lang*, formatting named placeholders."""
    entry = STRINGS.get(key)
    if entry is None:
        return key
    text = entry.get(lang) or entry.get("en") or key
    if kwargs:
        try:
            return text.format(**kwargs)
        except (KeyError, ValueError):
            return text
    return text


class Translator:
    """Small observable translator used by the UI."""

    def __init__(self, lang: str = "en") -> None:
        self.lang = lang if lang in LANGUAGES else "en"
        self._listeners: list[Any] = []

    def __call__(self, key: str, **kwargs: Any) -> str:
        return tr(key, self.lang, **kwargs)

    def set_language(self, lang: str) -> None:
        if lang not in LANGUAGES or lang == self.lang:
            return
        self.lang = lang
        for fn in list(self._listeners):
            fn(lang)

    def on_change(self, fn: Any) -> None:
        self._listeners.append(fn)
