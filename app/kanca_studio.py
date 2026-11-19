#!/usr/bin/env python3
"""Kanca Studio — native desktop control panel for the Kanca bridge.

Kanca is not an editor of its own: Blender authors the cutscene and Godot plays
it.  This app turns that two-process workflow into one window: it starts the
headless Blender server, launches the Godot preview, runs bakes, and shows the
live port state and process log.

    python3 app/kanca_studio.py
"""

from __future__ import annotations

import os
import socket
import sys
from pathlib import Path

from PySide6.QtCore import QProcess, QSettings, QTimer
from PySide6.QtGui import QFontDatabase, QTextCursor
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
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

STYLE = """
QWidget { background: #16181d; color: #e6e6e6; font-size: 13px; }
QGroupBox { border: 1px solid #2c3038; border-radius: 6px; margin-top: 14px; padding-top: 8px; }
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; color: #9aa4b2; }
QPushButton { background: #232830; border: 1px solid #333a45; border-radius: 5px; padding: 7px 12px; }
QPushButton:hover { background: #2c333d; }
QPushButton:disabled { color: #5a616b; border-color: #262b33; }
QPushButton#primary { background: #2f6fed; border-color: #2f6fed; font-weight: 600; }
QPushButton#primary:hover { background: #3d7bf5; }
QLineEdit, QSpinBox { background: #1d2128; border: 1px solid #333a45; border-radius: 4px; padding: 5px; }
QPlainTextEdit { background: #101216; border: 1px solid #2c3038; border-radius: 6px; }
QLabel#statusOk { color: #55c98a; }
QLabel#statusOff { color: #e06767; }
"""


