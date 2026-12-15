"""Start the Kanca live server inside the interactive Blender UI.

    blender demo/blender/kanca_demo.blend -P demo/blender/start_live_gui.py -- --port 7777

Different from ``start_live.py``: that one is for ``blender -b`` (no UI, its own
tick loop) and is used for demos and tests.  This script runs inside a normal
Blender window, so the artist can keep editing while the server streams: the
runtime's own ``bpy.app.timers`` loop does the work, we only start it.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from types import SimpleNamespace

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "blender_addon"))

from kanca import dirty  # noqa: E402


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=7777)
    return parser.parse_args(argv)


def main() -> int:
    args = parse_args()
    if dirty.get_runtime() is not None:
        print("KANCA_GUI already running", flush=True)
        return 0

    prefs = SimpleNamespace(host=args.host, port=args.port, tick_hz=30, mesh_hz=10, lod_ratio=0.35, lod2_ratio=0.12)
    try:  # If the addon is active, use the user's preferences (so it appears on the port etc. panel)
        prefs = bpy.context.preferences.addons["kanca"].preferences
        prefs.host = args.host
        prefs.port = args.port
    except Exception:
        pass

    try:
        runtime = dirty.KancaRuntime(bpy.context.scene, prefs)
        runtime.start()
    except OSError as exc:
        print(
            f"KANCA_GUI port_busy host={prefs.host} port={prefs.port} err={exc}",
            flush=True,
        )
        print(
            "KANCA_GUI tip: If 'Start live preview' is open in Studio, stop it; "
            "Two servers cannot use the same port.",
            flush=True,
        )
        return 1
    print(f"KANCA_GUI ready host={runtime.host} port={runtime.port}", flush=True)
    return 0


if __name__ == "__main__":
    main()
