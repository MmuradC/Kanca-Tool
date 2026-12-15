#!/usr/bin/env python3
"""Kanca Studio - native desktop control panel for the Kanca bridge.

Kanca is not an editor on its own: Blender authors the cutscene and Godot plays it. This app turns that two-process workflow into one window: it starts the headless Blender server, launches the Godot preview, runs bakes, and shows the live port state and process log.

    python3 app/kanca_studio.py

The look follows Material Design 3 (dark baseline scheme): tonal surfaces, pill buttons, status chips, a snackbar for results, and a thin progress bar while a background job runs. No extra dependency beyond PySide6.
"""

from __future__ import annotations

import html
import os
import re
import shutil
import socket
import sys
from pathlib import Path

from PySide6.QtCore import QByteArray, QPointF, QProcess, QSettings, QSize, Qt, QTimer, QUrl
from PySide6.QtGui import (
    QColor,
    QDesktopServices,
    QFont,
    QFontDatabase,
    QIcon,
    QIntValidator,
    QKeySequence,
    QPainter,
    QPixmap,
    QShortcut,
)
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QProgressBar,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SCENE = ROOT / "demo" / "blender" / "kanca_demo.blend"
DEFAULT_BAKE = ROOT / "demo" / "godot_project" / "bake"
GODOT_PROJECT = ROOT / "demo" / "godot_project"
START_SERVER = ROOT / "demo" / "blender" / "start_live.py"
START_SERVER_GUI = ROOT / "demo" / "blender" / "start_live_gui.py"
BAKE_SCRIPT = ROOT / "demo" / "blender" / "bake_demo.py"
DEMO_BUILDER = ROOT / "demo" / "blender" / "build_demo_scene.py"
IMPORT_SCRIPT = ROOT / "demo" / "blender" / "import_model.py"
APP_ICON = ROOT / "archive" / "brand" / "kanca-icon.svg"
MODEL_SUFFIXES = {".glb", ".gltf"}


def scenes_dir() -> Path:
    """Where imported models are wrapped into scenes (kept out of the repo)."""
    base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    return base / "kanca-studio" / "scenes"


# -- Material 3 (dark baseline) ---------------------------------------------

C = {
    "bg": "#111318",
    "card": "#1d2024",
    "high": "#282a2f",
    "highest": "#33353a",
    "outline": "#8e9099",
    "outline_var": "#44474e",
    "on_surface": "#e2e2e9",
    "ten_exists": "#c4c6d0",
    "primary": "#aac7ff",
    "primary_hover": "#bcd2ff",
    "on_primary": "#0a305f",
    "secondary_c": "#3e4759",
    "secondary_c_hover": "#4a5468",
    "on_secondary_c": "#dae2f9",
    "error": "#ffb4ab",
    "error_c": "#93000a",
    "on_error_c": "#ffdad6",
    "ok": "#7fdba1",
    "warn": "#f0c36d",
    "log_bg": "#0c0e12",
}

ROLE_COLORS = {
    "server": "#aac7ff",
    "godot": "#7fdba1",
    "blender": "#ffb77c",
    "bake": "#d0bcff",
    "demo": "#80d8d0",
    "import": "#80d8d0",
    "app": "#8e9099",
}

STYLE_TEMPLATE = """
QWidget { background: @bg@; color: @on_surface@; font-size: 14px; }
QToolTip { background: @on_surface@; color: #2f3036; border: none; padding: 6px 10px; border-radius: 6px; }

QFrame#card { background: @card@; border-radius: 16px; }
QFrame#card QLabel, QFrame#card QWidget#field { background: transparent; }
QLabel#cardTitle { font-size: 16px; font-weight: 600; color: @on_surface@; }
QLabel#fieldLabel { font-size: 12px; color: @on_var@; }
QLabel#helper { font-size: 12px; color: @on_var@; }
QLabel#helperError { font-size: 12px; color: @error@; }
QLabel#title { font-size: 24px; font-weight: 600; }
QLabel#subtitle { color: @on_var@; }
QLabel#hint { font-size: 12px; color: @on_var@; }

QLineEdit {
    background: @high@; border: none; border-bottom: 2px solid @outline@;
    border-top-left-radius: 8px; border-top-right-radius: 8px;
    padding: 9px 12px; min-height: 22px; selection-background-color: @primary@; selection-color: @on_primary@;
}
QLineEdit:hover { background: @highest@; }
QLineEdit:focus { border-bottom: 2px solid @primary@; }

QPushButton {
border: 2px solid transparent; border-radius: 20px; padding: 0 20px; min-height: 40px;
    font-weight: 600; background: transparent; color: @primary@;
}
QPushButton:focus { border: 2px solid @primary@; }
QPushButton:disabled { color: #5d6068; background: transparent; }

QPushButton#filled { background: @primary@; color: @on_primary@; }
QPushButton#filled:hover { background: @primary_hover@; }
QPushButton#filled:pressed { background: #8fb2ee; }
QPushButton#filled:disabled { background: #2b2d33; color: #6d7078; }
QPushButton#filled:focus { border: 2px solid #ffffff; }

QPushButton#tonal { background: @secondary_c@; color: @on_secondary_c@; }
QPushButton#tonal:hover { background: @secondary_c_hover@; }
QPushButton#tonal:pressed { background: #566179; }
QPushButton#tonal:disabled { background: #25272d; color: #5d6068; }

QPushButton#outlined { border: 1px solid @outline@; color: @primary@; }
QPushButton#outlined:hover { background: #22304a; }
QPushButton#outlined:focus { border: 2px solid @primary@; }
QPushButton#outlined:disabled { border: 1px solid #2f3238; }
QPushButton#danger { border: 1px solid #7a3a35; color: @error@; }
QPushButton#danger:hover { background: #3a1d1b; }
QPushButton#danger:focus { border: 2px solid @error@; }
QPushButton#danger:disabled { border: 1px solid #2f3238; color: #5d6068; }

QPushButton#text { padding: 0 12px; }
QPushButton#text:hover { background: #22304a; }

QPushButton#iconBtn { border-radius: 20px; padding: 0; min-width: 40px; max-width: 40px; background: transparent; }
QPushButton#iconBtn:hover { background: @highest@; }

QTextEdit#log {
    background: @log_bg@; border: none; border-radius: 12px; padding: 10px; color: @on_var@;
    selection-background-color: @primary@; selection-color: @on_primary@;
}

QProgressBar#busy { background: transparent; border: none; max-height: 3px; min-height: 3px; }
QProgressBar#busy::chunk { background: @primary@; border-radius: 1px; }

QLabel#snackbar { background: @on_surface@; color: #2f3036; border-radius: 8px; padding: 12px 18px; font-size: 14px; }

QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: #3a3d44; border-radius: 3px; min-height: 28px; }
QScrollBar::handle:vertical:hover { background: #4c5058; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
"""


