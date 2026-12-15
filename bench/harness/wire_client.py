"""Protocol client for the harness.

It does the minimum a real client must do — handshake, acknowledge, ping — and
records what arrives with ``time.monotonic()`` timestamps.  On Linux that clock
is system wide, so a timestamp taken here is directly comparable with one taken
inside the Blender process.

The ``.gd`` client is the reference; this one exists because a measurement
harness must be able to watch the wire without a renderer in the way.
"""

from __future__ import annotations

import importlib.util
import select
import socket
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load_protocol():
    """Load ``protocol.py`` without importing the ``kanca`` package (it needs bpy)."""
    path = ROOT / "blender_addon" / "kanca" / "protocol.py"
    spec = importlib.util.spec_from_file_location("kanca_protocol_bench", path)
    module = importlib.util.module_from_spec(spec)
    # dataclasses look their module up in sys.modules while building the class.
    sys.modules["kanca_protocol_bench"] = module
    spec.loader.exec_module(module)
    return module


p = _load_protocol()

ACK_KIND = {
    p.Op.NODE_UPSERT: p.AckKind.NODE,
    p.Op.TRANSFORM: p.AckKind.TRANSFORM,
    p.Op.MESH_REPLACE: p.AckKind.MESH,
    p.Op.LIGHT: p.AckKind.LIGHT,
    p.Op.CAMERA: p.AckKind.CAMERA,
    p.Op.MATERIAL: p.AckKind.MATERIAL,
}


