"""3D View sidebar panel."""

from __future__ import annotations

import bpy

from . import dirty


class KANCA_PT_live(bpy.types.Panel):
    bl_label = "Live Sync"
    bl_idname = "KANCA_PT_live"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Kanca"

    def draw(self, context: bpy.types.Context) -> None:
        layout = self.layout
        runtime = dirty.get_runtime()
        if runtime is None or not runtime.running:
            layout.operator("kanca.start_live", icon="PLAY")
        else:
            status = runtime.status()
            box = layout.box()
            box.label(text=f"{status['host']}:{status['port']}", icon="LINKED")
            box.label(text=f"Clients: {status['clients']}   Nodes: {status['nodes']}")
            box.label(
                text=(
                    f"Shots: {status['shots']}   Clips: {status['clips']}   "
                    f"Sent: {status['bytes'] / 1024.0:.1f} KiB"
                )
            )
            layout.operator("kanca.stop_live", icon="PAUSE")

        layout.separator()
        layout.operator("kanca.bake", icon="EXPORT")
        layout.operator("kanca.send_shots", icon="CAMERA_DATA")

        if runtime is not None and runtime.log_lines:
            box = layout.box()
            box.label(text="Log")
            for line in runtime.log_lines[-4:]:
                box.label(text=line[-72:])


def register() -> None:
    bpy.utils.register_class(KANCA_PT_live)


def unregister() -> None:
    bpy.utils.unregister_class(KANCA_PT_live)