def _build_style() -> str:
    style = STYLE_TEMPLATE
    for key, value in C.items():
        style = style.replace(f"@{key}@", value)
    return style


# Material icon outlines (24x24, Apache-2.0, Google Material Icons).
ICONS = {
    "play": "M8 5v14l11-7z",
    "stop": "M6 6h12v12H6z",
    "folder": "M20 6h-8l-2-2H4c-1.1 0-1.99.9-1.99 2L2 18c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V8c0-1.1-.9-2-2-2zm0 12H4V8h16v10z",
    "edit": "M3 17.25V21h3.75L17.81 9.94l-3.75-3.75L3 17.25zM20.71 7.04c.39-.39.39-1.02 0-1.41l-2.34-2.34c-.39-.39-1.02-.39-1.41 0l-1.83 1.83 3.75 3.75 1.83-1.83z",
    "eye": "M12 4.5C7 4.5 2.73 7.61 1 12c1.73 4.39 6 7.5 11 7.5s9.27-3.11 11-7.5c-1.73-4.39-6-7.5-11-7.5zM12 17c-2.76 0-5-2.24-5-5s2.24-5 5-5 5 2.24 5 5-2.24 5-5 5zm0-8c-1.66 0-3 1.34-3 3s1.34 3 3 3 3-1.34 3-3-1.34-3-3-3z",
    "download": "M19 9h-4V3H9v6H5l7 7 7-7zM5 18v2h14v-2H5z",
    "build": "M22.7 19l-9.1-9.1c.9-2.3.4-5-1.5-6.9-2-2-5-2.4-7.4-1.3L9 6 6 9 1.6 4.7C.4 7.1.9 10.1 2.9 12.1c1.9 1.9 4.6 2.4 6.9 1.5l9.1 9.1c.4.4 1 .4 1.4 0l2.3-2.3c.5-.4.5-1.1.1-1.4z",
    "upload": "M9 16h6v-6h4l-7-7-7 7h4zm-4 2h14v2H5z",
    "delete": "M6 19c0 1.1.9 2 2 2h8c1.1 0 2-.9 2-2V7H6v12zM19 4h-3.5l-1-1h-5l-1 1H5v2h14V4z",
    "code": (
        "M9.4 16.6 4.8 12l4.6-4.6L8 6l-6 6 6 6 1.4-1.4zm5.2 0 4.6-4.6-4.6-4.6L16 6l6 6-6 6-1.4-1.4z"
    ),
    "copy": "M16 1H4c-1.1 0-2 .9-2 2v14h2V3h12V1zm3 4H8c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h11c1.1 0 2-.9 2-2V7c0-1.1-.9-2-2-2zm0 16H8V7h11v14z",
}


def material_icon(name: str, color: str, disabled: str = "#5d6068", size: int = 20) -> QIcon:
    """Render a Material path into a crisp (2x) icon with a disabled variant."""
    icon = QIcon()
    for mode, tint in ((QIcon.Mode.Normal, color), (QIcon.Mode.Disabled, disabled)):
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
            f'<path fill="{tint}" d="{ICONS[name]}"/></svg>'
        )
        renderer = QSvgRenderer(QByteArray(svg.encode()))
        pixmap = QPixmap(size * 2, size * 2)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        renderer.render(painter)
        painter.end()
        pixmap.setDevicePixelRatio(2.0)
        icon.addPixmap(pixmap, mode)
    return icon


def button(text: str, kind: str, icon: str | None = None, tooltip: str = "") -> QPushButton:
    """A Material button: kind is filled | tonal | outlined | danger | text."""
    widget = QPushButton(text)
    widget.setObjectName(kind)
    widget.setCursor(Qt.CursorShape.PointingHandCursor)
    if icon:
        tint = {
            "filled": C["on_primary"],
            "tonal": C["on_secondary_c"],
            "danger": C["error"],
        }.get(kind, C["primary"])
        widget.setIcon(material_icon(icon, tint))
        widget.setIconSize(QSize(20, 20))
    if tooltip:
        widget.setToolTip(tooltip)
    return widget


