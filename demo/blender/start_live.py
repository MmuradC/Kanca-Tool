"""Run the Kanca live server without the Blender UI.

    blender -b demo/blender/kanca_demo.blend -P demo/blender/start_live.py -- \
        --port 7777

Background Blender has no event loop, so ``bpy.app.timers`` never fires; this
script drives ``KancaRuntime.tick()`` itself.  It is what Kanca Studio's
"Sunucuyu başlat" button runs when Blender should stay out of the way.

Background Blender also has no timeline playback: ``bpy.context.screen`` is
None, so ``is_animation_playing`` is always False and the scene frame never
moves.  Without help, ``TIME_SYNC`` would report one frozen instant, the Godot
director would stay on the first shot and the preview would look static.  This
script therefore hands time to ``blender_api``'s headless clock, which maps
wall time onto scene seconds (``--no-play`` keeps the old frozen behaviour,
``--no-loop`` stops at the last frame instead of wrapping).
"""

from __future__ import annotations

import argparse
import signal
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "blender_addon"))

from kanca import blender_api as api  # noqa: E402
from kanca import dirty  # noqa: E402

_stop = False


def _handle_signal(_signum, _frame) -> None:
    global _stop
    _stop = True


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=7777)
    parser.add_argument("--tick-hz", type=int, default=30)
    parser.add_argument("--mesh-hz", type=int, default=10)
    parser.add_argument("--lod-ratio", type=float, default=0.35, help="LOD1 Decimate ratio")
    parser.add_argument("--lod2-ratio", type=float, default=0.12, help="LOD2 Decimate ratio")
    parser.add_argument(
        "--no-play",
        action="store_true",
        help="freeze the clock instead of playing the timeline (old behaviour)",
    )
    parser.add_argument(
        "--no-loop",
        action="store_true",
        help="play once up to frame_end instead of looping the range",
    )
    return parser.parse_args(argv)


def main() -> int:
    args = parse_args()
    signal.signal(signal.SIGTERM, _handle_signal)
    signal.signal(signal.SIGINT, _handle_signal)

    prefs = SimpleNamespace(
        host=args.host,
        port=args.port,
        tick_hz=args.tick_hz,
        mesh_hz=args.mesh_hz,
        lod_ratio=args.lod_ratio,
        lod2_ratio=args.lod2_ratio,
    )

    scene = bpy.context.scene
    clock = None
    if not args.no_play:
        clock = api.start_headless_clock(scene, loop=not args.no_loop)
        print(f"KANCA_LIVE play {clock.describe()}", flush=True)
    runtime = dirty.KancaRuntime(scene, prefs)
    runtime.start()
    print(
        f"KANCA_LIVE ready host={args.host} port={args.port} scene={scene.name}"
        f" play={clock is not None}",
        flush=True,
    )
    try:
        while not _stop:
            runtime.tick()
            time.sleep(0.005)
    finally:
        runtime.stop()
        api.stop_headless_clock()
        print("KANCA_LIVE stopped", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
