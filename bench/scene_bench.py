"""Benchmark scene: ``N`` objects, one of them a probe the harness mutates.

The demo scene is 18 nodes and three of them carry animation clips, which is
wrong for measurement: a clipped node never sends ``TRANSFORM`` (its pose comes
from the clip), so the latency probe would measure nothing.  This scene is flat,
un-animated and big enough for a bandwidth comparison, and every object has the
same icosphere so a full snapshot has a meaningful size.

    blender -b --factory-startup -P bench/harness/blender_server.py -- --scene bench
"""

from __future__ import annotations

import math

import bpy

#: Icosphere subdivision used by :func:`build`.  ``detail=3`` gives 1280
#: triangles per object, which is above the server's decimation floor and is
#: what the LOD experiment needs.
#: Name of the object the harness moves; it must not carry an animation.
PROBE_NAME = "Probe"
DEFAULT_NODES = 100
GRID = 10


def _clear() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _material(name: str, color: tuple[float, float, float]) -> bpy.types.Material:
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    principled = next(
        node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED"
    )
    principled.inputs["Base Color"].default_value = (*color, 1.0)
    material.diffuse_color = (*color, 1.0)
    return material


def build(count: int = DEFAULT_NODES, detail: int = 1) -> bpy.types.Scene:
    """Create the benchmark scene and return it."""
    _clear()
    scene = bpy.context.scene
    scene.name = "KancaBench"
    scene.render.fps = 24
    scene.frame_start = 1
    scene.frame_end = 96

    shell = _material("BenchShell", (0.55, 0.57, 0.62))

    for index in range(count):
        row, column = divmod(index, GRID)
        bpy.ops.mesh.primitive_ico_sphere_add(
            subdivisions=detail,
            radius=0.35,
            location=(float(column) * 1.2 - 5.4, float(row) * 1.2 - 5.4, 0.6),
        )
        obj = bpy.context.active_object
        obj.name = PROBE_NAME if index == 0 else f"Bench_{index:03d}"
        obj.data.materials.append(shell)

    # The probe sits above the grid so a mutation is unambiguous.
    probe = bpy.data.objects[PROBE_NAME]
    probe.location = (0.0, -7.0, 1.0)

    bpy.ops.object.camera_add(location=(9.0, -11.0, 7.0))
    camera = bpy.context.active_object
    camera.name = "CAM_Bench"
    camera.rotation_euler = (math.radians(68.0), 0.0, math.radians(38.0))
    camera.data.lens = 35.0
    scene.camera = camera

    bpy.ops.object.light_add(type="SUN", location=(4.0, -6.0, 9.0))
    sun = bpy.context.active_object
    sun.name = "Sun"
    sun.data.energy = 3.0

    # A single cut so the shot list is not empty.
    marker = scene.timeline_markers.new("shot_1", frame=scene.frame_start)
    marker.camera = camera

    return scene