def icon_button(icon: str, tooltip: str) -> QPushButton:
    widget = QPushButton()
    widget.setObjectName("iconBtn")
    widget.setCursor(Qt.CursorShape.PointingHandCursor)
    widget.setIcon(material_icon(icon, C["ten_exists"]))
    widget.setIconSize(QSize(22, 22))
    widget.setToolTip(tooltip)
    return widget


class PortEdit(QLineEdit):
    """Integer text field with a QSpinBox-style value()/setValue() API.

    A real QSpinBox renders poorly under a custom QSS (its inner editor gets
    double padding), and the stepper arrows are useless for a port number.
    """

    LOW, HIGH = 1024, 65535

    def __init__(self, value: int = 7777) -> None:
        super().__init__()
        self.setValidator(QIntValidator(self.LOW, self.HIGH, self))
        self.setMaxLength(5)
        self.setValue(value)

    def value(self) -> int:
        try:
            return min(max(int(self.text()), self.LOW), self.HIGH)
        except ValueError:
            return 7777

    def setValue(self, value: int) -> None:  # noqa: N802 - mirrors QSpinBox
        self.setText(str(int(value)))


class Card(QFrame):
    def __init__(self, title: str) -> None:
        super().__init__()
        self.setObjectName("card")
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(20, 16, 20, 18)
        self.body.setSpacing(12)
        heading = QLabel(title)
        heading.setObjectName("cardTitle")
        self.body.addWidget(heading)


class Field(QWidget):
    """Filled text field with a label above and helper text below."""

    def __init__(self, label: str, editor: QWidget) -> None:
        super().__init__()
        self.setObjectName("field")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        caption = QLabel(label)
        caption.setObjectName("fieldLabel")
        self.helper = QLabel("")
        self.helper.setObjectName("helper")
        self.helper.setWordWrap(True)
        self.helper.hide()
        layout.addWidget(caption)
        layout.addWidget(editor)
        layout.addWidget(self.helper)

    def set_helper(self, text: str, error: bool = False) -> None:
        self.helper.setObjectName("helperError" if error else "helper")
        self.helper.style().unpolish(self.helper)
        self.helper.style().polish(self.helper)
        self.helper.setText(text)
        self.helper.setVisible(bool(text))


class StatusChip(QLabel):
    """Pill with a colored state dot.  ``text()`` stays plain."""

    COLORS = {"on": C["ok"], "off": C["error"], "busy": C["warn"], "idle": C["outline"]}

    def __init__(self, text: str, state: str = "off") -> None:
        super().__init__(text)
        self._state = state
        self._apply()

    def set_state(self, text: str, state: str) -> None:
        self.setText(text)
        self._state = state
        self._apply()

    def _apply(self) -> None:
        color = self.COLORS[self._state]
        self.setStyleSheet(
            f"QLabel {{ background: {C['card']}; border: 1px solid {C['outline_var']};"
            f" border-radius: 16px; padding: 6px 14px 6px 30px; color: {C['on_surface']}; }}"
        )
        self._dot = QColor(color)
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt API
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self._dot)
        painter.drawEllipse(QPointF(15, self.height() / 2), 5, 5)


