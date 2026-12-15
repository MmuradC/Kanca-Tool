"""Threaded TCP server.

Threading contract:
  * ``bpy`` is only touched on the main thread by ``dirty.KancaRuntime``.
  * Reader threads decode frames and push events into ``events`` / ``lod_requests``.
  * Writer threads only write bytes to sockets.
  * The Blender timer drains the queues and calls ``send`` / ``broadcast``.
"""

from __future__ import annotations

import queue
import socket
import threading
import time
from typing import Any, Callable

try:  # normal package import inside Blender
    from . import protocol as p
except ImportError:  # loaded as a top-level module by the integration tests
    import protocol as p

#: u32 len + u16 op + u32 seq: what every frame carries on top of its payload.
FRAME_OVERHEAD = 10


class ClientConnection:
    def __init__(self, sock: socket.socket, addr: tuple[str, int], server: "KancaServer", key: int) -> None:
        self.sock = sock
        self.addr = addr
        self.server = server
        self.key = key
        self.hello: dict[str, Any] | None = None
        # (node_id, AckKind) -> highest revision the client has applied.
        self.acked: dict[tuple[int, int], int] = {}
        self.acked_seq = 0
        self.connected_at = time.monotonic()
        self.last_seen = time.monotonic()
        self.bytes_sent = 0
        self.frames_sent = 0
        self.dropped_bulk = 0
        self.dropped_control = 0

        self.control: queue.Queue[tuple[int, bytes]] = queue.Queue(maxsize=2048)
        self.bulk: queue.Queue[tuple[int, bytes]] = queue.Queue(maxsize=64)
        self.stop_event = threading.Event()
        self._closed = False
        self._close_lock = threading.Lock()
        self._seq = 0
        self._seq_lock = threading.Lock()
        # Global enqueue order across both queues.  Bulk frames must not
        # overtake a NODE_UPSERT queued before them, or the client receives a
        # mesh for a node it has not created yet.
        self._order = 0
        self._order_lock = threading.Lock()

        self.reader = threading.Thread(target=self._read_loop, name=f"kanca-reader-{key}", daemon=True)
        self.writer = threading.Thread(target=self._write_loop, name=f"kanca-writer-{key}", daemon=True)
        self.reader.start()
        self.writer.start()

    def next_seq(self) -> int:
        with self._seq_lock:
            self._seq = (self._seq + 1) & 0xFFFFFFFF
            return self._seq

    def send(self, opcode: int, payload: bytes, bulk: bool = False) -> None:
        if self.stop_event.is_set():
            return
        frame = p.encode_frame(opcode, self.next_seq(), payload)
        with self._order_lock:
            self._order += 1
            item = (self._order, frame)
        target = self.bulk if bulk else self.control
        try:
            target.put_nowait(item)
        except queue.Full:
            if bulk:
                self.dropped_bulk += 1
                return
            # High-priority frames must get through: drop the oldest control frame.
            try:
                target.get_nowait()
            except queue.Empty:
                pass
            try:
                target.put_nowait(item)
            except queue.Full:
                self.dropped_control += 1

    def _write_loop(self) -> None:
        control: tuple[int, bytes] | None = None
        bulk: tuple[int, bytes] | None = None
        while not self.stop_event.is_set():
            if control is None:
                try:
                    control = self.control.get_nowait()
                except queue.Empty:
                    pass
            if bulk is None:
                try:
                    bulk = self.bulk.get_nowait()
                except queue.Empty:
                    pass
            if control is None and bulk is None:
                try:
                    control = self.control.get(timeout=0.05)
                except queue.Empty:
                    try:
                        bulk = self.bulk.get(timeout=0.05)
                    except queue.Empty:
                        continue
            # Emit whichever frame was enqueued first.  This preserves stream
            # order while still interleaving bulk traffic with control frames.
            if control is not None and (bulk is None or control[0] <= bulk[0]):
                self._send_bytes(control[1])
                control = None
            else:
                assert bulk is not None
                self._send_bytes(bulk[1])
                bulk = None
        self.close()

    def _send_bytes(self, frame: bytes) -> None:
        try:
            self.sock.sendall(frame)
        except OSError:
            self.stop_event.set()
            return
        self.bytes_sent += len(frame)
        self.frames_sent += 1

    def _read_loop(self) -> None:
        decoder = p.FrameDecoder()
        while not self.stop_event.is_set():
            try:
                data = self.sock.recv(65536)
            except OSError:
                break
            if not data:
                break
            try:
                frames = decoder.feed(data)
            except p.ProtocolError as exc:
                self.server.log(f"protocol error from {self.addr}: {exc}")
                break
            for frame in frames:
                self.last_seen = time.monotonic()
                try:
                    self._handle_frame(frame)
                except (p.ProtocolError, ValueError) as exc:
                    self.server.log(f"bad frame from {self.addr}: {exc}")
        self.close()

    def _handle_frame(self, frame: p.Frame) -> None:
        if frame.opcode == p.Op.HELLO:
            fields = p.decode_hello(frame.payload)
            self.hello = fields
            self.server.events.put(("hello", self, fields))
        elif frame.opcode == p.Op.PING:
            fields = p.decode_ping(frame.payload)
            server_us = time.monotonic_ns() // 1000
            self.send(p.Op.PONG, p.encode_pong(fields["client_us"], server_us))
        elif frame.opcode == p.Op.ACK:
            fields = p.decode_ack(frame.payload)
            self.acked_seq = max(self.acked_seq, int(fields["acked_seq"]))
            for node_id, revision, kind in fields["entries"]:
                key = (int(node_id), int(kind))
                if revision > self.acked.get(key, 0):
                    self.acked[key] = int(revision)
        elif frame.opcode == p.Op.LOD_REQUEST:
            fields = p.decode_lod_request(frame.payload)
            self.server.lod_requests.put((self, int(fields["node_id"]), int(fields["level"])))
        elif frame.opcode == p.Op.BYE:
            self.stop_event.set()
        else:
            self.server.log(f"ignoring opcode {frame.opcode} from client")

    def close(self) -> None:
        with self._close_lock:
            if self._closed:
                return
            self._closed = True
        self.stop_event.set()
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        try:
            self.sock.close()
        except OSError:
            pass
        self.server._remove_client(self)