class KancaStudio(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.settings = QSettings("Kanca", "KancaStudio")
        self.processes: dict[str, QProcess] = {}
        self._pending_godot = False
        self._wait_ticks = 0
        self._build_ui()
        self._load_settings()

        self.port_timer = QTimer(self)
        self.port_timer.timeout.connect(self._refresh_status)
        self.port_timer.start(1000)
        self._refresh_status()

    # -- UI ---------------------------------------------------------------

    def _build_ui(self) -> None:
        self.setWindowTitle("Kanca Studio")
        self.resize(760, 560)

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(10)

        title = QLabel("Kanca Studio")
        title.setStyleSheet("font-size: 20px; font-weight: 700;")
        subtitle = QLabel("Blender'dan Godot'a canlı cutscene köprüsü")
        subtitle.setStyleSheet("color: #8b94a2;")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        # Scene + connection.
        scene_box = QGroupBox("Sahne")
        scene_layout = QGridLayout(scene_box)
        self.scene_edit = QLineEdit(str(DEFAULT_SCENE))
        browse = QPushButton("Gözat…")
        browse.clicked.connect(self._browse_scene)
        scene_layout.addWidget(QLabel("Blender dosyası"), 0, 0)
        scene_layout.addWidget(self.scene_edit, 0, 1)
        scene_layout.addWidget(browse, 0, 2)

        self.host_edit = QLineEdit("127.0.0.1")
        self.host_edit.setFixedWidth(140)
        self.port_spin = QSpinBox()
        self.port_spin.setRange(1024, 65535)
        self.port_spin.setValue(7777)
        self.port_spin.setFixedWidth(90)
        connection = QHBoxLayout()
        connection.addWidget(QLabel("Sunucu"))
        connection.addWidget(self.host_edit)
        connection.addWidget(QLabel("Port"))
        connection.addWidget(self.port_spin)
        connection.addStretch(1)
        scene_layout.addLayout(connection, 1, 0, 1, 3)
        layout.addWidget(scene_box)

        # Actions.
        actions = QGroupBox("Oturum")
        grid = QGridLayout(actions)
        self.start_button = QPushButton("Canlı önizlemeyi başlat")
        self.start_button.setObjectName("primary")
        self.start_button.clicked.connect(self._start_session)
        self.blender_button = QPushButton("Blender'ı aç (düzenleme)")
        self.blender_button.clicked.connect(self._open_blender)
        self.godot_button = QPushButton("Godot önizlemesini aç")
        self.godot_button.clicked.connect(self._open_godot)
        self.bake_button = QPushButton("Bake (GLB + cutscene.json)")
        self.bake_button.clicked.connect(self._bake)
        self.demo_button = QPushButton("Demo sahnesini oluştur")
        self.demo_button.clicked.connect(self._build_demo)
        self.stop_button = QPushButton("Hepsini durdur")
        self.stop_button.clicked.connect(self._stop_all)

        grid.addWidget(self.start_button, 0, 0)
        grid.addWidget(self.godot_button, 0, 1)
        grid.addWidget(self.blender_button, 1, 0)
        grid.addWidget(self.bake_button, 1, 1)
        grid.addWidget(self.demo_button, 2, 0)
        grid.addWidget(self.stop_button, 2, 1)
        layout.addWidget(actions)

        # Status.
        status_row = QHBoxLayout()
        self.server_status = QLabel("Sunucu: kapalı")
        self.server_status.setObjectName("statusOff")
        self.godot_status = QLabel("Godot: kapalı")
        self.godot_status.setObjectName("statusOff")
        self.output_label = QLabel("")
        self.output_label.setStyleSheet("color: #8b94a2;")
        status_row.addWidget(self.server_status)
        status_row.addSpacing(18)
        status_row.addWidget(self.godot_status)
        status_row.addStretch(1)
        status_row.addWidget(self.output_label)
        layout.addLayout(status_row)

        # Log.
        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumBlockCount(800)
        self.log_view.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        layout.addWidget(self.log_view, 1)
        layout.addWidget(
            QLabel(
                "Tek tık: sunucu → Godot. Blender'da düzenlemek için “Blender'ı aç”, "
                "N paneli → Kanca → Start Live Sync."
            )
        )

        self.setCentralWidget(central)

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
        self.log_view.appendPlainText(message)
        self.log_view.moveCursor(QTextCursor.End)

    def _spawn(self, role: str, program: str, args: list[str]) -> bool:
        running = self.processes.get(role)
        if running is not None and running.state() != QProcess.NotRunning:
            self.log(f"[{role}] zaten çalışıyor")
            return False
        if not self._check_paths(role, program):
            return False
        process = QProcess(self)
        process.setProgram(program)
        process.setArguments(args)
        process.setProcessChannelMode(QProcess.MergedChannels)
        process.readyReadStandardOutput.connect(lambda: self._drain(role, process))
        process.finished.connect(
            lambda code, _status: self._finished(role, int(code))
        )
        process.errorOccurred.connect(
            lambda error: self.log(f"[{role}] süreç hatası: {error.name}")
        )
        self.processes[role] = process
        button = self._role_button(role)
        if button is not None:
            button.setEnabled(False)
        process.start()
        self.log(f"[{role}] $ {program} {' '.join(args)}")
        return True

    def _role_button(self, role: str) -> QPushButton | None:
        return {
            "blender": self.blender_button,
            "godot": self.godot_button,
            "bake": self.bake_button,
            "demo": self.demo_button,
        }.get(role)

    def _check_paths(self, role: str, program: str) -> bool:
        if role in {"server", "blender", "bake"} and not Path(self.scene_edit.text()).exists():
            self.log(f"[{role}] sahne bulunamadı: {self.scene_edit.text()}")
            return False
        if role == "godot" and not GODOT_PROJECT.exists():
            self.log(f"[godot] proje bulunamadı: {GODOT_PROJECT}")
            return False
        # QProcess reports "Failed to start" via errorOccurred; this just warns
        # early when the executable is obviously missing from PATH.
        if not any(Path(p, program).exists() for p in _path_dirs()):
            self.log(f"[{role}] '{program}' PATH içinde bulunamadı")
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
        self.log(f"[{role}] çıktı (kod {code})")
        button = self._role_button(role)
        if button is not None:
            button.setEnabled(True)
        self._refresh_status()

    # -- actions ----------------------------------------------------------

    def _start_session(self) -> None:
        """Start the headless server, then the Godot preview once the port opens."""
        self._save_settings()
        scene = Path(self.scene_edit.text())
        if not scene.exists():
            self.log(f"[server] sahne bulunamadı: {scene} — “Demo sahnesini oluştur” ile üret")
            return
        if not self._start_server():
            self.log("[server] sunucu başlatılamadı; Godot açılmadı")
            return
        self._pending_godot = True
        self._wait_ticks = 0

    def _start_server(self) -> bool:
        self._save_settings()
        host = self.host_edit.text().strip() or "127.0.0.1"
        if self._port_open(host, self.port_spin.value()):
            self.log(
                f"[server] port {self.port_spin.value()} zaten dinliyor; headless sunucu "
                "başlatılmadı. Düzenleyerek çalışmak için 'Blender'ı aç (düzenleme)' kullan."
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
        """Etkileşimli Blender'ı açar ve canlı sunucuyu İÇİNDE başlatır.

        Headless sunucu (''Canlı önizlemeyi başlat'') düzenlenemez; düzenleyerek
        çalışmak için sunucunun sanatçının penceresinde açılması gerekir.
        """
        self._save_settings()
        host = self.host_edit.text().strip() or "127.0.0.1"
        port = self.port_spin.value()

        # Headless onizleme ayni portu tutuyorsa durdur: iki sunucu ayni portu
        # kullanamaz ve Godot yanlis sunucuya baglanir (duzenlemeler yansimaz).
        server = self.processes.get("server")
        if server is not None and server.state() != QProcess.NotRunning:
            self.log("[blender] headless sunucu durduruluyor (düzenleme penceresi aynı portu kullanacak)")
            server.terminate()
            if not server.waitForFinished(3000):
                server.kill()
                server.waitForFinished(2000)
        elif self._port_open(host, port):
            self.log(f"[blender] uyarı: port {port} başka bir süreçte dinliyor; sunucu başlamayabilir")

        blender = self.settings.value("blender", "blender", str)
        ok = self._spawn(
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
            "[blender] canlı düzenleme: sunucu bu pencerede başlıyor (port %d); "
            "Godot portu dinleyince açılacak" % self.port_spin.value()
        )
        self._pending_godot = True
        self._wait_ticks = 0

    def _open_godot(self) -> None:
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
        self._save_settings()
        blender = self.settings.value("blender", "blender", str)
        self.output_label.setText(f"Çıktı: {DEFAULT_BAKE}")
        self._spawn(
            "bake",
            blender,
            [
                "-b", self.scene_edit.text(),
                "-P", str(BAKE_SCRIPT),
                "--", "--out", str(DEFAULT_BAKE),
            ],
        )

    def _build_demo(self) -> None:
        """Regenerate the procedural demo scene (a fresh clone has none)."""
        self._save_settings()
        blender = self.settings.value("blender", "blender", str)
        scene = Path(self.scene_edit.text())
        scene.parent.mkdir(parents=True, exist_ok=True)
        self._spawn(
            "demo",
            blender,
            [
                "-b", "--factory-startup",
                "-P", str(DEMO_BUILDER),
                "--", "--out", str(scene),
            ],
        )

    def _stop_all(self) -> None:
        for role in list(self.processes):
            process = self.processes[role]
            if process.state() == QProcess.NotRunning:
                continue
            self.log(f"[{role}] durduruluyor")
            process.terminate()
            if not process.waitForFinished(3000):
                process.kill()
                process.waitForFinished(1000)

    # -- status -----------------------------------------------------------

    def _refresh_status(self) -> None:
        server_up = self._port_open(self.host_edit.text().strip() or "127.0.0.1", self.port_spin.value())
        self._set_status(self.server_status, "Sunucu: dinliyor" if server_up else "Sunucu: kapalı", server_up)

        godot = self.processes.get("godot")
        godot_up = godot is not None and godot.state() != QProcess.NotRunning
        self._set_status(self.godot_status, "Godot: çalışıyor" if godot_up else "Godot: kapalı", godot_up)

        if self._pending_godot:
            if server_up and not godot_up:
                self._pending_godot = False
                self._open_godot()
            else:
                self._wait_ticks += 1
                if self._wait_ticks > 20:
                    self._pending_godot = False
                    self.log("[godot] sunucu 20 s içinde açılmadı; yine de başlatılıyor")
                    self._open_godot()

    @staticmethod
    def _set_status(label: QLabel, text: str, ok: bool) -> None:
        label.setText(text)
        label.setObjectName("statusOk" if ok else "statusOff")
        label.style().unpolish(label)
        label.style().polish(label)

    @staticmethod
    def _port_open(host: str, port: int) -> bool:
        try:
            with socket.create_connection((host, port), timeout=0.15):
                return True
        except OSError:
            return False

    def _browse_scene(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Blender sahnesi seç", str(ROOT / "demo" / "blender"), "Blender (*.blend)"
        )
        if path:
            self.scene_edit.setText(path)


def _path_dirs() -> list[str]:
    return os.environ.get("PATH", "").split(os.pathsep)


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Kanca Studio")
    app.setOrganizationName("Kanca")
    app.setStyleSheet(STYLE)
    window = KancaStudio()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
