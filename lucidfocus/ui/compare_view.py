"""Zoomable before/after canvas with a draggable split comparison."""
from __future__ import annotations

import math

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (QColor, QFont, QImage, QLinearGradient, QPainter,
                           QPainterPath, QPen, QPixmap, QRadialGradient)
from PySide6.QtWidgets import QPushButton, QSizePolicy, QWidget

from . import theme


def rgb_to_pixmap(rgb: np.ndarray | None) -> QPixmap | None:
    if rgb is None:
        return None
    arr = np.clip(np.asarray(rgb) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    h, w = arr.shape[:2]
    qimg = QImage(arr.data, w, h, 3 * w, QImage.Format_RGB888).copy()
    return QPixmap.fromImage(qimg)


class CompareView(QWidget):
    zoomChanged = Signal(float)
    dividerChanged = Signal(float)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumSize(360, 320)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMouseTracking(True)
        self.setCursor(Qt.ArrowCursor)
        self._original: QPixmap | None = None
        self._restored: QPixmap | None = None
        self._mode = "split"
        self._zoom = 1.0
        self._pan = QPointF(0, 0)
        self._split = 0.5
        self._dragging_pan = False
        self._dragging_split = False
        self._last_pos = QPointF(0, 0)
        self._labels = {"original": "ORIGINAL", "restored": "RESTORED",
                        "preview": "PREVIEW"}
        self._empty = True
        self._hover_split = False
        self.setAccessibleName("Image comparison view")

    # ------------------------------------------------------------------ data
    def set_images(self, original: np.ndarray | None,
                   restored: np.ndarray | None = None) -> None:
        self._original = rgb_to_pixmap(original)
        self._restored = rgb_to_pixmap(restored)
        self._empty = self._original is None
        self._pan = QPointF(0, 0)
        self._zoom = 1.0
        self.update()

    def clear(self) -> None:
        self._original = None
        self._restored = None
        self._empty = True
        self._zoom = 1.0
        self._pan = QPointF(0, 0)
        self.update()

    def set_restored(self, restored: np.ndarray | None) -> None:
        self._restored = rgb_to_pixmap(restored)
        self.update()

    def has_image(self) -> bool:
        return self._original is not None

    def set_mode(self, mode: str) -> None:
        if mode not in {"original", "split", "restored"}:
            return
        self._mode = mode
        self.update()

    def mode(self) -> str:
        return self._mode

    def set_labels(self, original: str, restored: str, preview: str) -> None:
        self._labels = {"original": original, "restored": restored, "preview": preview}
        self.update()

    # ------------------------------------------------------------------ view
    def _fit_scale(self) -> float:
        if self._original is None:
            return 1.0
        margin = 22.0
        iw, ih = self._original.width(), self._original.height()
        vw = max(1.0, self.width() - margin * 2)
        vh = max(1.0, self.height() - margin * 2)
        return min(vw / iw, vh / ih)

    def _draw_scale(self) -> float:
        return self._fit_scale() * self._zoom

    def _image_rect(self) -> QRectF:
        if self._original is None:
            return QRectF()
        scale = self._draw_scale()
        dw = self._original.width() * scale
        dh = self._original.height() * scale
        x = (self.width() - dw) / 2 + self._pan.x()
        y = (self.height() - dh) / 2 + self._pan.y()
        # Clamp panning so the image cannot be lost off-screen.
        margin = 22.0
        if dw <= self.width() - margin * 2:
            x = (self.width() - dw) / 2
        else:
            x = min(margin, max(self.width() - margin - dw, x))
        if dh <= self.height() - margin * 2:
            y = (self.height() - dh) / 2
        else:
            y = min(margin, max(self.height() - margin - dh, y))
        return QRectF(x, y, dw, dh)

    def reset_view(self) -> None:
        self._zoom = 1.0
        self._pan = QPointF(0, 0)
        self.zoomChanged.emit(self._zoom)
        self.update()

    def set_zoom(self, zoom: float, anchor: QPointF | None = None) -> None:
        zoom = max(1.0, min(16.0, float(zoom)))
        if abs(zoom - self._zoom) < 1e-4:
            return
        if anchor is None:
            anchor = QPointF(self.width() / 2, self.height() / 2)
        old_rect = self._image_rect()
        old_scale = self._draw_scale()
        if old_scale <= 0:
            return
        ix = (anchor.x() - old_rect.x()) / old_scale
        iy = (anchor.y() - old_rect.y()) / old_scale
        self._zoom = zoom
        new_scale = self._draw_scale()
        new_w = self._original.width() * new_scale  # type: ignore[union-attr]
        new_h = self._original.height() * new_scale  # type: ignore[union-attr]
        target_x = anchor.x() - ix * new_scale
        target_y = anchor.y() - iy * new_scale
        base_x = (self.width() - new_w) / 2
        base_y = (self.height() - new_h) / 2
        self._pan = QPointF(target_x - base_x, target_y - base_y)
        self.zoomChanged.emit(self._zoom)
        self.update()

    def zoom(self) -> float:
        return self._zoom

    # ----------------------------------------------------------------- paint
    def paintEvent(self, event) -> None:  # type: ignore[override]
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        outer = QRectF(0.5, 0.5, self.width() - 1, self.height() - 1)
        bg = QLinearGradient(0, 0, 0, self.height())
        bg.setColorAt(0, QColor("#0A1114"))
        bg.setColorAt(1, QColor("#070C0E"))
        p.fillRect(self.rect(), bg)
        if self._empty or self._original is None:
            self._paint_stage(p, outer)
            p.end()
            return

        rect = self._image_rect()
        path = QPainterPath()
        path.addRoundedRect(rect, 5, 5)
        p.save()
        p.setClipPath(path)
        # Soft dark surround under the photo.
        p.fillRect(rect, QColor("#030708"))
        if self._mode == "restored" and self._restored is not None:
            p.drawPixmap(rect, self._restored, QRectF(self._restored.rect()))
        elif self._mode == "split" and self._restored is not None:
            p.drawPixmap(rect, self._original, QRectF(self._original.rect()))
            clip_x = rect.x() + rect.width() * self._split
            p.setClipRect(QRectF(clip_x, rect.y(), rect.right() - clip_x, rect.height()))
            p.drawPixmap(rect, self._restored, QRectF(self._restored.rect()))
        else:
            p.drawPixmap(rect, self._original, QRectF(self._original.rect()))
        p.restore()

        p.setPen(QPen(QColor(255, 255, 255, 22), 1))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(rect, 5, 5)
        self._paint_labels(p, rect)
        if self._mode == "split" and self._restored is not None:
            self._paint_divider(p, rect)
        p.end()

    def _paint_stage(self, p: QPainter, rect: QRectF) -> None:
        glow = QRadialGradient(rect.center(), rect.width() * 0.6)
        glow.setColorAt(0.0, QColor(45, 195, 164, 12))
        glow.setColorAt(1.0, QColor(45, 195, 164, 0))
        p.fillRect(rect, glow)

    def _chip(self, p: QPainter, text: str, x: float, y: float,
              accent: bool = False) -> None:
        f = QFont(self.font())
        f.setPointSizeF(7.8)
        f.setWeight(QFont.DemiBold)
        f.setLetterSpacing(QFont.AbsoluteSpacing, 1.0)
        p.setFont(f)
        metrics = p.fontMetrics()
        w = metrics.horizontalAdvance(text) + 18
        h = 21
        r = QRectF(x, y, w, h)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(8, 15, 17, 205))
        p.drawRoundedRect(r, 6, 6)
        p.setPen(QColor(theme.ACCENT) if accent else QColor(theme.TEXT_SOFT))
        p.drawText(r, Qt.AlignCenter, text)

    def _paint_labels(self, p: QPainter, rect: QRectF) -> None:
        y = rect.y() + 12
        if self._mode in {"original", "split"}:
            self._chip(p, self._labels["original"], rect.x() + 12, y)
        if self._mode == "restored" and self._restored is not None:
            self._chip(p, self._labels["restored"], rect.x() + 12, y, accent=True)
        elif self._mode == "split" and self._restored is not None:
            self._chip(p, self._labels["restored"],
                       rect.right() - 104, y, accent=True)
        if self._restored is not None and self._mode != "original":
            # Preview quality badge in the lower-right.
            self._chip(p, self._labels["preview"],
                       rect.right() - 84, rect.bottom() - 33)

    def _paint_divider(self, p: QPainter, rect: QRectF) -> None:
        x = rect.x() + rect.width() * self._split
        p.setPen(QPen(QColor(255, 255, 255, 180), 1.2))
        p.drawLine(QPointF(x, rect.y()), QPointF(x, rect.bottom()))
        cy = rect.center().y()
        p.setPen(QPen(QColor(theme.ACCENT), 1.4))
        p.setBrush(QColor(10, 18, 20, 235))
        p.drawEllipse(QPointF(x, cy), 15, 15)
        # chevrons
        p.setPen(QPen(QColor(theme.ACCENT), 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        for direction in (-1, 1):
            p.drawLine(QPointF(x + direction * 2.5, cy - 4),
                       QPointF(x + direction * 6.0, cy))
            p.drawLine(QPointF(x + direction * 6.0, cy),
                       QPointF(x + direction * 2.5, cy + 4))

    # ---------------------------------------------------------------- events
    def resizeEvent(self, event) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        self.update()

    def _split_at(self, pos: QPointF) -> bool:
        rect = self._image_rect()
        if rect.width() <= 0:
            return False
        x = rect.x() + rect.width() * self._split
        return abs(pos.x() - x) <= 13

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        if self._original is None:
            return
        pos = QPointF(event.position())
        if (event.button() == Qt.LeftButton and self._mode == "split"
                and self._restored is not None and self._split_at(pos)):
            self._dragging_split = True
            self.setCursor(Qt.SizeHorCursor)
            return
        if event.button() == Qt.LeftButton and self._zoom > 1.01:
            self._dragging_pan = True
            self._last_pos = pos
            self.setCursor(Qt.ClosedHandCursor)

    def mouseMoveEvent(self, event) -> None:  # type: ignore[override]
        pos = QPointF(event.position())
        if self._dragging_split:
            rect = self._image_rect()
            if rect.width() > 1:
                self._split = float(max(0.03, min(0.97, (pos.x() - rect.x()) / rect.width())))
                self.dividerChanged.emit(self._split)
                self.update()
            return
        if self._dragging_pan:
            delta = pos - self._last_pos
            self._last_pos = pos
            self._pan += delta
            self.update()
            return
        if (self._mode == "split" and self._restored is not None
                and self._split_at(pos)):
            self.setCursor(Qt.SizeHorCursor)
            self._hover_split = True
        else:
            self._hover_split = False
            self.setCursor(Qt.OpenHandCursor if self._zoom > 1.01 else Qt.ArrowCursor)

    def mouseReleaseEvent(self, event) -> None:  # type: ignore[override]
        self._dragging_split = False
        self._dragging_pan = False
        self.setCursor(Qt.OpenHandCursor if self._zoom > 1.01 else Qt.ArrowCursor)

    def mouseDoubleClickEvent(self, event) -> None:  # type: ignore[override]
        self.reset_view()

    def wheelEvent(self, event) -> None:  # type: ignore[override]
        if self._original is None:
            return
        delta = event.angleDelta().y()
        if delta == 0:
            return
        factor = math.exp(delta * 0.0018)
        self.set_zoom(self._zoom * factor, QPointF(event.position()))
        event.accept()


class EmptyState(QWidget):
    openRequested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self._headline = ""
        self._sub = ""
        self._button = ""
        self._formats = ""
        self._on_open = None
        self.button = QPushButton(self)
        self.button.setObjectName("Primary")
        self.button.setCursor(Qt.PointingHandCursor)
        self.button.setIcon(theme.icon("folder", theme.INK, 17))
        self.button.clicked.connect(self.openRequested.emit)

    def set_texts(self, headline: str, sub: str, button: str, formats: str) -> None:
        self._headline = headline
        self._sub = sub
        self._button = button
        self._formats = formats
        self.button.setText(button)
        self._place_button()
        self.update()

    def set_open_callback(self, fn) -> None:
        self._on_open = fn

    def _place_button(self) -> None:
        width = max(154, self.button.sizeHint().width())
        self.button.resize(width, 40)
        y = int(self.height() * 0.43 + 104)
        self.button.move(int(self.width() / 2 - width / 2), y)

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        self._place_button()

    def paintEvent(self, event) -> None:  # type: ignore[override]
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        bg = QLinearGradient(0, 0, 0, self.height())
        bg.setColorAt(0, QColor("#0A1114"))
        bg.setColorAt(1, QColor("#070C0E"))
        p.fillRect(self.rect(), bg)
        glow = QRadialGradient(QPointF(self.width() / 2, self.height() * 0.46),
                               max(self.width(), self.height()) * 0.52)
        glow.setColorAt(0, QColor(60, 220, 188, 18))
        glow.setColorAt(1, QColor(60, 220, 188, 0))
        p.fillRect(self.rect(), glow)
        cy = self.height() * 0.43
        logo_size = 92
        logo = theme.logo_pixmap(logo_size)
        p.drawPixmap(int(self.width() / 2 - logo_size / 2), int(cy - logo_size - 18), logo)

        f = QFont(self.font())
        f.setPointSizeF(23)
        f.setWeight(QFont.DemiBold)
        p.setFont(f)
        p.setPen(QColor(theme.TEXT))
        p.drawText(QRectF(0, cy + 6, self.width(), 38), Qt.AlignCenter, self._headline)
        f.setPointSizeF(10.5)
        f.setWeight(QFont.Normal)
        p.setFont(f)
        p.setPen(QColor(theme.MUTED))
        p.drawText(QRectF(self.width() * 0.15, cy + 50, self.width() * 0.7, 46),
                   Qt.AlignHCenter | Qt.AlignTop | Qt.TextWordWrap, self._sub)
        f.setPointSizeF(8.2)
        f.setWeight(QFont.DemiBold)
        f.setLetterSpacing(QFont.AbsoluteSpacing, 0.8)
        p.setFont(f)
        p.setPen(QColor(theme.MUTED_2))
        p.drawText(QRectF(0, self.height() - 52, self.width(), 20),
                   Qt.AlignCenter, self._formats)
        p.end()

    def mouseReleaseEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.LeftButton and self._on_open is not None:
            self._on_open()
