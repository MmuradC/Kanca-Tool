#!/usr/bin/env python3
"""Render Kanca Studio to a PNG without taking over the desktop.

Qt's offscreen platform still lays out and paints widgets, so ``QWidget.grab``
produces the real interface.  The studio's own server is started first so the
capture shows live status and log lines instead of an idle window.

    python3 evrak/araclar/capture_studio.py

Writes ``evrak/gorseller/04-kanca-studio.png``.
"""

from __future__ import annotations

import os
import socket
import sys
import time
from pathlib import Path

# Force the offscreen platform: the desktop session may export
# QT_QPA_PLATFORM=wayland, and a real window would be tiled by the compositor
# to an arbitrary size.
os.environ["QT_QPA_PLATFORM"] = "offscreen"

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "app"))

from PySide6.QtWidgets import QApplication  # noqa: E402

import kanca_studio  # noqa: E402

OUT = ROOT / "evrak" / "gorseller" / "04-kanca-studio.png"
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
    if not kanca_studio.DEFAULT_SCENE.exists():
        print(f"missing scene: {kanca_studio.DEFAULT_SCENE}")
        return 1

    app = QApplication([])
    window = kanca_studio.KancaStudio()
    window.resize(1360, 900)
    window.show()
    pump(app, 0.4)

    port = free_port()
    window.scene_edit.setText(str(kanca_studio.DEFAULT_SCENE))
    window.port_spin.setValue(port)
    window._start_server()

    deadline = time.monotonic() + TIMEOUT_S
    while time.monotonic() < deadline:
        app.processEvents()
        time.sleep(0.02)
        if window._port_open("127.0.0.1", port):
            break
    # Let the log view collect the server banner and the status timer tick.
    pump(app, 2.0)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    pixmap = window.grab()
    saved = pixmap.save(str(OUT))
    print(
        f"STUDIO_CAPTURE {'ok' if saved else 'fail'} {OUT} "
        f"window={window.width()}x{window.height()} pixmap={pixmap.width()}x{pixmap.height()} "
        f"status={window.server_status.text()!r}"
    )

    window._stop_all()
    pump(app, 0.3)
    return 0 if saved else 2


if __name__ == "__main__":
    raise SystemExit(main())