class Snackbar(QLabel):
    """Transient result message at the bottom of the window."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setObjectName("snackbar")
        self.setWordWrap(True)
        self.setMaximumWidth(560)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)
        self.hide()

    def show_message(self, text: str, error: bool = False) -> None:
        self.setStyleSheet(
            f"QLabel#snackbar {{ background: {C['on_error_c'] if error else C['on_surface']};"
            f" color: {'#690005' if error else '#2f3036'}; border-radius: 8px; padding: 12px 18px; }}"
        )
        self.setText(text)
        # Word-wrapped labels collapse to a narrow sizeHint; give it a real width.
        self.setFixedWidth(min(560, self.fontMetrics().horizontalAdvance(text) + 40))
        self.reposition()
        self.show()
        self.raise_()
        self._timer.start(5000 if error else 3800)

    def reposition(self) -> None:
        parent = self.parentWidget()
        if parent is None:
            return
        self.adjustSize()
        self.move((parent.width() - self.width()) // 2, parent.height() - self.height() - 24)


LOG_LINE = re.compile(r"^\[(\w+)\]\s?(.*)$")
ERROR_WORDS = re.compile(r"error|failed|traceback|exception|could not", re.I)


class KancaStudio(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.settings = QSettings("Kanca", "KancaStudio")
        self.processes: dict[str, QProcess] = {}
        self._on_done: dict[str, callable] = {}
        self._import_out: Path | None = None
        self._pending_godot = False
        self._wait_ticks = 0
        self._detached: dict[str, int] = {}  # role -> pid of an app we leave open
        self._build_ui()
        self._load_settings()
        self._bind_shortcuts()

        self.port_timer = QTimer(self)
        self.port_timer.timeout.connect(self._refresh_status)
        self.port_timer.start(1000)
        self._refresh_status()

    # -- UI ---------------------------------------------------------------

    def _build_ui(self) -> None:
        self.setWindowTitle("Kanca Studio")
        if APP_ICON.exists():
            self.setWindowIcon(QIcon(str(APP_ICON)))
        self.resize(980, 720)
        self.setMinimumSize(820, 600)
        self.setAcceptDrops(True)

        central = QWidget()
        root = QVBoxLayout(central)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(16)

        # Header: brand on the left, live state chips on the right.
        header = QHBoxLayout()
        header.setSpacing(14)
        logo = QLabel()
        logo.setFixedSize(44, 44)
        if APP_ICON.exists():
            renderer = QSvgRenderer(str(APP_ICON))
            pixmap = QPixmap(88, 88)
            pixmap.fill(Qt.GlobalColor.transparent)
            painter = QPainter(pixmap)
            renderer.render(painter)
            painter.end()
            pixmap.setDevicePixelRatio(2.0)
            logo.setPixmap(pixmap)
        titles = QVBoxLayout()
        titles.setSpacing(0)
        title = QLabel("Kanca Studio")
        title.setObjectName("title")
        subtitle = QLabel("Live cutscene bridge from Blender to Godot")
        subtitle.setObjectName("subtitle")
        titles.addWidget(title)
        titles.addWidget(subtitle)
        self.server_status = StatusChip("Server: offline", "off")
        self.godot_status = StatusChip("Godot: closed", "off")
        self.blender_status = StatusChip("Blender: closed", "idle")
        header.addWidget(logo)
        header.addLayout(titles)
        header.addStretch(1)
        header.addWidget(self.server_status)
        header.addWidget(self.godot_status)
        header.addWidget(self.blender_status)
        root.addLayout(header)

        self.busy_bar = QProgressBar()
        self.busy_bar.setObjectName("busy")
        self.busy_bar.setRange(0, 0)
        self.busy_bar.setTextVisible(False)
        self.busy_bar.setFixedHeight(3)
        self.busy_bar.setVisible(False)
        root.addWidget(self.busy_bar)

        # Body: left = scene + connection, right = session actions.
        body = QHBoxLayout()
        body.setSpacing(16)

        left = QVBoxLayout()
        left.setSpacing(16)

        scene_card = Card("Stage")
        self.scene_edit = QLineEdit(str(DEFAULT_SCENE))
        self.scene_edit.setPlaceholderText("Choose .blend, .glb, or .gltf - or drag into the window")
        self.scene_edit.textChanged.connect(self._update_controls)
        self.scene_edit.returnPressed.connect(self._scene_edit_committed)
        browse = icon_button("folder", "Select scene (.blend) or model (.glb/.gltf)…")
        browse.clicked.connect(self._browse_scene)
        scene_row = QHBoxLayout()
        scene_row.setSpacing(6)
        scene_row.addWidget(self.scene_edit, 1)
        scene_row.addWidget(browse)
        scene_holder = QWidget()
        scene_holder.setObjectName("field")
        scene_holder.setLayout(scene_row)
        scene_row.setContentsMargins(0, 0, 0, 0)
        self.scene_field = Field("Scene (.blend) or model (.glb / .gltf)", scene_holder)
        scene_card.body.addWidget(self.scene_field)
        left.addWidget(scene_card)

        conn_card = Card("Connection")
        self.host_edit = QLineEdit("127.0.0.1")
        self.host_edit.setToolTip("The address that the live server will listen to")
        self.port_spin = PortEdit(7777)
        self.port_spin.setToolTip("TCP port (default 7777)")
        conn_row = QHBoxLayout()
        conn_row.setSpacing(12)
        conn_row.addWidget(Field("Server", self.host_edit), 3)
        conn_row.addWidget(Field("Port", self.port_spin), 2)
        conn_card.body.addLayout(conn_row)
        left.addWidget(conn_card)
        left.addStretch(1)

        session_card = Card("Oturum")
        top = QHBoxLayout()
        top.setSpacing(10)
        self.start_button = button(
            "Start live preview", "filled", "play",
            "Starts the server, opens the live scene in Godot editor when the port is opened (Ctrl+Enter)",
        )
        self.start_button.setMinimumHeight(48)
        self.start_button.clicked.connect(self._start_session)
        self.stop_button = button("Stop", "danger", "stop", "Stop the server and preview; Blender and Godot editor remain open (Ctrl+.)")
        self.stop_button.setMinimumHeight(48)
        self.stop_button.clicked.connect(self._stop_all)
        top.addWidget(self.start_button, 1)
        top.addWidget(self.stop_button)
        session_card.body.addLayout(top)

        grid = QGridLayout()
        grid.setSpacing(10)
        self.blender_button = button(
            "Edit in Blender", "tonal", "edit",
            "Opens interactive Blender; the server runs inside that window (Ctrl+E)",
        )
        self.blender_button.clicked.connect(self._open_blender)
        self.godot_button = button(
            "Godot preview", "tonal", "eye", "Only opens the Godot preview (Ctrl+G)"
        )
        self.godot_button.clicked.connect(self._open_godot)
        self.bake_button = button(
            "Bake (GLB + cutscene.json)", "tonal", "download",
            "Writes the GLB and cutscene.json that will be buried in Godot to the scene (Ctrl+B)",
        )
        self.bake_button.clicked.connect(self._bake)
        self.open_bake_button = button(
            "Open the Bake folder", "outlined", "folder", "Open the folder of the Bake output in the file manager"
        )
        self.open_bake_button.clicked.connect(self._open_bake_folder)
        self.editor_button = button(
            "Godot editor", "tonal", "code",
            "Opens the live scene in the Godot editor (Ctrl+Shift+G)",
        )
        self.editor_button.clicked.connect(self._open_godot_editor)
        self.project_button = button(
            "Open the project folder", "outlined", "folder",
            "Opens the Godot project's folder in the file manager",
        )
        self.project_button.clicked.connect(self._open_project_folder)
        grid.addWidget(self.blender_button, 0, 0)
        grid.addWidget(self.godot_button, 0, 1)
        grid.addWidget(self.bake_button, 1, 0)
        grid.addWidget(self.open_bake_button, 1, 1)
        grid.addWidget(self.editor_button, 2, 0)
        grid.addWidget(self.project_button, 2, 1)
        session_card.body.addLayout(grid)

        prep = QLabel("Prepare the stage")
        prep.setObjectName("fieldLabel")
        session_card.body.addWidget(prep)
        prep_row = QHBoxLayout()
        prep_row.setSpacing(10)
        self.demo_button = button(
            "Demo sahnesi", "outlined", "build",
            "Reproduces and selects the procedural demo scene; does not touch other files",
        )
        self.demo_button.clicked.connect(self._build_demo)
        self.import_button = button(
            "Import model…", "outlined", "upload",
            "Converts and selects a glTF/GLB model into a scene with camera and clipping",
        )
        self.import_button.clicked.connect(self._import_model)
        prep_row.addWidget(self.demo_button)
        prep_row.addWidget(self.import_button)
        prep_row.addStretch(1)
        session_card.body.addLayout(prep_row)

        hint = QLabel(
            "One click: server → Godot editor. To edit in Blender, 'Edit in Blender', "
            "N paneli → Kanca → Start Live Sync."
        )
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        session_card.body.addWidget(hint)
        session_card.body.addStretch(1)

        body.addLayout(left, 4)
        body.addWidget(session_card, 5)
        root.addLayout(body)

        # Log.
        log_card = Card("Daily")
        copy_button = icon_button("copy", "Copy the diary to the board")
        copy_button.clicked.connect(self._copy_log)
        clear_button = icon_button("delete", "Clear the diary")
        clear_button.clicked.connect(lambda: self.log_view.clear())
        # Title row: reuse the card's heading, put the tools beside it.
        heading = log_card.body.itemAt(0).widget()
        log_card.body.removeWidget(heading)
        title_row = QHBoxLayout()
        title_row.addWidget(heading)
        title_row.addStretch(1)
        title_row.addWidget(copy_button)
        title_row.addWidget(clear_button)
        log_card.body.insertLayout(0, title_row)

        self.log_view = QTextEdit()
        self.log_view.setObjectName("log")
        self.log_view.setReadOnly(True)
        self.log_view.document().setMaximumBlockCount(800)
        mono = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        mono.setPointSize(10)
        self.log_view.setFont(mono)
        self.log_view.setPlaceholderText("Process outputs are visible here.")
        log_card.body.addWidget(self.log_view, 1)
        root.addWidget(log_card, 1)

        self.setCentralWidget(central)
        self.snackbar = Snackbar(central)

    def _bind_shortcuts(self) -> None:
        for keys, slot in (
            ("Ctrl+Return", self._start_session),
            ("Ctrl+Enter", self._start_session),
            ("Ctrl+E", self._open_blender),
            ("Ctrl+G", self._open_godot),
            ("Ctrl+Shift+G", self._open_godot_editor),
            ("Ctrl+B", self._bake),
            ("Ctrl+.", self._stop_all),
        ):
            QShortcut(QKeySequence(keys), self, activated=slot)

    def resizeEvent(self, event) -> None:  # noqa: N802 - Qt API
        super().resizeEvent(event)
        if hasattr(self, "snackbar"):
            self.snackbar.reposition()

    # -- settings ---------------------------------------------------------

    def _load_settings(self) -> None:
        self.scene_edit.setText(self.settings.value("scene", str(DEFAULT_SCENE), str))
        self.host_edit.setText(self.settings.value("host", "127.0.0.1", str))
        self.port_spin.setValue(int(self.settings.value("port", 7777)))

    def _save_settings(self) -> None:
        self.settings.setValue("scene", self.scene_edit.text().strip())
        self.settings.setValue("host", self.host_edit.text().strip())
        self.settings.setValue("port", self.port_spin.value())

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt API
        self._save_settings()
        self._stop_all()
        super().closeEvent(event)

    # -- process plumbing -------------------------------------------------

    def log(self, message: str) -> None:
        match = LOG_LINE.match(message)
        role, text = (match.group(1), match.group(2)) if match else ("app", message)
        role_color = ROLE_COLORS.get(role, ROLE_COLORS["app"])
        text_color = C["error"] if ERROR_WORDS.search(text) else C["ten_exists"]
        self.log_view.append(
            f'<span style="color:{role_color}; font-weight:600">[{html.escape(role)}]</span> '
            f'<span style="color:{text_color}">{html.escape(text)}</span>'
        )
        scrollbar = self.log_view.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def _copy_log(self) -> None:
        QApplication.clipboard().setText(self.log_view.toPlainText())
        self.snackbar.show_message("Copied to clipboard")

    def _running(self, role: str) -> bool:
        pid = self._detached.get(role)
        if pid:
            try:
                os.kill(pid, 0)
                return True
            except ProcessLookupError:
                del self._detached[role]
        process = self.processes.get(role)
        return process is not None and process.state() != QProcess.ProcessState.NotRunning

    def _spawn_detached(self, role: str, program: str, args: list[str]) -> bool:
        """Start an app that holds the user's unsaved work.

