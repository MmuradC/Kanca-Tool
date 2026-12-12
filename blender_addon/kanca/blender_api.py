"""All ``bpy`` access lives here.

Keeping Blender API calls in one module makes the Blender 5.x migration
surface small and lets the rest of the add-on be reasoned about as plain
Python.  Coordinate conversion is also centralized: everything on the wire is
Godot's right-handed Y-up space.
"""

from __future__ import annotations

import hashlib
import struct
import time
import zlib
from array import array
from typing import Any, Iterable, Sequence

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

from . import protocol as p

SUPPORTED_TYPES = {"MESH", "CAMERA", "LIGHT", "EMPTY", "ARMATURE"}

_LIGHT_TYPES = {
    "POINT": p.LightType.POINT,
    "SUN": p.LightType.SUN,
    "SPOT": p.LightType.SPOT,
    "AREA": p.LightType.AREA,
}

_NODE_TYPES = {
    "MESH": p.NodeType.MESH,
    "CAMERA": p.NodeType.CAMERA,
    "LIGHT": p.NodeType.LIGHT,
    "ARMATURE": p.NodeType.ARMATURE,
    "EMPTY": p.NodeType.EMPTY,
}


# ---------------------------------------------------------------------------
# Coordinate conversion: Blender Z-up -> Godot Y-up
# ---------------------------------------------------------------------------


def to_godot_pos(v: Vector | Sequence[float]) -> tuple[float, float, float]:
    """C = 90 deg about X: (x, y, z) -> (x, z, -y)."""
    return (float(v[0]), float(v[2]), -float(v[1]))


def to_godot_quat(q: Quaternion) -> tuple[float, float, float, float]:
    """Quaternion under the same basis change, in Godot's ``(x, y, z, w)`` order.

    mathutils stores ``(w, x, y, z)``; the axis maps as ``(x, z, -y)`` while the
    angle is unchanged, so the wire value is ``(x, z, -y, w)``.
    """
    return (float(q.x), float(q.z), -float(q.y), float(q.w))


def to_godot_scale(s: Vector | Sequence[float]) -> tuple[float, float, float]:
    """Scale axes are permuted like positions: (sx, sy, sz) -> (sx, sz, sy)."""
    return (float(s[0]), float(s[2]), float(s[1]))


def local_trs(obj: bpy.types.Object) -> tuple[
    tuple[float, float, float],
    tuple[float, float, float, float],
    tuple[float, float, float],
]:
    location, rotation, scale = obj.matrix_local.decompose()
    return to_godot_pos(location), to_godot_quat(rotation), to_godot_scale(scale)


# ---------------------------------------------------------------------------
# Stable IDs
# ---------------------------------------------------------------------------


def object_id(obj: bpy.types.Object, used: set[int] | None = None) -> int:
    """Stable u32 id stored on the object as ``kanca_id``.

    Blender does not expose a persistent per-object UUID, so the id is derived
    from the object name once and stored as a custom property.  Renaming an
    object therefore does not change its identity.  ``used`` resolves the rare
    CRC32 collision deterministically.
    """
    value = obj.get("kanca_id")
    value = int(value) & 0xFFFFFFFF if value is not None else 0
    if used is not None and value in used:
        value = 0
    if value == 0:
        salt = 0
        while True:
            candidate = zlib.crc32(f"{obj.name}:{salt}".encode("utf-8")) & 0xFFFFFFFF
            if candidate != 0 and (used is None or candidate not in used):
                value = candidate
                break
            salt += 1
        # Blender ID properties are signed 32-bit C ints; store the unsigned
        # value in two's complement and mask it back on read.
        obj["kanca_id"] = value - 0x100000000 if value >= 0x80000000 else value
    if used is not None:
        used.add(value)
    return value


def node_type(obj: bpy.types.Object) -> int:
    return int(_NODE_TYPES.get(obj.type, p.NodeType.EMPTY))


def light_type(obj: bpy.types.Object) -> int:
    return int(_LIGHT_TYPES.get(getattr(obj.data, "type", "POINT"), p.LightType.POINT))


# ---------------------------------------------------------------------------
# Scene sampling
# ---------------------------------------------------------------------------


def scene_fps(scene: bpy.types.Scene) -> float:
    base = float(scene.render.fps_base) or 1.0
    return float(scene.render.fps) / base


