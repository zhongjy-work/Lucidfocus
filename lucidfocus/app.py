"""Application bootstrap."""
from __future__ import annotations

import os
import sys
import traceback

from PySide6.QtCore import QEvent, QLocale, QSettings, Qt, Signal
from PySide6.QtWidgets import QApplication, QMessageBox

from . import __app_name__, __version__
from .i18n import Translator
from .ui import theme
from .ui.main_window import MainWindow


class LucidFocusApplication(QApplication):
    """QApplication that accepts files opened from Finder / Explorer."""

    fileOpened = Signal(str)

    def event(self, event):  # type: ignore[override]
        if event.type() == QEvent.FileOpen:
            path = event.file()
            if path:
                self.fileOpened.emit(path)
            return True
        return super().event(event)


def _initial_language(settings: QSettings) -> str:
    saved = settings.value("language", "")
    if saved in {"zh", "en"}:
        return str(saved)
    # Qt 6 no longer exposes QLocale.Taiwanese; checking the locale name keeps
    # this working for zh_CN, zh_TW, zh_HK and any future Qt enum changes.
    if QLocale.system().name().lower().startswith("zh"):
        return "zh"
    return "en"


def _install_excepthook() -> None:
    def hook(exc_type, exc, tb) -> None:
        text = "".join(traceback.format_exception(exc_type, exc, tb))
        print(text, file=sys.stderr)
        if QApplication.instance() is not None:
            QMessageBox.critical(None, "LucidFocus", str(exc))

    sys.excepthook = hook


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv if argv is None else argv)
    if sys.platform == "darwin":
        # Keep the native macOS menu bar and title bar conventions.
        os.environ.setdefault("QT_MAC_WANTS_LAYER", "1")
    QApplication.setApplicationName(__app_name__)
    QApplication.setApplicationVersion(__version__)
    QApplication.setOrganizationName("LucidFocus")
    QApplication.setOrganizationDomain("lucidfocus.app")
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    app = LucidFocusApplication(argv)
    app.setApplicationDisplayName(__app_name__)
    theme.apply_palette(app)
    app.setStyleSheet(theme.stylesheet())
    app.setWindowIcon(theme.app_icon())

    settings = QSettings("LucidFocus", "LucidFocus")
    translator = Translator(_initial_language(settings))
    _install_excepthook()

    startup_path = None
    for arg in argv[1:]:
        if not arg.startswith("-"):
            startup_path = arg
            break
    window = MainWindow(translator, startup_path)
    app.fileOpened.connect(window.load_path)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
