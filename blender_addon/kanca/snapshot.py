"""Scene registry scan.

This module only builds *metadata* (identity, hierarchy, type, transform).
Geometry is sampled separately and rate-limited by the sync engine.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import bpy

from . import blender_api as api


@dataclass
class NodeInfo:
    node_id: int
    parent_id: int
    node_type: int
    name: str
    obj: bpy.types.Object
    trs: tuple


def depth(obj: bpy.types.Object) -> int:
    """Parent chain length.  ``Object.parent_recursive`` was removed in 5.2."""
    depth = 0
    parent = obj.parent
    while parent is not None:
        depth += 1
        parent = parent.parent
    return depth


def scan(scene: bpy.types.Scene) -> dict[int, NodeInfo]:
    """Return ``{node_id: NodeInfo}`` in parent-before-child order.

    Hidden-in-render objects are skipped: they cannot appear in a baked
    cutscene, so syncing them would make live and bake diverge.
    """
    objects = [
        obj
        for obj in scene.objects
        if obj.type in api.SUPPORTED_TYPES and not obj.hide_render
    ]
    objects.sort(key=lambda obj: (depth(obj), obj.name))

    infos: dict[int, NodeInfo] = {}
    name_to_id: dict[str, int] = {}
    used_ids: set[int] = set()

    for obj in objects:
        node_id = api.object_id(obj, used_ids)
        parent_id = 0
        if obj.parent is not None:
            parent_id = name_to_id.get(obj.parent.name, 0)
        infos[node_id] = NodeInfo(
            node_id=node_id,
            parent_id=parent_id,
            node_type=api.node_type(obj),
            name=obj.name,
            obj=obj,
            trs=api.local_trs(obj),
        )
        name_to_id[obj.name] = node_id

    return infos


def id_lookup(infos: dict[int, NodeInfo]) -> dict[str, int]:
    return {info.obj.name: node_id for node_id, info in infos.items()}