def frame_time(scene: bpy.types.Scene, frame: int | None = None) -> float:
    f = scene.frame_current if frame is None else frame
    return float(f) / max(scene_fps(scene), 1e-6)


class HeadlessClock:
    """Synthesized playback clock for a ``blender -b`` server.

    Background Blender has no screen, so ``is_animation_playing`` is always
    False and the timeline never moves: ``TIME_SYNC`` would report one frozen
    instant, the Godot director would never advance and the preview would stay
    on the first shot forever.

    The clock maps wall time onto scene seconds instead of stepping
    ``scene.frame_current``.  Stepping would re-evaluate the whole depsgraph
    (and re-dirty every mesh) on every tick for no visual gain, because an
    animated node's pose already comes from its sampled ``CLIP``, which plays
    locally in Godot.  It also leaves the artist's current frame untouched.

    Limitation, deliberately out of MVP scope: geometry whose *evaluated* shape
    depends on the frame without a keyframe (Build/Wave-style modifiers) does
    not advance in a headless preview.  Interactive Blender sessions do not use
    this clock at all: there the real timeline stays the time authority.
    """

    def __init__(
        self,
        fps: float,
        frame_start: int,
        frame_end: int,
        loop: bool = True,
        speed: float = 1.0,
    ) -> None:
        self.fps = max(float(fps), 1e-6)
        self.frame_start = int(frame_start)
        self.frame_end = int(frame_end)
        self.loop = bool(loop)
        self.speed = float(speed)
        self.start_time = self.frame_start / self.fps
        self.end_time = self.frame_end / self.fps
        self.length = max(self.end_time - self.start_time, 0.0)
        self.anchor = time.monotonic()

    def time(self) -> float:
        elapsed = max((time.monotonic() - self.anchor) * self.speed, 0.0)
        if self.length <= 0.0:
            return self.start_time
        if self.loop:
            elapsed %= self.length
        else:
            elapsed = min(elapsed, self.length)
        return self.start_time + elapsed

    def frame(self) -> int:
        return int(round(self.time() * self.fps))

    def describe(self) -> str:
        kind = "loop" if self.loop else "once"
        return (
            f"fps={self.fps:g} frames={self.frame_start}-{self.frame_end} "
            f"span={self.length:.2f}s {kind}"
        )


_headless_clock: HeadlessClock | None = None


def start_headless_clock(
    scene: bpy.types.Scene, *, loop: bool = True, speed: float = 1.0
) -> HeadlessClock:
    """Take over ``TIME_SYNC`` from a timeline that cannot move by itself."""
    global _headless_clock
    _headless_clock = HeadlessClock(
        scene_fps(scene), scene.frame_start, scene.frame_end, loop=loop, speed=speed
    )
    return _headless_clock


def stop_headless_clock() -> None:
    """Hand time back to the scene timeline."""
    global _headless_clock
    _headless_clock = None


def headless_clock() -> HeadlessClock | None:
    return _headless_clock


def is_playing() -> bool:
    if _headless_clock is not None:
        return True
    screen = getattr(bpy.context, "screen", None)
    return bool(screen and getattr(screen, "is_animation_playing", False))


def time_sync(scene: bpy.types.Scene) -> dict[str, Any]:
    clock = _headless_clock
    if clock is not None:
        return {
            "time_s": clock.time(),
            "frame": clock.frame(),
            "speed": clock.speed,
            "playing": True,
        }
    return {
        "time_s": frame_time(scene),
        "frame": int(scene.frame_current),
        "speed": 1.0,
        "playing": is_playing(),
    }


def playstate(scene: bpy.types.Scene) -> dict[str, Any]:
    clock = _headless_clock
    if clock is not None:
        return {
            "playing": True,
            "frame_start": clock.frame_start,
            "frame_end": clock.frame_end,
        }
    return {
        "playing": is_playing(),
        "frame_start": int(scene.frame_start),
        "frame_end": int(scene.frame_end),
    }


def scene_shots(scene: bpy.types.Scene) -> list[dict[str, Any]]:
    """Camera cuts from timeline markers with a bound camera.

    Falls back to the active scene camera when no marker carries one, so a
    simple scene still produces a one-shot cutscene.
    """
    fps = scene_fps(scene)
    shots: list[dict[str, Any]] = []
    for marker in sorted(scene.timeline_markers, key=lambda m: m.frame):
        camera = getattr(marker, "camera", None)
        if camera is None or camera.type != "CAMERA":
            continue
        shots.append(
            {
                "frame": int(marker.frame),
                "time_s": float(marker.frame) / fps,
                "camera": camera,
                "name": marker.name,
            }
        )
    if not shots and scene.camera is not None:
        shots.append(
            {
                "frame": int(scene.frame_start),
                "time_s": float(scene.frame_start) / fps,
                "camera": scene.camera,
                "name": "default",
            }
        )
    return shots


