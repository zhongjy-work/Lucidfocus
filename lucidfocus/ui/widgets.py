"""Reusable interface building blocks."""
from __future__ import annotations

from typing import Iterable

from PySide6.QtCore import (QEasingCurve, QRectF, QSize, Qt, QVariantAnimation,
                            Signal)
from PySide6.QtGui import (QColor, QFont, QPainter, QPen,
                           QPixmap)
from PySide6.QtWidgets import (QButtonGroup, QCheckBox, QFrame, QHBoxLayout,
                               QLabel, QProgressBar, QPushButton, QSizePolicy,
                               QSlider, QVBoxLayout, QWidget)

from . import theme


class Card(QFrame):
    """A rounded panel with an optional uppercase section label."""

    def __init__(self, title: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        self._outer = QVBoxLayout(self)
        self._outer.setContentsMargins(15, 13, 15, 14)
        self._outer.setSpacing(9)
        self.header = QHBoxLayout()
        self.header.setContentsMargins(0, 0, 0, 0)
        self.header.setSpacing(8)
        self.title_label = QLabel(title.upper())
        self.title_label.setObjectName("CardTitle")
        self.header.addWidget(self.title_label)
        self.header.addStretch(1)
        self._outer.addLayout(self.header)
        self.body = QVBoxLayout()
        self.body.setContentsMargins(0, 0, 0, 0)
        self.body.setSpacing(10)
        self._outer.addLayout(self.body)

    def set_title(self, title: str) -> None:
        self.title_label.setText(title.upper())

    def add_header_widget(self, widget: QWidget) -> None:
        self.header.addWidget(widget)

    def add(self, widget: QWidget) -> None:
        self.body.addWidget(widget)

    def add_layout(self, layout) -> None:
        self.body.addLayout(layout)


class Divider(QFrame):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Divider")
        self.setFixedHeight(1)


class SegmentedControl(QFrame):
    changed = Signal(str)

    def __init__(self, items: Iterable[tuple[str, str]], parent: QWidget | None = None,
                 accent: bool = False, stretch: bool = True) -> None:
        super().__init__(parent)
        self.setObjectName("Segmented")
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(3, 3, 3, 3)
        self._layout.setSpacing(2)
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._buttons: dict[str, QPushButton] = {}
        self._accent = accent
        for key, label in items:
            btn = QPushButton(label)
            btn.setObjectName("SegmentAccent" if accent else "Segment")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            if stretch:
                btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            btn.clicked.connect(lambda _=False, k=key: self._on_click(k))
            self._group.addButton(btn)
            self._layout.addWidget(btn)
            self._buttons[key] = btn
        if items:
            first = next(iter(self._buttons))
            self._buttons[first].setChecked(True)
        self._value = first if self._buttons else ""

    def _on_click(self, key: str) -> None:
        if key == self._value:
            return
        self._value = key
        self.changed.emit(key)

    def value(self) -> str:
        return self._value

    def set_value(self, key: str, emit: bool = False) -> None:
        if key not in self._buttons:
            return
        self._value = key
        self._buttons[key].setChecked(True)
        if emit:
            self.changed.emit(key)

    def set_item_text(self, key: str, text: str) -> None:
        if key in self._buttons:
            self._buttons[key].setText(text)

    def set_item_enabled(self, key: str, enabled: bool) -> None:
        if key in self._buttons:
            self._buttons[key].setEnabled(enabled)


class LabeledSlider(QWidget):
    valueChanged = Signal(int)

    def __init__(self, label: str, minimum: int = 0, maximum: int = 100,
                 value: int = 50, suffix: str = "%", divisor: int = 1,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._suffix = suffix
        self._divisor = max(1, int(divisor))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        self.label = QLabel(label)
        self.label.setObjectName("Muted")
        self.value_label = QLabel("")
        self.value_label.setObjectName("Mono")
        self.value_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        top.addWidget(self.label)
        top.addStretch(1)
        top.addWidget(self.value_label)
        layout.addLayout(top)
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(minimum, maximum)
        self.slider.setValue(value)
        self.slider.valueChanged.connect(self._on_value)
        layout.addWidget(self.slider)
        self._update(value)

    def _on_value(self, value: int) -> None:
        self._update(value)
        self.valueChanged.emit(value)

    def _update(self, value: int) -> None:
        shown = value / self._divisor
        text = f"{shown:.1f}" if self._divisor > 1 else f"{value}"
        self.value_label.setText(f"{text}{self._suffix}")

    def value(self) -> int:
        return self.slider.value()

    def set_value(self, value: int, emit: bool = False) -> None:
        self.slider.blockSignals(True)
        self.slider.setValue(int(value))
        self.slider.blockSignals(False)
        self._update(self.slider.value())
        if emit:
            self.valueChanged.emit(self.slider.value())

    def set_label(self, text: str) -> None:
        self.label.setText(text)

    def set_suffix(self, suffix: str) -> None:
        self._suffix = suffix
        self._update(self.slider.value())

    def set_range(self, minimum: int, maximum: int) -> None:
        self.slider.setRange(minimum, maximum)


class ScoreGauge(QWidget):
    """A 270° focus gauge with a soft pulse-free animation."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedSize(132, 116)
        self._target = 0.0
        self._display = 0.0
        self._active = False
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(650)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self._anim.valueChanged.connect(self._set_display)
        self._caption = "FOCUS"

    def set_caption(self, text: str) -> None:
        self._caption = text
        self.update()

    def _set_display(self, value) -> None:
        self._display = float(value)
        self.update()

    def set_score(self, score: float | None, animate: bool = True) -> None:
        if score is None:
            self._active = False
            self._target = 0.0
            self._anim.stop()
            self._display = 0.0
            self.update()
            return
        self._active = True
        self._target = max(0.0, min(100.0, float(score)))
        if animate:
            self._anim.stop()
            self._anim.setStartValue(float(self._display))
            self._anim.setEndValue(float(self._target))
            self._anim.start()
        else:
            self._display = self._target
            self.update()

    def _color(self) -> QColor:
        if not self._active:
            return QColor(theme.BORDER_HI)
        if self._display >= 68:
            return QColor(theme.ACCENT)
        if self._display >= 38:
            return QColor(theme.WARN)
        return QColor(theme.DANGER)

    def paintEvent(self, event) -> None:  # type: ignore[override]
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        rect = QRectF(14, 10, 104, 104)
        pen = QPen(QColor(theme.SURFACE_3), 7)
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        p.drawArc(rect, 225 * 16, -270 * 16)
        pen = QPen(self._color(), 7)
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        span = -270.0 * (self._display / 100.0)
        p.drawArc(rect, 225 * 16, int(span * 16))
        # subtle end dot
        if self._active and self._display > 0.5:
            import math
            angle = math.radians(225 + span)
            cx = rect.center().x() + rect.width() / 2 * math.cos(angle)
            cy = rect.center().y() - rect.height() / 2 * math.sin(angle)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(theme.TEXT))
            p.drawEllipse(QRectF(cx - 1.8, cy - 1.8, 3.6, 3.6))
        p.setPen(QColor(theme.TEXT))
        f = QFont(self.font())
        f.setPointSizeF(26)
        f.setWeight(QFont.DemiBold)
        p.setFont(f)
        text = "—" if not self._active else str(int(round(self._display)))
        p.drawText(QRectF(0, 40, self.width(), 42), Qt.AlignCenter, text)
        f.setPointSizeF(7.4)
        f.setWeight(QFont.DemiBold)
        f.setLetterSpacing(QFont.AbsoluteSpacing, 1.3)
        p.setFont(f)
        p.setPen(QColor(theme.MUTED))
        p.drawText(QRectF(0, 80, self.width(), 18), Qt.AlignCenter, self._caption)
        p.end()


class StatRow(QWidget):
    def __init__(self, label: str, value: str = "—", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        self.label = QLabel(label)
        self.label.setObjectName("MutedSmall")
        self.value = QLabel(value)
        self.value.setObjectName("Mono")
        self.value.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        layout.addWidget(self.label)
        layout.addStretch(1)
        layout.addWidget(self.value)

    def set_value(self, value: str) -> None:
        self.value.setText(value)

    def set_label(self, text: str) -> None:
        self.label.setText(text)


class Pill(QLabel):
    def __init__(self, text: str, kind: str = "Badge", parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        self.setObjectName(kind)
        self.setAlignment(Qt.AlignCenter)
        self.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)

    def set_kind(self, kind: str) -> None:
        self.setObjectName(kind)
        self.style().unpolish(self)
        self.style().polish(self)


class IconButton(QPushButton):
    def __init__(self, icon_name: str, tooltip: str = "", size: int = 32,
                 color: str = theme.MUTED, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Ghost")
        self.setFixedSize(size, size)
        self.setIconSize(QSize(16, 16))
        self._icon_name = icon_name
        self._color = color
        self.setIcon(theme.icon(icon_name, color, 18))
        self.setToolTip(tooltip)
        self.setCursor(Qt.PointingHandCursor)

    def set_icon_name(self, name: str, color: str | None = None) -> None:
        self._icon_name = name
        if color:
            self._color = color
        self.setIcon(theme.icon(self._icon_name, self._color, 18))

    def set_tooltip(self, text: str) -> None:
        self.setToolTip(text)


class NoticeBox(QFrame):
    def __init__(self, text: str = "", kind: str = "Info",
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName(f"Notice{kind}")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(8)
        self.icon_label = QLabel()
        self.icon_label.setPixmap(theme.icon(
            "alert" if kind in {"Warn", "Danger"} else "info",
            theme.WARN if kind == "Warn" else theme.DANGER if kind == "Danger" else theme.INFO,
            15).pixmap(15, 15))
        self.icon_label.setFixedWidth(16)
        self.text_label = QLabel(text)
        self.text_label.setWordWrap(True)
        self.text_label.setObjectName("MutedSmall")
        layout.addWidget(self.icon_label, 0, Qt.AlignTop)
        layout.addWidget(self.text_label, 1)

    def set_text(self, text: str) -> None:
        self.text_label.setText(text)

    def set_kind(self, kind: str) -> None:
        self.setObjectName(f"Notice{kind}")
        self.icon_label.setPixmap(theme.icon(
            "alert" if kind in {"Warn", "Danger"} else "info",
            theme.WARN if kind == "Warn" else theme.DANGER if kind == "Danger" else theme.INFO,
            15).pixmap(15, 15))
        self.style().unpolish(self)
        self.style().polish(self)


class ElidedLabel(QLabel):
    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        self._full = text
        self.setTextInteractionFlags(Qt.NoTextInteraction)

    def set_full_text(self, text: str) -> None:
        self._full = text
        self.setText(text)
        self.setToolTip(text)

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        metrics = self.fontMetrics()
        elided = metrics.elidedText(self._full, Qt.ElideMiddle, max(10, self.width()))
        super().setText(elided)


class ToggleRow(QWidget):
    toggled = Signal(bool)

    def __init__(self, text: str, checked: bool = True,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.check = QCheckBox(text)
        self.check.setChecked(checked)
        self.check.toggled.connect(self.toggled.emit)
        layout.addWidget(self.check)
        layout.addStretch(1)

    def isChecked(self) -> bool:
        return self.check.isChecked()

    def setChecked(self, value: bool) -> None:
        self.check.setChecked(value)

    def setText(self, text: str) -> None:
        self.check.setText(text)


class Thumbnail(QLabel):
    def __init__(self, size: int = 58, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._size = size
        self.setFixedSize(size, size)
        self.setScaledContents(False)
        self.setStyleSheet(
            f"background: {theme.SURFACE_2}; border: 1px solid {theme.BORDER}; "
            f"border-radius: 10px;")
        self._pixmap: QPixmap | None = None

    def set_image(self, rgb) -> None:
        import numpy as np
        from PySide6.QtGui import QImage
        arr = np.clip(rgb * 255 + 0.5, 0, 255).astype(np.uint8)
        h, w = arr.shape[:2]
        qimg = QImage(arr.data, w, h, 3 * w, QImage.Format_RGB888).copy()
        pix = QPixmap.fromImage(qimg).scaled(
            self._size, self._size, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        # centre-crop
        x = max(0, (pix.width() - self._size) // 2)
        y = max(0, (pix.height() - self._size) // 2)
        pix = pix.copy(x, y, self._size, self._size)
        self._pixmap = pix
        self.setPixmap(pix)
        self.setStyleSheet(
            f"background: {theme.SURFACE_2}; border: 1px solid {theme.BORDER}; "
            f"border-radius: 10px;")


class DropOverlay(QWidget):
    """Full-window drop target overlay."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self.hide()
        self._active = False
        self._main = "释放以打开"
        self._sub = "JPEG · PNG · TIFF · HEIC · RAW"

    def set_texts(self, main: str, sub: str) -> None:
        self._main = main
        self._sub = sub
        self.update()

    def set_active(self, active: bool) -> None:
        self._active = active
        if active:
            self.raise_()
            self.show()
        else:
            self.hide()
        self.update()

    def paintEvent(self, event) -> None:  # type: ignore[override]
        if not self._active:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.fillRect(self.rect(), QColor(6, 11, 13, 220))
        margin = 26
        rect = QRectF(margin, margin, self.width() - margin * 2,
                      self.height() - margin * 2)
        pen = QPen(QColor(theme.ACCENT), 1.6, Qt.DashLine)
        pen.setDashPattern([7, 5])
        p.setPen(pen)
        p.setBrush(QColor(99, 230, 196, 12))
        p.drawRoundedRect(rect, 22, 22)
        p.setPen(QColor(theme.ACCENT))
        f = QFont(self.font())
        f.setPointSizeF(18)
        f.setWeight(QFont.DemiBold)
        p.setFont(f)
        p.drawText(rect.adjusted(0, 0, 0, -30), Qt.AlignCenter, self._main)
        f.setPointSizeF(10)
        f.setWeight(QFont.Normal)
        p.setFont(f)
        p.setPen(QColor(theme.MUTED))
        p.drawText(rect.adjusted(0, 40, 0, 0), Qt.AlignCenter, self._sub)
        p.end()


class IndeterminateBar(QProgressBar):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setRange(0, 0)
        self.setTextVisible(False)
        self.setFixedHeight(3)
