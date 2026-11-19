#!/usr/bin/env python3
"""Generate ``protocol/golden/vectors.json`` from the Python codec.

The GDScript codec must decode these payloads and re-encode them byte-for-byte.
Run this whenever a wire format changes; commit the regenerated JSON together
with the codec change.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "blender_addon" / "kanca"))

import protocol as p  # noqa: E402


def build_vectors() -> list[dict[str, Any]]:
    vectors: list[dict[str, Any]] = []
    seq = 0

    def add(name: str, opcode: int, payload: bytes, summary: str = "") -> None:
        nonlocal seq
        seq += 1
        frame = p.encode_frame(opcode, seq, payload)
        vectors.append(
            {
                "name": name,
                "opcode": int(opcode),
                "seq": seq,
                "payload_hex": payload.hex(),
                "frame_hex": frame.hex(),
                "summary": summary,
            }
        )

    add("hello", p.Op.HELLO, p.encode_hello("test-client-0001", 0, 0b11), "client handshake")
    add(
        "hello_ack",
        p.Op.HELLO_ACK,
        p.encode_hello_ack(1, 42, 24.0, "DemoScene", 42),
        "server accepts version 0.1",
    )
    add("welcome", p.Op.WELCOME, p.encode_welcome(42, 2, 1), "full-state stream begins")
    add("scene_reset", p.Op.SCENE_RESET, p.encode_scene_reset(43), "generation changed")

    add(
        "node_upsert_mesh",
        p.Op.NODE_UPSERT,
        p.encode_node_upsert(1001, 0, p.NodeType.MESH, "Cube", 1),
        "root mesh node",
    )
    add("node_remove", p.Op.NODE_REMOVE, p.encode_node_remove(1002), "node deleted")

    add(
        "transform_trs",
        p.Op.TRANSFORM,
        p.encode_transform(1001, 1, 2, (1.0, 2.0, -3.0), (0.0, 0.0, 0.0, 1.0), None),
        "position + rotation",
    )
    add(
        "transform_scale_only",
        p.Op.TRANSFORM,
        p.encode_transform(1001, 2, 3, None, None, (2.0, 2.0, 2.0)),
        "mask = scale only",
    )

    verts = [
        (0.0, 0.0, 0.0),
        (1.0, 0.0, 0.0),
        (1.0, 0.0, -1.0),
        (0.0, 0.0, -1.0),
    ]
    normals = [(0.0, 1.0, 0.0)] * 4
    indices = [0, 1, 2, 0, 2, 3]
    add(
        "mesh_replace_normals",
        p.Op.MESH_REPLACE,
        p.encode_mesh_replace(1001, 1, 2, 0xDEADBEEF, verts, normals, indices),
        "quad with normals",
    )
    add(
        "mesh_replace_no_normals",
        p.Op.MESH_REPLACE,
        p.encode_mesh_replace(1001, 2, 3, 0xDEADBEEF, verts, None, indices),
        "flags bit0 clear",
    )

    add(
        "light_sun",
        p.Op.LIGHT,
        p.encode_light(2001, 2, p.LightType.SUN, 3.0, (1.0, 0.95, 0.9), 0.785398, 0.2, 0.1),
        "sun light",
    )
    add(
        "camera",
        p.Op.CAMERA,
        p.encode_camera(3001, 3, 50.0, 36.0, 0.0, 0.0, 0.1, 1000.0, True),
        "active camera intrinsics",
    )
    add(
        "material",
        p.Op.MATERIAL,
        p.encode_material(
            1001,
            4,
            (0.42, 0.36, 0.30, 1.0),
            0.15,
            0.65,
            (0.0, 0.0, 0.0),
            0.0,
        ),
        "Principled BSDF surface values",
    )
    add(
        "shots",
        p.Op.SHOTS,
        p.encode_shots(
            [
                {"frame": 1, "time_s": 0.0416667, "camera_id": 3001, "name": "shot_01"},
                {"frame": 73, "time_s": 3.0416667, "camera_id": 3002, "name": "shot_02"},
            ]
        ),
        "two camera cuts",
    )
    add(
        "clip",
        p.Op.CLIP,
        p.encode_clip(
            1001,
            "Walk",
            0x12345678,
            24.0,
            1,
            3,
            [
                (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0, 1.0),
                (0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0, 1.0),
                (0.0, 2.0, 0.0, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0, 1.0),
            ],
        ),
        "sampled TRS clip",
    )
    add("time_sync", p.Op.TIME_SYNC, p.encode_time_sync(12.5, 300, 1.0, True), "authoritative time")
    add("playstate", p.Op.PLAYSTATE, p.encode_playstate(True, 1, 720), "playback range")

    add("lod_request", p.Op.LOD_REQUEST, p.encode_lod_request(1001, 1), "client asks for LOD1")
    add(
        "lod_variant",
        p.Op.LOD_VARIANT,
        p.encode_lod_variant(1001, 1, 2, 0xDEADBEEF, verts, normals, indices),
        "server returns LOD1",
    )

    add(
        "ack",
        p.Op.ACK,
        p.encode_ack(
            17,
            [
                (1001, 2, p.AckKind.TRANSFORM),
                (1002, 7, p.AckKind.MESH),
            ],
        ),
        "client acknowledges per-kind revisions",
    )
    add("error", p.Op.ERROR, p.encode_error(p.ErrorCode.UNKNOWN_NODE, "unknown node 1002"), "error")
    add("ping", p.Op.PING, p.encode_ping(1234567890123), "client timestamp")
    add("pong", p.Op.PONG, p.encode_pong(1234567890123, 1234567890456), "server timestamp")
    add("bye", p.Op.BYE, p.encode_bye(), "clean shutdown")

    return vectors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out",
        default=str(ROOT / "protocol" / "golden" / "vectors.json"),
        help="output path",
    )
    args = parser.parse_args()

    vectors = build_vectors()
    document = {
        "protocol": "kanca",
        "version": "0.1.0",
        "endianness": "little",
        "note": "Generated by tests/protocol/gen_golden.py; do not edit by hand.",
        "vectors": vectors,
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {len(vectors)} vectors to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
