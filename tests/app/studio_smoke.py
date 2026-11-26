#!/usr/bin/env python3
"""Headless smoke test for Kanca Studio's process control.

Runs the studio's own "start server" path — the same code the *Canlı önizlemeyi
başlat* button runs — waits for the TCP socket, checks the status label, then
stops everything again.  No window and no Godot window are opened, so it is
safe in CI and on a headless machine.

    QT_QPA_PLATFORM=offscreen python3 tests/app/studio_smoke.py
"""

from __future__ import annotations

import os
import shutil
import socket
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "app"))

from PySide6.QtCore import QProcess, QSettings  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

import kanca_studio  # noqa: E402

TIMEOUT_S = 45.0


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def pump(app: QApplication, seconds: float) -> None:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        app.processEvents()
        time.sleep(0.02)


def main() -> int:
    if shutil.which("blender") is None:
        print("STUDIO_SMOKE skip blender not in PATH")
        return 0
    if not kanca_studio.DEFAULT_SCENE.exists():
        print(f"STUDIO_SMOKE fail missing scene {kanca_studio.DEFAULT_SCENE}")
        return 1

    app = QApplication([])
    # Keep the run's random port and scene out of the user's real Studio settings.
    settings_dir = tempfile.mkdtemp(prefix="kanca-studio-settings-")
    QSettings.setPath(QSettings.Format.NativeFormat, QSettings.Scope.UserScope, settings_dir)
    window = kanca_studio.KancaStudio()
    port = free_port()
    window.scene_edit.setText(str(kanca_studio.DEFAULT_SCENE))
    window.port_spin.setValue(port)

    window._start_server()

    ready = False
    deadline = time.monotonic() + TIMEOUT_S
    while time.monotonic() < deadline:
        app.processEvents()
        time.sleep(0.02)
        if window._port_open("127.0.0.1", port):
            ready = True
            break
        process = window.processes.get("server")
        if process is not None and process.state() == QProcess.NotRunning:
            break

    pump(app, 1.2)  # let the status timer run at least once
    status_text = window.server_status.text()
    log_text = window.log_view.toPlainText()

    window._stop_all()
    pump(app, 0.2)
    stopped = all(
        process.state() == QProcess.NotRunning
        for process in window.processes.values()
    )

    checks = {
        "spawned": "KANCA_LIVE" in log_text or "[server] $ blender" in log_text,
        "ready_line": "KANCA_LIVE ready" in log_text,
        "port_open": ready,
        "status_label": status_text == "Sunucu: dinliyor",
        "stopped": stopped,
    }
    problem = [name for name, ok in checks.items() if not ok]
    if problem:
        print(f"STUDIO_SMOKE fail port={port} checks={problem}")
        tail = "\n".join(log_text.splitlines()[-12:])
        print(tail)
        return 1

    print(f"STUDIO_SMOKE ok port={port} status='{status_text}' stopped={stopped}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
