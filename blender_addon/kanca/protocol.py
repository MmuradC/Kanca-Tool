"""Kanca wire protocol — Python codec (Blender side).

This module is deliberately dependency-free (stdlib only) so it can run inside
Blender's bundled Python.  The GDScript implementation in
``godot_addon/addons/kanca/runtime/protocol.gd`` mirrors every function here.
Golden vectors in ``protocol/golden/vectors.json`` keep the two in sync.

Wire frame::

    u32 length | u16 opcode | u32 seq | payload

``length`` counts opcode + seq + payload (6 + len(payload)).
All integers/floats are little-endian.
"""

from __future__ import annotations

import inspect
import struct
from dataclasses import dataclass
from enum import IntEnum
from typing import Any, Callable, Iterable, Sequence

MAGIC = b"KNC1"
VERSION = (0, 1, 0)
MAX_PAYLOAD = 16 * 1024 * 1024
_HEADER = struct.Struct("<IHI")
_U16 = struct.Struct("<H")
_U32 = struct.Struct("<I")
_U64 = struct.Struct("<Q")
_F32 = struct.Struct("<f")
_F64 = struct.Struct("<d")


class ProtocolError(ValueError):
    """Raised when a frame or payload cannot be decoded."""


class Op(IntEnum):
    HELLO = 1
    HELLO_ACK = 2
    WELCOME = 3
    SCENE_RESET = 4
    NODE_UPSERT = 10
    NODE_REMOVE = 11
    TRANSFORM = 12
    MESH_REPLACE = 13
    LIGHT = 14
    CAMERA = 15
    SHOTS = 16
    CLIP = 17
    TIME_SYNC = 18
    PLAYSTATE = 19
    LOD_REQUEST = 20
    LOD_VARIANT = 21
    MATERIAL = 22
    ACK = 30
    ERROR = 31
    PING = 32
    PONG = 33
    BYE = 99


class NodeType(IntEnum):
    EMPTY = 1
    MESH = 2
    CAMERA = 3
    LIGHT = 4
    ARMATURE = 5


class LightType(IntEnum):
    POINT = 1
    SUN = 2
    SPOT = 3
    AREA = 4


class ErrorCode(IntEnum):
    PROTO_MAJOR = 1
    BAD_FRAME = 2
    UNKNOWN_NODE = 3
    INTERNAL = 4


class AckKind(IntEnum):
    NODE = 0
    TRANSFORM = 1
    MESH = 2
    LIGHT = 3
    CAMERA = 4
    MATERIAL = 5


# ---------------------------------------------------------------------------
# Frame layer
# ---------------------------------------------------------------------------


@dataclass
class Frame:
    opcode: int
    seq: int
    payload: bytes


def encode_frame(opcode: int, seq: int, payload: bytes = b"") -> bytes:
    if len(payload) > MAX_PAYLOAD:
        raise ProtocolError(f"payload too large: {len(payload)}")
    return _HEADER.pack(6 + len(payload), int(opcode), seq & 0xFFFFFFFF) + payload


class FrameDecoder:
    """Incremental frame decoder; feed arbitrary TCP chunks."""

    def __init__(self) -> None:
        self._buf = bytearray()

    def feed(self, data: bytes) -> list[Frame]:
        self._buf.extend(data)
        frames: list[Frame] = []
        while len(self._buf) >= _HEADER.size:
            length, opcode, seq = _HEADER.unpack_from(self._buf, 0)
            if length < 6 or length > MAX_PAYLOAD + 6:
                self._buf.clear()
                raise ProtocolError(f"bad frame length: {length}")
            total = 4 + length
            if len(self._buf) < total:
                break
            payload = bytes(self._buf[10:total])
            del self._buf[:total]
            frames.append(Frame(opcode, seq, payload))
        return frames


# ---------------------------------------------------------------------------
# Primitive reader/writer
# ---------------------------------------------------------------------------