def camera_data(obj: bpy.types.Object, scene: bpy.types.Scene) -> dict[str, Any]:
    data = obj.data
    return {
        "lens": float(data.lens),
        "sensor_width": float(data.sensor_width),
        "shift_x": float(data.shift_x),
        "shift_y": float(data.shift_y),
        "clip_start": float(data.clip_start),
        "clip_end": float(data.clip_end),
        "active": obj == scene.camera,
    }


def _principled_inputs(material: bpy.types.Material) -> dict[str, Any]:
    """Input sockets of the material's Principled BSDF, by name."""
    if not material.use_nodes or material.node_tree is None:
        return {}
    for node in material.node_tree.nodes:
        if node.type == "BSDF_PRINCIPLED":
            return {socket.name: socket for socket in node.inputs}
    return {}


def _socket_value(sockets: dict[str, Any], *names: str, default: Any) -> Any:
    for name in names:
        socket = sockets.get(name)
        if socket is not None:
            try:
                return socket.default_value
            except AttributeError:
                continue
    return default


def material_data(obj: bpy.types.Object) -> dict[str, Any] | None:
    """Surface look of the object's first material slot.

    Only the Principled BSDF is bridged.  The wire carries one material per
    node, so multi-slot meshes keep their first slot and the rest falls back to
    the neutral material; per-slot splitting is future work.
    """
    material = obj.active_material
    if material is None:
        return None
    sockets = _principled_inputs(material)
    base = _socket_value(sockets, "Base Color", default=None)
    if base is None:
        viewport = material.diffuse_color
        base_color = (float(viewport[0]), float(viewport[1]), float(viewport[2]), float(viewport[3]))
    else:
        base_color = (float(base[0]), float(base[1]), float(base[2]), float(base[3]))
    emission = _socket_value(sockets, "Emission Color", "Emission", default=None)
    if emission is None:
        emission_color = (0.0, 0.0, 0.0)
    else:
        emission_color = (float(emission[0]), float(emission[1]), float(emission[2]))
    return {
        "base_color": base_color,
        "metallic": float(_socket_value(sockets, "Metallic", default=0.0)),
        "roughness": float(_socket_value(sockets, "Roughness", default=0.5)),
        "emission_color": emission_color,
        "emission_strength": float(
            _socket_value(sockets, "Emission Strength", default=0.0)
        ),
    }


def light_data(obj: bpy.types.Object) -> dict[str, Any]:
    data = obj.data
    return {
        "light_type": light_type(obj),
        "energy": float(data.energy),
        "color": (float(data.color[0]), float(data.color[1]), float(data.color[2])),
        "spot_size": float(getattr(data, "spot_size", 0.785398)),
        "spot_blend": float(getattr(data, "spot_blend", 0.0)),
        "shadow_soft_size": float(getattr(data, "shadow_soft_size", 0.0)),
    }


def godot_indices(mesh: bpy.types.Mesh) -> list[int]:
    """Triangulated indices with Godot's clockwise front-face winding.

    Blender emits counter-clockwise front faces.  The basis change is a proper
    rotation, so orientation is preserved and the winding must be reversed.
    The indices refer to ``mesh.vertices``; the live path uses
    :func:`mesh_payload`, which un-welds corners so normals survive the trip.
    """
    mesh.calc_loop_triangles()
    indices: list[int] = []
    for tri in mesh.loop_triangles:
        indices.extend((int(tri.vertices[0]), int(tri.vertices[2]), int(tri.vertices[1])))
    return indices


def _corner_normals(mesh: bpy.types.Mesh) -> np.ndarray:
    """Blender's own per-corner (split) normals, ``(loops, 3)`` in loop order."""
    out = np.empty(len(mesh.loops) * 3, dtype=np.float32)
    corner = getattr(mesh, "corner_normals", None)
    if corner is not None and len(corner) == len(mesh.loops):
        corner.foreach_get("vector", out)
    else:
        # Blender < 4.1: loop normals must be calculated explicitly.
        mesh.calc_normals_split()
        mesh.loops.foreach_get("normal", out)
    return out.reshape(-1, 3)