class HarnessClient:
    """Connects, acknowledges everything, and keeps a record of the traffic."""

    ACK_INTERVAL = 0.05
    PING_INTERVAL = 1.0

    def __init__(
        self,
        host: str,
        port: int,
        client_uuid: str = "kanca-bench",
        ack_interval: float = ACK_INTERVAL,
    ) -> None:
        self.host = host
        self.port = port
        self.client_uuid = client_uuid
        #: The Godot client acknowledges every 50 ms; the harness can tighten
        #: that to see how much of the latency is the ack round trip.
        self.ack_interval = ack_interval
        self.sock: socket.socket | None = None
        self.decoder = None
        self.connected_at = 0.0
        self.welcome_at = 0.0
        self.bytes_total = 0
        self.bytes_by_op: dict[int, int] = {}
        self.frames_by_op: dict[int, int] = {}
        self.snapshot_bytes = 0
        self.transforms: list[tuple[float, int, list[float] | None]] = []
        self.rtts: list[float] = []
        self.transforms_by_node: dict[int, int] = {}
        #: node_id -> {"bytes": ..., "triangles": ...} for the full-resolution mesh
        #: and for the reduced variant, recorded once per node (retransmissions
        #: would otherwise be counted twice).
        self.meshes: dict[int, dict] = {}
        self.variants: dict[int, dict] = {}
        self._acked: dict[tuple[int, int], int] = {}
        self._pending: list[tuple[int, int, int]] = []
        self._last_ack = 0.0
        self._last_ping = 0.0
        self._seq = 0
        self._last_seq = 0

    # -- lifecycle --------------------------------------------------------

    def connect(self) -> None:
        self.sock = socket.create_connection((self.host, self.port), timeout=5.0)
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.sock.setblocking(False)
        self.decoder = p.FrameDecoder()
        self.connected_at = time.monotonic()
        self._send(p.Op.HELLO, p.encode_hello(self.client_uuid, 0, 0))

    def close(self) -> None:
        if self.sock is not None:
            try:
                self.sock.close()
            except OSError:
                pass
        self.sock = None

    # -- pumping ----------------------------------------------------------

    def pump(self, timeout: float = 0.002) -> int:
        """Read whatever is available and answer it.  Returns frames handled."""
        if self.sock is None:
            return 0
        handled = 0
        ready, _, _ = select.select([self.sock], [], [], timeout)
        if ready:
            try:
                data = self.sock.recv(1 << 16)
            except (BlockingIOError, InterruptedError):
                data = b""
            if data:
                now = time.monotonic()
                self.bytes_total += len(data)
                for frame in self.decoder.feed(data):
                    handled += 1
                    self._last_seq = int(frame.seq)
                    self.bytes_by_op[frame.opcode] = self.bytes_by_op.get(frame.opcode, 0) + len(frame.payload) + 10
                    self.frames_by_op[frame.opcode] = self.frames_by_op.get(frame.opcode, 0) + 1
                    self._handle(frame, now)
        now = time.monotonic()
        if self._pending and now - self._last_ack >= self.ack_interval:
            self._flush_acks(now)
        if now - self._last_ping >= self.PING_INTERVAL:
            self._last_ping = now
            self._send(p.Op.PING, p.encode_ping(int(now * 1e6)))
        return handled

    # -- frame handling ---------------------------------------------------

    def _handle(self, frame, now: float) -> None:
        opcode = frame.opcode
        if opcode == p.Op.WELCOME:
            # WELCOME is the *start* marker: the full state follows it (see
            # docs/protocol.md 3.3).  The snapshot size is therefore measured by
            # waiting for the burst to go quiet, not by this frame.
            self.welcome_at = now
            return
        if opcode == p.Op.TRANSFORM:
            fields = p.decode_transform(frame.payload)
            node_id = int(fields["node_id"])
            self.transforms.append((now, node_id, fields.get("position")))
            self.transforms_by_node[node_id] = self.transforms_by_node.get(node_id, 0) + 1
            self._queue_ack(node_id, int(fields["new_rev"]), p.AckKind.TRANSFORM)
            return
        if opcode == p.Op.PONG:
            fields = p.decode_pong(frame.payload)
            rtt = now - int(fields["client_us"]) / 1e6
            if 0.0 <= rtt < 5.0:
                self.rtts.append(rtt)
            return
        if opcode == p.Op.MESH_REPLACE:
            fields = p.decode_mesh_replace(frame.payload)
            node_id = int(fields["node_id"])
            if node_id not in self.meshes:
                self.meshes[node_id] = {
                    "bytes": len(frame.payload) + 10,
                    "triangles": len(fields.get("indices") or []) // 3,
                    "vertices": len(fields.get("vertices") or []),
                }
        elif opcode == p.Op.LOD_VARIANT:
            fields = p.decode_lod_variant(frame.payload)
            node_id = int(fields["node_id"])
            self.variants[node_id] = {
                "bytes": len(frame.payload) + 10,
                "triangles": len(fields.get("indices") or []) // 3,
                "vertices": len(fields.get("vertices") or []),
            }
            return
        kind = ACK_KIND.get(opcode)
        if kind is None:
            return
        fields = p.decode_message(opcode, frame.payload)
        if not isinstance(fields, dict) or "node_id" not in fields:
            return
        revision = int(fields.get("new_rev", fields.get("revision", 0)))
        self._queue_ack(int(fields["node_id"]), revision, kind)

    def _queue_ack(self, node_id: int, revision: int, kind: int) -> None:
        if revision <= 0:
            return
        key = (node_id, int(kind))
        if self._acked.get(key, 0) >= revision:
            return
        self._acked[key] = revision
        self._pending.append((node_id, revision, int(kind)))

    def _flush_acks(self, now: float) -> None:
        entries, self._pending = self._pending, []
        self._last_ack = now
        self._send(p.Op.ACK, p.encode_ack(self._last_server_seq(), entries))

    def _last_server_seq(self) -> int:
        return self._last_seq

    def _send(self, opcode: int, payload: bytes) -> None:
        if self.sock is None:
            return
        self._seq = (self._seq + 1) & 0xFFFFFFFF
        try:
            self.sock.sendall(p.encode_frame(opcode, self._seq, payload))
        except OSError:
            self.sock = None

    def pump_until_idle(self, quiet: float = 0.15, timeout: float = 10.0) -> int:
        """Pump until no new bytes arrive for ``quiet`` seconds.

        The server sends the full scene as one burst after ``WELCOME``; there is
        no explicit end marker, so the end of the burst is defined as silence.
        """
        deadline = time.monotonic() + timeout
        idle_since = time.monotonic()
        while time.monotonic() < deadline:
            before = self.bytes_total
            self.pump(0.002)
            now = time.monotonic()
            if self.bytes_total != before:
                idle_since = now
                continue
            if now - idle_since >= quiet:
                break
        self.snapshot_bytes = self.bytes_total
        return self.snapshot_bytes

    def request_lod(self, node_id: int, level: int = 1) -> None:
        self._send(p.Op.LOD_REQUEST, p.encode_lod_request(node_id, level))

    def opcode_breakdown(self) -> str:
        parts = []
        for opcode, size in sorted(self.bytes_by_op.items(), key=lambda item: -item[1]):
            if not size:
                continue
            name = p.Op(opcode).name if opcode in p.Op._value2member_map_ else str(opcode)
            parts.append(f"{name}:{size}")
        return " ".join(parts)

    # -- reporting --------------------------------------------------------

    def rtt_ms(self) -> float:
        if not self.rtts:
            return 0.0
        return 1000.0 * sorted(self.rtts)[len(self.rtts) // 2]

    def bytes_since(self, mark: int) -> int:
        return self.bytes_total - mark
