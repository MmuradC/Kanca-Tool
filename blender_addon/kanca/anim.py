"""Animation clip extraction.

Blender-side playback is authoritative, but sending animation as per-tick
transform deltas couples visual smoothness to network latency.  Instead each
animated object is sampled at the scene FPS **once** and sent as a ``CLIP``;
Godot then plays it locally and only corrects drift against ``TIME_SYNC``.

Sampling reads f-curves directly (``FCurve.evaluate``) instead of stepping the
scene, so it never disturbs the timeline or the depsgraph.  Blender 5.x moved
curves to layered/slotted actions, so both APIs are supported.
"""

from __future__ import annotations

import hashlib
import math
import struct
from dataclasses import dataclass
from typing import Any, Iterable

import bpy
from mathutils import Euler, Quaternion

from . import blender_api as api

MAX_NAME = 200


def _curve_map(action: bpy.types.Action, slot: Any) -> dict[tuple[str, int], Any]:
    """``(data_path, array_index) -> FCurve`` for legacy and slotted actions."""
    curves: dict[tuple[str, int], Any] = {}
    legacy = getattr(action, "fcurves", None)
    if legacy is not None:
        for fcurve in legacy:
            curves[(fcurve.data_path, int(fcurve.array_index))] = fcurve
        return curves

    bags = []
    for layer in getattr(action, "layers", ()):
        for strip in getattr(layer, "strips", ()):
            channelbag = getattr(strip, "channelbag", None)
            if channelbag is None:
                continue
            if slot is not None:
                bag = channelbag(slot)
                if bag is not None:
                    bags.append(bag)
            else:
                for candidate in getattr(action, "slots", ()):
                    bag = channelbag(candidate)
                    if bag is not None:
                        bags.append(bag)
    for bag in bags:
        for fcurve in bag.fcurves:
            curves[(fcurve.data_path, int(fcurve.array_index))] = fcurve
    return curves


def _sampler(curves: dict[tuple[str, int], Any], path: str, index: int, fallback: float):
    fcurve = curves.get((path, index))
    if fcurve is None:
        return lambda _frame: fallback
    return fcurve.evaluate


@dataclass
class Source:
    name: str
    action: bpy.types.Action
    slot: Any
    frame_start: int
    frame_end: int
    action_frame_start: float
    action_scale: float


def _clamp_range(scene: bpy.types.Scene, start: float, end: float) -> tuple[int, int]:
    first = max(int(scene.frame_start), int(math.ceil(start)))
    last = min(int(scene.frame_end), int(math.floor(end)))
    return first, last


def sources(obj: bpy.types.Object, scene: bpy.types.Scene) -> list[Source]:
    """Active action first; otherwise the first usable NLA strip.

    A node carries one clip at a time (the protocol has no "switch clip"
    message), so NLA support is limited to the strip active at the current
    frame, falling back to the first strip on the first unmuted track.
    """
    data = obj.animation_data
    if data is None:
        return []

    if data.action is not None:
        action = data.action
        action_start, action_end = action.frame_range
        start, end = _clamp_range(scene, action_start, action_end)
        if end >= start:
            return [Source(action.name, action, data.action_slot, start, end, float(action_start), 1.0)]
        return []

    strips = []
    for track in data.nla_tracks:
        if track.mute:
            continue
        for strip in track.strips:
            if strip.action is None or strip.mute:
                continue
            strips.append(strip)
    if not strips:
        return []

    current = int(scene.frame_current)
    chosen = next(
        (s for s in strips if s.frame_start <= current <= s.frame_end),
        strips[0],
    )
    start, end = _clamp_range(scene, chosen.frame_start, chosen.frame_end)
    if end < start:
        return []
    scale = float(getattr(chosen, "scale", 1.0)) or 1.0
    return [
        Source(
            name=f"{chosen.action.name}_{chosen.name}",
            action=chosen.action,
            slot=getattr(chosen, "action_slot", None),
            frame_start=start,
            frame_end=end,
            action_frame_start=float(chosen.action_frame_start),
            action_scale=scale,
        )
    ]


def _rotation(frame: float, curves, mode: str, obj: bpy.types.Object) -> Quaternion:
    if mode == "QUATERNION":
        w = _sampler(curves, "rotation_quaternion", 0, obj.rotation_quaternion.w)(frame)
        x = _sampler(curves, "rotation_quaternion", 1, obj.rotation_quaternion.x)(frame)
        y = _sampler(curves, "rotation_quaternion", 2, obj.rotation_quaternion.y)(frame)
        z = _sampler(curves, "rotation_quaternion", 3, obj.rotation_quaternion.z)(frame)
        return Quaternion((w, x, y, z))
    euler = Euler(
        (
            _sampler(curves, "rotation_euler", 0, obj.rotation_euler.x)(frame),
            _sampler(curves, "rotation_euler", 1, obj.rotation_euler.y)(frame),
            _sampler(curves, "rotation_euler", 2, obj.rotation_euler.z)(frame),
        ),
        mode if mode in {"XYZ", "XZY", "YXZ", "YZX", "ZXY", "ZYX"} else "XYZ",
    )
    return euler.to_quaternion()


