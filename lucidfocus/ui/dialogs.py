"""Modal dialogs: rejection notice, errors and about."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import (QDialog, QFrame, QHBoxLayout, QLabel,
                               QPushButton, QVBoxLayout, QWidget)

from .. import __version__
from . import theme


class IconBadge(QWidget):
    def __init__(self, icon_name: str, color: str = theme.WARN, size: int = 54,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._name = icon_name
        self._color = color
        self._icon_size = 26
        self.setFixedSize(size, size)

    def paintEvent(self, event) -> None:  # type: ignore[override]
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setPen(Qt.NoPen)
        c = QColor(self._color)
        c.setAlpha(24)
        p.setBrush(c)
        p.drawRoundedRect(self.rect(), 16, 16)
        pix = theme.icon(self._name, self._color, self._icon_size).pixmap(
            self._icon_size, self._icon_size)
        p.drawPixmap((self.width() - self._icon_size) // 2,
                     (self.height() - self._icon_size) // 2, pix)
        p.end()


class NoticeDialog(QDialog):
    def __init__(self, title: str, heading: str, body: str, hint: str = "",
                 kind: str = "warn", parent: QWidget | None = None,
                 ok_text: str = "OK", extra_text: str = "") -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumWidth(470)
        self.setMaximumWidth(560)
        self.setWindowFlag(Qt.WindowContextHelpButtonHint, False)
        self._extra_action = None
        color = theme.WARN if kind == "warn" else theme.DANGER if kind == "danger" else theme.ACCENT
        icon_name = "alert" if kind in {"warn", "danger"} else "focus"

        root = QVBoxLayout(self)
        root.setContentsMargins(26, 24, 26, 20)
        root.setSpacing(14)
        top = QHBoxLayout()
        top.setSpacing(14)
        top.addWidget(IconBadge(icon_name, color, 52), 0, Qt.AlignTop)
        titles = QVBoxLayout()
        titles.setSpacing(5)
        h = QLabel(heading)
        h.setObjectName("H2")
        h.setWordWrap(True)
        titles.addWidget(h)
        self.body = QLabel(body)
        self.body.setObjectName("Muted")
        self.body.setWordWrap(True)
        self.body.setMinimumWidth(330)
        titles.addWidget(self.body)
        top.addLayout(titles, 1)
        root.addLayout(top)
        if hint:
            hint_frame = QFrame()
            hint_frame.setObjectName("Inset")
            hl = QHBoxLayout(hint_frame)
            hl.setContentsMargins(11, 9, 11, 9)
            icon = QLabel()
            icon.setPixmap(theme.icon("info", theme.MUTED, 15).pixmap(15, 15))
            hl.addWidget(icon, 0, Qt.AlignTop)
            hint_label = QLabel(hint)
            hint_label.setObjectName("MutedSmall")
            hint_label.setWordWrap(True)
            hl.addWidget(hint_label, 1)
            root.addWidget(hint_frame)
        root.addSpacing(2)
        actions = QHBoxLayout()
        actions.addStretch(1)
        if extra_text:
            self._extra_action = QPushButton(extra_text)
            self._extra_action.setObjectName("Secondary")
            self._extra_action.clicked.connect(self.reject)
            actions.addWidget(self._extra_action)
            self._extra_action.setVisible(bool(extra_text))
        self.ok = QPushButton(ok_text)
        self.ok.setObjectName("Primary")
        self.ok.setDefault(True)
        self.ok.clicked.connect(self.accept)
        actions.addWidget(self.ok)
        root.addLayout(actions)
        self.setStyleSheet(theme.stylesheet())

    def set_extra_visible(self, visible: bool) -> None:
        if self._extra_action is not None:
            self._extra_action.setVisible(visible)


class AboutDialog(QDialog):
    def __init__(self, t, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(t("about.title"))
        self.setModal(True)
        self.setFixedWidth(500)
        self.setWindowFlag(Qt.WindowContextHelpButtonHint, False)
        self.setStyleSheet(theme.stylesheet())
        root = QVBoxLayout(self)
        root.setContentsMargins(30, 26, 30, 22)
        root.setSpacing(12)

        header = QHBoxLayout()
        header.setSpacing(15)
        logo = QLabel()
        logo.setPixmap(theme.logo_pixmap(64))
        header.addWidget(logo)
        names = QVBoxLayout()
        names.setSpacing(1)
        name = QLabel("LucidFocus · 明焦")
        f = QFont(name.font())
        f.setPointSizeF(19)
        f.setWeight(QFont.DemiBold)
        name.setFont(f)
        names.addWidget(name)
        version = QLabel(f"{t('app.version')} {__version__}")
        version.setObjectName("MutedSmall")
        names.addWidget(version)
        header.addLayout(names)
        header.addStretch(1)
        root.addLayout(header)

        headline = QLabel(t("about.headline"))
        headline.setObjectName("H2")
        root.addWidget(headline)
        body = QLabel(t("about.body"))
        body.setWordWrap(True)
        body.setObjectName("Muted")
        root.addWidget(body)

        rule = QFrame()
        rule.setObjectName("Divider")
        root.addWidget(rule)
        tagline = QLabel(t("about.tagline"))
        tagline.setObjectName("MutedSmall")
        tagline.setWordWrap(True)
        root.addWidget(tagline)
        credits = QLabel(t("about.raw"))
        credits.setObjectName("Tiny")
        credits.setWordWrap(True)
        root.addWidget(credits)
        license_label = QLabel(t("about.license"))
        license_label.setObjectName("Tiny")
        license_label.setWordWrap(True)
        root.addWidget(license_label)

        actions = QHBoxLayout()
        actions.addStretch(1)
        close = QPushButton(t("about.close"))
        close.setObjectName("Secondary")
        close.clicked.connect(self.accept)
        actions.addWidget(close)
        root.addLayout(actions)


class ErrorDialog(NoticeDialog):
    def __init__(self, title: str, body: str, hint: str = "",
                 parent: QWidget | None = None, ok_text: str = "OK") -> None:
        super().__init__(title, title, body, hint, "danger", parent, ok_text)
