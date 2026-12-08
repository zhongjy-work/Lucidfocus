"""Visual language: palette, typography, icons and Qt stylesheet."""
from __future__ import annotations


from PySide6.QtCore import QByteArray, Qt, QUrl
from PySide6.QtGui import (QColor, QFont, QFontDatabase, QIcon, QPainter,
                           QPalette, QPixmap)
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QApplication

from ..core.utils import resource_path

# --------------------------------------------------------------------- palette
BG = "#080E11"
BG_DEEP = "#060B0D"
SURFACE = "#0F181C"
SURFACE_2 = "#142127"
SURFACE_3 = "#192A31"
BORDER = "#1E3037"
BORDER_HI = "#2B454D"
TEXT = "#E9F4F1"
TEXT_SOFT = "#B7CBC8"
MUTED = "#7F9899"
MUTED_2 = "#5D7476"
ACCENT = "#63E6C4"
ACCENT_HI = "#8BF7D9"
ACCENT_DARK = "#1B9C84"
INK = "#05201B"
WARN = "#F0B86E"
DANGER = "#FF7F84"
INFO = "#79C7FF"
PURPLE = "#B49CFF"

FONT_STACK = ["SF Pro Text", "SF Pro Display", "PingFang SC", "Segoe UI Variable",
              "Segoe UI", "Microsoft YaHei UI", "Noto Sans CJK SC", "Noto Sans",
              "Helvetica Neue", "Arial"]


def pick_font() -> QFont:
    available = set(QFontDatabase.families())
    families = [f for f in FONT_STACK if f in available]
    if not families:
        families = ["Sans Serif"]
    font = QFont()
    font.setFamilies(families)
    font.setPointSizeF(10.5)
    font.setStyleStrategy(QFont.PreferAntialias)
    return font


def apply_palette(app: QApplication) -> None:
    app.setStyle("Fusion")
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(BG))
    palette.setColor(QPalette.WindowText, QColor(TEXT))
    palette.setColor(QPalette.Base, QColor(SURFACE))
    palette.setColor(QPalette.AlternateBase, QColor(SURFACE_2))
    palette.setColor(QPalette.ToolTipBase, QColor(SURFACE_3))
    palette.setColor(QPalette.ToolTipText, QColor(TEXT))
    palette.setColor(QPalette.Text, QColor(TEXT))
    palette.setColor(QPalette.Button, QColor(SURFACE_2))
    palette.setColor(QPalette.ButtonText, QColor(TEXT))
    palette.setColor(QPalette.BrightText, QColor("#FFFFFF"))
    palette.setColor(QPalette.Highlight, QColor(ACCENT_DARK))
    palette.setColor(QPalette.HighlightedText, QColor("#FFFFFF"))
    palette.setColor(QPalette.Link, QColor(ACCENT))
    palette.setColor(QPalette.PlaceholderText, QColor(MUTED_2))
    palette.setColor(QPalette.Disabled, QPalette.Text, QColor(MUTED_2))
    palette.setColor(QPalette.Disabled, QPalette.ButtonText, QColor(MUTED_2))
    palette.setColor(QPalette.Disabled, QPalette.WindowText, QColor(MUTED_2))
    app.setPalette(palette)
    app.setFont(pick_font())


