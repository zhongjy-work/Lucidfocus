"""Background workers keeping the interface responsive during heavy processing."""
from __future__ import annotations

import traceback
from pathlib import Path

from PySide6.QtCore import QThread, Signal

from ..core.ai_restore import AIUnavailable
from ..core.analysis import analyze
from ..core.image_io import ImageLoadError, export_image, load_image
from ..core.models import (AnalysisResult, ExportSettings, LoadedImage,
                          RestoreSettings, RestoredImage)
from ..core.restore import restore_image


class CancelledError(Exception):
    pass


class _BaseWorker(QThread):
    progress = Signal(str, float)
    failed = Signal(str, str, object)
    succeeded = Signal(object)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._cancelled = False

    def cancel(self) -> None:
        self._cancelled = True

    def _check_cancel(self) -> None:
        if self._cancelled:
            raise CancelledError()

    def _publish(self, key: str, value: float) -> None:
        self._check_cancel()
        self.progress.emit(key, max(0.0, min(1.0, value)))

    def run(self) -> None:  # pragma: no cover - thread entry
        try:
            result = self._run()
            if not self._cancelled:
                self.succeeded.emit(result)
        except CancelledError:
            self.failed.emit("cancelled", "", {})
        except AIUnavailable as exc:
            self.failed.emit("ai", str(exc), {})
        except ImageLoadError as exc:
            self.failed.emit(exc.code, exc.detail, exc.params)
        except MemoryError as exc:
            self.failed.emit("memory", str(exc), {})
        except Exception as exc:  # noqa: BLE001 - surface a readable UI error
            traceback.print_exc()
            self.failed.emit("unknown", str(exc), {})

    def _run(self):
        raise NotImplementedError


class LoadAnalyzeWorker(_BaseWorker):
    loaded = Signal(object)
    analysed = Signal(object)

    def __init__(self, path: str | Path, parent=None) -> None:
        super().__init__(parent)
        self.path = Path(path)

    def _run(self):
        image = load_image(self.path, lambda key, v: self._publish(key, v * 0.34))
        self.loaded.emit(image)
        self._publish("status.analyzing", 0.40)
        result = analyze(image, lambda key, v: self._publish(key, 0.40 + v * 0.60))
        self.analysed.emit(result)
        return result


class PreviewWorker(_BaseWorker):
    def __init__(self, image: LoadedImage, analysis: AnalysisResult,
                 settings: RestoreSettings, parent=None) -> None:
        super().__init__(parent)
        self.image = image
        self.analysis = analysis
        self.settings = settings

    def _run(self):
        return restore_image(self.image, self.analysis, self.settings,
                             progress=self._publish, preview=True,
                             should_cancel=self._check_cancel)


class ExportWorker(_BaseWorker):
    def __init__(self, image: LoadedImage, analysis: AnalysisResult,
                 restore_settings: RestoreSettings, export_settings: ExportSettings,
                 destination: Path, preview_result: RestoredImage | None = None,
                 parent=None) -> None:
        super().__init__(parent)
        self.image = image
        self.analysis = analysis
        self.restore_settings = restore_settings
        self.export_settings = export_settings
        self.destination = destination
        self.preview_result = preview_result

    def _run(self):
        # Always re-run at full output resolution; the preview is only a proxy.
        restored = restore_image(
            self.image, self.analysis, self.restore_settings,
            progress=lambda key, v: self._publish(key, v * 0.82), preview=False,
            should_cancel=self._check_cancel)
        self._publish("status.exporting", 0.86)
        self._publish("export.writing", 0.90)
        try:
            path = export_image(restored, self.image, self.export_settings,
                                self.destination)
        except Exception as exc:
            raise ImageLoadError("export", str(exc)) from exc
        self._publish("status.exported", 1.0)
        return path
