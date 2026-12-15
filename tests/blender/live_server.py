"""End-to-end test of the *real* Blender server path.

Unlike ``tests/integration/fake_server.py`` (which hand-builds payloads), this
drives ``dirty.KancaRuntime`` against the demo scene and connects a raw socket
client that speaks the same wire protocol.  It proves snapshot -> dirty ->
server actually produces the deltas the Godot client relies on.

    blender -b --factory-startup -P tests/blender/live_server.py
"""

from __future__ import annotations

import socket
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "blender_addon"))
sys.path.insert(0, str(ROOT / "demo" / "blender"))

import bpy  # noqa: E402

import build_demo_scene  # noqa: E402
from kanca import dirty, protocol as p  # noqa: E402


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


class Client(threading.Thread):
    def __init__(self, port: int) -> None:
        super().__init__(daemon=True, name="kanca-test-client")
        self.port = port
        self.failures: list[str] = []
        self.facts: dict[str, object] = {}

        self.hero_id = 0
        self.static_id = 0
        self.hello_ack = False
        self.welcome = False
        self.reset = False
        self.shots = 0
        self.light_rev = 0
        self.camera_rev = 0
        self.hero_trs_rev = 0
        self.hero_transforms = 0
        self.static_trs_rev = 0
        self.mesh_revs: list[int] = []
        self.mesh_vertices: list[int] = []
        self.clip_hashes: list[int] = []
        self.clip_samples: list[int] = []
        self.clip_name = ""
        self.clip_frame_start = 0
        self.lod_triangles = 0
        self.base_triangles = 0
        self.latest_base_triangles = 0
        self.pong = False
        self.mesh_before_node: list[int] = []
        self.seen_nodes: set[int] = set()
        self.done = threading.Event()

    # -- helpers -----------------------------------------------------------
    def check(self, condition: bool, message: str) -> None:
        if not condition:
            self.failures.append(message)

    def ack_entries(self) -> list[tuple[int, int, int]]:
        entries: dict[tuple[int, int], int] = {}
        entries[(self.hero_id, p.AckKind.MESH)] = max(self.mesh_revs or [0])
        entries[(self.hero_id, p.AckKind.TRANSFORM)] = self.hero_trs_rev
        if self.static_id:
            entries[(self.static_id, p.AckKind.TRANSFORM)] = self.static_trs_rev
        if self.hero_id:
            entries[(self.hero_id, p.AckKind.NODE)] = 1
        for node_id in self.seen_nodes:
            entries.setdefault((node_id, p.AckKind.NODE), 1)
        return [(nid, rev, kind) for (nid, kind), rev in entries.items() if rev > 0]

    # -- thread ------------------------------------------------------------
    def run(self) -> None:
        try:
            self._run()
        except Exception as exc:  # noqa: BLE001 - surface thread failures in main
            self.failures.append(f"{type(exc).__name__}: {exc}")
        finally:
            self.done.set()

    def _run(self) -> None:
        sock = socket.create_connection(("127.0.0.1", self.port), timeout=5.0)
        sock.settimeout(0.2)
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        decoder = p.FrameDecoder()
        started = time.monotonic()
        last_ack = 0.0
        pinged = False
        lod_sent = False
        target_mesh_rev = 0

        sock.sendall(p.encode_frame(p.Op.HELLO, 1, p.encode_hello("blender-live-test", 0, 1)))
        while time.monotonic() - started < 12.0:
            now = time.monotonic()
            try:
                data = sock.recv(65536)
            except socket.timeout:
                data = b""
            if data:
                for frame in decoder.feed(data):
                    self._handle(frame)

            if now - last_ack >= 0.1:
                last_ack = now
                sock.sendall(
                    p.encode_frame(p.Op.ACK, 2, p.encode_ack(0, self.ack_entries()))
                )
            if not pinged and now - started >= 3.5:
                pinged = True
                sock.sendall(p.encode_frame(p.Op.PING, 3, p.encode_ping(int(now * 1e6))))
            if not lod_sent and now - started >= 4.6 and self.hero_id and self.mesh_revs:
                lod_sent = True
                target_mesh_rev = self.mesh_revs[-1]
                sock.sendall(
                    p.encode_frame(p.Op.LOD_REQUEST, 4, p.encode_lod_request(self.hero_id, 1))
                )
            if (
                self.lod_triangles
                and self.pong
                and self.light_rev >= 2
                and self.camera_rev >= 2
                and len(set(self.clip_hashes)) >= 2
            ):
                break
        sock.close()
        self.facts.update(
            {
                "hero_id": self.hero_id,
                "shots": self.shots,
                "mesh_revs": self.mesh_revs,
                "mesh_vertices": self.mesh_vertices,
                "base_triangles": self.base_triangles,
                "lod_triangles": self.lod_triangles,
                "light_rev": self.light_rev,
                "camera_rev": self.camera_rev,
                "hero_trs_rev": self.hero_trs_rev,
                "hero_transforms": self.hero_transforms,
                "static_trs_rev": self.static_trs_rev,
                "clip_hashes": self.clip_hashes,
                "clip_samples": self.clip_samples,
                "clip_name": self.clip_name,
                "lod_base_rev": target_mesh_rev,
            }
        )

    def _handle(self, frame: p.Frame) -> None:
        if frame.opcode == p.Op.PONG:
            self.pong = True
            return
        if frame.opcode == p.Op.HELLO_ACK:
            fields = p.decode_hello_ack(frame.payload)
            self.hello_ack = True
            self.facts["fps"] = fields["fps"]
            self.facts["scene"] = fields["scene_name"]
            return
        if frame.opcode == p.Op.SCENE_RESET:
            self.reset = True
            return
        if frame.opcode == p.Op.WELCOME:
            self.welcome = True
            return
        if frame.opcode == p.Op.SHOTS:
            self.shots = len(p.decode_shots(frame.payload)["shots"])
            return

        fields = p.decode_message(frame.opcode, frame.payload)
        if not fields:
            return
        node_id = int(fields.get("node_id", 0))
        if frame.opcode == p.Op.NODE_UPSERT:
            self.seen_nodes.add(node_id)
            if fields["name"] == "Hero":
                self.hero_id = node_id
            elif fields["name"] == "Pillar_1":
                self.static_id = node_id
        elif frame.opcode == p.Op.TRANSFORM:
            if self.hero_id == 0:
                self.mesh_before_node.append(-1)
            if node_id == self.hero_id:
                self.hero_transforms += 1
                self.hero_trs_rev = max(self.hero_trs_rev, int(fields["new_rev"]))
            elif node_id == self.static_id:
                self.static_trs_rev = max(self.static_trs_rev, int(fields["new_rev"]))
        elif frame.opcode == p.Op.CLIP:
            if node_id == self.hero_id:
                self.clip_hashes.append(int(fields["action_hash"]))
                self.clip_samples.append(len(fields["samples"]))
                self.clip_name = str(fields["clip_name"])
                self.clip_frame_start = int(fields["frame_start"])
        elif frame.opcode == p.Op.MESH_REPLACE:
            if node_id not in self.seen_nodes:
                self.mesh_before_node.append(node_id)
            if node_id == self.hero_id:
                self.mesh_revs.append(int(fields["new_rev"]))
                self.mesh_vertices.append(len(fields["vertices"]))
                triangles = len(fields["indices"]) // 3
                if self.base_triangles == 0:
                    self.base_triangles = triangles
                self.latest_base_triangles = triangles
        elif frame.opcode == p.Op.LIGHT:
            self.light_rev = max(self.light_rev, int(fields["revision"]))
        elif frame.opcode == p.Op.CAMERA:
            self.camera_rev = max(self.camera_rev, int(fields["revision"]))
        elif frame.opcode == p.Op.LOD_VARIANT:
            if node_id == self.hero_id:
                self.lod_triangles = len(fields["indices"]) // 3


