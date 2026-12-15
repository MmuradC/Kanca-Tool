"""Mesh LOD variant generation (levels 1 and 2).

Uses Blender's Decimate modifier on a temporary copy of the evaluated mesh.
The temporary object is moved out of view and removed immediately; the sync
engine sets ``building_lod`` so its own depsgraph handler ignores the churn.

LOD0 is the full mesh.  LOD1 and LOD2 are each decimated from LOD0 with their
own ratio (``DEFAULT_RATIOS``; the add-on preferences override them).
"""

from __future__ import annotations

from typing import Any

import bpy

from . import blender_api as api

# Below this many triangles a decimated variant saves almost nothing but can
# destroy the silhouette: a 12-triangle cube at ratio 0.35 collapses into a
# 4-triangle spike.  Such meshes simply never get a reduced level.
MIN_TRIANGLES = 256

#: Highest reduced level the server builds (the client asks for 1..MAX_LEVEL).
MAX_LEVEL = 2
#: Decimate ratio per reduced level, relative to the full mesh.
DEFAULT_RATIOS = {1: 0.35, 2: 0.12}


def build_decimated(
    scene: bpy.types.Scene,
    obj: bpy.types.Object,
    depsgraph: bpy.types.Depsgraph,
    ratio: float = 0.35,
) -> tuple[list[tuple[float, float, float]], list[tuple[float, float, float]], list[int], int] | None:
    base_mesh = api.evaluated_mesh_datablock(obj, depsgraph)
    if base_mesh is None:
        return None
    temp_obj: bpy.types.Object | None = None
    try:
        triangles = sum(max(len(poly.vertices) - 2, 0) for poly in base_mesh.polygons)
        if triangles < MIN_TRIANGLES:
            return None

        temp_obj = bpy.data.objects.new("__kanca_lod_tmp", base_mesh)
        temp_obj.location = (1.0e6, 1.0e6, 1.0e6)
        temp_obj.hide_render = True
        scene.collection.objects.link(temp_obj)

        modifier = temp_obj.modifiers.new("KancaLOD", "DECIMATE")
        modifier.decimate_type = "COLLAPSE"
        modifier.ratio = max(0.01, min(1.0, float(ratio)))
        modifier.use_collapse_triangulate = True

        bpy.context.view_layer.update()
        lod_depsgraph = bpy.context.evaluated_depsgraph_get()
        evaluated = temp_obj.evaluated_get(lod_depsgraph)
        mesh = evaluated.to_mesh()
        if mesh is None:
            return None
        try:
            vertices, normals, indices = api.mesh_payload(mesh)
            if not len(vertices) or not len(indices):
                return None
            return vertices, normals, indices, api.mesh_hash(vertices, indices)
        finally:
            evaluated.to_mesh_clear()
    finally:
        if temp_obj is not None:
            bpy.data.objects.remove(temp_obj, do_unlink=True)
        bpy.data.meshes.remove(base_mesh)


def triangle_count(indices: list[int] | tuple[int, ...]) -> int:
    return len(indices) // 3


def stats(
    original_indices: list[int],
    lod_indices: list[int],
) -> dict[str, Any]:
    original = triangle_count(original_indices)
    reduced = triangle_count(lod_indices)
    ratio = (reduced / original) if original else 0.0
    return {
        "original_triangles": original,
        "lod_triangles": reduced,
        "ratio": ratio,
        "reduction": 1.0 - ratio,
    }
