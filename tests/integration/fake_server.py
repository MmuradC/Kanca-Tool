#!/usr/bin/env python3
"""Blender-free server used by the live smoke test.

It speaks the real wire protocol through the real ``KancaServer`` socket and
queue code, but fills in scene payloads by hand.  That isolates the Godot
runtime from Blender's event loop, which is hard to drive in ``-b`` mode.
"""

from __future__ import annotations

import argparse
import math
import queue
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "blender_addon" / "kanca"))

import protocol as p  # noqa: E402
import server  # noqa: E402


def cube(size: float = 1.0) -> tuple[list[tuple[float, float, float]], list[tuple[float, float, float]], list[int]]:
    """Cube in Godot space with clockwise front faces (Godot's convention)."""
    h = size * 0.5
    faces = [
        # normal, four corners in clockwise order seen from outside
        ((1, 0, 0), [(h, -h, -h), (h, -h, h), (h, h, h), (h, h, -h)]),
        ((-1, 0, 0), [(-h, -h, -h), (-h, h, -h), (-h, h, h), (-h, -h, h)]),
        ((0, 1, 0), [(-h, h, -h), (h, h, -h), (h, h, h), (-h, h, h)]),
        ((0, -1, 0), [(-h, -h, -h), (-h, -h, h), (h, -h, h), (h, -h, -h)]),
        ((0, 0, 1), [(-h, -h, h), (-h, h, h), (h, h, h), (h, -h, h)]),
        ((0, 0, -1), [(-h, -h, -h), (h, -h, -h), (h, h, -h), (-h, h, -h)]),
    ]
    vertices: list[tuple[float, float, float]] = []
    normals: list[tuple[float, float, float]] = []
    indices: list[int] = []
    for normal, corners in faces:
        base = len(vertices)
        for corner in corners:
            vertices.append(corner)
            normals.append(normal)
        indices.extend((base, base + 1, base + 2, base, base + 2, base + 3))
    return vertices, normals, indices


MESH_ID = 1001
CAMERA_A = 1002
CAMERA_B = 1003
LIGHT_ID = 1004
EMPTY_ID = 1005


