"""glTF bake path.

The live protocol is for iteration; the bake is the persistence path.  Both
use the same scene sampling functions, which is what makes the live/bake
convergence experiment (E2) meaningful.
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import bpy

from . import blender_api as api
from . import snapshot


def _filtered_gltf_kwargs(kwargs: dict[str, Any]) -> dict[str, Any]:
    try:
        properties = bpy.ops.export_scene.gltf.get_rna_type().properties
    except Exception:  # noqa: BLE001 - exporter availability differs by build
        return kwargs
    valid = set(properties.keys())
    return {key: value for key, value in kwargs.items() if key in valid}


def export_glb(scene: bpy.types.Scene, filepath: Path) -> None:
    kwargs: dict[str, Any] = {
        "filepath": str(filepath),
        "export_format": "GLB",
        "export_yup": True,
        "export_apply": True,
        "export_cameras": True,
        "export_lights": True,
        "export_extras": True,
        "export_animations": True,
        "export_animation_mode": "NLA_TRACKS",
        "export_frame_range": True,
        "export_frame_step": 1,
        "export_force_sampling": True,
        "export_nla_strips": True,
        "export_skins": True,
        "export_morph": True,
        "export_materials": "EXPORT",
        "use_selection": False,
        "use_visible": False,
        "use_renderable": True,
    }
    filtered = _filtered_gltf_kwargs(kwargs)
    try:
        bpy.ops.export_scene.gltf(**filtered)
    except TypeError:
        # Blender 5.x occasionally drops/renames glTF properties.  Retry with
        # only the properties we are sure about, so a bake still succeeds.
        minimal = {
            "filepath": str(filepath),
            "export_format": "GLB",
            "export_yup": True,
            "export_cameras": True,
            "export_lights": True,
        }
        bpy.ops.export_scene.gltf(**_filtered_gltf_kwargs(minimal))


def build_sidecar(scene: bpy.types.Scene, infos: dict[int, snapshot.NodeInfo]) -> dict[str, Any]:
    fps = api.scene_fps(scene)
    by_name = snapshot.id_lookup(infos)
    shots = []
    for shot in api.scene_shots(scene):
        camera = shot["camera"]
        camera_id = by_name.get(camera.name)
        if camera_id is None:
            continue
        shots.append(
            {
                "frame": int(shot["frame"]),
                "time_s": float(shot["time_s"]),
                "camera_id": int(camera_id),
                "camera_name": camera.name,
                "name": str(shot["name"]),
            }
        )

    nodes = []
    for node_id, info in infos.items():
        nodes.append(
            {
                "node_id": int(node_id),
                "parent_id": int(info.parent_id),
                "type": int(info.node_type),
                "name": info.name,
            }
        )

    return {
        "format": "kanca-cutscene",
        "version": "0.1.0",
        "scene": scene.name,
        "fps": fps,
        "frame_start": int(scene.frame_start),
        "frame_end": int(scene.frame_end),
        "shots": shots,
        "nodes": nodes,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


def bake_scene(
    scene: bpy.types.Scene,
    out_dir: str,
    log: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    log = log or print
    started = time.perf_counter()
    directory = Path(bpy.path.abspath(out_dir)).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    glb_path = directory / f"{scene.name}.glb"
    sidecar_path = directory / "cutscene.json"

    log(f"Kanca bake: exporting {glb_path}")
    export_glb(scene, glb_path)

    infos = snapshot.scan(scene)
    sidecar = build_sidecar(scene, infos)
    sidecar_path.write_text(
        json.dumps(sidecar, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    elapsed = time.perf_counter() - started
    result = {
        "ok": True,
        "glb": str(glb_path),
        "sidecar": str(sidecar_path),
        "glb_bytes": glb_path.stat().st_size if glb_path.exists() else 0,
        "nodes": len(infos),
        "shots": len(sidecar["shots"]),
        "seconds": elapsed,
    }
    log(
        f"Kanca bake: {result['nodes']} nodes, {result['shots']} shots, "
        f"{result['glb_bytes'] / 1024:.1f} KiB, {elapsed:.2f}s"
    )
    return result
