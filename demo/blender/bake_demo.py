"""Bakes the currently open scene to GLB + cutscene.json.

    blender -b demo/blender/kanca_demo.blend -P demo/blender/bake_demo.py -- \
        --out demo/godot_project/bake

The Blender add-on panel's Bake button calls the same function.
"""

from __future__ import annotations

import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "blender_addon"))

from kanca import bake  # noqa: E402


def main(argv: list[str]) -> int:
    args = argv[argv.index("--") + 1 :] if "--" in argv else []
    out = "demo/godot_project/bake"
    if "--out" in args:
        out = args[args.index("--out") + 1]
    scene = bpy.context.scene
    result = bake.bake_scene(scene, str(Path(out).resolve()))
    print(
        "KANCA_BAKE ok glb=%s sidecar=%s nodes=%d shots=%d seconds=%.2f"
        % (result["glb"], result["sidecar"], result["nodes"], result["shots"], result["seconds"]),
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