def _clip_hash(name: str, fps: float, frame_start: int, frame_end: int, samples: Iterable) -> int:
    digest = hashlib.blake2b(digest_size=4)
    digest.update(name.encode("utf-8"))
    digest.update(struct.pack("<fii", float(fps), int(frame_start), int(frame_end)))
    flat = [float(c) for sample in samples for c in sample]
    digest.update(struct.pack(f"<{len(flat)}f", *flat))
    return int.from_bytes(digest.digest(), "little")


def sample(obj: bpy.types.Object, scene: bpy.types.Scene, source: Source) -> dict[str, Any] | None:
    curves = _curve_map(source.action, source.slot)
    if not curves:
        return None

    fps = api.scene_fps(scene)
    mode = obj.rotation_mode
    location = obj.location
    scale = obj.scale

    loc_x = _sampler(curves, "location", 0, location[0])
    loc_y = _sampler(curves, "location", 1, location[1])
    loc_z = _sampler(curves, "location", 2, location[2])
    scale_x = _sampler(curves, "scale", 0, scale[0])
    scale_y = _sampler(curves, "scale", 1, scale[1])
    scale_z = _sampler(curves, "scale", 2, scale[2])

    samples: list[list[float]] = []
    for frame in range(source.frame_start, source.frame_end + 1):
        action_frame = source.action_frame_start + (frame - source.frame_start) * source.action_scale
        position = api.to_godot_pos((loc_x(action_frame), loc_y(action_frame), loc_z(action_frame)))
        rotation = api.to_godot_quat(_rotation(action_frame, curves, mode, obj))
        size = api.to_godot_scale((scale_x(action_frame), scale_y(action_frame), scale_z(action_frame)))
        samples.append([*position, *rotation, *size])

    if not samples:
        return None
    name = source.name[:MAX_NAME]
    return {
        "name": name,
        "fps": fps,
        "frame_start": source.frame_start,
        "frame_end": source.frame_end,
        "samples": samples,
        "action_hash": _clip_hash(name, fps, source.frame_start, source.frame_end, samples),
    }


def extract(obj: bpy.types.Object, scene: bpy.types.Scene) -> dict[str, Any] | None:
    """Primary clip for ``obj``, or ``None`` when it is not animated."""
    for source in sources(obj, scene):
        clip = sample(obj, scene, source)
        if clip is not None:
            return clip
    return None


def _base_channels(obj: bpy.types.Object, curves: dict[tuple[str, int], Any]) -> list[float]:
    """Static channel values, i.e. those without an f-curve.

    A clip stores sampled TRS for *every* channel, so an unkeyed channel is
    baked at its current value.  Those values must therefore take part in the
    fingerprint; keyed channels are covered by their keyframes.
    """
    values: list[float] = []
    for path, vector in (("location", obj.location), ("scale", obj.scale)):
        for index in range(3):
            if (path, index) not in curves:
                values.append(float(vector[index]))
    if obj.rotation_mode == "QUATERNION":
        path, rotation, count = "rotation_quaternion", obj.rotation_quaternion, 4
    else:
        path, rotation, count = "rotation_euler", obj.rotation_euler, 3
    for index in range(count):
        if (path, index) not in curves:
            values.append(float(rotation[index]))
    return values


def fingerprint(obj: bpy.types.Object, scene: bpy.types.Scene) -> int | None:
    """Cheap change detector: identity, keyframe values and static channels.

    O(keyframes), not O(frames x channels), so it is safe to run on a timer.
    """
    candidates = sources(obj, scene)
    if not candidates:
        return None
    digest = hashlib.blake2b(digest_size=4)
    for source in candidates:
        digest.update(source.name.encode("utf-8"))
        digest.update(struct.pack("<fii", source.action_scale, source.frame_start, source.frame_end))
        curves = _curve_map(source.action, source.slot)
        for (path, index), fcurve in sorted(curves.items()):
            digest.update(f"{path}:{index}".encode("utf-8"))
            for key in fcurve.keyframe_points:
                digest.update(struct.pack("<ff", float(key.co[0]), float(key.co[1])))
        base = _base_channels(obj, curves)
        if base:
            digest.update(struct.pack(f"<{len(base)}f", *base))
    return int.from_bytes(digest.digest(), "little")
