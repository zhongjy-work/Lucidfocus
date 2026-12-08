"""Circular export progress dialog."""
from __future__ import annotations

import math

from PySide6.QtCore import QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (QDialog, QFrame, QHBoxLayout, QLabel,
                               QVBoxLayout, QWidget)

from . import theme


class CircularProgress(QWidget):
    """A mint ring progress indicator with an optional busy shimmer."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedSize(142, 142)
        self._value = 0.0
        self._target = 0.0
        self._busy = False
        self._complete = False
        self._phase = 0.0
        self._caption = "EXPORT"
        self._timer = QTimer(self)
        self._timer.setInterval(45)
        self._timer.timeout.connect(self._tick)

    def set_caption(self, text: str) -> None:
        self._caption = text
        self.update()

    def set_progress(self, value: float, busy: bool = False) -> None:
        self._target = max(0.0, min(1.0, float(value)))
        self._value = self._target
        self._busy = busy and 0.0 < self._target < 1.0
        if self._busy:
            if not self._timer.isActive():
                self._timer.start()
        else:
            self._timer.stop()
        self.update()

    def set_complete(self) -> None:
        self._value = self._target = 1.0
        self._complete = True
        self._busy = False
        self._timer.stop()
        self.update()

    def _tick(self) -> None:
        self._phase = (self._phase + 7.0) % 360.0
        self.update()

    def paintEvent(self, event) -> None:  # type: ignore[override]
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        rect = QRectF(13, 13, self.width() - 26, self.height() - 26)
        p.setBrush(Qt.NoBrush)
        base_pen = QPen(QColor(theme.SURFACE_3), 9)
        base_pen.setCapStyle(Qt.RoundCap)
        p.setPen(base_pen)
        p.drawArc(rect, 90 * 16, -360 * 16)

        if self._complete:
            p.setPen(QPen(QColor(theme.ACCENT), 9, Qt.SolidLine, Qt.RoundCap))
            p.drawArc(rect, 90 * 16, -360 * 16)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(theme.ACCENT))
            p.drawEllipse(rect.center(), 48, 48)
            pen = QPen(QColor(theme.INK), 7, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            p.setPen(pen)
            p.drawLine(rect.center() + QRectF(-24, 0, 1, 1).topLeft(),
                       rect.center() + QRectF(-6, 17, 1, 1).topLeft())
            p.drawLine(rect.center() + QRectF(-6, 17, 1, 1).topLeft(),
                       rect.center() + QRectF(26, -16, 1, 1).topLeft())
        else:
            if self._busy:
                busy_pen = QPen(QColor(theme.ACCENT_HI), 4)
                busy_pen.setCapStyle(Qt.RoundCap)
                p.setPen(busy_pen)
                p.drawArc(rect.adjusted(4, 4, -4, -4),
                          int(self._phase * 16), -48 * 16)
            pen = QPen(QColor(theme.ACCENT), 9)
            pen.setCapStyle(Qt.RoundCap)
            p.setPen(pen)
            p.drawArc(rect, 90 * 16, int(-360 * 16 * self._value))

            p.setPen(QColor(theme.TEXT))
            f = QFont(self.font())
            f.setPointSizeF(22)
            f.setWeight(QFont.DemiBold)
            p.setFont(f)
            p.drawText(self.rect(), Qt.AlignCenter, f"{int(round(self._value * 100))}%")
            f.setPointSizeF(7.4)
            f.setWeight(QFont.DemiBold)
            f.setLetterSpacing(QFont.AbsoluteSpacing, 1.2)
            p.setFont(f)
            p.setPen(QColor(theme.MUTED))
            p.drawText(QRectF(0, 88, self.width(), 18), Qt.AlignCenter,
                       self._caption)
        p.end()


class ExportProgressDialog(QDialog):
    """Frameless, window-modal progress dialog shown while exporting."""

    def __init__(self, parent: QWidget, t, title: str, body: str,
                 filename: str, info: str) -> None:
        super().__init__(parent)
        self.t = t
        self._active = True
        self.setWindowTitle(title)
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setModal(True)
        self.setWindowModality(Qt.WindowModal)
        self.setFixedSize(430, 410)
        root = QVBoxLayout(self)
        root.setContentsMargins(14, 14, 14, 14)
        card = QFrame()
        card.setObjectName("ProgressCard")
        root.addWidget(card)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(26, 22, 26, 22)
        layout.setSpacing(8)
        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.addStretch(1)
        self.badge = QLabel(self.t("ai.badge_offline"))
        self.badge.setObjectName("BadgeAccent")
        top.addWidget(self.badge)
        layout.addLayout(top)
        self.title = QLabel(title)
        self.title.setObjectName("H2")
        self.title.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.title)
        self.body = QLabel(body)
        self.body.setObjectName("MutedSmall")
        self.body.setWordWrap(True)
        self.body.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.body)
        layout.addSpacing(4)
        self.ring = CircularProgress()
        self.ring.set_caption(self.t("export.ring_label"))
        layout.addWidget(self.ring, 0, Qt.AlignHCenter)
        self.stage = QLabel("")
        self.stage.setObjectName("Muted")
        self.stage.setAlignment(Qt.AlignCenter)
        self.stage.setWordWrap(True)
        layout.addWidget(self.stage)
        self.filename = QLabel(filename)
        self.filename.setObjectName("Mono")
        self.filename.setAlignment(Qt.AlignCenter)
        self.filename.setWordWrap(True)
        layout.addWidget(self.filename)
        self.info = QLabel(info)
        self.info.setObjectName("Tiny")
        self.info.setAlignment(Qt.AlignCenter)
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        layout.addStretch(1)

    def set_progress(self, value: float, stage: str) -> None:
        self.stage.setText(stage)
        self.ring.set_progress(value, busy=True)

    def complete(self) -> None:
        self._active = False
        self.ring.set_complete()
        self.title.setText(self.t("export.complete"))
        self.body.setText(self.t("export.complete_body"))
        self.stage.setText(self.t("export.complete_stage"))

    def closeEvent(self, event) -> None:  # type: ignore[override]
        if self._active:
            event.ignore()
        else:
            super().closeEvent(event)

    def keyPressEvent(self, event) -> None:  # type: ignore[override]
        if event.key() == Qt.Key_Escape and self._active:
            return
        super().keyPressEvent(event)

    def show_centered(self) -> None:
        parent = self.parentWidget()
        self.show()
        if parent is not None:
            geo = self.frameGeometry()
            geo.moveCenter(parent.frameGeometry().center())
            self.move(geo.topLeft())
        self.raise_()
        self.activateWindow()
