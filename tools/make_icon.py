"""Generate the LucidFocus application icon and macOS .icns bundle."""
from __future__ import annotations

import math
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QColor, QGuiApplication, QImage, QLinearGradient,
                           QPainter, QPainterPath, QPen, QRadialGradient)

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"


def rounded_rect(path: QPainterPath, rect: QRectF, radius: float) -> None:
    path.addRoundedRect(rect, radius, radius)


def draw_icon(size: int = 1024) -> QImage:
    ss = 2
    s = size * ss
    img = QImage(s, s, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing, True)

    # Background
    outer = QRectF(0, 0, s, s)
    bg = QLinearGradient(0, 0, s, s)
    bg.setColorAt(0.0, QColor("#101B20"))
    bg.setColorAt(0.55, QColor("#0A1215"))
    bg.setColorAt(1.0, QColor("#071013"))
    path = QPainterPath()
    rounded_rect(path, outer, s * 0.225)
    p.fillPath(path, bg)

    # Soft teal glow from the lens
    glow = QRadialGradient(QPointF(s * 0.5, s * 0.47), s * 0.46)
    glow.setColorAt(0.0, QColor(56, 231, 196, 42))
    glow.setColorAt(0.55, QColor(56, 231, 196, 12))
    glow.setColorAt(1.0, QColor(56, 231, 196, 0))
    p.fillPath(path, glow)

    # Inner rim
    p.setPen(QPen(QColor(86, 205, 181, 46), s * 0.006))
    p.setBrush(Qt.NoBrush)
    p.drawPath(path)

    cx, cy = s / 2, s / 2
    ring_r = s * 0.292

    # Aperture blades: six overlapping translucent arcs with mint edges.
    p.setBrush(Qt.NoBrush)
    for i in range(6):
        grad = QLinearGradient(cx - ring_r, cy - ring_r, cx + ring_r, cy + ring_r)
        grad.setColorAt(0.0, QColor("#86FFDC"))
        grad.setColorAt(0.5, QColor("#37D6B5"))
        grad.setColorAt(1.0, QColor("#178E7D"))
        pen = QPen(grad, s * 0.052)
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        start = int((i * 60 + 8) * 16)
        span = int(44 * 16)
        rect = QRectF(cx - ring_r, cy - ring_r, ring_r * 2, ring_r * 2)
        p.drawArc(rect, start, span)

    # Inner lens barrel
    inner_r = s * 0.166
    inner = QRadialGradient(QPointF(cx - inner_r * 0.3, cy - inner_r * 0.35), inner_r * 1.8)
    inner.setColorAt(0.0, QColor("#0B1B1C"))
    inner.setColorAt(0.7, QColor("#061012"))
    inner.setColorAt(1.0, QColor("#020708"))
    p.setBrush(inner)
    p.setPen(QPen(QColor(103, 230, 203, 150), s * 0.008))
    p.drawEllipse(QPointF(cx, cy), inner_r, inner_r)

    # Focus crosshair ticks inside the lens
    p.setPen(QPen(QColor(180, 255, 238, 90), s * 0.006))
    for angle in (0, 90, 180, 270):
        a = math.radians(angle)
        r0, r1 = inner_r * 0.72, inner_r * 0.90
        p.drawLine(QPointF(cx + math.cos(a) * r0, cy + math.sin(a) * r0),
                   QPointF(cx + math.cos(a) * r1, cy + math.sin(a) * r1))

    # Central four-point sparkle
    sparkle = QPainterPath()
    r_long, r_short = s * 0.095, s * 0.017
    sparkle.moveTo(cx, cy - r_long)
    sparkle.quadTo(cx + r_short * 0.6, cy - r_short * 0.6, cx + r_long, cy)
    sparkle.quadTo(cx + r_short * 0.6, cy + r_short * 0.6, cx, cy + r_long)
    sparkle.quadTo(cx - r_short * 0.6, cy + r_short * 0.6, cx - r_long, cy)
    sparkle.quadTo(cx - r_short * 0.6, cy - r_short * 0.6, cx, cy - r_long)
    p.fillPath(sparkle, QColor("#EAFFF9"))

    # Focus brackets at the corners
    p.setPen(QPen(QColor(183, 255, 240, 195), s * 0.014, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    m = s * 0.142
    arm = s * 0.075
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        x = cx + sx * (s * 0.385)
        y = cy + sy * (s * 0.385)
        p.drawLine(QPointF(x, y), QPointF(x - sx * arm, y))
        p.drawLine(QPointF(x, y), QPointF(x, y - sy * arm))

    p.end()
    return img.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)


def main() -> None:
    app = QGuiApplication(sys.argv)
    ASSETS.mkdir(exist_ok=True)
    icon = draw_icon(1024)
    icon.save(str(ASSETS / "lucidfocus_icon.png"))
    icon.scaled(512, 512, Qt.KeepAspectRatio, Qt.SmoothTransformation).save(
        str(ASSETS / "lucidfocus_icon_512.png"))
    icon.scaled(256, 256, Qt.KeepAspectRatio, Qt.SmoothTransformation).save(
        str(ASSETS / "lucidfocus_icon_256.png"))
    icon.scaled(128, 128, Qt.KeepAspectRatio, Qt.SmoothTransformation).save(
        str(ASSETS / "lucidfocus_icon_128.png"))

    iconset = ASSETS / "LucidFocus.iconset"
    iconset.mkdir(exist_ok=True)
    specs = [(16, 1), (16, 2), (32, 1), (32, 2), (128, 1), (128, 2),
             (256, 1), (256, 2), (512, 1), (512, 2)]
    for px, scale in specs:
        name = f"icon_{px}x{px}{'@2x' if scale == 2 else ''}.png"
        size = px * scale
        icon.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation).save(
            str(iconset / name))
    icns = ASSETS / "LucidFocus.icns"
    if sys.platform == "darwin":
        subprocess.run(["iconutil", "-c", "icns", str(iconset), "-o", str(icns)], check=True)
    print("wrote", ASSETS / "lucidfocus_icon.png", icns if icns.exists() else "")


if __name__ == "__main__":
    main()
