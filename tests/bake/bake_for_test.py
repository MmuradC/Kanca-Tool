"""Bake the procedural demo scene for the bake conformance suite.

    blender -b --factory-startup -P tests/bake/bake_for_test.py -- --out <dir>

The demo ``.blend`` is gitignored, so the suite builds the scene procedurally
instead of depending on a file a fresh clone does not have.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "blender_addon"))
sys.path.insert(0, str(ROOT / "demo" / "blender"))

import build_demo_scene  # noqa: E402
from kanca import bake  # noqa: E402


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True)
    return parser.parse_args(argv)


def main() -> int:
    args = parse_args()
    scene = build_demo_scene.build()
    result = bake.bake_scene(scene, args.out)
    print(
        "KANCA_BAKE %s glb=%s sidecar=%s nodes=%d shots=%d bytes=%d"
        % (
            "ok" if result["ok"] else "fail",
            result["glb"],
            result["sidecar"],
            result["nodes"],
            result["shots"],
            result["glb_bytes"],
        ),
        flush=True,
    )
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
