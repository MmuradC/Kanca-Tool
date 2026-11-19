"""Operators: start/stop live sync, bake, force shot list."""

from __future__ import annotations

import bpy

from . import bake
from . import dirty


class KANCA_OT_start_live(bpy.types.Operator):
    bl_idname = "kanca.start_live"
    bl_label = "Start Live Sync"
    bl_description = "Listen for a Kanca Godot client on the configured port"
    bl_options = {"REGISTER"}

    def execute(self, context: bpy.types.Context) -> set[str]:
        if dirty.get_runtime() is not None:
            self.report({"INFO"}, "Kanca is already running")
            return {"CANCELLED"}
        prefs = context.preferences.addons[__package__].preferences
        try:
            runtime = dirty.KancaRuntime(context.scene, prefs)
            runtime.start()
        except OSError as exc:
            self.report({"ERROR"}, f"Cannot start Kanca: {exc}")
            return {"CANCELLED"}
        self.report({"INFO"}, f"Kanca listening on {runtime.host}:{runtime.port}")
        return {"FINISHED"}


class KANCA_OT_stop_live(bpy.types.Operator):
    bl_idname = "kanca.stop_live"
    bl_label = "Stop Live Sync"
    bl_description = "Stop the Kanca server"
    bl_options = {"REGISTER"}

    def execute(self, context: bpy.types.Context) -> set[str]:
        dirty.stop_runtime()
        self.report({"INFO"}, "Kanca stopped")
        return {"FINISHED"}


class KANCA_OT_bake(bpy.types.Operator):
    bl_idname = "kanca.bake"
    bl_label = "Bake to glTF"
    bl_description = "Export the scene as GLB plus cutscene.json"
    bl_options = {"REGISTER"}

    directory: bpy.props.StringProperty(
        name="Output directory",
        subtype="DIR_PATH",
        default="//kanca_bake/",
    )

    def invoke(self, context: bpy.types.Context, event: bpy.types.Event) -> set[str]:
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def execute(self, context: bpy.types.Context) -> set[str]:
        try:
            result = bake.bake_scene(context.scene, self.directory)
        except Exception as exc:  # noqa: BLE001 - surface exporter errors in the UI
            self.report({"ERROR"}, f"Bake failed: {exc}")
            return {"CANCELLED"}
        self.report(
            {"INFO"},
            f"Baked {result['nodes']} nodes and {result['shots']} shots to {result['glb']}",
        )
        return {"FINISHED"}


class KANCA_OT_send_shots(bpy.types.Operator):
    bl_idname = "kanca.send_shots"
    bl_label = "Resend Shot List"
    bl_description = "Force a SHOTS message from timeline markers"
    bl_options = {"REGISTER"}

    def execute(self, context: bpy.types.Context) -> set[str]:
        runtime = dirty.get_runtime()
        if runtime is None:
            self.report({"WARNING"}, "Kanca is not running")
            return {"CANCELLED"}
        runtime.send_shots(force=True)
        return {"FINISHED"}


_CLASSES = (
    KANCA_OT_start_live,
    KANCA_OT_stop_live,
    KANCA_OT_bake,
    KANCA_OT_send_shots,
)


def register() -> None:
    for cls in _CLASSES:
        bpy.utils.register_class(cls)


def unregister() -> None:
    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)