class Writer:
    def __init__(self) -> None:
        self._parts: list[bytes] = []

    def raw(self, data: bytes) -> "Writer":
        self._parts.append(bytes(data))
        return self

    def u8(self, value: int) -> "Writer":
        self._parts.append(struct.pack("<B", value & 0xFF))
        return self

    def u16(self, value: int) -> "Writer":
        self._parts.append(_U16.pack(value & 0xFFFF))
        return self

    def u32(self, value: int) -> "Writer":
        self._parts.append(_U32.pack(value & 0xFFFFFFFF))
        return self

    def i32(self, value: int) -> "Writer":
        self._parts.append(struct.pack("<i", value))
        return self

    def u64(self, value: int) -> "Writer":
        self._parts.append(_U64.pack(value & 0xFFFFFFFFFFFFFFFF))
        return self

    def f32(self, value: float) -> "Writer":
        self._parts.append(_F32.pack(float(value)))
        return self

    def f64(self, value: float) -> "Writer":
        self._parts.append(_F64.pack(float(value)))
        return self

    def f32_array(self, values: Sequence[float]) -> "Writer":
        if hasattr(values, "astype"):  # NumPy, without requiring it here
            self._parts.append(values.astype("<f4", copy=False).tobytes())
            return self
        self._parts.append(struct.pack(f"<{len(values)}f", *[float(v) for v in values]))
        return self

    def u32_array(self, values: Sequence[int]) -> "Writer":
        if hasattr(values, "astype"):
            self._parts.append(values.astype("<u4", copy=False).tobytes())
            return self
        self._parts.append(struct.pack(f"<{len(values)}I", *[int(v) & 0xFFFFFFFF for v in values]))
        return self

    def str8(self, text: str) -> "Writer":
        data = text.encode("utf-8")
        if len(data) > 0xFF:
            raise ProtocolError("string too long for u8 length prefix")
        self.u8(len(data))
        return self.raw(data)

    def str16(self, text: str) -> "Writer":
        data = text.encode("utf-8")
        if len(data) > 0xFFFF:
            raise ProtocolError("string too long for u16 length prefix")
        self.u16(len(data))
        return self.raw(data)

    def build(self) -> bytes:
        return b"".join(self._parts)


class Reader:
    def __init__(self, data: bytes) -> None:
        self._data = memoryview(data)
        self.pos = 0

    def _need(self, n: int) -> None:
        if self.pos + n > len(self._data):
            raise ProtocolError("payload truncated")

    def raw(self, n: int) -> bytes:
        self._need(n)
        out = bytes(self._data[self.pos : self.pos + n])
        self.pos += n
        return out

    def u8(self) -> int:
        self._need(1)
        value = self._data[self.pos]
        self.pos += 1
        return int(value)

    def u16(self) -> int:
        self._need(2)
        value = _U16.unpack_from(self._data, self.pos)[0]
        self.pos += 2
        return int(value)

    def u32(self) -> int:
        self._need(4)
        value = _U32.unpack_from(self._data, self.pos)[0]
        self.pos += 4
        return int(value)

    def i32(self) -> int:
        self._need(4)
        value = struct.unpack_from("<i", self._data, self.pos)[0]
        self.pos += 4
        return int(value)

    def u64(self) -> int:
        self._need(8)
        value = _U64.unpack_from(self._data, self.pos)[0]
        self.pos += 8
        return int(value)

    def f32(self) -> float:
        self._need(4)
        value = _F32.unpack_from(self._data, self.pos)[0]
        self.pos += 4
        return float(value)

    def f64(self) -> float:
        self._need(8)
        value = _F64.unpack_from(self._data, self.pos)[0]
        self.pos += 8
        return float(value)

    def f32_array(self, count: int) -> list[float]:
        self._need(4 * count)
        values = list(struct.unpack_from(f"<{count}f", self._data, self.pos))
        self.pos += 4 * count
        return values

    def u32_array(self, count: int) -> list[int]:
        self._need(4 * count)
        values = list(struct.unpack_from(f"<{count}I", self._data, self.pos))
        self.pos += 4 * count
        return values

    def str8(self) -> str:
        n = self.u8()
        return self.raw(n).decode("utf-8")

    def str16(self) -> str:
        n = self.u16()
        return self.raw(n).decode("utf-8")

    def remaining(self) -> int:
        return len(self._data) - self.pos

    def end(self) -> None:
        if self.remaining() != 0:
            raise ProtocolError(f"{self.remaining()} trailing bytes")


# ---------------------------------------------------------------------------
# Message encoders / decoders
# ---------------------------------------------------------------------------


def encode_hello(client_uuid: str, last_generation: int = 0, caps: int = 0) -> bytes:
    version = (VERSION[0] << 8) | VERSION[1]
    return (
        Writer()
        .raw(MAGIC)
        .u16(version)
        .u16(version)
        .str8(client_uuid)
        .u32(last_generation)
        .u16(caps)
        .build()
    )


