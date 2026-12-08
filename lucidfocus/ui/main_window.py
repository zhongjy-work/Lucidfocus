"""Main application window and interaction flow."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PySide6.QtCore import QSettings, QTimer, Qt
from PySide6.QtGui import (QAction, QFont, QKeySequence, QPixmap)
from PySide6.QtWidgets import (QComboBox, QFileDialog, QFrame,
                               QGridLayout, QHBoxLayout, QLabel, QMainWindow,
                               QMessageBox, QProgressBar, QPushButton,
                               QScrollArea, QSizePolicy, QStackedWidget,
                               QVBoxLayout, QWidget)

from .. import __version__
from ..core.ai_restore import models_available
from ..core.image_io import (FILE_DIALOG_FILTER, estimated_export_bytes, is_supported,
                             suggest_output_path)
from ..core.models import (AnalysisResult, ExportSettings, LoadedImage,
                           RestoreSettings, RestoredImage)
from ..core.restore import (constrained_scale, output_dimensions,
                            output_scale_bounds)
from ..core.utils import (human_bytes, open_in_file_manager,
                          resize_long_edge)
from ..i18n import Translator
from . import theme
from .compare_view import CompareView, EmptyState
from .dialogs import AboutDialog, ErrorDialog, NoticeDialog
from .progress import ExportProgressDialog
from .widgets import (Card, Divider, DropOverlay, ElidedLabel, IconButton,
                      LabeledSlider, NoticeBox, Pill,
                      ScoreGauge, SegmentedControl, StatRow, Thumbnail,
                      ToggleRow)
from .workers import (ExportWorker, LoadAnalyzeWorker,
                      PreviewWorker)

PREVIEW_EDGE = 2600


class MainWindow(QMainWindow):
    def __init__(self, translator: Translator, startup_path: str | None = None) -> None:
        super().__init__()
        self.t = translator
        self.settings = QSettings("LucidFocus", "LucidFocus")
        self._startup_path = startup_path
        self.image: LoadedImage | None = None
        self.analysis: AnalysisResult | None = None
        self.restored_preview: RestoredImage | None = None
        self._preview_original: np.ndarray | None = None
        self._active_worker = None
        self._busy = False
        self._busy_kind: str | None = None
        self._state = "empty"
        self._status_key = "status.ready"
        self._status_kwargs: dict = {}
        self._dirty = False
        self._rejection_shown = False
        self._last_export_path: Path | None = None
        self._toast_path: Path | None = None
        self._export_dialog: ExportProgressDialog | None = None
        self._closing = False

        self.setAcceptDrops(True)
        self.setMinimumSize(1180, 760)
        self.resize(1500, 950)
        self.setWindowIcon(theme.app_icon())
        self.setWindowTitle("LucidFocus · 明焦")
        self._build_ui()
        self._build_menu()
        self._apply_language()
        self._reset_state()
        self._restore_geometry()

        self.t.on_change(self._on_language_change)
        self._toast_timer = QTimer(self)
        self._toast_timer.setSingleShot(True)
        self._toast_timer.timeout.connect(self.toast.hide)
        if self._startup_path:
            QTimer.singleShot(120, lambda: self.load_path(self._startup_path))

    # ------------------------------------------------------------------ build
    def _build_ui(self) -> None:
        central = QWidget(self)
        central.setObjectName("AppRoot")
        self.setCentralWidget(central)
        self._central = central
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._build_header())
        line = QFrame()
        line.setFixedHeight(1)
        line.setStyleSheet(f"background: {theme.BORDER};")
        root.addWidget(line)

        body = QWidget()
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(18, 14, 18, 10)
        body_layout.setSpacing(13)
        self._body_layout = body_layout

        left_scroll = QScrollArea()
        left_scroll.setWidgetResizable(True)
        left_scroll.setFixedWidth(324)
        left_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        left_scroll.setFrameShape(QFrame.NoFrame)
        left_inner = QWidget()
        self._left_layout = QVBoxLayout(left_inner)
        self._left_layout.setContentsMargins(0, 0, 6, 4)
        self._left_layout.setSpacing(12)
        self._build_source_card()
        self._build_analysis_card()
        self._left_layout.addWidget(self.source_card)
        self._left_layout.addWidget(self.analysis_card)
        self._left_layout.addStretch(1)
        left_scroll.setWidget(left_inner)
        body_layout.addWidget(left_scroll)

        body_layout.addWidget(self._build_viewer(), 1)

        right = QWidget()
        right.setFixedWidth(352)
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(10)
        right_scroll = QScrollArea()
        right_scroll.setWidgetResizable(True)
        right_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        right_scroll.setFrameShape(QFrame.NoFrame)
        right_inner = QWidget()
        self._right_layout = QVBoxLayout(right_inner)
        self._right_layout.setContentsMargins(0, 0, 6, 4)
        self._right_layout.setSpacing(8)
        self._build_restoration_card()
        self._build_ai_card()
        self._build_output_card()
        self.restore_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)
        self.ai_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)
        self.output_card.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)
        self._right_layout.addWidget(self.restore_card)
        self._right_layout.addWidget(self.ai_card)
        self._right_layout.addWidget(self.output_card)
        self._right_layout.addStretch(1)
        right_scroll.setWidget(right_inner)
        right_layout.addWidget(right_scroll, 1)
        self._build_export_card()
        right_layout.addWidget(self.export_card)
        body_layout.addWidget(right)

        root.addWidget(body, 1)
        root.addWidget(self._build_footer())

        self.drop_overlay = DropOverlay(central)
        self.drop_overlay.set_texts(self.t("view.drop_active"),
                                    self.t("import.formats_common"))
        self._build_toast(central)

    def _build_header(self) -> QWidget:
        header = QWidget()
        header.setObjectName("Header")
        header.setFixedHeight(80)
        layout = QHBoxLayout(header)
        layout.setContentsMargins(24, 12, 24, 12)
        layout.setSpacing(12)

        logo = QLabel()
        logo.setPixmap(theme.logo_pixmap(38))
        logo.setFixedSize(38, 38)
        layout.addWidget(logo)

        names = QVBoxLayout()
        names.setContentsMargins(0, 1, 0, 0)
        names.setSpacing(1)
        name_row = QHBoxLayout()
        name_row.setContentsMargins(0, 0, 0, 0)
        name_row.setSpacing(8)
        self.name_label = QLabel("LucidFocus")
        f = QFont(self.name_label.font())
        f.setPointSizeF(15.5)
        f.setWeight(QFont.DemiBold)
        f.setLetterSpacing(QFont.AbsoluteSpacing, -0.2)
        self.name_label.setFont(f)
        name_row.addWidget(self.name_label)
        self.zh_pill = Pill("明焦", "BadgeAccent")
        self.zh_pill.setStyleSheet(
            f"background: rgba(99,230,196,20); color: {theme.ACCENT};"
            f"border: 1px solid rgba(99,230,196,55); border-radius: 7px;"
            f"padding: 1px 7px; font-size: 10px; font-weight: 600;")
        name_row.addWidget(self.zh_pill)
        name_row.addStretch(1)
        names.addLayout(name_row)
        self.tagline_label = QLabel(self.t("app.tagline"))
        self.tagline_label.setObjectName("MutedSmall")
        names.addWidget(self.tagline_label)
        layout.addLayout(names)
        layout.addStretch(1)

        self.privacy_pill = QFrame()
        self.privacy_pill.setObjectName("Inset")
        pl = QHBoxLayout(self.privacy_pill)
        pl.setContentsMargins(10, 5, 10, 5)
        pl.setSpacing(6)
        lock = QLabel()
        lock.setPixmap(theme.icon("lock", theme.ACCENT, 13).pixmap(13, 13))
        pl.addWidget(lock)
        self.privacy_label = QLabel(self.t("privacy.short"))
        self.privacy_label.setObjectName("MutedSmall")
        pl.addWidget(self.privacy_label)
        layout.addWidget(self.privacy_pill)

        self.language_seg = SegmentedControl([("zh", "中文"), ("en", "EN")],
                                             stretch=False)
        self.language_seg.setFixedWidth(104)
        self.language_seg.changed.connect(self._on_language_selected)
        layout.addWidget(self.language_seg)

        self.about_button = IconButton("info", self.t("app.about"), 34)
        self.about_button.clicked.connect(self._show_about)
        layout.addWidget(self.about_button)
        return header

    def _build_source_card(self) -> None:
        self.source_card = Card(self.t("import.title"))
        self.source_tag = Pill("RAW", "BadgeAccent")
        self.source_tag.hide()
        self.source_card.add_header_widget(self.source_tag)

        self.source_empty = QWidget()
        el = QVBoxLayout(self.source_empty)
        el.setContentsMargins(0, 0, 0, 0)
        el.setSpacing(9)
        self.source_no_image = QLabel(self.t("source.no_image"))
        self.source_no_image.setObjectName("H3")
        el.addWidget(self.source_no_image)
        self.source_hint = QLabel(self.t("source.open_hint"))
        self.source_hint.setObjectName("MutedSmall")
        self.source_hint.setWordWrap(True)
        el.addWidget(self.source_hint)
        self.source_open_btn = QPushButton(self.t("import.open"))
        self.source_open_btn.setObjectName("Secondary")
        self.source_open_btn.setIcon(theme.icon("folder", theme.TEXT, 16))
        self.source_open_btn.setCursor(Qt.PointingHandCursor)
        self.source_open_btn.clicked.connect(self._open_dialog)
        el.addWidget(self.source_open_btn)
        self.source_formats = QLabel(
            f"{self.t('import.formats_common')}\n{self.t('import.formats_raw')}")
        self.source_formats.setObjectName("Tiny")
        self.source_formats.setWordWrap(True)
        el.addWidget(self.source_formats)
        self.source_card.add(self.source_empty)

        self.source_loaded = QWidget()
        ll = QVBoxLayout(self.source_loaded)
        ll.setContentsMargins(0, 0, 0, 0)
        ll.setSpacing(10)
        top = QHBoxLayout()
        top.setSpacing(10)
        self.thumb = Thumbnail(58)
        top.addWidget(self.thumb)
        info = QVBoxLayout()
        info.setSpacing(3)
        self.source_name = ElidedLabel("")
        self.source_name.setObjectName("H3")
        info.addWidget(self.source_name)
        self.source_brief = QLabel("")
        self.source_brief.setObjectName("MutedSmall")
        info.addWidget(self.source_brief)
        self.source_another = QPushButton(self.t("import.open_another"))
        self.source_another.setObjectName("Link")
        self.source_another.setCursor(Qt.PointingHandCursor)
        self.source_another.clicked.connect(self._open_dialog)
        info.addWidget(self.source_another, 0, Qt.AlignLeft)
        top.addLayout(info, 1)
        ll.addLayout(top)
        ll.addWidget(Divider())
        self.meta_grid = QGridLayout()
        self.meta_grid.setHorizontalSpacing(10)
        self.meta_grid.setVerticalSpacing(6)
        self.meta_grid.setColumnStretch(1, 1)
        ll.addLayout(self.meta_grid)
        self._meta_rows: dict[str, tuple[QLabel, QLabel]] = {}
        for i, (key, label) in enumerate([
            ("dimensions", self.t("import.dimensions")),
            ("size", self.t("import.file_size")),
            ("format", self.t("import.format")),
            ("camera", self.t("import.camera")),
            ("lens", self.t("import.lens")),
            ("exposure", self.t("import.exposure")),
        ]):
            lab = QLabel(label)
            lab.setObjectName("MutedSmall")
            val = QLabel("—")
            val.setObjectName("Mono")
            val.setAlignment(Qt.AlignRight | Qt.AlignTop)
            val.setWordWrap(True)
            self.meta_grid.addWidget(lab, i, 0)
            self.meta_grid.addWidget(val, i, 1)
            self._meta_rows[key] = (lab, val)
        self.source_loaded.hide()
        self.source_card.add(self.source_loaded)

    def _build_analysis_card(self) -> None:
        self.analysis_card = Card(self.t("analysis.title"))
        self.confidence_pill = Pill("—", "Badge")
        self.confidence_pill.hide()
        self.analysis_card.add_header_widget(self.confidence_pill)

        top = QHBoxLayout()
        top.setSpacing(6)
        self.gauge = ScoreGauge()
        top.addWidget(self.gauge, 0, Qt.AlignTop)
        info = QVBoxLayout()
        info.setSpacing(7)
        self.analysis_pill = Pill("", "BadgeAccent")
        self.analysis_pill.hide()
        info.addWidget(self.analysis_pill, 0, Qt.AlignLeft)
        self.analysis_body = QLabel(self.t("analysis.waiting"))
        self.analysis_body.setObjectName("Muted")
        self.analysis_body.setWordWrap(True)
        self.analysis_body.setMinimumWidth(140)
        info.addWidget(self.analysis_body, 1)
        top.addLayout(info, 1)
        self.analysis_card.add_layout(top)

        self.analysis_progress = QProgressBar()
        self.analysis_progress.setRange(0, 1000)
        self.analysis_progress.setTextVisible(False)
        self.analysis_progress.setFixedHeight(3)
        self.analysis_progress.hide()
        self.analysis_card.add(self.analysis_progress)

        self.analysis_stats = QWidget()
        sl = QVBoxLayout(self.analysis_stats)
        sl.setContentsMargins(0, 1, 0, 0)
        sl.setSpacing(7)
        sl.addWidget(Divider())
        self.stat_blur_type = StatRow(self.t("analysis.blur_type"))
        self.stat_radius = StatRow(self.t("analysis.blur_radius"))
        self.stat_edge = StatRow(self.t("analysis.edge_quality"))
        self.stat_noise = StatRow(self.t("analysis.noise"))
        sl.addWidget(self.stat_blur_type)
        sl.addWidget(self.stat_radius)
        sl.addWidget(self.stat_edge)
        sl.addWidget(self.stat_noise)
        detail_head = QLabel(self.t("analysis.detail").upper())
        detail_head.setObjectName("CardTitle")
        detail_head.setStyleSheet("font-size: 9px;")
        sl.addWidget(detail_head)
        self.detail_edges = StatRow(self.t("analysis.edges"))
        self.detail_hf = StatRow(self.t("analysis.hf"))
        self.detail_span = StatRow(self.t("analysis.span"))
        self.detail_confidence = StatRow(self.t("analysis.confidence"))
        for row in (self.detail_edges, self.detail_hf,
                    self.detail_span, self.detail_confidence):
            sl.addWidget(row)
        self.analysis_stats.hide()
        self.analysis_card.add(self.analysis_stats)

        self.analysis_notice = NoticeBox("", "Info")
        self.analysis_notice.hide()
        self.analysis_card.add(self.analysis_notice)
        self.analysis_scale_note = QLabel("")
        self.analysis_scale_note.setObjectName("Tiny")
        self.analysis_scale_note.setWordWrap(True)
        self.analysis_scale_note.hide()
        self.analysis_card.add(self.analysis_scale_note)

    def _build_viewer(self) -> QWidget:
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        bar = QFrame()
        bar.setObjectName("Card")
        bar.setFixedHeight(52)
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(8, 7, 8, 7)
        bl.setSpacing(5)
        self.view_seg = SegmentedControl([
            ("original", self.t("view.original")),
            ("split", self.t("view.split")),
            ("restored", self.t("view.restored")),
        ], stretch=False, accent=True)
        self.view_seg.setFixedWidth(232)
        self.view_seg.changed.connect(self._on_view_mode)
        bl.addWidget(self.view_seg)
        bl.addStretch(1)
        self.zoom_out_btn = IconButton("zoom_out", self.t("view.zoom_out"), 32)
        self.zoom_out_btn.clicked.connect(lambda: self.compare.set_zoom(self.compare.zoom() / 1.3))
        bl.addWidget(self.zoom_out_btn)
        self.zoom_fit_btn = IconButton("fit", self.t("view.fit"), 32)
        self.zoom_fit_btn.clicked.connect(self._reset_zoom)
        bl.addWidget(self.zoom_fit_btn)
        self.zoom_actual_btn = QPushButton(self.t("view.actual"))
        self.zoom_actual_btn.setObjectName("Ghost")
        self.zoom_actual_btn.setFixedWidth(38)
        self.zoom_actual_btn.setToolTip(self.t("view.actual_tip"))
        self.zoom_actual_btn.clicked.connect(self._actual_zoom)
        bl.addWidget(self.zoom_actual_btn)
        self.zoom_in_btn = IconButton("zoom_in", self.t("view.zoom_in"), 32)
        self.zoom_in_btn.clicked.connect(lambda: self.compare.set_zoom(self.compare.zoom() * 1.3))
        bl.addWidget(self.zoom_in_btn)
        self.zoom_label = QLabel("100%")
        self.zoom_label.setObjectName("Mono")
        self.zoom_label.setAlignment(Qt.AlignCenter)
        self.zoom_label.setFixedWidth(46)
        bl.addWidget(self.zoom_label)
        self.preview_pill = Pill(self.t("view.preview_badge"), "BadgeAccent")
        self.preview_pill.hide()
        bl.addWidget(self.preview_pill)
        bl.addSpacing(5)
        layout.addWidget(bar)

        canvas_frame = QFrame()
        canvas_frame.setObjectName("Card")
        cl = QVBoxLayout(canvas_frame)
        cl.setContentsMargins(6, 6, 6, 6)
        cl.setSpacing(0)
        self.canvas_stack = QStackedWidget()
        self.empty_state = EmptyState()
        self.empty_state.set_texts(
            self.t("view.no_image_title"), self.t("view.no_image_sub"),
            self.t("import.open"),
            f"{self.t('import.formats_common')}   ·   {self.t('import.formats_raw')}")
        self.empty_state.openRequested.connect(self._open_dialog)
        self.compare = CompareView()
        self.compare.zoomChanged.connect(self._on_zoom_changed)
        self.compare.set_labels(self.t("view.original_badge"),
                                self.t("view.restored_badge"),
                                self.t("view.preview_badge"))
        self.canvas_stack.addWidget(self.empty_state)
        self.canvas_stack.addWidget(self.compare)
        cl.addWidget(self.canvas_stack)
        layout.addWidget(canvas_frame, 1)
        self.view_hint = QLabel(self.t("view.hint"))
        self.view_hint.setObjectName("Tiny")
        self.view_hint.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.view_hint)
        return container

    def _build_restoration_card(self) -> None:
        self.restore_card = Card(self.t("restore.title"))
        self.mode_label = QLabel(self.t("restore.mode"))
        self.mode_label.setObjectName("MutedSmall")
        self.restore_card.add(self.mode_label)
        self.mode_seg = SegmentedControl([
            ("auto", self.t("restore.mode_auto")),
            ("defocus", self.t("restore.mode_defocus")),
            ("motion", self.t("restore.mode_motion")),
            ("enhance", self.t("restore.mode_enhance")),
        ])
        self.mode_seg.changed.connect(self._on_mode_changed)
        self.restore_card.add(self.mode_seg)
        self.mode_hint = QLabel(self.t("restore.mode_auto_hint"))
        self.mode_hint.setObjectName("Tiny")
        self.mode_hint.setWordWrap(True)
        self.restore_card.add(self.mode_hint)

        self.strength = LabeledSlider(self.t("restore.strength"), 0, 100, 68)
        self.strength.valueChanged.connect(self._on_settings_changed)
        self.restore_card.add(self.strength)

        self.advanced_toggle = QPushButton(self.t("restore.advanced"))
        self.advanced_toggle.setObjectName("Ghost")
        self.advanced_toggle.setCursor(Qt.PointingHandCursor)
        self.advanced_toggle.setIcon(theme.icon("chevron_right", theme.MUTED, 14))
        self.advanced_toggle.setStyleSheet("text-align: right; padding: 2px 4px;")
        self.advanced_toggle.setFixedHeight(22)
        self.advanced_toggle.clicked.connect(self._toggle_advanced)
        self.restore_card.add_header_widget(self.advanced_toggle)

        self.advanced_box = QWidget()
        al = QVBoxLayout(self.advanced_box)
        al.setContentsMargins(0, 0, 0, 0)
        al.setSpacing(8)
        self.detail = LabeledSlider(self.t("restore.detail"), 0, 100, 35)
        self.detail.valueChanged.connect(self._on_settings_changed)
        al.addWidget(self.detail)
        self.denoise = LabeledSlider(self.t("restore.denoise"), 0, 100, 18)
        self.denoise.valueChanged.connect(self._on_settings_changed)
        al.addWidget(self.denoise)
        self.sigma_slider = LabeledSlider(self.t("restore.sigma"), 5, 80, 15,
                                          " px", divisor=10)
        self.sigma_slider.valueChanged.connect(self._on_settings_changed)
        al.addWidget(self.sigma_slider)
        self.motion_angle = LabeledSlider(self.t("restore.motion_angle"), 0, 180, 0, "°")
        self.motion_angle.valueChanged.connect(self._on_settings_changed)
        al.addWidget(self.motion_angle)
        self.motion_length = LabeledSlider(self.t("restore.motion_length"), 1, 300, 40,
                                           " px", divisor=10)
        self.motion_length.valueChanged.connect(self._on_settings_changed)
        al.addWidget(self.motion_length)
        self.advanced_box.hide()
        self.restore_card.add(self.advanced_box)
        self._advanced_expanded = False

        self.restore_btn = QPushButton(self.t("restore.button"))
        self.restore_btn.setObjectName("Primary")
        self.restore_btn.setCursor(Qt.PointingHandCursor)
        self.restore_btn.setIcon(theme.icon("sparkle", theme.INK, 17))
        self.restore_btn.setMinimumHeight(41)
        self.restore_btn.clicked.connect(self._start_restore)
        self.restore_msg = QLabel("")
        self.restore_msg.setObjectName("MutedSmall")
        self.restore_msg.setWordWrap(True)
        self.restore_msg.hide()
        self.preview_note = QLabel("")
        self.preview_note.setObjectName("Tiny")
        self.preview_note.setWordWrap(True)
        self.preview_note.hide()

    def _build_ai_card(self) -> None:
        self.ai_card = Card(self.t("ai.title"))
        self.ai_badge = Pill(self.t("ai.badge_offline"), "BadgeAccent")
        self.ai_card.add_header_widget(self.ai_badge)
        self._ai_available = models_available()
        self.ai_toggle = ToggleRow(self.t("ai.enable"), checked=True)
        self.ai_toggle.toggled.connect(self._on_ai_toggled)
        self.ai_card.add(self.ai_toggle)
        self.ai_strength = LabeledSlider(self.t("ai.strength"), 0, 100, 45)
        self.ai_strength.valueChanged.connect(self._on_ai_strength_changed)
        self.ai_card.add(self.ai_strength)
        self.ai_hint = QLabel(self.t("ai.hint"))
        self.ai_hint.setObjectName("Tiny")
        self.ai_hint.setWordWrap(True)
        self.ai_card.add(self.ai_hint)
        self.ai_apply_hint = QLabel(self.t("ai.apply_hint"))
        self.ai_apply_hint.setObjectName("Tiny")
        self.ai_apply_hint.setWordWrap(True)
        self.ai_apply_hint.setStyleSheet(f"color: {theme.ACCENT};")
        self.ai_card.add(self.ai_apply_hint)
        self.ai_status = QLabel("")
        self.ai_status.setObjectName("Tiny")
        self.ai_status.setWordWrap(True)
        self.ai_card.add(self.ai_status)
        if not self._ai_available:
            self.ai_toggle.setChecked(False)
            self.ai_toggle.setEnabled(False)
            self.ai_strength.setEnabled(False)
            self.ai_status.setText(self.t("ai.unavailable"))
        else:
            self.ai_status.setText(self.t("ai.ready"))

    def _build_output_card(self) -> None:
        self.output_card = Card(self.t("output.title"))
        self.scale_slider = LabeledSlider(self.t("output.scale"), 80, 100, 100)
        self.scale_slider.valueChanged.connect(self._on_scale_changed)
        self.output_card.add(self.scale_slider)
        self.orig_dims_row = StatRow(self.t("output.original"), "—")
        self.out_dims_row = StatRow(self.t("output.dimensions"), "—")
        self.output_card.add(self.orig_dims_row)
        self.output_card.add(self.out_dims_row)
        self.min_note = QLabel("")
        self.min_note.setObjectName("Tiny")
        self.min_note.setWordWrap(True)
        self.output_card.add(self.min_note)
        self.scale_notice = NoticeBox(self.t("output.downscale_warning"), "Warn")
        self.scale_notice.hide()
        self.output_card.add(self.scale_notice)

        self.format_label = QLabel(self.t("output.format"))
        self.format_label.setObjectName("MutedSmall")
        self.output_card.add(self.format_label)
        self.format_combo = QComboBox()
        for name in ("JPEG", "PNG", "TIFF", "WebP"):
            self.format_combo.addItem(name, name)
        saved_format = str(self.settings.value("output_format", "JPEG"))
        idx = self.format_combo.findData(saved_format)
        self.format_combo.setCurrentIndex(max(0, idx))
        self.format_combo.currentIndexChanged.connect(self._on_format_changed)
        self.output_card.add(self.format_combo)

        self.quality_slider = LabeledSlider(self.t("output.quality"), 40, 100, 95)
        self.quality_slider.valueChanged.connect(self._on_settings_changed)
        self.quality_slider.set_value(int(self.settings.value("quality", 95)))
        self.quality_slider.setVisible(
            self.format_combo.currentData() in {"JPEG", "WebP"})
        self.output_card.add(self.quality_slider)
        self.metadata_toggle = ToggleRow(
            self.t("output.metadata"),
            self.settings.value("keep_metadata", True, type=bool))
        self.metadata_toggle.toggled.connect(lambda _: self._on_settings_changed())
        self.output_card.add(self.metadata_toggle)

    def _build_export_card(self) -> None:
        self.export_card = Card(self.t("output.actions_title"))
        # The principal action is pinned below the scroll area so it stays
        # visible while the user adjusts AI strength, blur model or output.
        self.export_card.add(self.restore_btn)
        self.export_card.add(self.restore_msg)
        self.export_estimate = QLabel("")
        self.export_estimate.setObjectName("Tiny")
        self.export_card.add(self.export_estimate)
        self.export_btn = QPushButton(self.t("output.export"))
        self.export_btn.setObjectName("Secondary")
        self.export_btn.setCursor(Qt.PointingHandCursor)
        self.export_btn.setIcon(theme.icon("download", theme.TEXT, 17))
        self.export_btn.setMinimumHeight(41)
        self.export_btn.clicked.connect(self._start_export)
        self.export_card.add(self.export_btn)
        self.export_note = QLabel(self.t("output.export_ready"))
        self.export_note.setObjectName("Tiny")
        self.export_note.setWordWrap(True)
        self.export_card.add(self.export_note)

    def _build_footer(self) -> QWidget:
        footer = QWidget()
        footer.setObjectName("Footer")
        footer.setFixedHeight(36)
        layout = QHBoxLayout(footer)
        layout.setContentsMargins(20, 5, 20, 5)
        layout.setSpacing(9)
        self.status_dot = QLabel()
        self.status_dot.setFixedSize(6, 6)
        self.status_dot.setStyleSheet(
            f"background: {theme.ACCENT}; border-radius: 3px;")
        layout.addWidget(self.status_dot)
        self.status_label = QLabel(self.t("status.ready"))
        self.status_label.setObjectName("MutedSmall")
        layout.addWidget(self.status_label)
        self.footer_progress = QProgressBar()
        self.footer_progress.setRange(0, 1000)
        self.footer_progress.setTextVisible(False)
        self.footer_progress.setFixedWidth(150)
        self.footer_progress.hide()
        layout.addWidget(self.footer_progress)
        layout.addStretch(1)
        self.footer_local = QLabel(self.t("status.local"))
        self.footer_local.setObjectName("Tiny")
        layout.addWidget(self.footer_local)
        version = QLabel(f"v{__version__}")
        version.setObjectName("Tiny")
        layout.addWidget(version)
        return footer

    def _build_toast(self, parent: QWidget) -> None:
        self.toast = QFrame(parent)
        self.toast.setObjectName("Toast")
        self.toast.hide()
        layout = QHBoxLayout(self.toast)
        layout.setContentsMargins(14, 9, 10, 9)
        layout.setSpacing(10)
        self.toast_icon = QLabel()
        self.toast_icon.setPixmap(theme.icon("check", theme.ACCENT, 16).pixmap(16, 16))
        layout.addWidget(self.toast_icon)
        self.toast_label = QLabel("")
        self.toast_label.setObjectName("MutedSmall")
        layout.addWidget(self.toast_label)
        self.toast_button = QPushButton(self.t("toast.show"))
        self.toast_button.setObjectName("Link")
        self.toast_button.setCursor(Qt.PointingHandCursor)
        self.toast_button.clicked.connect(self._show_last_export)
        layout.addWidget(self.toast_button)

    def _build_menu(self) -> None:
        menubar = self.menuBar()
        menubar.setNativeMenuBar(True)
        self.file_menu = menubar.addMenu("File")
        self.open_action = QAction("Open…", self)
        self.open_action.setShortcut(QKeySequence.Open)
        self.open_action.triggered.connect(self._open_dialog)
        self.file_menu.addAction(self.open_action)
        self.export_action = QAction("Export…", self)
        self.export_action.setShortcut(QKeySequence.Save)
        self.export_action.triggered.connect(self._start_export)
        self.export_action.setEnabled(False)
        self.file_menu.addAction(self.export_action)
        self.file_menu.addSeparator()
        self.quit_action = QAction("Quit", self)
        self.quit_action.setShortcut(QKeySequence.Quit)
        self.quit_action.setMenuRole(QAction.QuitRole)
        self.quit_action.triggered.connect(self.close)
        self.file_menu.addAction(self.quit_action)
        self.help_menu = menubar.addMenu("Help")
        self.about_action = QAction("About LucidFocus", self)
        self.about_action.setMenuRole(QAction.AboutRole)
        self.about_action.triggered.connect(self._show_about)
        self.help_menu.addAction(self.about_action)
        if sys.platform != "darwin":
            menubar.setVisible(False)
        for action in (self.open_action, self.export_action, self.quit_action,
                       self.about_action):
            self.addAction(action)

    # --------------------------------------------------------------- language
    def _on_language_selected(self, lang: str) -> None:
        self.t.set_language(lang)
        self.settings.setValue("language", lang)

    def _on_language_change(self, lang: str) -> None:
        self.language_seg.set_value(lang)
        self._apply_language()
        self._refresh_analysis_ui()
        self._refresh_source_ui()
        self._refresh_output_ui()
        self._refresh_controls()
        if self.restored_preview is not None:
            self.preview_pill.setToolTip(self.t(
                "restore.preview_note", w=self.restored_preview.width,
                h=self.restored_preview.height))
        self._status(self._status_key, **self._status_kwargs)

    def _apply_language(self) -> None:
        t = self.t
        self.language_seg.set_value(self.t.lang)
        self.tagline_label.setText(t("app.tagline"))
        self.privacy_label.setText(t("privacy.short"))
        self.about_button.set_tooltip(t("app.about"))
        self.source_card.set_title(t("import.title"))
        self.source_no_image.setText(t("source.no_image"))
        self.source_hint.setText(t("source.open_hint"))
        self.source_open_btn.setText(t("import.open"))
        self.source_formats.setText(f"{t('import.formats_common')}\n{t('import.formats_raw')}")
        self.source_another.setText(t("import.open_another"))
        for key, (lab, _val) in self._meta_rows.items():
            lab.setText(t({
                "dimensions": "import.dimensions", "size": "import.file_size",
                "format": "import.format", "camera": "import.camera",
                "lens": "import.lens", "exposure": "import.exposure",
            }[key]))
        self.analysis_card.set_title(t("analysis.title"))
        self.stat_blur_type.set_label(t("analysis.blur_type"))
        self.stat_radius.set_label(t("analysis.blur_radius"))
        self.stat_edge.set_label(t("analysis.edge_quality"))
        self.stat_noise.set_label(t("analysis.noise"))
        self.detail_edges.set_label(t("analysis.edges"))
        self.detail_hf.set_label(t("analysis.hf"))
        self.detail_span.set_label(t("analysis.span"))
        self.detail_confidence.set_label(t("analysis.confidence"))
        self.gauge.set_caption(t("analysis.focus_word"))
        self.view_seg.set_item_text("original", t("view.original"))
        self.view_seg.set_item_text("split", t("view.split"))
        self.view_seg.set_item_text("restored", t("view.restored"))
        self.zoom_out_btn.set_tooltip(t("view.zoom_out"))
        self.zoom_fit_btn.set_tooltip(t("view.fit"))
        self.zoom_actual_btn.setText(t("view.actual"))
        self.zoom_actual_btn.setToolTip(t("view.actual_tip"))
        self.zoom_in_btn.set_tooltip(t("view.zoom_in"))
        self.preview_pill.setText(
            t("view.preview_ai") if (self.restored_preview is not None
                                     and self.restored_preview.ai_applied)
            else t("view.preview_badge"))
        self.empty_state.set_texts(
            t("view.no_image_title"), t("view.no_image_sub"), t("import.open"),
            f"{t('import.formats_common')}   ·   {t('import.formats_raw')}")
        self.compare.set_labels(t("view.original_badge"), t("view.restored_badge"),
                                t("view.preview_badge"))
        self.view_hint.setText(t("view.hint"))
        self.drop_overlay.set_texts(t("view.drop_active"), t("import.formats_common"))

        self.restore_card.set_title(t("restore.title"))
        self.mode_label.setText(t("restore.mode"))
        self.mode_seg.set_item_text("auto", t("restore.mode_auto"))
        self.mode_seg.set_item_text("defocus", t("restore.mode_defocus"))
        self.mode_seg.set_item_text("motion", t("restore.mode_motion"))
        self.mode_seg.set_item_text("enhance", t("restore.mode_enhance"))
        self.strength.set_label(t("restore.strength"))
        self.advanced_toggle.setText(t("restore.advanced"))
        self.ai_card.set_title(t("ai.title"))
        self.ai_badge.setText(t("ai.badge_offline"))
        self.ai_toggle.setText(t("ai.enable"))
        self.ai_strength.set_label(t("ai.strength"))
        self.ai_hint.setText(t("ai.hint"))
        self.ai_apply_hint.setText(t("ai.apply_hint"))
        self.export_card.set_title(t("output.actions_title"))
        self._refresh_ai_status()
        self.detail.set_label(t("restore.detail"))
        self.denoise.set_label(t("restore.denoise"))
        self.sigma_slider.set_label(t("restore.sigma"))
        self.motion_angle.set_label(t("restore.motion_angle"))
        self.motion_length.set_label(t("restore.motion_length"))
        self._sync_mode_hint()
        self.restore_btn.setText(t("restore.button"))
        self.output_card.set_title(t("output.title"))
        self.scale_slider.set_label(t("output.scale"))
        self.orig_dims_row.set_label(t("output.original"))
        self.out_dims_row.set_label(t("output.dimensions"))
        self.format_label.setText(t("output.format"))
        self.quality_slider.set_label(t("output.quality"))
        self.metadata_toggle.setText(t("output.metadata"))
        self.scale_notice.set_text(t("output.downscale_warning"))
        self.export_card.set_title(t("output.actions_title"))
        self.export_btn.setText(t("output.export"))
        self.export_note.setText(t("output.export_ready"))
        self.toast_button.setText(t("toast.show"))
        self.footer_local.setText(t("status.local"))
        self.file_menu.setTitle(t("menu.file"))
        self.help_menu.setTitle(t("menu.help"))
        self.open_action.setText(t("action.open"))
        self.export_action.setText(t("action.export"))
        self.quit_action.setText(t("action.quit"))
        self.about_action.setText(t("action.about"))
        if self.image is not None:
            self.setWindowTitle(f"LucidFocus · 明焦 — {self.image.display_name}")
        else:
            self.setWindowTitle("LucidFocus · 明焦")
        self._sync_mode_hint()

    # ------------------------------------------------------------------ state
    def _reset_state(self) -> None:
        self._close_export_dialog()
        self._state = "empty"
        self._set_busy(False)
        self.source_empty.show()
        self.source_loaded.hide()
        self.source_tag.hide()
        self.canvas_stack.setCurrentWidget(self.empty_state)
        self.compare.clear()
        self.analysis_stats.hide()
        self.analysis_pill.hide()
        self.confidence_pill.hide()
        self.analysis_notice.hide()
        self.analysis_scale_note.hide()
        self.analysis_progress.hide()
        self.gauge.set_score(None, animate=False)
        self.analysis_body.setText(self.t("analysis.waiting"))
        self.restore_msg.hide()
        self.preview_note.setText("")
        self.orig_dims_row.set_value("—")
        self.out_dims_row.set_value("—")
        self.min_note.setText("")
        self.scale_notice.hide()
        self.export_estimate.setText("")
        self.preview_pill.hide()
        self._refresh_controls()
        self._refresh_ai_status()
        self._status("status.ready")

    def _set_busy(self, busy: bool, kind: str | None = None) -> None:
        self._busy = busy
        self._busy_kind = kind
        self.footer_progress.setVisible(busy)
        if busy:
            self.footer_progress.setValue(0)
        self._refresh_controls()

    def _refresh_controls(self) -> None:
        if not hasattr(self, "restore_btn"):
            return
        busy = self._busy
        has_image = self.image is not None
        analysable = self.analysis is not None
        recoverable = bool(self.analysis and self.analysis.recoverable) and not busy
        can_preview = recoverable and not busy
        can_export = self.restored_preview is not None and not busy
        self.open_action.setEnabled(not busy)
        self.export_action.setEnabled(can_export)
        self.source_open_btn.setEnabled(not busy)
        self.source_another.setEnabled(not busy)
        self.empty_state.button.setEnabled(not busy)
        self.restore_btn.setEnabled(can_preview)
        self.export_btn.setEnabled(can_export)
        self.scale_slider.setEnabled(has_image and not busy)
        self.format_combo.setEnabled(has_image and not busy)
        self.quality_slider.setEnabled(has_image and not busy)
        self.metadata_toggle.setEnabled(has_image and not busy)
        self.mode_seg.setEnabled(has_image and analysable and not busy)
        self.strength.setEnabled(has_image and recoverable)
        self.detail.setEnabled(has_image and recoverable)
        self.denoise.setEnabled(has_image and recoverable)
        self.sigma_slider.setEnabled(has_image and recoverable)
        self.motion_angle.setEnabled(has_image and recoverable)
        self.motion_length.setEnabled(has_image and recoverable)
        ai_available = self._ai_available and has_image and not busy
        self.ai_toggle.setEnabled(ai_available)
        self.ai_strength.setEnabled(
            ai_available and self.ai_toggle.isChecked())
        if not recoverable:
            self.restore_btn.setText(self.t("restore.not_available")
                                     if self.analysis is not None else self.t("restore.button"))
        elif self.restored_preview is not None and self._dirty:
            self.restore_btn.setText(self.t("restore.button_apply"))
        else:
            self.restore_btn.setText(self.t("restore.button"))
        self.advanced_toggle.setEnabled(has_image and not busy)
        if self.restored_preview is None:
            self.export_note.setText(self.t("output.export_ready"))
        elif not busy and self.image is not None:
            w, h = output_dimensions(self.image, self.scale_slider.value() / 100.0)
            self.export_note.setText(self.t("output.export_ready_full", w=w, h=h))
        if busy:
            self.restore_msg.hide()
        else:
            self._refresh_restore_message()

    def _refresh_restore_message(self) -> None:
        if self.image is None or self.analysis is None:
            self.restore_msg.hide()
            return
        if self.restored_preview is not None and self._dirty:
            self.restore_msg.show()
            self.restore_msg.setText(self.t("restore.stale"))
            self.restore_msg.setStyleSheet(f"color: {theme.WARN};")
        elif self.restored_preview is not None:
            self.restore_msg.show()
            self.restore_msg.setText(self.t("restore.up_to_date"))
            self.restore_msg.setStyleSheet(f"color: {theme.ACCENT};")
        elif self.analysis.verdict == "sharp":
            self.restore_msg.show()
            self.restore_msg.setText(self.t("analysis.sharp_notice"))
            self.restore_msg.setStyleSheet(f"color: {theme.INFO};")
        elif self.analysis.verdict == "borderline":
            self.restore_msg.show()
            self.restore_msg.setText(self.t("analysis.borderline_notice"))
            self.restore_msg.setStyleSheet(f"color: {theme.WARN};")
        else:
            self.restore_msg.hide()

    def _status(self, key: str, tone: str = "normal", **kwargs) -> None:
        self._status_key = key
        self._status_kwargs = kwargs
        self.status_label.setText(self.t(key, **kwargs))
        color = {"normal": theme.ACCENT, "warn": theme.WARN,
                 "error": theme.DANGER, "muted": theme.MUTED_2}.get(tone, theme.ACCENT)
        self.status_dot.setStyleSheet(f"background: {color}; border-radius: 3px;")

    def _set_progress(self, value: float) -> None:
        self.footer_progress.setValue(int(max(0.0, min(1.0, value)) * 1000))

    # --------------------------------------------------------------- open/load
    def _open_dialog(self) -> None:
        if self._busy:
            return
        start = str(self.settings.value("last_dir", str(Path.home())))
        path, _ = QFileDialog.getOpenFileName(
            self, self.t("dialog.open_title"), start, FILE_DIALOG_FILTER)
        if path:
            self.load_path(path)

    def load_path(self, path: str | Path) -> None:
        if self._busy:
            return
        p = Path(path)
        if not is_supported(p):
            self._show_error("unsupported", "")
            return
        self.settings.setValue("last_dir", str(p.parent))
        self._state = "loading"
        self._rejection_shown = False
        self.image = None
        self.analysis = None
        self.restored_preview = None
        self._preview_original = None
        self._dirty = False
        self.compare.clear()
        self.preview_pill.hide()
        self.canvas_stack.setCurrentWidget(self.empty_state)
        self.source_empty.hide()
        self.source_loaded.show()
        self.source_name.set_full_text(p.name)
        self.source_brief.setText(self.t("status.loading"))
        self.thumb.setPixmap(QPixmap())
        self.source_tag.hide()
        for key, (lab, val) in self._meta_rows.items():
            lab.hide()
            val.hide()
            val.setText("—")
        self._analysis_show_busy()
        self._set_busy(True, "loading")
        self._status("status.loading")
        self._set_progress(0.0)
        self.setWindowTitle(f"LucidFocus · 明焦 — {p.name}")

        worker = LoadAnalyzeWorker(p)
        worker.loaded.connect(self._on_image_loaded)
        worker.analysed.connect(self._on_analysis_done)
        worker.progress.connect(self._on_worker_progress)
        worker.failed.connect(self._on_worker_failed)
        worker.finished.connect(self._on_worker_finished)
        self._active_worker = worker
        worker.start()

    def _on_worker_progress(self, key: str, value: float) -> None:
        self._set_progress(value)
        if self._state in {"loading", "analysing"}:
            self.analysis_body.setText(self.t(key))
            self.analysis_progress.setValue(int(value * 1000))
        elif self._busy_kind == "restoring":
            self.status_label.setText(self.t(key))
        elif self._busy_kind == "exporting":
            self.status_label.setText(self.t(key))
            if self._export_dialog is not None:
                self._export_dialog.set_progress(value, self.t(key))

    def _on_image_loaded(self, image: LoadedImage) -> None:
        self.image = image
        self._preview_original = resize_long_edge(image.rgb, PREVIEW_EDGE, linear=True)
        self.compare.set_images(self._preview_original)
        self.compare.set_mode("original")
        self.view_seg.set_value("original")
        self.zoom_label.setText(self.t("view.fit_value"))
        self.canvas_stack.setCurrentWidget(self.compare)
        self._state = "analysing"
        self._analysis_show_busy()
        self._refresh_source_ui()
        self._refresh_output_ui()
        self._sync_mode_defaults()
        self._status("status.analyzing")
        self.setWindowTitle(f"LucidFocus · 明焦 — {image.display_name}")

    def _on_analysis_done(self, result: AnalysisResult) -> None:
        self.analysis = result
        self._state = "ready"
        self._set_busy(False)
        self._analysis_show_result()
        self._refresh_controls()
        self._refresh_ai_status()
        self._refresh_output_ui()
        if result.recoverable:
            self.strength.set_value(int(round(result.recommended_strength * 100)))
            self.sigma_slider.set_value(int(round(result.blur_sigma_px * 10)))
            if self._ai_available and self.ai_toggle.isChecked():
                recommended_ai = max(0.30, min(0.65,
                                               0.28 + 0.09 * result.blur_sigma_px))
                self.ai_strength.set_value(int(round(recommended_ai * 100)))
            self._status("status.analysed")
        else:
            self._status("status.analysed", tone="warn")
            QTimer.singleShot(260, self._show_rejection_dialog)

    def _on_worker_failed(self, code: str, detail: str, params: dict) -> None:
        self._close_export_dialog()
        self._set_busy(False)
        if code == "cancelled":
            self._status("status.cancelled", tone="muted")
            return
        if self.image is None:
            self._state = "empty"
            self._reset_state()
        else:
            self._state = "ready"
        self._show_error(code, detail, params or {})
        self._status("status.error", tone="error")

    def _on_worker_finished(self) -> None:
        worker = self.sender()
        if worker is self._active_worker:
            self._active_worker = None
        if worker is not None:
            worker.deleteLater()
        QTimer.singleShot(0, self._settle_after_task)

    def _settle_after_task(self) -> None:
        """Re-enable controls after a worker finishes, regardless of signal order."""
        if self._export_dialog is not None:
            return
        if self._active_worker is not None and self._active_worker.isRunning():
            return
        if self._busy:
            self._set_busy(False)
        self._refresh_controls()
        if self.isVisible():
            try:
                self.raise_()
                self.activateWindow()
                if self.windowHandle() is not None:
                    self.windowHandle().requestActivate()
            except Exception:
                pass

    # --------------------------------------------------------------- analysis
    def _analysis_show_busy(self) -> None:
        self.gauge.set_score(None, animate=False)
        self.analysis_pill.hide()
        self.confidence_pill.hide()
        self.analysis_body.setText(self.t("analysis.analysing"))
        self.analysis_stats.hide()
        self.analysis_notice.hide()
        self.analysis_scale_note.hide()
        self.analysis_progress.show()
        self.analysis_progress.setValue(0)
        self.restore_msg.hide()

    def _analysis_show_result(self) -> None:
        a = self.analysis
        if a is None:
            return
        self.analysis_progress.hide()
        self.gauge.set_score(a.focus_score)
        self.analysis_pill.show()
        self.analysis_pill.set_kind({
            "sharp": "BadgeAccent", "recoverable": "BadgeAccent",
            "borderline": "BadgeWarn",
        }.get(a.verdict, "BadgeDanger"))
        self.analysis_pill.setText(self.t(f"verdict.{a.verdict}"))
        self.analysis_body.setText(self.t(f"verdict.{a.verdict}.body"))
        self.confidence_pill.show()
        self.confidence_pill.setText(
            self.t("analysis.confidence_value", v=int(round(a.confidence * 100))))
        self.analysis_stats.show()
        self.stat_blur_type.set_value(self.t(f"blur.{a.blur_type}"))
        if a.verdict == "sharp":
            self.stat_radius.set_value(f"< 1.0 {self.t('analysis.px')}")
        else:
            self.stat_radius.set_value(f"{a.blur_sigma_px:.1f} {self.t('analysis.px')}")
        self.stat_edge.set_value(self._level_text(a.detail_score))
        self.stat_noise.set_value(self._level_text(a.noise_level))
        self.detail_edges.set_value(str(a.edge_count))
        self.detail_hf.set_value(f"{a.hf_ratio * 100:.2f}%")
        self.detail_span.set_value(f"{a.edge_width_px:.2f} px")
        self.detail_confidence.set_value(f"{a.confidence * 100:.0f}%")
        self.analysis_scale_note.setText(
            self.t("analysis.scale_note", mp=a.analysis_megapixels))
        self.analysis_scale_note.show()
        if a.verdict == "borderline":
            self.analysis_notice.set_kind("Warn")
            self.analysis_notice.set_text(self.t("analysis.borderline_notice"))
            self.analysis_notice.show()
        elif a.verdict == "sharp":
            self.analysis_notice.set_kind("Info")
            self.analysis_notice.set_text(self.t("analysis.sharp_notice"))
            self.analysis_notice.show()
        elif not a.recoverable:
            self.analysis_notice.set_kind("Danger")
            if "too_small" in a.reasons:
                text = self.t("analysis.too_small_short")
            elif "low_detail" in a.reasons:
                text = self.t("analysis.low_detail_short")
            else:
                text = self.t("analysis.too_blurred_short")
            self.analysis_notice.set_text(text)
            self.analysis_notice.show()
        else:
            self.analysis_notice.hide()

    def _level_text(self, value: float) -> str:
        if value < 0.18:
            return self.t("level.low")
        if value < 0.50:
            return self.t("level.medium")
        return self.t("level.high")

    def _refresh_analysis_ui(self) -> None:
        if self.analysis is not None:
            self._analysis_show_result()
        elif self._state == "analysing":
            self._analysis_show_busy()
        else:
            self.gauge.set_score(None, animate=False)
            self.analysis_pill.hide()
            self.confidence_pill.hide()
            self.analysis_body.setText(self.t("analysis.waiting"))
            self.analysis_stats.hide()
            self.analysis_notice.hide()
            self.analysis_scale_note.hide()
            self.analysis_progress.hide()

    def _show_rejection_dialog(self) -> None:
        a = self.analysis
        if a is None or a.recoverable or self._rejection_shown:
            return
        self._rejection_shown = True
        if "too_small" in a.reasons:
            title = self.t("reject.too_small.title")
            heading = title
            body = self.t("reject.too_small.body", min=480)
            hint = ""
        elif "low_detail" in a.reasons:
            title = self.t("reject.low_detail.title")
            heading = title
            body = self.t("reject.low_detail.body", edges=a.edge_count)
            hint = self.t("reject.low_detail.hint")
        else:
            title = self.t("reject.too_blurred.title")
            heading = title
            body = self.t("reject.too_blurred.body",
                          radius=a.blur_sigma_px, limit=a.blur_limit_px)
            hint = self.t("reject.too_blurred.hint")
        dialog = NoticeDialog(title, heading, body, hint, "danger", self,
                              self.t("app.got_it"))
        dialog.exec()
        self._refresh_controls()

    # ----------------------------------------------------------------- source
    def _refresh_source_ui(self) -> None:
        if self.image is None:
            return
        im = self.image
        self.source_empty.hide()
        self.source_loaded.show()
        self.source_name.set_full_text(im.display_name)
        self.source_brief.setText(f"{im.format_name}  ·  {im.width} × {im.height}")
        self.source_tag.setVisible(im.is_raw)
        self.thumb.set_image(im.rgb)
        ext = im.path.suffix.lower().lstrip(".").upper()
        fmt = im.format_name if im.is_raw else f"{im.format_name} ({ext})"
        values = {
            "dimensions": f"{im.width} × {im.height}",
            "size": human_bytes(im.file_size),
            "format": fmt,
            "camera": im.capture.camera,
            "lens": im.capture.lens,
            "exposure": "  ·  ".join(x for x in (
                im.capture.exposure, im.capture.aperture,
                f"ISO {im.capture.iso}" if im.capture.iso else "",
                im.capture.focal) if x),
        }
        for key, (lab, val) in self._meta_rows.items():
            text = values.get(key, "")
            if text:
                lab.show()
                val.show()
                val.setText(text)
            else:
                lab.hide()
                val.hide()

    # ------------------------------------------------------------------ modes
    def _sync_mode_defaults(self) -> None:
        self.mode_seg.set_value("auto")
        self._advanced_expanded = False
        self._sync_advanced_visibility()
        if self.analysis is not None:
            self.sigma_slider.set_value(max(5, min(80, int(round(self.analysis.blur_sigma_px * 10)))))
            self.strength.set_value(int(round(self.analysis.recommended_strength * 100)))
        self._sync_mode_hint()

    def _sync_mode_hint(self) -> None:
        mode = self.mode_seg.value()
        key = {
            "auto": "restore.mode_auto_hint",
            "defocus": "restore.defocus_hint",
            "motion": "restore.motion_hint",
            "enhance": "restore.enhance_hint",
        }.get(mode, "restore.mode_auto_hint")
        self.mode_hint.setText(self.t(key))

    def _toggle_advanced(self) -> None:
        self._advanced_expanded = not self._advanced_expanded
        self._sync_advanced_visibility()

    def _sync_advanced_visibility(self) -> None:
        mode = self.mode_seg.value()
        if mode in {"defocus", "motion"} and not self._advanced_expanded:
            self._advanced_expanded = True
        self.sigma_slider.setVisible(mode == "defocus")
        self.motion_angle.setVisible(mode == "motion")
        self.motion_length.setVisible(mode == "motion")
        self.advanced_box.setVisible(self._advanced_expanded)
        self.advanced_toggle.setIcon(theme.icon(
            "chevron_down" if self._advanced_expanded else "chevron_right",
            theme.MUTED, 14))

    def _on_mode_changed(self, mode: str) -> None:
        if mode in {"auto", "enhance"}:
            self._advanced_expanded = False
        self._sync_advanced_visibility()
        self._sync_mode_hint()
        if mode == "defocus" and self.analysis is not None:
            self.sigma_slider.set_value(
                max(5, min(80, int(round(self.analysis.blur_sigma_px * 10)))))
        self._on_settings_changed()

    # --------------------------------------------------------------- settings
    def _current_restore_settings(self) -> RestoreSettings:
        mode = self.mode_seg.value()
        return RestoreSettings(
            mode=mode,
            strength=self.strength.value() / 100.0,
            detail=self.detail.value() / 100.0,
            denoise=self.denoise.value() / 100.0,
            scale=self.scale_slider.value() / 100.0,
            sigma_override=(self.sigma_slider.value() / 10.0
                            if mode == "defocus" else None),
            motion_angle=float(self.motion_angle.value()),
            motion_length=self.motion_length.value() / 10.0,
            ai_enabled=bool(self.ai_toggle.isChecked() and self._ai_available),
            ai_strength=self.ai_strength.value() / 100.0,
        )

    def _settings_signature(self) -> tuple:
        s = self._current_restore_settings()
        return (s.mode, round(s.strength, 3), round(s.detail, 3),
                round(s.denoise, 3), round(s.scale, 4),
                None if s.sigma_override is None else round(s.sigma_override, 2),
                s.motion_angle, round(s.motion_length, 1),
                s.ai_enabled, round(s.ai_strength, 3))

    def _on_settings_changed(self, *_args) -> None:
        self._update_output_ui()
        if self.restored_preview is not None:
            if self._settings_signature() != self._last_restore_signature:
                self._dirty = True
        self._refresh_controls()

    def _on_scale_changed(self, _value: int) -> None:
        self._on_settings_changed()

    def _on_format_changed(self, _index: int) -> None:
        fmt = self.format_combo.currentData() or "JPEG"
        self.settings.setValue("output_format", fmt)
        self.quality_slider.setVisible(fmt in {"JPEG", "WebP"})
        self._on_settings_changed()

    def _on_ai_toggled(self, enabled: bool) -> None:
        self.ai_strength.setEnabled(enabled and self._ai_available and not self._busy)
        self._refresh_ai_status()
        self._on_settings_changed()

    def _on_ai_strength_changed(self, _value: int) -> None:
        self._on_settings_changed()

    def _refresh_ai_status(self) -> None:
        if not hasattr(self, "ai_status"):
            return
        if not self._ai_available:
            self.ai_status.setText(self.t("ai.unavailable"))
            self.ai_status.setStyleSheet(f"color: {theme.DANGER};")
            return
        if not self.ai_toggle.isChecked():
            self.ai_status.setText(self.t("ai.disabled"))
            self.ai_status.setStyleSheet(f"color: {theme.MUTED};")
            return
        result = self.restored_preview
        if result is not None and result.ai_applied:
            if result.ai_face_count == 1:
                text = self.t("ai.applied_one", s=result.ai_seconds)
            elif result.ai_face_count:
                text = self.t("ai.applied", s=result.ai_seconds,
                              n=result.ai_face_count)
            else:
                text = self.t("ai.applied_no_face", s=result.ai_seconds)
            self.ai_status.setText(text)
            self.ai_status.setStyleSheet(f"color: {theme.ACCENT};")
        else:
            self.ai_status.setText(self.t("ai.ready"))
            self.ai_status.setStyleSheet(f"color: {theme.MUTED};")

    # ----------------------------------------------------------------- output
    def _refresh_output_ui(self) -> None:
        if self.image is None:
            self.orig_dims_row.set_value("—")
            self.out_dims_row.set_value("—")
            self.min_note.setText("")
            self.scale_notice.hide()
            self.preview_note.setText("")
            self.export_estimate.setText("")
            return
        im = self.image
        lo, _hi = output_scale_bounds(im)
        min_pct = int(np.ceil(lo * 100 - 1e-6))
        self.scale_slider.set_range(min_pct, 100)
        if self.scale_slider.value() < min_pct:
            self.scale_slider.set_value(min_pct)
        scale = constrained_scale(im, self.scale_slider.value() / 100.0)
        w, h = output_dimensions(im, scale)
        min_long = int(round(max(im.width, im.height) * lo))
        self.orig_dims_row.set_value(f"{im.width} × {im.height}")
        self.out_dims_row.set_value(f"{w} × {h}")
        pct = int(round(min_long / max(im.long_edge, 1) * 100))
        self.min_note.setText(self.t("output.min_note", min=min_long, pct=pct))
        self.scale_notice.setVisible(scale < 0.9995)
        self.preview_note.setText(self.t("restore.preview_note", w=w, h=h))
        if scale < 0.9995:
            self.scale_notice.set_text(self.t("output.downscale_warning"))
        self._update_export_estimate(w, h)

    def _update_export_estimate(self, w: int, h: int) -> None:
        fmt = self.format_combo.currentData() or "JPEG"
        quality = self.quality_slider.value()
        fake = RestoredImage(rgb=np.zeros((1, 1, 3), np.float32), width=w, height=h,
                             applied_sigma=0, mode="", elapsed_seconds=0)
        size = estimated_export_bytes(fake, ExportSettings(format=fmt, quality=quality))
        self.export_estimate.setText(f"{self.t('output.estimated')}  ·  {size}")

    def _update_output_ui(self) -> None:
        self._refresh_output_ui()

    def _on_zoom_changed(self, zoom: float) -> None:
        self.zoom_label.setText(f"{int(round(zoom * 100))}%")

    def _reset_zoom(self) -> None:
        self.compare.reset_view()
        self.zoom_label.setText(self.t("view.fit_value"))

    def _actual_zoom(self) -> None:
        fit = self.compare._fit_scale()
        if fit > 0:
            self.compare.set_zoom(1.0 / fit)
            self.zoom_label.setText(f"{int(round(self.compare.zoom() * 100))}%")

    def _on_view_mode(self, mode: str) -> None:
        if mode in {"restored", "split"} and self.restored_preview is None:
            self.view_seg.set_value("original")
            return
        self.compare.set_mode(mode)

    # --------------------------------------------------------------- restore
    def _start_restore(self) -> None:
        if self.image is None or self.analysis is None or not self.analysis.recoverable:
            return
        if self._busy:
            return
        settings = self._current_restore_settings()
        self._last_restore_signature = self._settings_signature()
        self._set_busy(True, "restoring")
        self._state = "restoring"
        self.restore_msg.show()
        self.restore_msg.setText(self.t("restore.preparing"))
        self.restore_msg.setStyleSheet(f"color: {theme.MUTED};")
        self._status("status.restoring")
        self._set_progress(0.0)
        worker = PreviewWorker(self.image, self.analysis, settings)
        worker.progress.connect(self._on_worker_progress)
        worker.succeeded.connect(self._on_preview_done)
        worker.failed.connect(self._on_worker_failed)
        worker.finished.connect(self._on_worker_finished)
        self._active_worker = worker
        worker.start()

    def _on_preview_done(self, result: RestoredImage) -> None:
        self._set_busy(False)
        self.restored_preview = result
        self.compare.set_restored(result.rgb)
        self.compare.set_mode("split")
        self.view_seg.set_value("split")
        self.preview_pill.show()
        self.preview_pill.setText(self.t("view.preview_ai") if result.ai_applied
                                  else self.t("view.preview_badge"))
        self.preview_pill.setToolTip(self.t(
            "restore.preview_note", w=result.width, h=result.height))
        self._dirty = False
        self._state = "ready"
        self._status("status.restored", s=result.elapsed_seconds)
        self._refresh_controls()
        self._refresh_ai_status()
        self._refresh_output_ui()

    # ----------------------------------------------------------------- export
    def _start_export(self) -> None:
        if self.image is None or self.analysis is None or self.restored_preview is None:
            return
        if self._busy:
            return
        fmt = self.format_combo.currentData() or "JPEG"
        suggested = suggest_output_path(self.image, fmt)
        start = str(suggested)
        path_str, _ = QFileDialog.getSaveFileName(
            self, self.t("dialog.save_title"), start,
            f"{fmt} (*.{suggested.suffix.lstrip('.').replace('.', '')})")
        if not path_str:
            return
        dest = Path(path_str)
        suffix_map = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG",
                      ".tif": "TIFF", ".tiff": "TIFF", ".webp": "WebP"}
        inferred = suffix_map.get(dest.suffix.lower())
        if inferred is None:
            ext = {"JPEG": ".jpg", "PNG": ".png", "TIFF": ".tif", "WEBP": ".webp"}[fmt]
            dest = dest.with_suffix(ext)
        elif inferred != fmt:
            fmt = inferred
            idx = self.format_combo.findData(fmt)
            if idx >= 0:
                self.format_combo.blockSignals(True)
                self.format_combo.setCurrentIndex(idx)
                self.format_combo.blockSignals(False)
                self.quality_slider.setVisible(fmt in {"JPEG", "WebP"})
        if dest.exists():
            answer = QMessageBox.question(
                self, self.t("dialog.overwrite_title"),
                self.t("dialog.overwrite_body", name=dest.name),
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if answer != QMessageBox.Yes:
                return
        self.settings.setValue("last_dir", str(dest.parent))
        export_settings = ExportSettings(
            format=fmt, quality=self.quality_slider.value(),
            keep_metadata=self.metadata_toggle.isChecked())
        self.settings.setValue("quality", self.quality_slider.value())
        self.settings.setValue("keep_metadata", self.metadata_toggle.isChecked())
        self._set_busy(True, "exporting")
        self._state = "exporting"
        self._status("status.exporting", format=fmt)
        self._set_progress(0.0)
        out_w, out_h = output_dimensions(self.image, self._current_restore_settings().scale)
        self._export_dialog = ExportProgressDialog(
            self, self.t,
            self.t("export.progress_title"),
            self.t("export.progress_body"),
            dest.name,
            self.t("export.progress_info", format=fmt, w=out_w, h=out_h))
        self._export_dialog.show_centered()
        worker = ExportWorker(self.image, self.analysis,
                              self._current_restore_settings(), export_settings, dest)
        worker.progress.connect(self._on_worker_progress)
        worker.succeeded.connect(self._on_export_done)
        worker.failed.connect(self._on_worker_failed)
        worker.finished.connect(self._on_worker_finished)
        self._active_worker = worker
        worker.start()

    def _on_export_done(self, path) -> None:
        self._set_busy(False)
        self._state = "ready"
        self._last_export_path = Path(path)
        self._status("output.saved", path=str(path))
        if self._export_dialog is not None:
            self._export_dialog.complete()
            QTimer.singleShot(550, self._finish_export_success)
        else:
            self._finish_export_success()
        self._refresh_controls()

    def _show_last_export(self) -> None:
        if self._toast_path is not None:
            open_in_file_manager(self._toast_path)
        self.toast.hide()

    def _finish_export_success(self) -> None:
        dialog = self._export_dialog
        self._export_dialog = None
        if dialog is not None:
            dialog._active = False
            dialog.close()
            dialog.deleteLater()
        if self._last_export_path is None:
            return
        self._toast_path = self._last_export_path
        self.toast_label.setText(self.t("toast.saved",
                                        name=self._last_export_path.name))
        self.toast.show()
        self.toast.adjustSize()
        self._position_toast()
        self._toast_timer.start(6500)
        QTimer.singleShot(0, self._settle_after_task)

    def _close_export_dialog(self) -> None:
        dialog = self._export_dialog
        self._export_dialog = None
        if dialog is not None:
            dialog._active = False
            dialog.close()
            dialog.deleteLater()

    # ------------------------------------------------------------------ toast
    def _position_toast(self) -> None:
        if not hasattr(self, "toast") or not self.toast.isVisible():
            return
        self.toast.adjustSize()
        w = min(max(self.toast.width(), 300), 540)
        self.toast.resize(w, self.toast.height())
        x = (self._central.width() - w) // 2
        y = self._central.height() - 36 - self.toast.height() - 18
        self.toast.move(max(12, x), max(60, y))
        self.toast.raise_()

    # ----------------------------------------------------------------- errors
    def _show_error(self, code: str, detail: str, params: dict | None = None) -> None:
        params = params or {}
        t = self.t
        if code == "unsupported":
            body = t("error.unsupported")
        elif code == "missing":
            body = t("error.missing")
        elif code == "decode":
            body = t("error.decode")
        elif code == "raw":
            body = t("error.raw")
        elif code == "too_large":
            body = t("error.too_large", mp=params.get("mp", 0),
                     limit=params.get("limit", 110))
        elif code == "memory":
            body = t("error.memory")
        elif code == "export":
            body = t("error.export")
        elif code == "ai":
            body = t("error.ai")
        else:
            body = t("error.unknown", detail=detail[:300])
        title_key = {"export": "error.export_title", "ai": "error.ai_title"}.get(
            code, "error.title")
        ErrorDialog(t(title_key), body, "", self, t("app.got_it")).exec()
        if self.image is None:
            self._reset_state()

    # ------------------------------------------------------------------ about
    def _show_about(self) -> None:
        AboutDialog(self.t, self).exec()

    # ------------------------------------------------------------- drag & drop
    def dragEnterEvent(self, event) -> None:  # type: ignore[override]
        if self._busy or not event.mimeData().hasUrls():
            return
        for url in event.mimeData().urls():
            if url.isLocalFile() and is_supported(url.toLocalFile()):
                event.acceptProposedAction()
                self.drop_overlay.set_active(True)
                return

    def dragLeaveEvent(self, event) -> None:  # type: ignore[override]
        self.drop_overlay.set_active(False)

    def dropEvent(self, event) -> None:  # type: ignore[override]
        self.drop_overlay.set_active(False)
        if self._busy:
            return
        for url in event.mimeData().urls():
            if url.isLocalFile() and is_supported(url.toLocalFile()):
                self.load_path(url.toLocalFile())
                event.acceptProposedAction()
                return

    # ---------------------------------------------------------------- geometry
    def _restore_geometry(self) -> None:
        geometry = self.settings.value("geometry")
        if geometry is not None:
            self.restoreGeometry(geometry)

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        if hasattr(self, "drop_overlay"):
            self.drop_overlay.setGeometry(self._central.rect())
        if hasattr(self, "toast"):
            self._position_toast()
        if hasattr(self, "privacy_pill"):
            self.privacy_pill.setVisible(self.width() >= 1240)

    def closeEvent(self, event) -> None:  # type: ignore[override]
        if self._active_worker is not None and self._active_worker.isRunning():
            answer = QMessageBox.question(
                self, self.t("dialog.quit_title"), self.t("dialog.quit_body"),
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if answer != QMessageBox.Yes:
                event.ignore()
                return
            self._active_worker.cancel()
            self._active_worker.wait(8000)
            if self._active_worker is not None and self._active_worker.isRunning():
                event.ignore()
                return
        self.settings.setValue("geometry", self.saveGeometry())
        super().closeEvent(event)