def send_full_state(server_: server.KancaServer, client: server.ClientConnection, generation: int) -> None:
    fps = 24.0
    server_.send(client, p.Op.HELLO_ACK, p.encode_hello_ack(1, generation, fps, "FakeScene", 4))
    server_.send(client, p.Op.SCENE_RESET, p.encode_scene_reset(generation))

    shots = [
        {"frame": 1, "time_s": 1.0 / fps, "camera_id": CAMERA_A, "name": "shot_A"},
        {"frame": 49, "time_s": 49.0 / fps, "camera_id": CAMERA_B, "name": "shot_B"},
    ]
    server_.send(client, p.Op.SHOTS, p.encode_shots(shots))
    server_.send(client, p.Op.WELCOME, p.encode_welcome(generation, len(shots), 1))

    server_.send(
        client,
        p.Op.NODE_UPSERT,
        p.encode_node_upsert(EMPTY_ID, 0, p.NodeType.EMPTY, "Rig", 1),
    )
    server_.send(
        client,
        p.Op.NODE_UPSERT,
        p.encode_node_upsert(MESH_ID, EMPTY_ID, p.NodeType.MESH, "Cube", 1),
    )
    server_.send(
        client,
        p.Op.NODE_UPSERT,
        p.encode_node_upsert(CAMERA_A, 0, p.NodeType.CAMERA, "CamA", 1),
    )
    server_.send(
        client,
        p.Op.NODE_UPSERT,
        p.encode_node_upsert(CAMERA_B, 0, p.NodeType.CAMERA, "CamB", 1),
    )
    server_.send(
        client,
        p.Op.NODE_UPSERT,
        p.encode_node_upsert(LIGHT_ID, 0, p.NodeType.LIGHT, "Sun", 1),
    )

    server_.send(
        client,
        p.Op.TRANSFORM,
        p.encode_transform(EMPTY_ID, 0, 1, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0), None),
    )
    server_.send(
        client,
        p.Op.TRANSFORM,
        p.encode_transform(MESH_ID, 0, 1, (0.0, 0.8, 0.0), (0.0, 0.0, 0.0, 1.0), (1.0, 1.0, 1.0)),
    )
    server_.send(
        client,
        p.Op.TRANSFORM,
        p.encode_transform(CAMERA_A, 0, 1, (3.5, 2.2, 4.5), (-0.18, 0.22, 0.07, 0.95), None),
    )
    server_.send(
        client,
        p.Op.TRANSFORM,
        # Shot B sits far enough away that the cube's pixel radius drops
        # below the LOD threshold, so the client must pull LOD1 on its own.
        p.encode_transform(CAMERA_B, 0, 1, (-16.0, 9.0, 12.0), (0.12, -0.33, -0.04, 0.93), None),
    )
    server_.send(
        client,
        p.Op.TRANSFORM,
        p.encode_transform(LIGHT_ID, 0, 1, (0.0, 5.0, 0.0), (0.38, 0.15, 0.0, 0.91), None),
    )

    vertices, normals, indices = cube()
    server_.send(
        client,
        p.Op.MESH_REPLACE,
        p.encode_mesh_replace(MESH_ID, 0, 1, 0x12345678, vertices, normals, indices),
        bulk=True,
    )
    server_.send(
        client,
        p.Op.CAMERA,
        p.encode_camera(CAMERA_A, 1, 50.0, 36.0, 0.0, 0.0, 0.1, 500.0, True),
    )
    server_.send(
        client,
        p.Op.CAMERA,
        p.encode_camera(CAMERA_B, 1, 35.0, 36.0, 0.0, 0.0, 0.1, 500.0, False),
    )
    server_.send(
        client,
        p.Op.LIGHT,
        p.encode_light(LIGHT_ID, 1, p.LightType.SUN, 3.0, (1.0, 0.96, 0.9), 0.785, 0.2, 0.1),
    )
    # A 6 s (145-sample) bob so the clip is still playing at the end of the
    # smoke run and the client's AnimationPlayer path is exercised throughout.
    samples = [
        [0.0, 0.8 + 0.4 * math.sin(i / 24.0 * math.tau), 0.0, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0, 1.0]
        for i in range(145)
    ]
    server_.send(
        client,
        p.Op.CLIP,
        p.encode_clip(MESH_ID, "CubeBob", 0xC0FFEE, fps, 1, 145, samples),
    )
    server_.send(client, p.Op.PLAYSTATE, p.encode_playstate(True, 1, 250))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=7801)
    parser.add_argument("--seconds", type=float, default=10.0)
    parser.add_argument("--generation", type=int, default=4242)
    args = parser.parse_args()

    server_ = server.KancaServer("127.0.0.1", args.port, log=lambda m: print("[fake]", m))
    server_.start()
    print(f"READY port={args.port}", flush=True)

    generation = args.generation
    started = time.monotonic()
    deadline = started + args.seconds
    hello_seen = False
    lod_seen = False
    last_sync = 0.0
    peer: server.ClientConnection | None = None

    try:
        while time.monotonic() < deadline:
            try:
                kind, client, data = server_.events.get(timeout=0.05)
            except queue.Empty:
                kind = ""
                client = None
                data = None
            if kind == "hello":
                hello_seen = True
                peer = client
                print(f"[fake] hello from {client.addr}: {data.get('client_uuid')}", flush=True)
                send_full_state(server_, client, generation)
                print("[fake] full state sent", flush=True)
            elif kind == "connected":
                print("[fake] client connected", flush=True)
            elif kind == "disconnected":
                print("[fake] client disconnected", flush=True)

            while True:
                try:
                    lod_client, node_id, level = server_.lod_requests.get_nowait()
                except queue.Empty:
                    break
                vertices, normals, indices = cube()
                server_.send(
                    lod_client,
                    p.Op.LOD_VARIANT,
                    p.encode_lod_variant(node_id, level, 1, 0x12345678, vertices, normals, indices),
                    bulk=True,
                )
                lod_seen = True
                print(f"[fake] LOD{level} sent for node {node_id}", flush=True)

            now = time.monotonic()
            if hello_seen and now - last_sync >= 0.1:
                last_sync = now
                elapsed = now - started
                server_.broadcast(
                    p.Op.TIME_SYNC,
                    p.encode_time_sync(1.0 / 24.0 + elapsed, int(1 + elapsed * 24), 1.0, True),
                )
    finally:
        # ``snapshot_clients`` is empty once the client quits, so keep the
        # connection object from the hello event and read its ACK table.
        acked = dict(peer.acked) if peer is not None else {}
        server_.stop()

    required = {
        (EMPTY_ID, p.AckKind.NODE): 1,
        (MESH_ID, p.AckKind.TRANSFORM): 1,
        (MESH_ID, p.AckKind.MESH): 1,
        (CAMERA_A, p.AckKind.CAMERA): 1,
        (CAMERA_B, p.AckKind.CAMERA): 1,
        (LIGHT_ID, p.AckKind.LIGHT): 1,
    }
    missing = [key for key, rev in required.items() if acked.get(key, 0) < rev]
    ok = hello_seen and not missing
    print(
        f"FAKE_SERVER {'ok' if ok else 'fail'} hello={hello_seen} lod={lod_seen} "
        f"acks={len(acked)} missing={missing}",
        flush=True,
    )
    for key in sorted(acked):
        print(f"  ack node={key[0]} kind={key[1]} rev={acked[key]}", flush=True)
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