def decode_hello(payload: bytes) -> dict[str, Any]:
    r = Reader(payload)
    magic = r.raw(4)
    if magic != MAGIC:
        raise ProtocolError("bad magic")
    out = {
        "proto_min": r.u16(),
        "proto_max": r.u16(),
        "client_uuid": r.str8(),
        "last_generation": r.u32(),
        "caps": r.u16(),
    }
    r.end()
    return out


def encode_hello_ack(version: int, generation: int, fps: float, scene_name: str, object_count: int) -> bytes:
    return (
        Writer()
        .u16(version)
        .u32(generation)
        .f32(fps)
        .str8(scene_name)
        .u32(object_count)
        .build()
    )


def decode_hello_ack(payload: bytes) -> dict[str, Any]:
    r = Reader(payload)
    out = {
        "version": r.u16(),
        "generation": r.u32(),
        "fps": r.f32(),
        "scene_name": r.str8(),
        "object_count": r.u32(),
    }
    r.end()
    return out


def encode_welcome(generation: int, shot_count: int, clip_count: int) -> bytes:
    return Writer().u32(generation).u16(shot_count).u16(clip_count).build()


def decode_welcome(payload: bytes) -> dict[str, Any]:
    r = Reader(payload)
    out = {"generation": r.u32(), "shot_count": r.u16(), "clip_count": r.u16()}
    r.end()
    return out


def encode_scene_reset(generation: int) -> bytes:
    return Writer().u32(generation).build()


def decode_scene_reset(payload: bytes) -> dict[str, Any]:
    r = Reader(payload)
    out = {"generation": r.u32()}
    r.end()
    return out


def encode_node_upsert(
    node_id: int, parent_id: int, node_type: int, name: str, revision: int
) -> bytes:
    return (
        Writer()
        .u32(node_id)
        .u32(parent_id)
        .u8(node_type)
        .str8(name)
        .u32(revision)
        .build()
    )


def decode_node_upsert(payload: bytes) -> dict[str, Any]:
    r = Reader(payload)
    out = {
        "node_id": r.u32(),
        "parent_id": r.u32(),
        "node_type": r.u8(),
        "name": r.str8(),
        "revision": r.u32(),
    }
    r.end()
    return out


def encode_node_remove(node_id: int) -> bytes:
    return Writer().u32(node_id).build()


def decode_node_remove(payload: bytes) -> dict[str, Any]:
    r = Reader(payload)
    out = {"node_id": r.u32()}
    r.end()
    return out


def encode_transform(
    node_id: int,
    base_rev: int,
    new_rev: int,
    position: Sequence[float] | None = None,
    rotation: Sequence[float] | None = None,
    scale: Sequence[float] | None = None,
) -> bytes:
    mask = 0
    values: list[float] = []
    if position is not None:
        mask |= 1
        values.extend(position)
    if rotation is not None:
        mask |= 2
        values.extend(rotation)
    if scale is not None:
        mask |= 4
        values.extend(scale)
    w = Writer().u32(node_id).u32(base_rev).u32(new_rev).u8(mask)
    if values:
        w.f32_array(values)
    return w.build()


def decode_transform(payload: bytes) -> dict[str, Any]:
    r = Reader(payload)
    out: dict[str, Any] = {
        "node_id": r.u32(),
        "base_rev": r.u32(),
        "new_rev": r.u32(),
        "changed_mask": r.u8(),
    }
    mask = out["changed_mask"]
    if mask & 1:
        out["position"] = r.f32_array(3)
    if mask & 2:
        out["rotation"] = r.f32_array(4)
    if mask & 4:
        out["scale"] = r.f32_array(3)
    r.end()
    return out


def _flat(rows: Sequence[Sequence[float]]):
    """``(n, 3)`` rows as one flat run; NumPy arrays stay arrays."""
    if hasattr(rows, "ravel"):
        return rows.ravel()
    return [c for row in rows for c in row]


def encode_mesh_replace(
    node_id: int,
    base_rev: int,
    new_rev: int,
    topology_hash: int,
    vertices: Sequence[Sequence[float]],
    normals: Sequence[Sequence[float]] | None,
    indices: Sequence[int],
) -> bytes:
    has_normals = normals is not None
    flat_pos = _flat(vertices)
    flat_nrm = _flat(normals) if has_normals else []
    w = (
        Writer()
        .u32(node_id)
        .u32(base_rev)
        .u32(new_rev)
        .u32(topology_hash)
        .u8(1 if has_normals else 0)
        .u32(len(vertices))
        .u32(len(indices))
        .f32_array(flat_pos)
    )
    if has_normals:
        w.f32_array(flat_nrm)
    w.u32_array(indices)
    return w.build()