def bump_hero_key(hero: bpy.types.Object) -> None:
    """Change a key so the clip's action hash must change."""
    action = hero.animation_data.action
    channelbag = action.layers[0].strips[0].channelbag(hero.animation_data.action_slot)
    curve = channelbag.fcurves[2]
    curve.keyframe_points[1].co[1] += 2.0
    curve.update()


def main() -> int:
    scene = build_demo_scene.build()
    hero = bpy.data.objects["Hero"]
    pillar = bpy.data.objects["Pillar_1"]
    sun = bpy.data.objects["Sun"]
    wide = bpy.data.objects["CAM_Wide"]

    port = free_port()
    prefs = SimpleNamespace(host="127.0.0.1", port=port, tick_hz=30, mesh_hz=10, lod_ratio=0.35)
    runtime = dirty.KancaRuntime(scene, prefs)
    runtime.start()

    client = Client(port)
    client.start()

    started = time.monotonic()
    edits = [
        (1.8, "pillar_move"),
        (2.4, "sun_energy"),
        (3.0, "camera_lens"),
        (3.6, "hero_mesh"),
        (4.6, "hero_clip"),
    ]
    applied: set[str] = set()
    try:
        while time.monotonic() - started < 12.0 and not client.done.is_set():
            runtime.tick()
            elapsed = time.monotonic() - started
            for when, name in edits:
                if name in applied or elapsed < when:
                    continue
                applied.add(name)
                if name == "pillar_move":
                    # Static node: its TRANSFORM deltas must keep flowing.
                    pillar.location.z += 0.4
                elif name == "sun_energy":
                    sun.data.energy = 6.5
                elif name == "camera_lens":
                    wide.data.lens = 62.0
                elif name == "hero_mesh":
                    # Geometry change must be detected without help from a
                    # depsgraph handler: background mode runs no event loop.
                    modifier = hero.modifiers.new("SmokeSubdiv", "SUBSURF")
                    modifier.levels = 1
                    modifier.render_levels = 1
                elif name == "hero_clip":
                    bump_hero_key(hero)
            time.sleep(0.005)
    finally:
        client.join(timeout=5.0)
        runtime.stop()

    facts = client.facts
    failures = list(client.failures)
    if not client.hello_ack:
        failures.append("no HELLO_ACK")
    if not client.welcome:
        failures.append("no WELCOME")
    if client.shots != 4:
        failures.append(f"expected 4 shots, got {client.shots}")
    if not client.hero_id:
        failures.append("hero node never announced")
    if client.mesh_before_node:
        failures.append(f"MESH_REPLACE arrived before NODE_UPSERT for {client.mesh_before_node[:3]}")
    if client.light_rev < 2:
        failures.append(f"light revision did not advance (rev={client.light_rev})")
    if client.camera_rev < 2:
        failures.append(f"camera revision did not advance (rev={client.camera_rev})")
    if len(client.mesh_revs) < 2:
        failures.append(f"mesh revision did not advance: {client.mesh_revs}")
    if client.static_trs_rev < 2:
        failures.append(f"static transform did not advance (rev={client.static_trs_rev})")
    if not client.clip_hashes:
        failures.append("no CLIP received")
    elif len(set(client.clip_hashes)) < 2:
        failures.append(f"clip hash did not change after a keyframe edit: {client.clip_hashes}")
    if client.clip_name != "HeroAction":
        failures.append(f"unexpected clip name: {client.clip_name!r}")
    if client.clip_samples and client.clip_samples[0] != 96:
        failures.append(f"expected 96 clip samples, got {client.clip_samples[0]}")
    if client.hero_transforms > 1:
        failures.append(
            f"clip-driven hero also received {client.hero_transforms} TRANSFORM messages"
        )
    if not client.pong:
        failures.append("no PONG")
    if client.lod_triangles <= 0:
        failures.append("no LOD_VARIANT received")
    elif client.latest_base_triangles and client.lod_triangles >= client.latest_base_triangles:
        failures.append(
            "LOD did not reduce triangles: "
            f"{client.lod_triangles} >= {client.latest_base_triangles}"
            f" (mesh revisions {client.mesh_revs}, vertices {client.mesh_vertices})"
        )
    if facts.get("scene") != scene.name:
        failures.append(f"scene name mismatch: {facts.get('scene')}")

    if failures:
        print("KANCA_BLENDER_LIVE fail: " + "; ".join(failures), flush=True)
        return 2
    print(
        "KANCA_BLENDER_LIVE ok scene=%s shots=%d nodes=%d hero_tris=%d latest_tris=%d "
        "lod_tris=%d light_rev=%d camera_rev=%d mesh_revs=%s static_trs_rev=%d clip=%s "
        "samples=%s clip_hashes=%s hero_transforms=%d"
        % (
            facts["scene"], client.shots, len(client.seen_nodes), client.base_triangles,
            client.latest_base_triangles, client.lod_triangles, client.light_rev,
            client.camera_rev, client.mesh_revs,
            client.static_trs_rev, facts["clip_name"], facts["clip_samples"],
            [hex(h) for h in facts["clip_hashes"]], facts["hero_transforms"],
        ),
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