class KancaServer:
    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 7777,
        log: Callable[[str], None] | None = None,
    ) -> None:
        self.host = host
        self.port = port
        self.log = log or print
        self.clients: list[ClientConnection] = []
        self.clients_lock = threading.Lock()
        self.events: queue.Queue[tuple[str, ClientConnection, Any]] = queue.Queue()
        self.lod_requests: queue.Queue[tuple[ClientConnection, int, int]] = queue.Queue()

        self.bytes_sent = 0
        self.frames_sent = 0
        self._stop = threading.Event()
        self._listen: socket.socket | None = None
        self._accept_thread: threading.Thread | None = None
        self._next_key = 0
        self.last_error = ""

    # -- lifecycle ---------------------------------------------------------

    def start(self) -> None:
        listen = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        listen.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listen.bind((self.host, self.port))
        listen.listen(8)
        listen.settimeout(0.5)
        self._listen = listen
        self._stop.clear()
        self._accept_thread = threading.Thread(target=self._accept_loop, name="kanca-accept", daemon=True)
        self._accept_thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._listen is not None:
            try:
                self._listen.close()
            except OSError:
                pass
        with self.clients_lock:
            clients = list(self.clients)
        for client in clients:
            client.close()
        if self._accept_thread is not None:
            self._accept_thread.join(timeout=1.0)
        for client in clients:
            client.reader.join(timeout=1.0)
            client.writer.join(timeout=1.0)
        with self.clients_lock:
            self.clients.clear()
        self._listen = None
        self._accept_thread = None

    # -- client management -------------------------------------------------

    def _accept_loop(self) -> None:
        while not self._stop.is_set():
            assert self._listen is not None
            try:
                sock, addr = self._listen.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            try:
                sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            except OSError:
                pass
            self._next_key += 1
            client = ClientConnection(sock, addr, self, self._next_key)
            with self.clients_lock:
                self.clients.append(client)
            self.events.put(("connected", client, None))

    def _remove_client(self, client: ClientConnection) -> None:
        with self.clients_lock:
            if client in self.clients:
                self.clients.remove(client)
        self.events.put(("disconnected", client, None))

    @property
    def client_count(self) -> int:
        with self.clients_lock:
            return len(self.clients)

    def snapshot_clients(self) -> list[ClientConnection]:
        with self.clients_lock:
            return list(self.clients)

    # -- sending -----------------------------------------------------------

    def send(self, client: ClientConnection, opcode: int, payload: bytes, bulk: bool = False) -> None:
        client.send(opcode, payload, bulk=bulk)
        # ``client.bytes_sent`` is updated by the writer thread; approximate
        # stats are enough for the UI, so the frame size is counted here.  A
        # frame that never reached the socket (queue full, connection closing)
        # must not inflate the traffic figure the HUD and the thesis report.
        if not client.stop_event.is_set():
            self.bytes_sent += FRAME_OVERHEAD + len(payload)
            self.frames_sent += 1

    def broadcast(self, opcode: int, payload: bytes, bulk: bool = False) -> None:
        for client in self.snapshot_clients():
            self.send(client, opcode, payload, bulk=bulk)

    def send_error(self, client: ClientConnection, code: int, message: str) -> None:
        self.send(client, p.Op.ERROR, p.encode_error(code, message))
