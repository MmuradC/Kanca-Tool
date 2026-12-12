"""E6, Blender side: make one edit, deliver it by one path, wait for Godot.

All four paths run in this one Blender session (an artist already has Blender
open) against one headless Godot editor (already open too).
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "blender_addon"))

from kanca import bake, dirty  # noqa: E402

WARMUP = 2
TIMEOUT_S = 90.0


def main() -> int:
    parser = argparse.ArgumentParser()
    for name in ("scene-name", "project", "exchange", "out", "move", "mesh"):
        parser.add_argument(f"--{name}", required=True)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--reps", type=int, default=10)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    project, exchange = Path(args.project), Path(args.exchange)
    scene = bpy.context.scene
    bpy.context.preferences.filepaths.save_version = 0

    runtime = dirty.KancaRuntime(scene, SimpleNamespace(
        host="127.0.0.1", port=args.port, tick_hz=30, mesh_hz=10, lod_ratio=0.35, lod2_ratio=0.12))
    runtime.start()

    mover = scene.objects[args.move]
    mesh = scene.objects[args.mesh].data
    top = max(range(len(mesh.vertices)), key=lambda i: mesh.vertices[i].co.z)
    base_x, base_z = mover.location.x, mesh.vertices[top].co.z
    response = exchange / "response.json"
    counter = 0

    def pump(seconds: float) -> None:
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            runtime.tick()
            time.sleep(0.002)

    def exchange_one(path: str, kind: str) -> tuple[float, float, dict]:
        """Returns (total seconds, seconds spent writing a file, reply)."""
        nonlocal counter
        counter += 1
        step = 0.05 * counter
        expect = (base_x if kind == "transform" else base_z) + step
        request = {"id": counter, "path": path, "kind": kind, "expect": expect,
                   "node": args.move if kind == "transform" else args.mesh}
        response.unlink(missing_ok=True)

        def send() -> None:
            (exchange / "request.tmp").write_text(json.dumps(request))
            (exchange / "request.tmp").rename(exchange / "request.json")

        if path == "live":
            send()
            pump(0.05)  # Godot has read the request before the clock starts
        t0 = time.time()
        if kind == "transform":
            mover.location.x = expect
        else:
            mesh.vertices[top].co.z = expect
            mesh.update()
            mesh.update_tag()  # what an interactive edit does; a script must ask
        bpy.context.view_layer.update()
        written = 0.0
        if path == "gltf":
            bpy.ops.export_scene.gltf(filepath=str(project / "gltf" / "scene.glb"),
                                      export_format="GLB", export_cameras=True, export_lights=True)
            request["file"] = "res://gltf/scene.glb"
        elif path == "blend":
            bpy.ops.wm.save_as_mainfile(filepath=str(project / "blend" / "scene.blend"), copy=True)
            request["file"] = "res://blend/scene.blend"
        elif path == "bake":
            result = bake.bake_scene(scene, str(project / "bake"))
            request["file"] = "res://bake/" + Path(result["glb"]).name
        if path != "live":
            written = time.time() - t0
            send()
        deadline = time.monotonic() + TIMEOUT_S
        while not response.exists():
            if time.monotonic() > deadline:
                raise RuntimeError(f"{path}/{kind}: Godot {TIMEOUT_S:.0f} s içinde yanıt vermedi")
            runtime.tick()
            time.sleep(0.002)
        reply = json.loads(response.read_text())
        return reply["t1"] - t0, written, reply

    # First exchange: waits for the editor to come up and sync the scene.
    exchange_one("live", "transform")
    pump(3.0)

    rows = []
    try:
        for path in ("live", "gltf", "blend", "bake"):
            for kind in ("transform", "mesh"):
                for rep in range(WARMUP + args.reps):
                    total, written, reply = exchange_one(path, kind)
                    pump(0.5)  # let ACKs and the mesh rate limit settle
                    if rep >= WARMUP:
                        rows.append([args.scene_name, path, kind, rep - WARMUP, f"{total * 1000:.1f}",
                                     f"{written * 1000:.1f}", reply["bytes"], reply["shots"],
                                     reply["clips"], int(reply["ok"])])
                print(f"E6 {args.scene_name} {path} {kind} done", flush=True)
    finally:
        runtime.stop()
        with open(args.out, "a", newline="") as handle:
            csv.writer(handle).writerows(rows)
    return 0


if __name__ == "__main__":
    main()