It is not our child, so neither "Stop" nor closing Studio takes it down.
Its output does not reach the log.
        """
        if self._running(role):
            self.log(f"[{role}] is already working")
            return False
        if not self._check_paths(role, program):
            return False
        started, pid = QProcess.startDetached(program, args, str(ROOT))
        if not started:
            self._process_error(role, "FailedToStart")
            return False
        self._detached[role] = int(pid)
        self.log(f"[{role}] $ {program} {' '.join(args)}")
        self._update_controls()
        return True

    def _spawn(self, role: str, program: str, args: list[str], on_done=None) -> bool:
        if self._running(role):
            self.log(f"[{role}] is already working")
            return False
        if not self._check_paths(role, program):
            return False
        process = QProcess(self)
        process.setProgram(program)
        process.setArguments(args)
        process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        process.readyReadStandardOutput.connect(lambda: self._drain(role, process))
        process.finished.connect(lambda code, _status: self._finished(role, int(code)))
        process.errorOccurred.connect(
            lambda error: self._process_error(role, error.name)
        )
        self.processes[role] = process
        if on_done is not None:
            self._on_done[role] = on_done
        else:
            self._on_done.pop(role, None)
        process.start()
        self.log(f"[{role}] $ {program} {' '.join(args)}")
        self._update_controls()
        return True

    def _process_error(self, role: str, name: str) -> None:
        self.log(f"[{role}] process error: {name}")
        if name == "FailedToStart":
            self.snackbar.show_message(f"{role}: the program could not be started - check the log", error=True)
        self._update_controls()

    def _check_paths(self, role: str, program: str) -> bool:
        if role in {"server", "blender", "bake"} and not Path(self.scene_edit.text()).exists():
            self.log(f"[{role}] scene not found: {self.scene_edit.text()}")
            self.snackbar.show_message("Stage file not found", error=True)
            return False
        if role in {"godot", "editor"} and not GODOT_PROJECT.exists():
            self.log(f"[{role}] project not found: {GODOT_PROJECT}")
            self.snackbar.show_message("Godot project not found", error=True)
            return False
        # QProcess reports "Failed to start" via errorOccurred; this just warns
        # early when the executable is obviously missing from PATH.
        if shutil.which(program) is None:
            self.log(f"[{role}] '{program}'Not found in PATH")
            self.snackbar.show_message(f"'{program}'Not found in PATH", error=True)
            return False
        return True

    def _drain(self, role: str, process: QProcess) -> None:
        data = bytes(process.readAllStandardOutput())
        if not data:
            return
        for line in data.decode("utf-8", "replace").splitlines():
            if line.strip():
                self.log(f"[{role}] {line}")

    def _finished(self, role: str, code: int) -> None:
        self.log(f"[{role}] output (code {code})")
        callback = self._on_done.pop(role, None)
        if callback is not None:
            callback(code)
        self._refresh_status()

    # -- control state ----------------------------------------------------

    def _update_controls(self) -> None:
        scene = Path(self.scene_edit.text().strip())
        scene_ok = scene.is_file() and scene.suffix.lower() == ".blend"
        if not self.scene_edit.text().strip():
            self.scene_field.set_helper("")
        elif scene.is_file() and scene.suffix.lower() in MODEL_SUFFIXES:
            self.scene_field.set_helper(
                "This is a model file - press Enter to convert it to a scene.", error=True
            )
        elif scene_ok:
            size = scene.stat().st_size / 1024
            self.scene_field.set_helper(f"Ready · {size:,.0f} KB")
        else:
            self.scene_field.set_helper(
                "File not found - select a .blend/.glb with the folder button, drag it to the window "
                "or produce with the 'Demo scene'.",
                error=True,
            )

        server_up = self._running("server")
        blender_up = self._running("blender")
        godot_up = self._running("godot")
        session_up = server_up or blender_up
        any_running = any(self._running(role) for role in self.processes) or self._pending_godot

        self.start_button.setEnabled(scene_ok and not session_up)
        self.start_button.setText("The session is running" if session_up else "Start live preview")
        self.stop_button.setEnabled(any_running)
        self.blender_button.setEnabled(scene_ok and not blender_up)
        self.godot_button.setEnabled(not godot_up)
        self.editor_button.setEnabled(not self._running("editor"))
        self.project_button.setEnabled(GODOT_PROJECT.exists())
        self.bake_button.setEnabled(scene_ok and not self._running("bake"))
        self.open_bake_button.setEnabled(DEFAULT_BAKE.exists())
        self.demo_button.setEnabled(not self._running("demo"))
        self.import_button.setEnabled(not self._running("import"))

        busy = self._pending_godot or any(
            self._running(role) for role in ("bake", "demo", "import")
        )
        self.busy_bar.setVisible(busy)

    # -- actions ----------------------------------------------------------

    def _start_session(self) -> None:
        """Start the headless server, then the Godot editor once the port opens."""
        if not self.start_button.isEnabled():
            return
        self._save_settings()
        scene = Path(self.scene_edit.text())
        if not scene.exists():
            self.log(f"[server] scene not found: {scene} - Produce with the “demo scene”")
            return
        if not self._start_server():
            self.log("[server] the server could not be started; Godot did not open")
            return
        self._pending_godot = True
        self._wait_ticks = 0
        self._update_controls()

    def _start_server(self) -> bool:
        self._save_settings()
        host = self.host_edit.text().strip() or "127.0.0.1"
        if self._port_open(host, self.port_spin.value()):
            self.log(
                f"[server] port {self.port_spin.value()} already listening; headless server "
                "not started. To work by editing, use 'Open Blender (edit)'."
            )
            self.snackbar.show_message(
                f"Port {self.port_spin.value()} already in use - another session may be open",
                error=True,
            )
            return False
        blender = self.settings.value("blender", "blender", str)
        return self._spawn(
            "server",
            blender,
            [
                "-b",
                self.scene_edit.text(),
                "-P",
                str(START_SERVER),
                "--",
                "--host", self.host_edit.text().strip() or "127.0.0.1",
                "--port", str(self.port_spin.value()),
            ],
        )

    def _open_blender(self) -> None:
        """Opens interactive Blender and launches the live server INSIDE.

        The headless server (''Start Live Preview'') cannot be edited; to work by editing,
        the server needs to be opened in the artist's window.
        """
        if not self.blender_button.isEnabled():
            return
        self._save_settings()
        host = self.host_edit.text().strip() or "127.0.0.1"
        port = self.port_spin.value()

        # If Headless preview holds the same port, stop: two servers same port
        # kullanamaz ve Godot yanlis sunucuya baglanir (duzenlemeler yansimaz).
        server = self.processes.get("server")
        if server is not None and server.state() != QProcess.ProcessState.NotRunning:
            self.log("[blender] headless server is stopping (the edit window will use the same port)")
            server.terminate()
            if not server.waitForFinished(3000):
                server.kill()
                server.waitForFinished(2000)
        elif self._port_open(host, port):
            self.log(f"[blender] warning: port {port} listening in another process; the server may not start")

        blender = self.settings.value("blender", "blender", str)
        ok = self._spawn_detached(
            "blender",
            blender,
            [
                self.scene_edit.text(),
                "-P",
                str(START_SERVER_GUI),
                "--",
                "--host", self.host_edit.text().strip() or "127.0.0.1",
                "--port", str(self.port_spin.value()),
            ],
        )
        if not ok:
            return
        self.log(
            "[blender] live editing: the server starts in this window (port %d); "
            "Godot port will open when listened to" % self.port_spin.value()
        )
        self._pending_godot = True
        self._wait_ticks = 0
        self._update_controls()

    def _open_godot(self) -> None:
        if self._running("godot"):
            return
        self._save_settings()
        godot = self.settings.value("godot", "godot", str)
        self._spawn(
            "godot",
            godot,
            [
                "--path", str(GODOT_PROJECT),
                "--",
                "--kanca-host", self.host_edit.text().strip() or "127.0.0.1",
                "--kanca-port", str(self.port_spin.value()),
                "--kanca-connect",
            ],
        )

    def _bake(self) -> None:
        if not self.bake_button.isEnabled():
            return
        self._save_settings()
        blender = self.settings.value("blender", "blender", str)

        def done(code: int) -> None:
            if code == 0:
                self.snackbar.show_message(f"Alright then - it's out: {DEFAULT_BAKE}")
            else:
                self.snackbar.show_message(f"Bake failed (code {code}) - check the diary", error=True)

        self._spawn(
            "bake",
            blender,
            [
                "-b", self.scene_edit.text(),
                "-P", str(BAKE_SCRIPT),
                "--", "--out", str(DEFAULT_BAKE),
            ],
            on_done=done,
        )

    def _open_godot_editor(self) -> None:
        """Open the Godot project in the editor (runs the 'Godot preview' game)."""
        self._save_settings()
        godot = self.settings.value("godot", "godot", str)
        if self._running("editor"):
            return  # already open; its live panel reconnects by itself
        self._spawn_detached(
            "editor",
            godot,
            [
                "--editor", "--path", str(GODOT_PROJECT), "res://live.tscn",
                "--",
                "--kanca-host", self.host_edit.text().strip() or "127.0.0.1",
                "--kanca-port", str(self.port_spin.value()),
            ],
        )

    def _open_project_folder(self) -> None:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(GODOT_PROJECT)))

    def _open_bake_folder(self) -> None:
        DEFAULT_BAKE.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(DEFAULT_BAKE)))

    def _build_demo(self) -> None:
        """Regenerate the procedural demo scene (a fresh clone has none).

        Always writes to ``DEFAULT_SCENE``: the scene field may hold the user's
        own file, which must never be overwritten.
        """
        self._save_settings()
        blender = self.settings.value("blender", "blender", str)
        scene = DEFAULT_SCENE
        scene.parent.mkdir(parents=True, exist_ok=True)

        def done(code: int) -> None:
            if code == 0:
                self.scene_edit.setText(str(scene))
                self._save_settings()
                self.snackbar.show_message("The demo scene is ready - you can press 'Start live preview'")
            else:
                self.snackbar.show_message(f"Demo scene could not be generated (code {code})", error=True)

        self._spawn(
            "demo",
            blender,
            [
                "-b", "--factory-startup",
                "-P", str(DEMO_BUILDER),
                "--", "--out", str(scene),
            ],
            on_done=done,
        )

    def _import_model(self) -> None:
        """Wrap a glTF/GLB into a Kanca scene (model + sun + 3 cameras + cuts)."""
        start = self.settings.value("model_dir", str(Path.home()), str)
        path, _ = QFileDialog.getOpenFileName(
            self, "Select glTF / GLB model", start, "glTF (*.glb *.gltf)"
        )
        if not path:
            return
        self.settings.setValue("model_dir", str(Path(path).parent))
        self._import_path(path)

    def _import_path(self, path: str) -> None:
        if self._running("import"):
            self.snackbar.show_message("A model is already being imported", error=True)
            return
        # Some extractors write Windows-style paths as the literal file name
        # (backslashes included); keep only the last component for the scene.
        stem = Path(re.split(r"[\\/]", Path(path).name)[-1]).stem
        out = scenes_dir() / f"{stem}.blend"
        blender = self.settings.value("blender", "blender", str)

        def done(code: int) -> None:
            if code == 0 and out.exists():
                self.scene_edit.setText(str(out))
                self._save_settings()
                self.snackbar.show_message(
                    f"{out.stem} turned into a stage - now “Start live preview”"
                )
            else:
                self.snackbar.show_message(
                    f"Model could not be imported (code {code}) - check the diary", error=True
                )

        self._spawn(
            "import",
            blender,
            [
                "-b", "--factory-startup",
                "-P", str(IMPORT_SCRIPT),
                "--", "--model", path, "--out", str(out),
            ],
            on_done=done,
        )

    def _stop_all(self) -> None:
        self._pending_godot = False
        for role in list(self.processes):
            process = self.processes[role]
            if process.state() == QProcess.ProcessState.NotRunning:
                continue
            self.log(f"[{role}] stopping")
            process.terminate()
            if not process.waitForFinished(3000):
                process.kill()
                process.waitForFinished(1000)
        self._update_controls()

    # -- status -----------------------------------------------------------

    def _refresh_status(self) -> None:
        server_up = self._port_open(self.host_edit.text().strip() or "127.0.0.1", self.port_spin.value())
        self.server_status.set_state(
            "Server: listening" if server_up else "Server: offline", "on" if server_up else "off"
        )

        godot_up = self._running("godot")
        self.godot_status.set_state(
            "Godot: running" if godot_up else "Godot: closed", "on" if godot_up else "off"
        )

        blender_up = self._running("blender")
        self.blender_status.set_state(
            "Blender: open" if blender_up else "Blender: closed", "on" if blender_up else "idle"
        )

        if self._pending_godot:
            if server_up:
                self._pending_godot = False
                self._open_godot_editor()
            else:
                self._wait_ticks += 1
                if self._wait_ticks > 20:
                    self._pending_godot = False
                    self.log("[editor] the server did not open within 20 seconds; the editor is opening anyway")
                    self._open_godot_editor()
        self._update_controls()

    @staticmethod
    def _port_open(host: str, port: int) -> bool:
        try:
            with socket.create_connection((host, port), timeout=0.15):
                return True
        except OSError:
            return False

    def _browse_scene(self) -> None:
        start = self.settings.value("browse_dir", str(ROOT / "demo" / "blender"), str)
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Choose a scene or model",
            start,
            "Scene or model (*.blend *.glb *.gltf);;Blender (*.blend);;glTF (*.glb *.gltf);;All (*)",
        )
        if path:
            self.settings.setValue("browse_dir", str(Path(path).parent))
            self.open_path(path)

    def open_path(self, path: str) -> None:
        """Use a .blend as the scene; wrap a .glb/.gltf into one first."""
        suffix = Path(path).suffix.lower()
        if suffix in MODEL_SUFFIXES:
            self._import_path(path)
        elif suffix == ".blend":
            self.scene_edit.setText(path)
            self._save_settings()
        else:
            self.snackbar.show_message(
                f"Unsupported file: {Path(path).name} - Choose .blend, .glb, or .gltf", error=True
            )

    def _scene_edit_committed(self) -> None:
        """A model path typed or pasted into the scene field is imported on Enter."""
        text = self.scene_edit.text().strip()
        if Path(text).suffix.lower() in MODEL_SUFFIXES and Path(text).is_file():
            self._import_path(text)

    # -- drag & drop ------------------------------------------------------

    @staticmethod
    def _dropped_path(event) -> str | None:
        for url in event.mimeData().urls():
            if url.isLocalFile():
                local = url.toLocalFile()
                if Path(local).suffix.lower() in MODEL_SUFFIXES | {".blend"}:
                    return local
        return None

    def dragEnterEvent(self, event) -> None:  # noqa: N802 - Qt API
        if self._dropped_path(event):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event) -> None:  # noqa: N802 - Qt API
        path = self._dropped_path(event)
        if path:
            event.acceptProposedAction()
            self.open_path(path)


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Kanca Studio")
    app.setOrganizationName("Kanca")
    app.setDesktopFileName("kanca-studio")
    font = QFont()
    font.setFamilies(["Roboto", "Inter", "Noto Sans", "Sans Serif"])
    font.setPointSize(10)
    app.setFont(font)
    app.setStyleSheet(_build_style())
    window = KancaStudio()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
