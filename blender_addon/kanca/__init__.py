"""Kanca — live Blender -> Godot cutscene synchronization.

Add ``blender_addon`` to Blender's script path (or install this folder as an
add-on), then open View3D > Sidebar > Kanca > Start Live Sync.
"""

from __future__ import annotations

import bpy

from . import dirty
from . import operators
from . import preferences
from . import ui

bl_info = {
    "name": "Kanca Live Sync",
    "author": "Muhammed Murad Chamaa",
    "version": (0, 1, 0),
    "blender": (4, 2, 0),
    "location": "View3D > Sidebar > Kanca",
    "description": "Incremental live cutscene sync from Blender to Godot",
    "category": "Import-Export",
}


def _on_load_post(*args) -> None:
    dirty.stop_runtime()


def register() -> None:
    preferences.register()
    operators.register()
    ui.register()
    if _on_load_post not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load_post)


def unregister() -> None:
    dirty.stop_runtime()
    try:
        bpy.app.handlers.load_post.remove(_on_load_post)
    except ValueError:
        pass
    ui.unregister()
    operators.unregister()
    preferences.unregister()