def decode_mesh_replace(payload: bytes) -> dict[str, Any]:
    r = Reader(payload)
    out: dict[str, Any] = {
        "node_id": r.u32(),
        "base_rev": r.u32(),
        "new_rev": r.u32(),
        "topology_hash": r.u32(),
    }
    flags = r.u8()
    vertex_count = r.u32()
    index_count = r.u32()
    flat_pos = r.f32_array(vertex_count * 3)
    out["vertices"] = [flat_pos[i : i + 3] for i in range(0, len(flat_pos), 3)]
    out["normals"] = None
    if flags & 1:
        flat_nrm = r.f32_array(vertex_count * 3)
        out["normals"] = [flat_nrm[i : i + 3] for i in range(0, len(flat_nrm), 3)]
    out["indices"] = r.u32_array(index_count)
    r.end()
    return out


def encode_light(
    node_id: int,
    revision: int,
    light_type: int,
    energy: float,
    color: Sequence[float],
    spot_size: float,
    spot_blend: float,
    shadow_soft_size: float,
) -> bytes:
    return (
        Writer()
        .u32(node_id)
        .u32(revision)
        .u8(light_type)
        .f32(energy)
        .f32_array(color)
        .f32(spot_size)
        .f32(spot_blend)
        .f32(shadow_soft_size)
        .build()
    )


def decode_light(payload: bytes) -> dict[str, Any]:
    r = Reader(payload)
    out = {
        "node_id": r.u32(),
        "revision": r.u32(),
        "light_type": r.u8(),
        "energy": r.f32(),
        "color": r.f32_array(3),
        "spot_size": r.f32(),
        "spot_blend": r.f32(),
        "shadow_soft_size": r.f32(),
    }
    r.end()
    return out


def encode_camera(
    node_id: int,
    revision: int,
    lens: float,
    sensor_width: float,
    shift_x: float,
    shift_y: float,
    clip_start: float,
    clip_end: float,
    active: bool,
) -> bytes:
    return (
        Writer()
        .u32(node_id)
        .u32(revision)
        .f32(lens)
        .f32(sensor_width)
        .f32(shift_x)
        .f32(shift_y)
        .f32(clip_start)
        .f32(clip_end)
        .u8(1 if active else 0)
        .build()
    )


def decode_camera(payload: bytes) -> dict[str, Any]:
    r = Reader(payload)
    out = {
        "node_id": r.u32(),
        "revision": r.u32(),
        "lens": r.f32(),
        "sensor_width": r.f32(),
        "shift_x": r.f32(),
        "shift_y": r.f32(),
        "clip_start": r.f32(),
        "clip_end": r.f32(),
        "active": bool(r.u8()),
    }
    r.end()
    return out


def encode_material(
    node_id: int,
    revision: int,
    base_color: Sequence[float],
    metallic: float,
    roughness: float,
    emission_color: Sequence[float],
    emission_strength: float,
) -> bytes:
    return (
        Writer()
        .u32(node_id)
        .u32(revision)
        .f32_array(base_color)
        .f32(metallic)
        .f32(roughness)
        .f32_array(emission_color)
        .f32(emission_strength)
        .build()
    )


def decode_material(payload: bytes) -> dict[str, Any]:
    r = Reader(payload)
    out = {
        "node_id": r.u32(),
        "revision": r.u32(),
        "base_color": r.f32_array(4),
        "metallic": r.f32(),
        "roughness": r.f32(),
        "emission_color": r.f32_array(3),
        "emission_strength": r.f32(),
    }
    r.end()
    return out


def encode_shots(shots: Iterable[dict[str, Any]]) -> bytes:
    items = list(shots)
    w = Writer().u16(len(items))
    for shot in items:
        w.u32(int(shot["frame"]))
        w.f64(float(shot["time_s"]))
        w.u32(int(shot["camera_id"]))
        w.str8(str(shot.get("name", "")))
    return w.build()


def decode_shots(payload: bytes) -> dict[str, Any]:
    r = Reader(payload)
    count = r.u16()
    shots = []
    for _ in range(count):
        shots.append(
            {
                "frame": r.u32(),
                "time_s": r.f64(),
                "camera_id": r.u32(),
                "name": r.str8(),
            }
        )
    r.end()
    return {"shots": shots}