# ----------------------------------------------------------------------- icons
_ICONS: dict[str, str] = {
    "folder": '<path d="M3.5 7.2a2 2 0 0 1 2-2h4l2 2h7a2 2 0 0 1 2 2v8.6a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z"/>',
    "image": '<rect x="3" y="4" width="18" height="16" rx="2.5"/><circle cx="8.5" cy="9.5" r="1.6"/><path d="m4 17 4.8-4.6a1.5 1.5 0 0 1 2 0L16 17"/><path d="m13.5 14.5 1.7-1.6a1.5 1.5 0 0 1 2 0L21 16.5"/>',
    "sparkle": '<path d="m12 3 1.9 5.2L19 10l-5.1 1.8L12 17l-1.9-5.2L5 10l5.1-1.8z"/><path d="M18.5 16.5 19.3 19l2.2.8-2.2.8-.8 2.4-.8-2.4-2.2-.8 2.2-.8z"/>',
    "download": '<path d="M12 3.5v12"/><path d="m7.5 11 4.5 4.5L16.5 11"/><path d="M4 18.5v1a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-1"/>',
    "eye": '<path d="M2.5 12S6 5.8 12 5.8 21.5 12 21.5 12 18 18.2 12 18.2 2.5 12 2.5 12z"/><circle cx="12" cy="12" r="3"/>',
    "split": '<rect x="3" y="4" width="18" height="16" rx="2.4"/><path d="M12 4v16"/><path d="M6.8 9.2h2.4M6.8 12h2.4M14.8 9.2h2.4M14.8 12h2.4"/>',
    "compare": '<path d="M4 5.5h6v13H4z"/><path d="M14 5.5h6v13h-6z"/><path d="M12 3v18"/>',
    "zoom_in": '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m15.4 15.4 4.6 4.6"/><path d="M10.5 7.8v5.4M7.8 10.5h5.4"/>',
    "zoom_out": '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m15.4 15.4 4.6 4.6"/><path d="M7.8 10.5h5.4"/>',
    "fit": '<path d="M9 4H5.5A1.5 1.5 0 0 0 4 5.5V9"/><path d="M15 4h3.5A1.5 1.5 0 0 1 20 5.5V9"/><path d="M9 20H5.5A1.5 1.5 0 0 1 4 18.5V15"/><path d="M15 20h3.5a1.5 1.5 0 0 0 1.5-1.5V15"/>',
    "one": '<path d="M9 8.5 11 7v10"/><path d="M15.5 7h1v10h-1"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 10.6V17"/><circle cx="12" cy="7.6" r=".9" fill="currentColor" stroke="none"/>',
    "help": '<circle cx="12" cy="12" r="9"/><path d="M9.6 9.1a2.5 2.5 0 1 1 3.3 2.4c-.8.3-1.1.9-1.1 1.7v.4"/><circle cx="11.8" cy="16.5" r=".9" fill="currentColor" stroke="none"/>',
    "check": '<path d="m5 12.5 4.2 4.2L19 7"/>',
    "alert": '<path d="M12 4 21 20H3z"/><path d="M12 9.5v5"/><circle cx="12" cy="17.3" r=".9" fill="currentColor" stroke="none"/>',
    "lock": '<rect x="5" y="10" width="14" height="10" rx="2"/><path d="M8 10V7.5a4 4 0 0 1 8 0V10"/>',
    "globe": '<circle cx="12" cy="12" r="9"/><path d="M3.5 12h17"/><path d="M12 3a14 14 0 0 1 0 18"/><path d="M12 3a14 14 0 0 0 0 18"/>',
    "close": '<path d="m6 6 12 12M18 6 6 18"/>',
    "chevron_down": '<path d="m7 10 5 5 5-5"/>',
    "chevron_right": '<path d="m10 7 5 5-5 5"/>',
    "reset": '<path d="M4.5 10a8 8 0 1 1 1.2 6.3"/><path d="M4.2 4.8V10h5.2"/>',
    "external": '<path d="M14 4h6v6"/><path d="M20 4 11 13"/><path d="M18 14.5v4A1.5 1.5 0 0 1 16.5 20h-11A1.5 1.5 0 0 1 4 18.5v-11A1.5 1.5 0 0 1 5.5 6h4"/>',
    "aperture": '<circle cx="12" cy="12" r="9"/><path d="m14.3 3.8-5 8.6"/><path d="M21 9.5H12"/><path d="m17.5 19-4.5-7.8"/><path d="m3 9.5 4.5 7.8"/><path d="M6.5 5 11 12.8"/><path d="M9.7 21.2 14.7 12.6"/>',
    "camera": '<path d="M4 8.5h3l1.3-2h7.4L17 8.5h3a1 1 0 0 1 1 1V18a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V9.5a1 1 0 0 1 1-1z"/><circle cx="12" cy="13" r="3.4"/>',
    "sliders": '<path d="M4 7h7M15 7h5M4 17h5M13 17h7"/><circle cx="13" cy="7" r="2"/><circle cx="11" cy="17" r="2"/>',
    "focus": '<path d="M4 9V5.5A1.5 1.5 0 0 1 5.5 4H9"/><path d="M15 4h3.5A1.5 1.5 0 0 1 20 5.5V9"/><path d="M20 15v3.5a1.5 1.5 0 0 1-1.5 1.5H15"/><path d="M9 20H5.5A1.5 1.5 0 0 1 4 18.5V15"/><circle cx="12" cy="12" r="3"/>',
}