def _godot_axes(rows: np.ndarray) -> np.ndarray:
    """:func:`to_godot_pos` for a whole ``(n, 3)`` array."""
    out = rows[:, [0, 2, 1]]
    out[:, 2] *= -1.0
    return out


def mesh_payload(
    mesh: bpy.types.Mesh,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Triangles in Godot coordinates with Blender's shading intact.

    ``mesh.vertices[i].normal`` is the *averaged* vertex normal, so a flat-shaded
    cube arrives in Godot with diagonally smoothed corners and renders as a
    gradient with visible triangle seams.  Splitting the corners by Blender's
    corner normals reproduces exactly what the viewport shows: flat faces stay
    flat, smooth faces stay smooth.  Corners that agree on position and normal
    are still shared, so smooth meshes cost no extra vertices.

    Returns ``(n, 3)`` float32 positions and normals plus uint32 indices.  A
    heavy mesh is rebuilt on every vertex edit, so this stays in NumPy.
    """
    mesh.calc_loop_triangles()
    loops = np.empty(len(mesh.loop_triangles) * 3, dtype=np.int32)
    mesh.loop_triangles.foreach_get("loops", loops)
    # Reversed loop order: Godot culls back faces clockwise.
    loops = loops.reshape(-1, 3)[:, [0, 2, 1]].ravel()
    if not loops.size:
        empty = np.empty((0, 3), dtype=np.float32)
        return empty, empty, np.empty(0, dtype=np.uint32)

    loop_vertex = np.empty(len(mesh.loops), dtype=np.int32)
    mesh.loops.foreach_get("vertex_index", loop_vertex)
    positions = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", positions)
    vertex = loop_vertex[loops].astype(np.int64)
    normal = _corner_normals(mesh)[loops]

    # One shared vertex per (vertex index, quantized normal), numbered in the
    # order the triangles first use it.  Each normal component fits 18 bits.
    quantized = np.rint(normal.astype(np.float64) * 100000).astype(np.int64) + (1 << 17)
    high = (vertex << 18) | quantized[:, 0]
    low = (quantized[:, 1] << 18) | quantized[:, 2]
    order = np.lexsort((low, high))  # stable: ties keep triangle order
    high, low = high[order], low[order]
    starts = np.ones(order.size, dtype=bool)
    starts[1:] = (high[1:] != high[:-1]) | (low[1:] != low[:-1])
    first = order[starts]  # first corner using each group
    rank = np.empty(first.size, dtype=np.uint32)
    rank[np.argsort(first)] = np.arange(first.size, dtype=np.uint32)
    indices = np.empty(order.size, dtype=np.uint32)
    indices[order] = rank[np.cumsum(starts) - 1]

    used = np.sort(first)
    return (
        _godot_axes(positions.reshape(-1, 3)[vertex[used]]),
        _godot_axes(normal[used]),
        indices,
    )


def mesh_data(
    obj: bpy.types.Object, depsgraph: bpy.types.Depsgraph
) -> tuple[
    list[tuple[float, float, float]],
    list[tuple[float, float, float]],
    list[int],
]:
    """Evaluated, triangulated mesh in Godot local coordinates."""
    evaluated = obj.evaluated_get(depsgraph)
    mesh = evaluated.to_mesh()
    if mesh is None:
        return [], [], []
    try:
        return mesh_payload(mesh)
    finally:
        evaluated.to_mesh_clear()


def mesh_hash(
    vertices: Sequence[Sequence[float]], indices: Sequence[int]
) -> int:
    """32-bit content hash used for change detection and ``topology_hash``."""
    digest = hashlib.blake2b(digest_size=4)
    digest.update(struct.pack("<II", len(vertices), len(indices)))
    digest.update(np.asarray(vertices, dtype=np.float32).tobytes())
    digest.update(np.asarray(indices, dtype=np.uint32).tobytes())
    return int.from_bytes(digest.digest(), "little")


def evaluated_mesh_datablock(
    obj: bpy.types.Object, depsgraph: bpy.types.Depsgraph
) -> bpy.types.Mesh | None:
    evaluated = obj.evaluated_get(depsgraph)
    mesh = bpy.data.meshes.new_from_object(evaluated, depsgraph=depsgraph)
    return mesh