def encode_clip(
    node_id: int,
    clip_name: str,
    action_hash: int,
    fps: float,
    frame_start: int,
    frame_end: int,
    samples: Sequence[Sequence[float]],
) -> bytes:
    flat = [c for s in samples for c in s]
    return (
        Writer()
        .u32(node_id)
        .str8(clip_name)
        .u32(action_hash)
        .f32(fps)
        .i32(frame_start)
        .i32(frame_end)
        .u32(len(samples))
        .f32_array(flat)
        .build()
    )


def decode_clip(payload: bytes) -> dict[str, Any]:
    r = Reader(payload)
    out: dict[str, Any] = {
        "node_id": r.u32(),
        "clip_name": r.str8(),
        "action_hash": r.u32(),
        "fps": r.f32(),
        "frame_start": r.i32(),
        "frame_end": r.i32(),
    }
    count = r.u32()
    flat = r.f32_array(count * 10)
    out["samples"] = [flat[i : i + 10] for i in range(0, len(flat), 10)]
    r.end()
    return out


def encode_time_sync(time_s: float, frame: int, speed: float, playing: bool) -> bytes:
    return (
        Writer()
        .f64(time_s)
        .i32(frame)
        .f32(speed)
        .u8(1 if playing else 0)
        .build()
    )


def decode_time_sync(payload: bytes) -> dict[str, Any]:
    r = Reader(payload)
    out = {
        "time_s": r.f64(),
        "frame": r.i32(),
        "speed": r.f32(),
        "playing": bool(r.u8()),
    }
    r.end()
    return out


def encode_playstate(playing: bool, frame_start: int, frame_end: int) -> bytes:
    return Writer().u8(1 if playing else 0).i32(frame_start).i32(frame_end).build()


def decode_playstate(payload: bytes) -> dict[str, Any]:
    r = Reader(payload)
    out = {"playing": bool(r.u8()), "frame_start": r.i32(), "frame_end": r.i32()}
    r.end()
    return out


def encode_lod_request(node_id: int, level: int) -> bytes:
    return Writer().u32(node_id).u8(level).build()


def decode_lod_request(payload: bytes) -> dict[str, Any]:
    r = Reader(payload)
    out = {"node_id": r.u32(), "level": r.u8()}
    r.end()
    return out


def encode_lod_variant(
    node_id: int,
    level: int,
    base_rev: int,
    topology_hash: int,
    vertices: Sequence[Sequence[float]],
    normals: Sequence[Sequence[float]] | None,
    indices: Sequence[int],
) -> bytes:
    flat_pos = _flat(vertices)
    flat_nrm = _flat(normals) if normals is not None else []
    w = (
        Writer()
        .u32(node_id)
        .u8(level)
        .u32(base_rev)
        .u32(topology_hash)
        .u8(1 if normals is not None else 0)
        .u32(len(vertices))
        .u32(len(indices))
        .f32_array(flat_pos)
    )
    if normals is not None:
        w.f32_array(flat_nrm)
    w.u32_array(indices)
    return w.build()


def decode_lod_variant(payload: bytes) -> dict[str, Any]:
    r = Reader(payload)
    out: dict[str, Any] = {
        "node_id": r.u32(),
        "level": r.u8(),
        "base_rev": r.u32(),
        "topology_hash": r.u32(),
    }
    flags = r.u8()
    vertex_count = r.u32()
    index_count = r.u32()
    flat_pos = r.f32_array(vertex_count * 3)
    out["vertices"] = [flat_pos[i : i + 3] for i in range(0, len(flat_pos), 3)]
    out["normals"] = None
    if flags & 1:
        flat_nrm = r.f32_array(vertex_count * 3)
        out["normals"] = [flat_nrm[i : i + 3] for i in range(0, len(flat_nrm), 3)]
    out["indices"] = r.u32_array(index_count)
    r.end()
    return out


def encode_ack(acked_seq: int, entries: Iterable[tuple[int, int, int]]) -> bytes:
    items = list(entries)
    w = Writer().u32(acked_seq).u16(len(items))
    for entry in items:
        if len(entry) == 3:
            node_id, revision, kind = entry
        else:
            node_id, revision = entry  # type: ignore[misc]
            kind = AckKind.NODE
        w.u32(node_id).u32(revision).u8(int(kind))
    return w.build()


def decode_ack(payload: bytes) -> dict[str, Any]:
    r = Reader(payload)
    out: dict[str, Any] = {"acked_seq": r.u32()}
    count = r.u16()
    entries = []
    for _ in range(count):
        entries.append((r.u32(), r.u32(), r.u8()))
    out["entries"] = entries
    r.end()
    return out


