"""Build the F-16 take-off cinematic as a Kanca scene.

    blender -b --factory-startup -P demo/blender/build_aircraft_cinematic.py

Takes the aircraft mesh from the scene ``import_model.py`` produced (the model
itself is not in the repo, see ``demo/godot_project/assets/aircraft/SOURCE.md``),
rescales it to real size and adds a runway, an afterburner and four moving
cameras.  Twelve seconds at 24 fps:

    shot 1  front quarter, the jet starts its roll
    shot 2  side tracking, rotation and lift-off
    shot 3  chase camera on the climb out
    shot 4  tower camera, banking away
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
FPS = 24
FRAMES = 288

# Source mesh (millimetres, nose along -Y): main gear contact point.
SOURCE_OBJECT = "F16_vtk"
SOURCE_PIVOT = Vector((0.0, 9365.0, -65.0))
SOURCE_SCALE = 0.001
NOZZLE = Vector((0.0, 5.8, 1.86))  # metres, from the pivot


def smooth(t: float, start: float, end: float) -> float:
    x = min(max((t - start) / (end - start), 0.0), 1.0)
    return x * x * (3.0 - 2.0 * x)


def flight(t: float) -> tuple[Vector, tuple[float, float, float]]:
    """Position and (pitch-x, roll-y, yaw-z) of the aircraft at ``t`` seconds."""
    if t < 5.0:
        travelled = 3.0 * t + 2.2 * t * t
    else:
        travelled = 70.0 + 25.0 * (t - 5.0) + 1.5 * (t - 5.0) ** 2
    height = 1.4 * max(t - 5.4, 0.0) ** 2
    drift = -0.9 * max(t - 8.5, 0.0) ** 2
    # Nose is -Y, so nose-up is a negative rotation about X.
    pitch = -math.radians(13.0 * smooth(t, 4.6, 5.8) + 9.0 * smooth(t, 6.0, 8.0))
    roll = math.radians(42.0 * smooth(t, 8.4, 10.2) - 20.0 * smooth(t, 10.6, 12.0))
    yaw = -math.radians(9.0 * smooth(t, 8.8, 12.0))
    return Vector((drift, 60.0 - travelled, height)), (pitch, roll, yaw)


def material(name, color, roughness=0.8, metallic=0.0, emission=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission
    return mat


def boxes(name, specs, mat):
    """One mesh object holding many axis-aligned boxes: ``(centre, size)``."""
    verts, faces = [], []
    quads = ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))
    for centre, size in specs:
        base = len(verts)
        for sx in (-0.5, 0.5):
            for sy in (-0.5, 0.5):
                for sz in (-0.5, 0.5):
                    verts.append((
                        centre[0] + sx * size[0],
                        centre[1] + sy * size[1],
                        centre[2] + sz * size[2],
                    ))
        faces.extend(tuple(base + i for i in quad) for quad in quads)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def aircraft(source: Path):
    with bpy.data.libraries.load(str(source)) as (available, wanted):
        if SOURCE_OBJECT not in available.objects:
            raise RuntimeError(f"{source.name}: '{SOURCE_OBJECT}' nesnesi yok")
        wanted.objects = [SOURCE_OBJECT]
    obj = wanted.objects[0]
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    obj.data.transform(
        Matrix.Scale(SOURCE_SCALE, 4) @ Matrix.Translation(-SOURCE_PIVOT) @ obj.matrix_world
    )
    obj.matrix_world = Matrix.Identity(4)
    # The tessellated CAD mesh mixes face windings.  The live path draws front
    # faces only, so a flipped patch would show up as a hole.
    shell = bmesh.new()
    shell.from_mesh(obj.data)
    bmesh.ops.remove_doubles(shell, verts=shell.verts, dist=0.001)
    bmesh.ops.recalc_face_normals(shell, faces=shell.faces)
    shell.to_mesh(obj.data)
    shell.free()
    obj.name = obj.data.name = "F16"
    obj.data.materials.clear()
    obj.data.materials.append(material("F16_Gri", (0.23, 0.26, 0.30), 0.48, 0.2))
    obj.rotation_mode = "YXZ"  # roll first, then pitch, then heading
    return obj


def flame(parent):
    """Afterburner cone pointing aft, child of the aircraft."""
    sides, radius, length = 16, 0.4, 2.6
    verts = [
        (radius * math.cos(a), 0.0, radius * math.sin(a))
        for a in (2.0 * math.pi * i / sides for i in range(sides))
    ]
    verts.append((0.0, length, 0.0))
    faces = [(i, (i + 1) % sides, sides) for i in range(sides)]
    faces.append(tuple(reversed(range(sides))))
    mesh = bpy.data.meshes.new("Alev")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(material("Alev", (1.0, 0.36, 0.06), emission=6.0))
    obj = bpy.data.objects.new("Alev", mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    obj.location = NOZZLE
    return obj


def airfield():
    boxes("Zemin", [((0, -140, -0.17), (700, 700, 0.1))], material("Cim", (0.05, 0.09, 0.035)))
    boxes("Pist", [((0, -140, -0.05), (28, 520, 0.1))], material("Asfalt", (0.025, 0.027, 0.032)))
    white = material("Boya", (0.75, 0.75, 0.72))
    marks = [((0, y, 0.01), (0.5, 7.0, 0.02)) for y in range(100, -390, -14)]
    marks += [((x, y, 0.01), (0.35, 520, 0.02)) for x in (-12.5, 12.5) for y in (-140,)]
    marks += [((x, 84, 0.01), (1.2, 12, 0.02)) for x in (-9, -6.5, -4, 4, 6.5, 9)]
    boxes("Cizgiler", marks, white)
    boxes(
        "Isiklar",
        [((x, y, 0.2), (0.28, 0.28, 0.4)) for x in (-14.6, 14.6) for y in range(110, -391, -20)],
        material("Isik", (1.0, 0.72, 0.18), emission=4.0),
    )
    boxes(
        "Hangarlar",
        [((-52, y, 5.0), (26, 22, 10)) for y in (40, 8, -24)],
        material("Sac", (0.18, 0.20, 0.23), 0.55, 0.3),
    )
    boxes(
        "Kule",
        [((46, -150, 9), (5, 5, 18)), ((46, -150, 19.5), (9, 9, 3)), ((46, -150, 22), (10, 10, 0.5))],
        material("Beton", (0.30, 0.30, 0.28)),
    )


def camera(name, lens):
    data = bpy.data.cameras.new(name)
    data.lens = lens
    data.clip_start = 0.3
    data.clip_end = 2000.0
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.rotation_mode = "QUATERNION"
    return obj


def aim(frame, obj, position, target, previous):
    rotation = (target - position).to_track_quat("-Z", "Y")
    if previous is not None:
        rotation.make_compatible(previous)  # no 360° flip between samples
    obj.location = position
    obj.rotation_quaternion = rotation
    obj.keyframe_insert("location", frame=frame)
    obj.keyframe_insert("rotation_quaternion", frame=frame)
    return rotation


def build(source: Path) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "KancaF16"
    scene.render.fps = FPS
    scene.frame_start, scene.frame_end = 1, FRAMES

    jet = aircraft(source)
    burner = flame(jet)
    airfield()

    sun = bpy.data.objects.new("Gunes", bpy.data.lights.new("Gunes", "SUN"))
    sun.data.energy = 3.2
    sun.data.color = (1.0, 0.86, 0.68)
    sun.rotation_euler = (math.radians(58), 0.0, math.radians(62))
    scene.collection.objects.link(sun)

    # (first frame, camera, offset-or-position, follows the jet)
    shots = [
        (1, camera("CAM_Kalkis", 45.0), Vector((10.0, 22.0, 1.4)), False),
        (73, camera("CAM_Yan", 40.0), Vector((24.0, -5.0, 2.6)), True),
        (145, camera("CAM_Takip", 32.0), Vector((7.0, 24.0, 5.5)), True),
        (217, camera("CAM_Kule", 55.0), Vector((34.0, -222.0, 7.0)), False),
    ]

    previous = {}
    for frame in range(1, FRAMES + 1):
        t = (frame - 1) / FPS
        position, (pitch, roll, yaw) = flight(t)
        jet.location = position
        jet.rotation_euler = (pitch, roll, yaw)
        jet.keyframe_insert("location", frame=frame)
        jet.keyframe_insert("rotation_euler", frame=frame)

        flicker = 1.0 + 0.12 * math.sin(frame * 2.3) + 0.08 * math.sin(frame * 5.1)
        burner.scale = (1.0, (0.55 + 0.45 * smooth(t, 0.2, 1.2)) * flicker, 1.0)
        burner.keyframe_insert("scale", frame=frame)

        target = position + Vector((0.0, -1.5, 2.0))
        for _first, cam, offset, follows in shots:
            at = position + offset if follows else offset
            previous[cam.name] = aim(frame, cam, at, target, previous.get(cam.name))

    for index, (first, cam, _offset, _follows) in enumerate(shots):
        marker = scene.timeline_markers.new(f"shot_{index + 1}", frame=first)
        marker.camera = cam
    scene.camera = shots[0][1]
    scene.frame_set(1)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default=str(HERE / "kanca_aircraft_live.blend"))
    parser.add_argument("--out", default=str(HERE / "kanca_f16_cinematic.blend"))
    args = parser.parse_args(argv[argv.index("--") + 1 :] if "--" in argv else [])
    source, out = Path(args.source).resolve(), Path(args.out).resolve()
    if not source.exists():
        print(f"KANCA_CINEMATIC uçak sahnesi yok: {source} (bkz. assets/aircraft/SOURCE.md)")
        return 2
    build(source)
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out))
    print(f"KANCA_CINEMATIC saved={out} frames={FRAMES} fps={FPS}")
    return 0


if __name__ == "__main__":
    code = main(sys.argv)
    if code:
        raise SystemExit(code)
