"""Wrap a glTF/GLB model in a ready-to-sync Kanca scene.

    blender -b --factory-startup -P demo/blender/import_model.py -- \
        --model path/to/model.glb --out path/to/scene.blend

    # ...or fetch it first (any direct .glb/.gltf URL, no login):
    blender -b --factory-startup -P demo/blender/import_model.py -- \
        --url https://example.com/fighter.glb --out demo/blender/kanca_aircraft.blend

``--url`` exists because model sites hand out a link, not a path; the download
is verified before importing so an HTML error page is reported as such instead
of failing later inside the glTF importer.

Kanca Studio runs this from "Import model". The result has the same shape as
the procedural demo: the model, a sun, three cameras framed from the model's
bounding box and a few timeline markers, so "Start live preview" works
immediately and the artist only has to start editing.
"""

from __future__ import annotations

import math
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

#: Model downloads are capped so a wrong link cannot fill the disk.
MAX_DOWNLOAD_MB = 300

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


def decimate(ratio: float) -> int:
    """Collapse every mesh to ``ratio`` of its triangles; returns the mesh count."""
    count = 0
    for obj in [o for o in bpy.context.scene.objects if o.type == "MESH"]:
        modifier = obj.modifiers.new("KancaLiveDecimate", "DECIMATE")
        modifier.decimate_type = "COLLAPSE"
        modifier.ratio = max(0.01, min(1.0, ratio))
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=modifier.name)
        count += 1
    return count


def triangle_count() -> int:
    return sum(
        sum(max(len(poly.vertices) - 2, 0) for poly in obj.data.polygons)
        for obj in bpy.context.scene.objects
        if obj.type == "MESH"
    )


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
        raise RuntimeError(f"{model.name}: no mesh inside")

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


def download(url: str) -> Path | None:
    """Fetch a model to a temp file, verifying that it really is a glТF."""
    target = Path(tempfile.mkstemp(prefix="kanca-model-", suffix=".glb")[1])
    request = urllib.request.Request(url, headers={"User-Agent": "Kanca/0.1 (+model import)"})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            length = response.headers.get("Content-Length")
            if length and int(length) > MAX_DOWNLOAD_MB * 1024 * 1024:
                print(f"KANCA_IMPORT url is too large: {int(length) / 1024 / 1024:.0f} MiB", flush=True)
                return None
            written = 0
            with target.open("wb") as handle:
                while chunk := response.read(1 << 20):
                    written += len(chunk)
                    if written > MAX_DOWNLOAD_MB * 1024 * 1024:
                        print(f"KANCA_IMPORT download limit exceeded ({MAX_DOWNLOAD_MB} MiB)", flush=True)
                        return None
                    handle.write(chunk)
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as exc:
        print(f"KANCA_IMPORT download failed: {exc}", flush=True)
        return None

    head = target.read_bytes()[:20]
    if head[:4] == b"glTF":
        print(f"KANCA_IMPORT downloaded={target} bytes={written} format=glb", flush=True)
        return target
    if head.lstrip()[:1] == b"{":
        # .gltf JSON; keep the .gltf suffix so the importer picks the right path.
        text = target.with_suffix(".gltf")
        target.replace(text)
        print(f"KANCA_IMPORT downloaded={text} bytes={written} format=gltf", flush=True)
        return text
    print(f"KANCA_IMPORT this is not a glTF (first bytes {head[:8]!r}) - link HTML/zip olabilir", flush=True)
    return None


def main(argv: list[str]) -> int:
    args = argv[argv.index("--") + 1 :] if "--" in argv else []

    def option(name: str) -> str | None:
        return args[args.index(name) + 1] if name in args and args.index(name) + 1 < len(args) else None

    model, url, out = option("--model"), option("--url"), option("--out")
    ratio = float(option("--decimate") or 0.0)
    if not out or (not model and not url):
        print(
            "KANCA_IMPORT usage: (--model <glb/gltf> | --url <http(s)>) --out <scene.blend>",
            flush=True,
        )
        return 2
    if not model:
        downloaded = download(url)
        if downloaded is None:
            return 2
        model = str(downloaded)
    model_path, out_path = Path(model), Path(out)
    if not model_path.exists():
        print(f"KANCA_IMPORT model not found: {model_path}", flush=True)
        return 2
    out_path.parent.mkdir(parents=True, exist_ok=True)

    scene = build(model_path)
    if ratio > 0.0:
        # A fighter straight from a model site is far too heavy for the live
        # path (MESH_REPLACE carries the whole mesh): the bake build keeps the
        # full detail, the live build is collapsed here instead of by hand.
        meshes = decimate(ratio)
        print(
            f"KANCA_IMPORT decimated meshes={meshes} ratio={ratio} triangles={triangle_count()}",
            flush=True,
        )
    # Re-importing overwrites the scene; a .blend1 backup next to it is noise.
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out_path.resolve()))
    print(
        f"KANCA_IMPORT saved={out_path} objects={len(scene.objects)} "
        f"markers={len(scene.timeline_markers)} triangles={triangle_count()}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