def encode_error(code: int, message: str) -> bytes:
    return Writer().u16(code).str16(message).build()


def decode_error(payload: bytes) -> dict[str, Any]:
    r = Reader(payload)
    out = {"code": r.u16(), "message": r.str16()}
    r.end()
    return out


def encode_ping(client_us: int) -> bytes:
    return Writer().u64(client_us).build()


def decode_ping(payload: bytes) -> dict[str, Any]:
    r = Reader(payload)
    out = {"client_us": r.u64()}
    r.end()
    return out


def encode_pong(client_us: int, server_us: int) -> bytes:
    return Writer().u64(client_us).u64(server_us).build()


def decode_pong(payload: bytes) -> dict[str, Any]:
    r = Reader(payload)
    out = {"client_us": r.u64(), "server_us": r.u64()}
    r.end()
    return out


def encode_bye() -> bytes:
    return b""


def decode_bye(payload: bytes) -> dict[str, Any]:
    if payload:
        raise ProtocolError("BYE must have an empty payload")
    return {}


# ---------------------------------------------------------------------------
# Registry used by the golden-vector generator / tests
# ---------------------------------------------------------------------------

ENCODERS = {
    Op.HELLO: encode_hello,
    Op.HELLO_ACK: encode_hello_ack,
    Op.WELCOME: encode_welcome,
    Op.SCENE_RESET: encode_scene_reset,
    Op.NODE_UPSERT: encode_node_upsert,
    Op.NODE_REMOVE: encode_node_remove,
    Op.TRANSFORM: encode_transform,
    Op.MESH_REPLACE: encode_mesh_replace,
    Op.LIGHT: encode_light,
    Op.CAMERA: encode_camera,
    Op.MATERIAL: encode_material,
    Op.SHOTS: encode_shots,
    Op.CLIP: encode_clip,
    Op.TIME_SYNC: encode_time_sync,
    Op.PLAYSTATE: encode_playstate,
    Op.LOD_REQUEST: encode_lod_request,
    Op.LOD_VARIANT: encode_lod_variant,
    Op.ACK: encode_ack,
    Op.ERROR: encode_error,
    Op.PING: encode_ping,
    Op.PONG: encode_pong,
    Op.BYE: encode_bye,
}

DECODERS = {
    Op.HELLO: decode_hello,
    Op.HELLO_ACK: decode_hello_ack,
    Op.WELCOME: decode_welcome,
    Op.SCENE_RESET: decode_scene_reset,
    Op.NODE_UPSERT: decode_node_upsert,
    Op.NODE_REMOVE: decode_node_remove,
    Op.TRANSFORM: decode_transform,
    Op.MESH_REPLACE: decode_mesh_replace,
    Op.LIGHT: decode_light,
    Op.CAMERA: decode_camera,
    Op.MATERIAL: decode_material,
    Op.SHOTS: decode_shots,
    Op.CLIP: decode_clip,
    Op.TIME_SYNC: decode_time_sync,
    Op.PLAYSTATE: decode_playstate,
    Op.LOD_REQUEST: decode_lod_request,
    Op.LOD_VARIANT: decode_lod_variant,
    Op.ACK: decode_ack,
    Op.ERROR: decode_error,
    Op.PING: decode_ping,
    Op.PONG: decode_pong,
    Op.BYE: decode_bye,
}


def _filtered_call(fn: Callable[..., bytes], fields: dict[str, Any]) -> bytes:
    """Call ``fn`` with only the keys its signature accepts."""
    allowed = set(inspect.signature(fn).parameters)
    return fn(**{k: v for k, v in fields.items() if k in allowed})


def encode_message(opcode: int, fields: dict[str, Any] | None = None, **kwargs: Any) -> bytes:
    """Encode a message from a field dictionary (used by tests / replay tools)."""
    merged: dict[str, Any] = dict(fields or {})
    merged.update(kwargs)
    try:
        fn = ENCODERS[opcode]
    except KeyError as exc:
        raise ProtocolError(f"unknown opcode: {opcode}") from exc
    return _filtered_call(fn, merged)


def decode_message(opcode: int, payload: bytes) -> dict[str, Any]:
    try:
        fn = DECODERS[opcode]
    except KeyError as exc:
        raise ProtocolError(f"unknown opcode: {opcode}") from exc
    return fn(payload)