def icon(name: str, color: str = MUTED, size: int = 18) -> QIcon:
    svg = _ICONS.get(name, _ICONS["info"]).replace("currentColor", color)
    body = (f'<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" '
            f'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.7" '
            f'stroke-linecap="round" stroke-linejoin="round">{svg}</svg>')
    renderer = QSvgRenderer(QByteArray(body.encode("utf-8")))
    dpr = 2
    pix = QPixmap(size * dpr, size * dpr)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.Antialiasing, True)
    renderer.render(painter)
    painter.end()
    pix.setDevicePixelRatio(dpr)
    return QIcon(pix)


def logo_pixmap(size: int = 40) -> QPixmap:
    path = resource_path("assets", "lucidfocus_icon.png")
    if path.exists():
        pix = QPixmap(str(path))
        if not pix.isNull():
            pix = pix.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            return pix
    # Fallback: a simple aperture glyph rendered on a dark rounded tile.
    pix = QPixmap(size, size)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing, True)
    p.setBrush(QColor(SURFACE_3))
    p.setPen(Qt.NoPen)
    p.drawRoundedRect(0, 0, size, size, size * 0.24, size * 0.24)
    from PySide6.QtCore import QRect
    inner = int(size * 0.66)
    icon("aperture", ACCENT, inner).paint(p, QRect(int(size * 0.17), int(size * 0.17),
                                                   inner, inner))
    p.end()
    return pix


def app_icon() -> QIcon:
    icns = resource_path("assets", "LucidFocus.icns")
    png = resource_path("assets", "lucidfocus_icon.png")
    result = QIcon()
    if icns.exists():
        result.addFile(str(icns))
    if png.exists():
        result.addFile(str(png))
    return result


