"""Add-on preferences."""

from __future__ import annotations

import bpy


class KancaPreferences(bpy.types.AddonPreferences):
    bl_idname = __package__

    host: bpy.props.StringProperty(
        name="Host",
        description="Interface to listen on (loopback only for the MVP)",
        default="127.0.0.1",
    )
    port: bpy.props.IntProperty(
        name="Port",
        description="TCP port for the Godot client",
        default=7777,
        min=1024,
        max=65535,
    )
    tick_hz: bpy.props.IntProperty(
        name="Tick rate",
        description="Blender-side coalescing/serialization rate",
        default=30,
        min=5,
        max=60,
    )
    mesh_hz: bpy.props.IntProperty(
        name="Mesh rate",
        description="Maximum full-mesh updates per second per object",
        default=10,
        min=1,
        max=30,
    )
    lod_ratio: bpy.props.FloatProperty(
        name="LOD ratio",
        description="Decimate ratio for mesh LOD1 (relative to the full mesh)",
        default=0.35,
        min=0.05,
        max=0.95,
    )
    lod2_ratio: bpy.props.FloatProperty(
        name="LOD2 ratio",
        description="Decimate ratio for mesh LOD2 (relative to the full mesh, at most the LOD1 ratio)",
        default=0.12,
        min=0.02,
        max=0.95,
    )

    def draw(self, context: bpy.types.Context) -> None:
        layout = self.layout
        column = layout.column()
        column.prop(self, "host")
        column.prop(self, "port")
        column.prop(self, "tick_hz")
        column.prop(self, "mesh_hz")
        column.prop(self, "lod_ratio")
        column.prop(self, "lod2_ratio")
        column.label(text="Loopback only; the MVP has no authentication.", icon="INFO")


def register() -> None:
    bpy.utils.register_class(KancaPreferences)


def unregister() -> None:
    bpy.utils.unregister_class(KancaPreferences)
