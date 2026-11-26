"""Wrap a glTF/GLB model in a ready-to-sync Kanca scene.

    blender -b --factory-startup -P demo/blender/import_model.py -- \
        --model path/to/model.glb --out path/to/scene.blend

Kanca Studio runs this from "Model içe aktar".  The result is the same shape as
the procedural demo: the model, a sun, three cameras framed from the model's
bounding box and a few timeline markers, so "Canlı önizlemeyi başlat" works at
once and the artist only has to start editing.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

FPS = 24
FRAME_START = 1
CUT_FRAMES = (1, 25, 49)
FRAME_END = 72


def _world_bounds(objects) -> tuple[Vector, float]:
    corners = []
    for obj in objects:
        if obj.type != "MESH":
            continue
        corners.extend(obj.matrix_world @ Vector(c) for c in obj.bound_box)
    if not corners:
        return Vector((0.0, 0.0, 0.0)), 1.0
    low = Vector((min(c[i] for c in corners) for i in range(3)))
    high = Vector((max(c[i] for c in corners) for i in range(3)))
    center = (low + high) / 2.0
    radius = max((high - low).length / 2.0, 0.05)
    return center, radius


def _camera(scene, name: str, location: Vector, look_at: Vector, lens: float, radius: float):
    data = bpy.data.cameras.new(name)
    data.lens = lens
    data.clip_start = max(radius / 500.0, 0.001)
    data.clip_end = radius * 200.0
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (look_at - location).to_track_quat("-Z", "Y").to_euler()
    return obj


def build(model: Path) -> bpy.types.Scene:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "KancaModel"
    scene.render.fps = FPS
    scene.frame_start = FRAME_START
    scene.frame_end = FRAME_END

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(model))
    imported = [o for o in bpy.data.objects if o not in before]
    if not any(o.type == "MESH" for o in imported):
        raise RuntimeError(f"{model.name}: içinde mesh yok")

    center, radius = _world_bounds(imported)
    # Distance at which a sphere of `radius` fills the frame for a given lens.
    def distance(lens: float) -> float:
        half_fov = math.atan(18.0 / lens)
        return radius / math.sin(half_fov) * 1.05

    sun_data = bpy.data.lights.new("Sun", "SUN")
    sun_data.energy = 3.0
    sun = bpy.data.objects.new("Sun", sun_data)
    sun.rotation_euler = (math.radians(52), 0.0, math.radians(35))
    scene.collection.objects.link(sun)

    wide = _camera(
        scene, "CAM_Wide",
        center + Vector((1.0, -1.0, 0.55)).normalized() * distance(35.0), center, 35.0, radius,
    )
    close = _camera(
        scene, "CAM_Close",
        center + Vector((0.55, -1.0, 0.2)).normalized() * distance(70.0), center, 70.0, radius,
    )
    side = _camera(
        scene, "CAM_Side",
        center + Vector((-1.0, 0.5, 0.35)).normalized() * distance(35.0), center, 35.0, radius,
    )
    for index, frame in enumerate(CUT_FRAMES):
        marker = scene.timeline_markers.new(f"shot_{index + 1}", frame=frame)
        marker.camera = (wide, close, side)[index]
    scene.camera = wide

    scene.frame_set(FRAME_START)
    return scene


def main(argv: list[str]) -> int:
    args = argv[argv.index("--") + 1 :] if "--" in argv else []

    def option(name: str) -> str | None:
        return args[args.index(name) + 1] if name in args and args.index(name) + 1 < len(args) else None

    model, out = option("--model"), option("--out")
    if not model or not out:
        print("KANCA_IMPORT usage: --model <glb/gltf> --out <scene.blend>", flush=True)
        return 2
    model_path, out_path = Path(model), Path(out)
    if not model_path.exists():
        print(f"KANCA_IMPORT model bulunamadı: {model_path}", flush=True)
        return 2
    out_path.parent.mkdir(parents=True, exist_ok=True)

    scene = build(model_path)
    # Re-importing overwrites the scene; a .blend1 backup next to it is noise.
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out_path.resolve()))
    print(
        f"KANCA_IMPORT saved={out_path} objects={len(scene.objects)} "
        f"markers={len(scene.timeline_markers)}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