# ----------------------------------------------------------------- stylesheet
def stylesheet() -> str:
    chevron = QUrl.fromLocalFile(
        str(resource_path("assets", "chevron_down.png"))).toString()
    check = QUrl.fromLocalFile(
        str(resource_path("assets", "check_dark.png"))).toString()
    return f"""
    * {{
        outline: none;
    }}
    QWidget {{
        color: {TEXT};
        font-size: 13px;
        selection-background-color: {ACCENT_DARK};
        selection-color: #FFFFFF;
    }}
    QWidget#AppRoot {{
        background: {BG};
    }}
    QWidget#Header {{
        background: transparent;
    }}
    QWidget#Footer {{
        background: {BG_DEEP};
        border-top: 1px solid {BORDER};
    }}
    QFrame#Card {{
        background: {SURFACE};
        border: 1px solid {BORDER};
        border-radius: 16px;
    }}
    QFrame#Inset {{
        background: {SURFACE_2};
        border: 1px solid {BORDER};
        border-radius: 12px;
    }}
    QFrame#Divider {{
        background: {BORDER};
        max-height: 1px;
        border: none;
    }}
    QLabel {{
        background: transparent;
        color: {TEXT};
    }}
    QLabel#CardTitle {{
        color: {MUTED};
        font-size: 10px;
        font-weight: 700;
        letter-spacing: 1.4px;
    }}
    QLabel#H1 {{
        font-size: 26px;
        font-weight: 650;
        letter-spacing: -0.4px;
    }}
    QLabel#H2 {{
        font-size: 17px;
        font-weight: 600;
        letter-spacing: -0.2px;
    }}
    QLabel#H3 {{
        font-size: 14px;
        font-weight: 600;
    }}
    QLabel#Muted {{
        color: {MUTED};
    }}
    QLabel#MutedSmall {{
        color: {MUTED};
        font-size: 11px;
    }}
    QLabel#Tiny {{
        color: {MUTED_2};
        font-size: 10px;
    }}
    QLabel#Accent {{
        color: {ACCENT};
    }}
    QLabel#Warn {{
        color: {WARN};
    }}
    QLabel#Danger {{
        color: {DANGER};
    }}
    QLabel#Mono {{
        font-family: "Menlo", "Cascadia Mono", "Consolas", "DejaVu Sans Mono", monospace;
        font-size: 11px;
        color: {TEXT_SOFT};
    }}
    QLabel#GaugeValue {{
        font-size: 40px;
        font-weight: 620;
        letter-spacing: -1.6px;
    }}
    QLabel#Badge {{
        background: {SURFACE_3};
        color: {TEXT_SOFT};
        border-radius: 8px;
        padding: 3px 8px;
        font-size: 10px;
        font-weight: 600;
    }}
    QLabel#BadgeAccent {{
        background: rgba(99, 230, 196, 28);
        color: {ACCENT};
        border: 1px solid rgba(99, 230, 196, 60);
        border-radius: 8px;
        padding: 3px 8px;
        font-size: 10px;
        font-weight: 600;
    }}
    QLabel#BadgeWarn {{
        background: rgba(240, 184, 110, 24);
        color: {WARN};
        border: 1px solid rgba(240, 184, 110, 55);
        border-radius: 8px;
        padding: 3px 8px;
        font-size: 10px;
        font-weight: 600;
    }}
    QLabel#BadgeDanger {{
        background: rgba(255, 127, 132, 24);
        color: {DANGER};
        border: 1px solid rgba(255, 127, 132, 60);
        border-radius: 8px;
        padding: 3px 8px;
        font-size: 10px;
        font-weight: 600;
    }}
    QPushButton {{
        background: transparent;
        border: 1px solid transparent;
        border-radius: 9px;
        color: {TEXT_SOFT};
        padding: 7px 12px;
        font-weight: 550;
    }}
    QPushButton:hover {{
        background: {SURFACE_2};
        color: {TEXT};
    }}
    QPushButton:pressed {{
        background: {SURFACE_3};
    }}
    QPushButton:disabled {{
        color: {MUTED_2};
        background: transparent;
    }}
    QPushButton#Primary {{
        background: {ACCENT};
        color: {INK};
        border: 1px solid {ACCENT};
        border-radius: 11px;
        padding: 11px 18px;
        font-size: 13px;
        font-weight: 700;
    }}
    QPushButton#Primary:hover {{
        background: {ACCENT_HI};
        border-color: {ACCENT_HI};
    }}
    QPushButton#Primary:pressed {{
        background: #4CD3B4;
        border-color: #4CD3B4;
    }}
    QPushButton#Primary:disabled {{
        background: {SURFACE_3};
        border-color: {BORDER};
        color: {MUTED_2};
    }}
    QPushButton#Secondary {{
        background: {SURFACE_2};
        color: {TEXT};
        border: 1px solid {BORDER_HI};
        border-radius: 10px;
        padding: 9px 14px;
        font-weight: 600;
    }}
    QPushButton#Secondary:hover {{
        background: {SURFACE_3};
        border-color: {ACCENT_DARK};
    }}
    QPushButton#Secondary:disabled {{
        color: {MUTED_2};
        border-color: {BORDER};
        background: transparent;
    }}
    QPushButton#Ghost {{
        background: transparent;
        color: {MUTED};
        border: none;
        padding: 6px 8px;
    }}
    QPushButton#Ghost:hover {{
        background: {SURFACE_2};
        color: {TEXT};
    }}
    QPushButton#Danger {{
        background: rgba(255, 127, 132, 18);
        color: {DANGER};
        border: 1px solid rgba(255, 127, 132, 70);
        border-radius: 9px;
        padding: 8px 12px;
    }}
    QPushButton#Link {{
        background: transparent;
        border: none;
        color: {ACCENT};
        padding: 2px;
        font-weight: 600;
        text-align: left;
    }}
    QPushButton#Link:hover {{
        color: {ACCENT_HI};
        text-decoration: underline;
    }}
    QPushButton#Segment {{
        background: transparent;
        border: none;
        border-radius: 7px;
        color: {MUTED};
        padding: 6px 8px;
        font-size: 11px;
        font-weight: 600;
    }}
    QPushButton#Segment:hover {{
        color: {TEXT};
        background: {SURFACE_3};
    }}
    QPushButton#Segment:checked {{
        background: {SURFACE_3};
        color: {TEXT};
    }}
    QPushButton#SegmentAccent:checked {{
        background: rgba(99, 230, 196, 20);
        color: {ACCENT};
    }}
    QFrame#Segmented {{
        background: {BG_DEEP};
        border: 1px solid {BORDER};
        border-radius: 9px;
    }}
    QFrame#Segmented QPushButton {{
        min-height: 22px;
    }}
    QSlider::groove:horizontal {{
        height: 4px;
        background: {SURFACE_3};
        border-radius: 2px;
    }}
    QSlider::sub-page:horizontal {{
        background: {ACCENT};
        border-radius: 2px;
    }}
    QSlider::add-page:horizontal {{
        background: {SURFACE_3};
        border-radius: 2px;
    }}
    QSlider::handle:horizontal {{
        background: {TEXT};
        border: 2px solid {ACCENT};
        width: 12px;
        height: 12px;
        margin: -6px 0;
        border-radius: 8px;
    }}
    QSlider::handle:horizontal:hover {{
        background: {ACCENT_HI};
        border-color: {ACCENT_HI};
    }}
    QSlider::sub-page:horizontal:disabled {{
        background: {BORDER_HI};
    }}
    QSlider::handle:horizontal:disabled {{
        background: {MUTED_2};
        border-color: {BORDER_HI};
    }}
    QComboBox {{
        background: {SURFACE_2};
        border: 1px solid {BORDER_HI};
        border-radius: 9px;
        padding: 7px 10px;
        min-height: 18px;
        color: {TEXT};
    }}
    QComboBox:hover {{
        border-color: {ACCENT_DARK};
    }}
    QComboBox:focus {{
        border-color: {ACCENT_DARK};
    }}
    QComboBox::drop-down {{
        border: none;
        width: 24px;
    }}
    QComboBox::down-arrow {{
        image: url("{chevron}");
        width: 12px;
        height: 8px;
        margin-right: 7px;
    }}
    QComboBox QAbstractItemView {{
        background: {SURFACE_2};
        border: 1px solid {BORDER_HI};
        border-radius: 8px;
        padding: 4px;
        selection-background-color: {SURFACE_3};
        selection-color: {TEXT};
        outline: none;
    }}
    QCheckBox {{
        color: {TEXT_SOFT};
        spacing: 8px;
    }}
    QCheckBox::indicator {{
        width: 16px;
        height: 16px;
        border-radius: 5px;
        border: 1px solid {BORDER_HI};
        background: {SURFACE_2};
    }}
    QCheckBox::indicator:hover {{
        border-color: {ACCENT_DARK};
    }}
    QCheckBox::indicator:checked {{
        background: {ACCENT};
        border-color: {ACCENT};
        image: url("{check}");
    }}
    QProgressBar {{
        background: {SURFACE_3};
        border: none;
        border-radius: 2px;
        max-height: 3px;
        min-height: 3px;
        text-align: center;
        color: transparent;
    }}
    QProgressBar::chunk {{
        background: {ACCENT};
        border-radius: 2px;
    }}
    QToolTip {{
        background: {SURFACE_3};
        color: {TEXT};
        border: 1px solid {BORDER_HI};
        border-radius: 6px;
        padding: 5px 8px;
    }}
    QMenu {{
        background: {SURFACE_2};
        border: 1px solid {BORDER_HI};
        border-radius: 8px;
        padding: 5px;
    }}
    QMenu::item {{
        padding: 6px 22px 6px 12px;
        border-radius: 5px;
    }}
    QMenu::item:selected {{
        background: {SURFACE_3};
    }}
    QMenuBar {{
        background: {BG_DEEP};
        color: {TEXT_SOFT};
    }}
    QScrollArea {{
        background: transparent;
        border: none;
    }}
    QScrollBar:vertical {{
        background: transparent;
        width: 8px;
        margin: 2px;
    }}
    QScrollBar::handle:vertical {{
        background: {BORDER_HI};
        border-radius: 4px;
        min-height: 30px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: {MUTED_2};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0;
    }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
        background: transparent;
    }}
    QDialog {{
        background: {SURFACE};
    }}
    QMessageBox {{
        background: {SURFACE};
    }}
    QFrame#ProgressCard {{
        background: {SURFACE};
        border: 1px solid {BORDER_HI};
        border-radius: 18px;
    }}
    QFrame#Toast {{
        background: {SURFACE_3};
        border: 1px solid {BORDER_HI};
        border-radius: 11px;
    }}
    QFrame#NoticeInfo {{
        background: rgba(121, 199, 255, 14);
        border: 1px solid rgba(121, 199, 255, 45);
        border-radius: 10px;
    }}
    QFrame#NoticeWarn {{
        background: rgba(240, 184, 110, 13);
        border: 1px solid rgba(240, 184, 110, 45);
        border-radius: 10px;
    }}
    QFrame#NoticeDanger {{
        background: rgba(255, 127, 132, 13);
        border: 1px solid rgba(255, 127, 132, 45);
        border-radius: 10px;
    }}
    """
