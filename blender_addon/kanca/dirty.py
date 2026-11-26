"""Live sync engine.

The engine is deliberately main-thread-only.  Blender handlers mark work
dirty; a persistent timer drains network events, samples the scene, and
serializes updates into the server's queues.
"""

from __future__ import annotations

import queue
import random
import time
import traceback
import zlib
from dataclasses import dataclass, field
from typing import Any

import bpy

from . import anim
from . import blender_api as api
from . import lod
from . import protocol as p
from . import server
from . import snapshot

HISTORY_LIMIT = 64

# Sent when a mesh has no material, so a removed material replaces rather than
# leaves the previous look on the client.
MATERIAL_DEFAULT = {
    "base_color": (0.78, 0.79, 0.82, 1.0),
    "metallic": 0.0,
    "roughness": 0.75,
    "emission_color": (0.0, 0.0, 0.0),
    "emission_strength": 0.0,
}


@dataclass
class NodeState:
    node_id: int
    obj: bpy.types.Object
    parent_id: int
    node_type: int
    name: str
    revision: int = 1
    trs: tuple | None = None
    trs_rev: int = 0
    history: dict[int, tuple] = field(default_factory=dict)

    mesh: tuple | None = None
    mesh_hash: int = 0
    mesh_rev: int = 0
    mesh_sent: dict[int, int] = field(default_factory=dict)
    mesh_sent_at: dict[int, float] = field(default_factory=dict)
    mesh_dirty: bool = True
    last_mesh_check: float = 0.0
    geo_fingerprint: tuple | None = None

    light: dict | None = None
    light_rev: int = 0
    light_sent_at: dict[int, float] = field(default_factory=dict)

    camera: dict | None = None
    camera_rev: int = 0
    camera_sent_at: dict[int, float] = field(default_factory=dict)

    material: dict | None = None
    material_rev: int = 0
    material_sent_at: dict[int, float] = field(default_factory=dict)
    last_material_check: float = 0.0

    # Sampled animation and the hash last delivered to each client.  ``None``
    # means the object is not animated; a previously sent clip is then
    # retracted with an empty CLIP.
    clip: dict | None = None
    clip_hash: int = 0
    clip_fingerprint: int | None = None
    clip_sent: dict[int, int] = field(default_factory=dict)
    last_clip_check: float = 0.0

    transform_sent_at: dict[int, float] = field(default_factory=dict)
    lod_cache: dict[int, tuple] = field(default_factory=dict)
    lod_failed: set[int] = field(default_factory=set)

    #: Per-client dedupe/rate-limit tables are keyed by ``ClientConnection.key``.
    _PER_CLIENT_TABLES = (
        "mesh_sent",
        "mesh_sent_at",
        "light_sent_at",
        "camera_sent_at",
        "material_sent_at",
        "clip_sent",
        "transform_sent_at",
    )

    def forget_client(self, key: int) -> None:
        """Drop every trace of one client from this node's bookkeeping.

        Without it the per-client tables keep one entry per node for every
        client that ever connected, so a session with repeated reconnects (the
        30 minute soak) grows without bound.  Geometry itself (``lod_cache``)
        is client independent and stays.
        """
        for table in self._PER_CLIENT_TABLES:
            getattr(self, table).pop(key, None)


_RUNTIME: "KancaRuntime | None" = None


def get_runtime() -> "KancaRuntime | None":
    return _RUNTIME


def stop_runtime() -> None:
    global _RUNTIME
    if _RUNTIME is not None:
        try:
            _RUNTIME.stop()
        finally:
            _RUNTIME = None


