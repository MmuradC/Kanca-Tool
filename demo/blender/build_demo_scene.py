"""Builds the Kanca demo cutscene procedurally.

Run from the Blender UI (Scripting > Open) or headless:

    blender -b --factory-startup -P demo/blender/build_demo_scene.py -- \
        --out demo/blender/kanca_demo.blend

The scene is intentionally deterministic and asset-free: no downloaded
models, so the repository stays small and the demo rebuilds anywhere.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

FPS = 24
FRAME_START = 1
FRAME_END = 96
CUT_FRAMES = (1, 25, 49, 73)


def _material(name: str, color: tuple[float, float, float], roughness: float = 0.5) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Roughness"].default_value = roughness
    mat.diffuse_color = (*color, 1.0)
    return mat


def _link(obj: bpy.types.Object, material: bpy.types.Material) -> None:
    if obj.data is not None and hasattr(obj.data, "materials"):
        obj.data.materials.append(material)


def _cube(name: str, location, scale, material) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    _link(obj, material)
    return obj


def _sphere(name: str, location, radius, material, segments: int = 32) -> bpy.types.Object:
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=segments // 2, radius=radius, location=location)
    obj = bpy.context.active_object
    obj.name = name
    _link(obj, material)
    # Smooth shading keeps the low-poly demo readable; the LOD path benefits
    # from having a fair number of triangles to decimate.
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


def _camera(name: str, location, look_at, lens: float) -> bpy.types.Object:
    data = bpy.data.cameras.new(name)
    data.lens = lens
    data.clip_start = 0.1
    data.clip_end = 500.0
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    direction = Vector(look_at) - Vector(location)
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return obj


def build() -> bpy.types.Scene:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "KancaDemo"
    scene.render.fps = FPS
    scene.frame_start = FRAME_START
    scene.frame_end = FRAME_END

    stone = _material("Stone", (0.34, 0.35, 0.38), 0.8)
    sand = _material("Sand", (0.52, 0.45, 0.33), 0.95)
    brass = _material("Brass", (0.82, 0.62, 0.24), 0.25)
    cloth = _material("Cloth", (0.62, 0.18, 0.18), 0.7)

    _cube("Ground", (0.0, 0.0, -0.05), (16.0, 16.0, 0.1), sand)

    # A small plaza: pillars around the hero, plus a back wall for depth.
    angles = [math.radians(a) for a in (20, 100, 190, 280)]
    for index, angle in enumerate(angles):
        x = math.cos(angle) * 4.2
        y = math.sin(angle) * 4.2
        _cube(f"Pillar_{index}", (x, y, 1.4), (0.5, 0.5, 2.8), stone)
        _cube(f"Capital_{index}", (x, y, 2.9), (0.75, 0.75, 0.2), brass)
    _cube("BackWall", (0.0, 6.0, 1.5), (10.0, 0.4, 3.0), stone)

    hero = _sphere("Hero", (0.0, 0.0, 1.0), 0.9, cloth, segments=48)
    ring = _cube("HeroRing", (0.0, 0.0, 0.08), (2.4, 2.4, 0.06), brass)

    # Orbit a small brass moon around the hero so transforms change every frame.
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.28, location=(2.4, 0.0, 1.6))
    moon = bpy.context.active_object
    moon.name = "Moon"
    _link(moon, brass)

    # Animations: hero bob + moon orbit.  These become sampled clips on the
    # wire and NLA tracks in the bake.
    hero.keyframe_insert("location", frame=FRAME_START)
    hero.location.z = 1.35
    hero.keyframe_insert("location", frame=FRAME_START + 24)
    hero.location.z = 1.0
    hero.keyframe_insert("location", frame=FRAME_START + 48)
    hero.location.z = 1.25
    hero.keyframe_insert("location", frame=FRAME_END)

    moon.keyframe_insert("rotation_euler", frame=FRAME_START)
    for frame in range(FRAME_START, FRAME_END + 1, 8):
        angle = (frame - FRAME_START) / (FRAME_END - FRAME_START) * math.tau
        moon.location = (math.cos(angle) * 2.4, math.sin(angle) * 2.4, 1.6)
        moon.keyframe_insert("location", frame=frame)

    ring.keyframe_insert("rotation_euler", frame=FRAME_START)
    for frame in range(FRAME_START, FRAME_END + 1, 8):
        ring.rotation_euler.z = (frame - FRAME_START) * 0.05
        ring.keyframe_insert("rotation_euler", frame=frame)

    # Lights.
    sun_data = bpy.data.lights.new("Sun", "SUN")
    sun_data.energy = 3.0
    sun_data.color = (1.0, 0.95, 0.85)
    sun = bpy.data.objects.new("Sun", sun_data)
    sun.rotation_euler = (math.radians(52), 0.0, math.radians(35))
    scene.collection.objects.link(sun)

    spot_data = bpy.data.lights.new("Spot", "SPOT")
    spot_data.energy = 900.0
    spot_data.color = (1.0, 0.72, 0.42)
    spot_data.spot_size = math.radians(50)
    spot_data.spot_blend = 0.35
    spot = bpy.data.objects.new("Spot", spot_data)
    spot.location = (0.0, -3.6, 4.2)
    spot.rotation_euler = (math.radians(48), 0.0, 0.0)
    scene.collection.objects.link(spot)

    # Three cameras and three cuts, matching the thesis demo (6 cuts can be
    # produced by looping the timeline twice).
    wide = _camera("CAM_Wide", (7.5, -7.5, 4.5), (0.0, 0.0, 1.0), 35.0)
    close = _camera("CAM_Close", (1.9, -2.4, 1.6), (0.0, 0.0, 1.0), 50.0)
    orbit = _camera("CAM_Orbit", (-6.0, 4.0, 2.2), (0.0, 0.0, 1.2), 28.0)

    shot_cameras = (wide, close, orbit)
    for index, frame in enumerate(CUT_FRAMES):
        camera = shot_cameras[index % len(shot_cameras)]
        marker = scene.timeline_markers.new(f"shot_{index + 1}", frame=frame)
        marker.camera = camera
    scene.camera = wide

    scene.frame_set(FRAME_START)
    return scene


def main(argv: list[str]) -> int:
    args = argv[argv.index("--") + 1 :] if "--" in argv else []
    out = Path("demo/blender/kanca_demo.blend")
    if "--out" in args:
        out = Path(args[args.index("--out") + 1])
    out.parent.mkdir(parents=True, exist_ok=True)

    scene = build()
    bpy.ops.wm.save_as_mainfile(filepath=str(out.resolve()))
    print(f"KANCA_SCENE saved={out} objects={len(scene.objects)} markers={len(scene.timeline_markers)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