class KancaRuntime:
    def __init__(self, scene: bpy.types.Scene, prefs: Any) -> None:
        self.scene = scene
        self.prefs = prefs
        self.host = str(getattr(prefs, "host", "127.0.0.1"))
        self.port = int(getattr(prefs, "port", 7777))
        self.tick_hz = int(getattr(prefs, "tick_hz", 30))
        self.mesh_hz = int(getattr(prefs, "mesh_hz", 10))
        self.lod_ratio = float(getattr(prefs, "lod_ratio", lod.DEFAULT_RATIOS[1]))
        # Both reduced levels are decimated from the full mesh, not from each
        # other, so LOD2 never inherits LOD1's collapse artefacts.
        lod2 = float(getattr(prefs, "lod2_ratio", lod.DEFAULT_RATIOS[2]))
        self.lod_ratios = {1: self.lod_ratio, 2: min(lod2, self.lod_ratio)}

        self.server = server.KancaServer(self.host, self.port, log=self.log)
        self.nodes: dict[int, NodeState] = {}
        self.order: list[int] = []
        self.generation = random.getrandbits(32) or 1
        self.running = False
        self.building_lod = False

        self._scanning = False
        self._timer = None
        self._depsgraph_handler = None
        self._frame_handler = None
        self._last_scan = 0.0
        self._last_time_sync = 0.0
        self._last_playstate = 0.0
        self._last_shots_check = 0.0
        self._shots_hash = -1
        self._shots_payload = b""
        self._shots_list: list[dict[str, Any]] = []
        self._playstate_hash = ""
        self.log_lines: list[str] = []

    # -- lifecycle ---------------------------------------------------------

    def start(self) -> None:
        global _RUNTIME
        if self.running:
            return
        self.server.start()
        self.running = True
        self._scan_registry(initial=True)
        self._depsgraph_handler = self._on_depsgraph
        self._frame_handler = self._on_frame_change
        bpy.app.handlers.depsgraph_update_post.append(self._depsgraph_handler)
        bpy.app.handlers.frame_change_post.append(self._frame_handler)
        self._timer = self._timer_callback
        bpy.app.timers.register(self._timer, first_interval=0.0, persistent=True)
        _RUNTIME = self
        self.log(f"listening on {self.host}:{self.port} (generation {self.generation})")

    def stop(self) -> None:
        global _RUNTIME
        if not self.running:
            return
        self.running = False
        if self._timer is not None:
            try:
                bpy.app.timers.unregister(self._timer)
            except Exception:  # noqa: BLE001 - timer may already be gone
                pass
            self._timer = None
        if self._depsgraph_handler is not None:
            try:
                bpy.app.handlers.depsgraph_update_post.remove(self._depsgraph_handler)
            except ValueError:
                pass
            self._depsgraph_handler = None
        if self._frame_handler is not None:
            try:
                bpy.app.handlers.frame_change_post.remove(self._frame_handler)
            except ValueError:
                pass
            self._frame_handler = None
        self.server.stop()
        self.nodes.clear()
        self.order.clear()
        self.log("stopped")
        if _RUNTIME is self:
            _RUNTIME = None

    def log(self, message: str) -> None:
        line = f"[Kanca] {message}"
        print(line)
        self.log_lines.append(line)
        if len(self.log_lines) > 12:
            del self.log_lines[:-12]

    # -- Blender handlers --------------------------------------------------

    def _on_depsgraph(self, scene: bpy.types.Scene, depsgraph: bpy.types.Depsgraph) -> None:
        if self.building_lod or self._scanning:
            return
        # ``Object.is_updated_geometry`` was removed in Blender 5.2.  The
        # depsgraph update list names the IDs that changed; over-marking is
        # harmless because the mesh hash still filters no-op samples.
        updated: set[int] = set()
        for entry in getattr(depsgraph, "updates", ()):
            try:
                updated.add(int(entry[0].as_pointer()))
            except (AttributeError, TypeError, ValueError):
                continue
        if not updated:
            return
        for node in self.nodes.values():
            obj = node.obj
            try:
                if obj.as_pointer() in updated:
                    node.mesh_dirty = True
                    continue
                data = obj.data
                if data is not None and data.as_pointer() in updated:
                    node.mesh_dirty = True
            except ReferenceError:
                continue

    def _on_frame_change(self, *args: Any) -> None:
        # Animation can move any mesh, so every mesh is re-hashed at the
        # mesh_hz limit; unchanged hashes are not sent.
        for node in self.nodes.values():
            if node.node_type == p.NodeType.MESH:
                node.mesh_dirty = True

    @staticmethod
    def _geometry_fingerprint(obj: bpy.types.Object) -> tuple:
        """O(1) structural fingerprint, independent of Blender update flags.

        Catches modifier stack changes, datablock swaps, and topology edits
        that change counts.  Vertex-only edits rely on the depsgraph handler.
        """
        data = obj.data
        if data is None:
            return (0, 0, 0, 0)
        return (
            int(data.as_pointer()),
            len(getattr(data, "vertices", ())),
            len(getattr(data, "polygons", ())),
            len(obj.modifiers),
        )

    def _timer_callback(self) -> float | None:
        if not self.running:
            return None
        started = time.perf_counter()
        try:
            self.tick()
        except Exception:  # noqa: BLE001 - never let the timer die
            self.log("tick error:\n" + traceback.format_exc())
        elapsed = time.perf_counter() - started
        interval = 1.0 / max(5, self.tick_hz)
        # If a tick overruns, do not pile up work; Blender calls us again.
        return max(0.001, interval - elapsed)

    # -- tick --------------------------------------------------------------

    def tick(self) -> None:
        now = time.monotonic()
        self._drain_events()
        self._drain_lod_requests()

        if now - self._last_scan >= 0.25:
            self._scan_registry(initial=False)
            self._last_scan = now

        self._update_content(now)
        self._retransmit(now)

        if now - self._last_time_sync >= 0.1:
            self._last_time_sync = now
            if self.server.client_count:
                sync = api.time_sync(self.scene)
                self.server.broadcast(
                    p.Op.TIME_SYNC,
                    p.encode_time_sync(
                        sync["time_s"], sync["frame"], sync["speed"], sync["playing"]
                    ),
                )

        if now - self._last_playstate >= 0.2:
            self._last_playstate = now
            state = api.playstate(self.scene)
            key = repr(state)
            if key != self._playstate_hash:
                self._playstate_hash = key
                self.server.broadcast(
                    p.Op.PLAYSTATE,
                    p.encode_playstate(
                        state["playing"], state["frame_start"], state["frame_end"]
                    ),
                )

        if now - self._last_shots_check >= 0.5:
            self._last_shots_check = now
            self._send_shots_if_changed()

    # -- network events ----------------------------------------------------

    def _drain_events(self) -> None:
        while True:
            try:
                kind, client, data = self.server.events.get_nowait()
            except queue.Empty:
                return
            if kind == "hello":
                self._handle_hello(client, data)
            elif kind == "connected":
                self.log(f"client connected: {client.addr}")
            elif kind == "disconnected":
                self.log(f"client disconnected: {client.addr}")
                self._forget_client(client.key)

    def _forget_client(self, key: int) -> None:
        """Release the per-client bookkeeping of a client that went away."""
        for node in self.nodes.values():
            node.forget_client(key)

    def _handle_hello(self, client: server.ClientConnection, hello: dict[str, Any]) -> None:
        proto_min = int(hello.get("proto_min", 0))
        proto_max = int(hello.get("proto_max", 0))
        target = (p.VERSION[0] << 8) | p.VERSION[1]
        if not (proto_min <= target <= proto_max):
            self.server.send_error(client, p.ErrorCode.PROTO_MAJOR, f"protocol {target} not supported")
            client.close()
            return

        client.hello = hello
        version = (p.VERSION[0] << 8) | p.VERSION[1]
        self.server.send(
            client,
            p.Op.HELLO_ACK,
            p.encode_hello_ack(
                version,
                self.generation,
                api.scene_fps(self.scene),
                self.scene.name,
                len(self.nodes),
            ),
        )

        last_generation = int(hello.get("last_generation", 0))
        if last_generation != self.generation:
            self.server.send(client, p.Op.SCENE_RESET, p.encode_scene_reset(self.generation))

        self._send_shots_if_changed(force=True)
        self.server.send(
            client,
            p.Op.WELCOME,
            p.encode_welcome(
                self.generation,
                len(self._shots_list),
                sum(1 for node in self.nodes.values() if node.clip is not None),
            ),
        )
        self._send_full_state(client)
        self.log(f"handshake complete with {client.addr}")

    def _send_full_state(self, client: server.ClientConnection) -> None:
        now = time.monotonic()
        # 1. Registry first, parents before children.
        for node_id in self.order:
            node = self.nodes.get(node_id)
            if node is None:
                continue
            self.server.send(
                client,
                p.Op.NODE_UPSERT,
                p.encode_node_upsert(
                    node.node_id, node.parent_id, node.node_type, node.name, node.revision
                ),
            )
        # 2. Full transforms (base_rev = 0).
        for node_id in self.order:
            node = self.nodes.get(node_id)
            if node is None or node.trs is None:
                continue
            self.server.send(
                client,
                p.Op.TRANSFORM,
                p.encode_transform(node.node_id, 0, node.trs_rev, node.trs[0], node.trs[1], node.trs[2]),
            )
            node.transform_sent_at[client.key] = now
        # 3. Geometry / light / camera payloads.
        for node_id in self.order:
            node = self.nodes.get(node_id)
            if node is None:
                continue
            self._send_mesh(node, client, now, force=True)
            self._send_light(node, client, now)
            self._send_camera(node, client, now)
            self._send_material(node, client, now)
            self._send_clip(node, client)
        # 4. Time and cut list.
        if self._shots_payload:
            self.server.send(client, p.Op.SHOTS, self._shots_payload)
        sync = api.time_sync(self.scene)
        self.server.send(
            client,
            p.Op.TIME_SYNC,
            p.encode_time_sync(sync["time_s"], sync["frame"], sync["speed"], sync["playing"]),
        )
        state = api.playstate(self.scene)
        self.server.send(
            client,
            p.Op.PLAYSTATE,
            p.encode_playstate(state["playing"], state["frame_start"], state["frame_end"]),
        )

    def _drain_lod_requests(self) -> None:
        for _ in range(2):
            try:
                client, node_id, level = self.server.lod_requests.get_nowait()
            except queue.Empty:
                return
            node = self.nodes.get(node_id)
            if node is None or node.mesh is None:
                continue
            level = max(1, min(int(level), lod.MAX_LEVEL))
            if level in node.lod_failed:
                # Known-impossible for this geometry, but still answer:
                # a client that connected later has no memory of the
                # earlier reply and would retry until its timeout, forever.
                self._send_unavailable(client, node, level)
                continue
            variant = node.lod_cache.get(level)
            if variant is None:
                self.building_lod = True
                try:
                    depsgraph = bpy.context.evaluated_depsgraph_get()
                    built = lod.build_decimated(
                        self.scene, node.obj, depsgraph, self.lod_ratios[level]
                    )
                except Exception:  # noqa: BLE001 - a failed LOD must not kill sync
                    self.log("LOD build failed:\n" + traceback.format_exc())
                    built = None
                finally:
                    self.building_lod = False
                if built is None:
                    node.lod_failed.add(level)
                    self.log(f"LOD{level} unavailable for {node.name}")
                    self._send_unavailable(client, node, level)
                    continue
                vertices, normals, indices, topology_hash = built
                variant = (vertices, normals, indices, topology_hash, node.mesh_rev)
                node.lod_cache[level] = variant
                stats = lod.stats(node.mesh[2], indices)
                self.log(
                    f"LOD{level} {node.name}: {stats['original_triangles']} -> "
                    f"{stats['lod_triangles']} triangles ({stats['reduction'] * 100:.1f}%)"
                )
            vertices, normals, indices, topology_hash, base_rev = variant
            self.server.send(
                client,
                p.Op.LOD_VARIANT,
                p.encode_lod_variant(
                    node_id, level, base_rev, topology_hash, vertices, normals, indices
                ),
                bulk=True,
            )

    # -- registry ----------------------------------------------------------

    def _send_unavailable(
        self, client: server.ClientConnection, node: NodeState, level: int
    ) -> None:
        """Answer "this geometry has no reduced level".

        An empty variant is the protocol's "unavailable" reply.  It is sent for
        every request, not just the first one: the fact is cached per node, but
        the answer belongs to each client session separately.  Suppressing the
        repeat reply left a reconnecting client waiting out its 3 s timeout and
        retrying forever.
        """
        self.server.send(
            client,
            p.Op.LOD_VARIANT,
            p.encode_lod_variant(node.node_id, level, node.mesh_rev, 0, [], None, []),
            bulk=True,
        )

    def _scan_registry(self, initial: bool) -> None:
        self._scanning = True
        try:
            infos = snapshot.scan(self.scene)
        finally:
            self._scanning = False

        removed = [node_id for node_id in self.nodes if node_id not in infos]
        for node_id in removed:
            self.server.broadcast(p.Op.NODE_REMOVE, p.encode_node_remove(node_id))
            del self.nodes[node_id]

        for node_id, info in infos.items():
            node = self.nodes.get(node_id)
            if node is None:
                node = NodeState(
                    node_id=node_id,
                    obj=info.obj,
                    parent_id=info.parent_id,
                    node_type=info.node_type,
                    name=info.name,
                    trs=info.trs,
                    trs_rev=1,
                )
                node.history[1] = info.trs
                self.nodes[node_id] = node
                self._extract_content(node)
                node.mesh_rev = node.revision if node.mesh is not None else 0
                node.light_rev = node.revision if node.light is not None else 0
                node.camera_rev = node.revision if node.camera is not None else 0
                node.material_rev = node.revision if node.material is not None else 0
                self._announce(node)
                continue

            meta_changed = (
                node.parent_id != info.parent_id
                or node.node_type != info.node_type
                or node.name != info.name
            )
            node.obj = info.obj
            if meta_changed:
                node.parent_id = info.parent_id
                node.node_type = info.node_type
                node.name = info.name
                node.revision += 1
                self._announce(node)
            self._set_transform(node, info.trs)

        self.order = [
            node_id
            for node_id, info in sorted(
                infos.items(),
                key=lambda item: (snapshot.depth(item[1].obj), item[1].obj.name),
            )
        ]

        if initial:
            self._send_shots_if_changed(force=True)
            self.log(f"scene scan: {len(self.nodes)} nodes")

    def _extract_content(self, node: NodeState) -> None:
        depsgraph = bpy.context.evaluated_depsgraph_get()
        try:
            if node.node_type == p.NodeType.MESH:
                vertices, normals, indices = api.mesh_data(node.obj, depsgraph)
                node.mesh = (vertices, normals, indices)
                node.mesh_hash = api.mesh_hash(vertices, indices)
                node.mesh_dirty = False
                node.geo_fingerprint = self._geometry_fingerprint(node.obj)
                node.material = api.material_data(node.obj) or MATERIAL_DEFAULT
            elif node.node_type == p.NodeType.LIGHT:
                node.light = api.light_data(node.obj)
            elif node.node_type == p.NodeType.CAMERA:
                node.camera = api.camera_data(node.obj, self.scene)
        except ReferenceError:
            node.mesh = None
        self._refresh_clip(node)

    def _announce(self, node: NodeState) -> None:
        self.server.broadcast(
            p.Op.NODE_UPSERT,
            p.encode_node_upsert(
                node.node_id, node.parent_id, node.node_type, node.name, node.revision
            ),
        )

    # -- content updates ---------------------------------------------------

    def _set_transform(self, node: NodeState, trs: tuple) -> None:
        if node.trs is not None and node.trs == trs:
            return
        node.revision += 1
        node.trs = trs
        node.trs_rev = node.revision
        node.history[node.revision] = trs
        if len(node.history) > HISTORY_LIMIT:
            for old in sorted(node.history)[: len(node.history) - HISTORY_LIMIT]:
                del node.history[old]

    def _refresh_clip(self, node: NodeState) -> None:
        """Re-sample a node's animation when its keyframes changed.

        ``anim.fingerprint`` is O(keyframes) and runs at ~2 Hz, so this never
        samples the full clip unless something actually changed.
        """
        try:
            fingerprint = anim.fingerprint(node.obj, self.scene)
        except ReferenceError:
            node.clip = None
            node.clip_hash = 0
            node.clip_fingerprint = None
            return
        if fingerprint == node.clip_fingerprint:
            return
        node.clip_fingerprint = fingerprint
        node.clip = anim.extract(node.obj, self.scene)
        node.clip_hash = node.clip["action_hash"] if node.clip else 0

    def _update_content(self, now: float) -> None:
        depsgraph = bpy.context.evaluated_depsgraph_get()
        mesh_interval = 1.0 / max(1, self.mesh_hz)
        clip_interval = 0.5
        for node in list(self.nodes.values()):
            try:
                obj = node.obj
                if not obj.name:
                    continue
                if now - node.last_clip_check >= clip_interval:
                    node.last_clip_check = now
                    self._refresh_clip(node)
                self._set_transform(node, api.local_trs(obj))
                if node.node_type == p.NodeType.MESH:
                    if now - node.last_material_check >= mesh_interval:
                        node.last_material_check = now
                        material = api.material_data(obj) or MATERIAL_DEFAULT
                        if material != node.material:
                            node.material = material
                            node.revision += 1
                            node.material_rev = node.revision
                    fingerprint = self._geometry_fingerprint(obj)
                    if fingerprint != node.geo_fingerprint:
                        node.geo_fingerprint = fingerprint
                        node.mesh_dirty = True
                    if not node.mesh_dirty:
                        continue
                    if now - node.last_mesh_check < mesh_interval:
                        continue
                    node.last_mesh_check = now
                    node.mesh_dirty = False
                    vertices, normals, indices = api.mesh_data(obj, depsgraph)
                    digest = api.mesh_hash(vertices, indices)
                    if digest != node.mesh_hash or node.mesh is None:
                        node.mesh = (vertices, normals, indices)
                        node.mesh_hash = digest
                        node.geo_fingerprint = self._geometry_fingerprint(obj)
                        node.revision += 1
                        node.mesh_rev = node.revision
                        node.lod_cache.clear()
                        node.lod_failed.clear()
                elif node.node_type == p.NodeType.LIGHT:
                    data = api.light_data(obj)
                    if data != node.light:
                        node.light = data
                        node.revision += 1
                        node.light_rev = node.revision
                elif node.node_type == p.NodeType.CAMERA:
                    data = api.camera_data(obj, self.scene)
                    if data != node.camera:
                        node.camera = data
                        node.revision += 1
                        node.camera_rev = node.revision
            except ReferenceError:
                continue

    # -- outbound ----------------------------------------------------------

    def _retransmit(self, now: float) -> None:
        clients = self.server.snapshot_clients()
        if not clients:
            return
        for client in clients:
            if client.hello is None:
                continue
            for node_id in self.order:
                node = self.nodes.get(node_id)
                if node is None:
                    continue
                self._send_transform(node, client, now)
                self._send_clip(node, client)
                self._send_mesh(node, client, now)
                self._send_light(node, client, now)
                self._send_camera(node, client, now)
                self._send_material(node, client, now)

    def _send_transform(
        self, node: NodeState, client: server.ClientConnection, now: float
    ) -> None:
        if node.trs is None:
            return
        # A clip owns the node's local TRS on the client.  Sending live
        # transforms too would fight the AnimationPlayer between seeks.
        if node.clip is not None:
            return
        acked = client.acked.get((node.node_id, p.AckKind.TRANSFORM), 0)
        if acked >= node.trs_rev:
            return
        last = node.transform_sent_at.get(client.key, 0.0)
        if now - last < 0.02:
            return

        if acked == 0 or acked not in node.history:
            payload = p.encode_transform(
                node.node_id, 0, node.trs_rev, node.trs[0], node.trs[1], node.trs[2]
            )
        else:
            base = node.history[acked]
            position = base[0] != node.trs[0]
            rotation = base[1] != node.trs[1]
            scale = base[2] != node.trs[2]
            if not (position or rotation or scale):
                return
            payload = p.encode_transform(
                node.node_id,
                acked,
                node.trs_rev,
                node.trs[0] if position else None,
                node.trs[1] if rotation else None,
                node.trs[2] if scale else None,
            )

        self.server.send(client, p.Op.TRANSFORM, payload)
        node.transform_sent_at[client.key] = now

    def _send_clip(self, node: NodeState, client: server.ClientConnection) -> None:
        """Send a clip once per client until its hash changes.

        Clips go on the control queue: they are rare, bounded, and a node
        without one has no transform stream at all (see ``_send_transform``).
        """
        sent = node.clip_sent.get(client.key)
        if node.clip is None:
            if sent is None or sent == 0:
                return
            self.server.send(
                client,
                p.Op.CLIP,
                p.encode_clip(node.node_id, "", 0, api.scene_fps(self.scene), 0, 0, []),
            )
            node.clip_sent[client.key] = 0
            return
        if sent == node.clip_hash:
            return
        clip = node.clip
        self.server.send(
            client,
            p.Op.CLIP,
            p.encode_clip(
                node.node_id,
                clip["name"],
                clip["action_hash"],
                clip["fps"],
                clip["frame_start"],
                clip["frame_end"],
                clip["samples"],
            ),
        )
        node.clip_sent[client.key] = node.clip_hash

    def _send_mesh(
        self,
        node: NodeState,
        client: server.ClientConnection,
        now: float,
        force: bool = False,
    ) -> None:
        if node.mesh is None or node.mesh_rev == 0:
            return
        acked = client.acked.get((node.node_id, p.AckKind.MESH), 0)
        if not force and acked >= node.mesh_rev:
            return
        last = node.mesh_sent_at.get(client.key, 0.0)
        if not force and now - last < 1.0 / max(1, self.mesh_hz):
            return
        # Resend if the ACK for the last send has not arrived after 2 s.
        if not force and node.mesh_sent.get(client.key, 0) >= node.mesh_rev and now - last < 2.0:
            return
        vertices, normals, indices = node.mesh
        self.server.send(
            client,
            p.Op.MESH_REPLACE,
            p.encode_mesh_replace(
                node.node_id,
                acked,
                node.mesh_rev,
                node.mesh_hash,
                vertices,
                normals,
                indices,
            ),
            bulk=True,
        )
        node.mesh_sent[client.key] = node.mesh_rev
        node.mesh_sent_at[client.key] = now

    def _send_light(
        self, node: NodeState, client: server.ClientConnection, now: float
    ) -> None:
        if node.light is None or node.light_rev == 0:
            return
        acked = client.acked.get((node.node_id, p.AckKind.LIGHT), 0)
        if acked >= node.light_rev:
            return
        last = node.light_sent_at.get(client.key, 0.0)
        if now - last < 0.1:
            return
        self.server.send(
            client,
            p.Op.LIGHT,
            p.encode_light(node.node_id, node.light_rev, **node.light),
        )
        node.light_sent_at[client.key] = now

    def _send_camera(
        self, node: NodeState, client: server.ClientConnection, now: float
    ) -> None:
        if node.camera is None or node.camera_rev == 0:
            return
        acked = client.acked.get((node.node_id, p.AckKind.CAMERA), 0)
        if acked >= node.camera_rev:
            return
        last = node.camera_sent_at.get(client.key, 0.0)
        if now - last < 0.1:
            return
        self.server.send(
            client,
            p.Op.CAMERA,
            p.encode_camera(node.node_id, node.camera_rev, **node.camera),
        )
        node.camera_sent_at[client.key] = now

    def _send_material(
        self, node: NodeState, client: server.ClientConnection, now: float
    ) -> None:
        if node.material is None or node.material_rev == 0:
            return
        acked = client.acked.get((node.node_id, p.AckKind.MATERIAL), 0)
        if acked >= node.material_rev:
            return
        last = node.material_sent_at.get(client.key, 0.0)
        if now - last < 0.1:
            return
        self.server.send(
            client,
            p.Op.MATERIAL,
            p.encode_material(node.node_id, node.material_rev, **node.material),
        )
        node.material_sent_at[client.key] = now

    # -- shots -------------------------------------------------------------

    def _collect_shots(self) -> list[dict[str, Any]]:
        by_name = {node.name: node_id for node_id, node in self.nodes.items()}
        shots = []
        for shot in api.scene_shots(self.scene):
            camera_id = by_name.get(shot["camera"].name)
            if camera_id is None:
                continue
            shots.append(
                {
                    "frame": int(shot["frame"]),
                    "time_s": float(shot["time_s"]),
                    "camera_id": int(camera_id),
                    "name": str(shot["name"]),
                }
            )
        return shots

    def _send_shots_if_changed(self, force: bool = False) -> None:
        shots = self._collect_shots()
        payload = p.encode_shots(shots)
        digest = zlib.crc32(payload)
        if not force and digest == self._shots_hash:
            return
        self._shots_hash = digest
        self._shots_payload = payload
        self._shots_list = shots
        self.server.broadcast(p.Op.SHOTS, payload)

    def send_shots(self, force: bool = True) -> None:
        self._send_shots_if_changed(force=force)
        self.log(f"shots: {len(self._shots_list)}")

    # -- UI ----------------------------------------------------------------

    def status(self) -> dict[str, Any]:
        return {
            "running": self.running,
            "host": self.host,
            "port": self.port,
            "clients": self.server.client_count,
            "nodes": len(self.nodes),
            "shots": len(self._shots_list),
            "clips": sum(1 for node in self.nodes.values() if node.clip is not None),
            "bytes": self.server.bytes_sent,
            "frames": self.server.frames_sent,
            "generation": self.generation,
            "log": list(self.log_lines[-4:]),
        }
