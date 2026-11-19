"""Kanca measurement harness.

    python3 bench/harness/run.py --exp e1 --reps 5      # edit -> frame on the wire
    python3 bench/harness/run.py --exp e2               # live vs bake convergence
    python3 bench/harness/run.py --exp e3               # full snapshot vs delta
    python3 bench/harness/run.py --exp e5               # LOD triangle/bandwidth gain
    python3 bench/harness/run.py --exp e4 --minutes 30  # soak (opt-in: slow)

Each run starts the real Blender server (``dirty.KancaRuntime``) on the benchmark
scene, connects the harness client and writes one CSV row per repetition to
``bench/results/``.  The definitions matter more than the numbers, so they are
stated in the code and in ``bench/README.md``:

E1  ``mutation -> socket``: the probe object is moved at a fixed rate, and each
    arriving ``TRANSFORM`` is matched to the mutation that produced it by its
    position value.  The difference between the two ``CLOCK_MONOTONIC``
    timestamps is the latency.  It covers detection, encoding and the transport;
    it does *not* include client rendering, and the server's own batching floor
    (one tick every ~2 ms, transform rate limit 20 ms) is part of the result.
    RTT from PING/PONG is reported next to it, never instead of it.

E3  ``snapshot vs delta``: bytes until ``WELCOME`` (the full scene) against the
    bytes needed to keep one object moving at ``--mutation-hz`` for a window.
    The comparison is against the naive policy of resending the whole scene for
    every edit, which is the baseline the protocol replaces.

E5  ``LOD gain``: requests the reduced variant for every mesh and compares
    triangles and bytes against the full-resolution ``MESH_REPLACE`` of the same
    node.  Both numbers are what the acceptance table asks for (>=20 % fewer
    triangles, >=25 % fewer bytes); the empty reply ("this mesh is already too
    low-poly to reduce") is counted, not silently dropped.

E4  ``soak``: RSS of the Blender process, node and frame counters, and one
    reconnect in the middle, which is exactly where the per-client tables used
    to grow without bound.

E2  ``live vs bake``: runs inside Blender (``convergence.py``) with no client or
    server.  The live path's shot list and sampled clips are compared against
    what the glTF bake produced, at the glTF key times.  Tolerances are stated
    up front as float32 storage noise (1e-5 m/scale, 0.01 deg); anything larger
    is a real divergence, not a measurement artefact.
"""

from __future__ import annotations

import argparse
import csv
import os
import queue
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "bench" / "harness"))

from wire_client import HarnessClient  # noqa: E402

BLENDER = os.environ.get("BLENDER", "blender")
RESULTS = ROOT / "bench" / "results"
SERVER_SCRIPT = ROOT / "bench" / "harness" / "blender_server.py"
CONVERGENCE_SCRIPT = ROOT / "bench" / "harness" / "convergence.py"


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


class BlenderServer:
    """Runs the benchmark server and parses the lines it prints."""

    def __init__(
        self,
        seconds: float,
        mutations_hz: float,
        nodes: int,
        scene: str = "bench",
        detail: int = 1,
    ) -> None:
        self.port = free_port()
        self.mutations: list[tuple[float, float]] = []  # (monotonic, godot_y)
        self.sent: list[tuple[float, float]] = []       # server-side send times
        self.ready = threading.Event()
        self.lines: queue.Queue[str] = queue.Queue()
        self.info: dict[str, str] = {}
        self.process = subprocess.Popen(
            [
                BLENDER, "-b", "--factory-startup",
                "-P", str(SERVER_SCRIPT), "--",
                "--scene", scene,
                "--nodes", str(nodes),
                "--detail", str(detail),
                "--seconds", "%.3f" % seconds,
                "--mutation-hz", "%.3f" % mutations_hz,
                "--port", str(self.port),
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        self._thread = threading.Thread(target=self._read, daemon=True)
        self._thread.start()

    def _read(self) -> None:
        assert self.process.stdout is not None
        for line in self.process.stdout:
            line = line.rstrip("\n")
            self.lines.put(line)
            if line.startswith("BENCH_READY"):
                for part in line.split()[1:]:
                    key, _, value = part.partition("=")
                    self.info[key] = value
                self.ready.set()
            elif line.startswith("MUT "):
                _, _index, stamp, value = line.split()
                self.mutations.append((float(stamp), float(value)))
            elif line.startswith("SEND "):
                _, stamp, value = line.split()
                self.sent.append((float(stamp), float(value)))

    def wait_ready(self, timeout: float = 60.0) -> bool:
        return self.ready.wait(timeout)

    def rss_mb(self) -> float:
        try:
            status = Path(f"/proc/{self.process.pid}/status").read_text(encoding="utf-8")
        except OSError:
            return 0.0
        for line in status.splitlines():
            if line.startswith("VmRSS:"):
                return int(line.split()[1]) / 1024.0
        return 0.0

    def stop(self, timeout: float = 5.0) -> None:
        if self.process.poll() is None:
            self.process.terminate()
        try:
            self.process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait(timeout=5.0)


def first_arrivals(
    stamps: list[tuple[float, float]], samples: list[tuple[float, float]]
) -> list[tuple[float, float]]:
    """For every mutation, the first sample that carried its value.

    One edit can produce several frames: until the ACK arrives the server
    retransmits the same revision.  Counting every frame would let duplicates
    inflate the distribution, so latency is defined as "time until the edit is
    visible for the first time" — one sample per mutation.
    """
    arrivals: dict[float, float] = {}
    for when, value in samples:
        matched: float | None = None
        for stamp, candidate in stamps:
            if stamp > when:
                break
            if abs(candidate - value) < 1e-3:
                matched = stamp
        if matched is None:
            continue
        if matched not in arrivals or when < arrivals[matched]:
            arrivals[matched] = when
    return sorted(arrivals.items())


def percentile(values: list[float], fraction: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, int(round(fraction * (len(ordered) - 1)))))
    return ordered[index]


def write_csv(name: str, rows: list[dict]) -> Path:
    RESULTS.mkdir(parents=True, exist_ok=True)
    path = RESULTS / name
    if not rows:
        return path
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    return path


# ---------------------------------------------------------------------------
# E1: mutation -> frame on the wire
# ---------------------------------------------------------------------------


def run_e1(args: argparse.Namespace) -> int:
    rows: list[dict] = []
    pooled: list[float] = []
    for rep in range(args.reps):
        # The server must outlive the measurement window: the client needs time
        # to connect and to receive the full-state burst first.
        server = BlenderServer(args.seconds + 10.0, args.mutation_hz, args.nodes)
        try:
            if not server.wait_ready():
                tail = []
                while not server.lines.empty():
                    tail.append(server.lines.get_nowait())
                print(f"E1 fail rep={rep} server did not start")
                print("\n".join(tail[-5:]))
                return 2
            client = HarnessClient("127.0.0.1", server.port, ack_interval=args.ack_interval)
            client.connect()
            deadline = time.monotonic() + args.seconds
            while time.monotonic() < deadline:
                client.pump(0.002)
            client.close()
        finally:
            server.stop()

        received = [(when, float(pos[1])) for when, _node, pos in client.transforms if pos]
        latencies = [arrival - stamp for stamp, arrival in first_arrivals(server.mutations, received)]
        pooled.extend(latencies)
        server_side = [arrival - stamp for stamp, arrival in first_arrivals(server.mutations, server.sent)]
        transport = [arrival - stamp for stamp, arrival in first_arrivals(server.sent, received)]
        row = {
            "rep": rep,
            "nodes": int(server.info.get("nodes", 0)),
            "mutations": len(server.mutations),
            "samples": len(latencies),
            "p50_ms": round(1000 * percentile(latencies, 0.50), 3),
            "p95_ms": round(1000 * percentile(latencies, 0.95), 3),
            "max_ms": round(1000 * max(latencies), 3) if latencies else 0.0,
            "rtt_ms": round(client.rtt_ms(), 3),
            "server_ms": round(1000 * percentile(server_side, 0.50), 3),
            "transport_ms": round(1000 * percentile(transport, 0.50), 3),
            "ack_interval_ms": round(1000 * args.ack_interval, 1),
        }
        rows.append(row)
        print(
            "E1 rep=%d nodes=%d mutations=%d samples=%d p50=%.1fms p95=%.1fms max=%.1fms "
            "(server=%.1fms transport=%.1fms) rtt=%.1fms"
            % (
                rep, row["nodes"], row["mutations"], row["samples"],
                row["p50_ms"], row["p95_ms"], row["max_ms"],
                row["server_ms"], row["transport_ms"], row["rtt_ms"],
            )
        )

    path = write_csv(f"e1-latency{args.label}.csv", rows)
    if not pooled:
        print("E1 fail: no mutation could be matched to a frame")
        return 2
    if min(pooled) < 0 or percentile(pooled, 0.50) > 5.0:
        print("E1 warning: implausible latency; do both processes share CLOCK_MONOTONIC?")
        return 2
    # Percentiles are pooled across repetitions: one repetition only carries
    # ~120 samples, which is too few for a stable 95th percentile.
    print(
        "E1 ok reps=%d samples=%d p50=%.1fms p95=%.1fms p99=%.1fms max=%.1fms rtt=%.1fms csv=%s"
        % (
            len(rows), len(pooled),
            1000 * percentile(pooled, 0.50),
            1000 * percentile(pooled, 0.95),
            1000 * percentile(pooled, 0.99),
            1000 * max(pooled),
            rows[-1]["rtt_ms"], path,
        )
    )
    return 0


# ---------------------------------------------------------------------------
# E2: live vs bake convergence
# ---------------------------------------------------------------------------


def run_e2(args: argparse.Namespace) -> int:
    workdir = Path(tempfile.mkdtemp(prefix="kanca-e2-"))
    try:
        result = subprocess.run(
            [
                BLENDER, "-b", "--factory-startup",
                "-P", str(CONVERGENCE_SCRIPT), "--", "--out", str(workdir),
            ],
            capture_output=True,
            text=True,
            timeout=600,
        )
        output = result.stdout + result.stderr
        line = next((item for item in output.splitlines() if item.startswith("E2 ")), "")
        if not line:
            tail = "\n".join(output.strip().splitlines()[-12:])
            print(f"E2 fail: no summary line\n{tail}")
            return 2
        fields = {}
        for part in line.split()[2:]:
            key, _, value = part.partition("=")
            fields[key] = value
        detail_path = workdir / "e2-convergence.json"
        if detail_path.exists():
            (RESULTS / "e2-convergence.json").parent.mkdir(parents=True, exist_ok=True)
            (RESULTS / "e2-convergence.json").write_text(detail_path.read_text(encoding="utf-8"), encoding="utf-8")
        row = {
            "shots": int(fields.get("shots", 0)),
            "shot_mismatches": int(fields.get("mismatches", -1)),
            "animated": int(fields.get("animated", 0)),
            "samples": int(fields.get("samples", 0)),
            "max_pos_m": float(fields.get("max_pos_m", -1)),
            "max_rot_deg": float(fields.get("max_rot_deg", -1)),
            "max_scale": float(fields.get("max_scale", -1)),
            "bake_seconds": float(fields.get("bake_s", -1)),
        }
        path = write_csv(f"e2-convergence{args.label}.csv", [row])
    finally:
        shutil.rmtree(workdir, ignore_errors=True)

    passed = line.split()[1] == "ok"
    print(
        "E2 %s shots=%d mismatches=%d animated=%d samples=%d max_pos_m=%.3g "
        "max_rot_deg=%.3g max_scale=%.3g bake_s=%.3f csv=%s"
        % (
            "ok" if passed else "fail",
            row["shots"], row["shot_mismatches"], row["animated"], row["samples"],
            row["max_pos_m"], row["max_rot_deg"], row["max_scale"], row["bake_seconds"], path,
        )
    )
    return 0 if passed else 2


# ---------------------------------------------------------------------------
# E3: full snapshot vs delta traffic
# ---------------------------------------------------------------------------


def run_e3(args: argparse.Namespace) -> int:
    seconds = max(args.seconds, 2.0)
    server = BlenderServer(seconds + 10.0, args.mutation_hz, args.nodes)
    try:
        if not server.wait_ready():
            print("E3 fail server did not start")
            return 2
        client = HarnessClient("127.0.0.1", server.port)
        client.connect()
        # Let the initial full-state burst finish, record its size, then measure
        # only what the delta stream costs while one object keeps moving.
        snapshot = client.pump_until_idle()
        mark = client.bytes_total
        for opcode, size in list(client.bytes_by_op.items()):
            client.bytes_by_op[opcode] = 0
        window_start = time.monotonic()
        deadline = window_start + seconds
        while time.monotonic() < deadline:
            client.pump(0.002)
        window_end = time.monotonic()
        client.close()
    finally:
        server.stop()

    delta = client.bytes_since(mark)
    # Only the mutations inside the measured window count: the server keeps
    # mutating while the handshake and the state burst are still in flight, and
    # how long it takes to shut down is not part of the measurement.
    edits = max(sum(1 for stamp, _value in server.mutations if window_start <= stamp <= window_end), 1)
    naive = snapshot * edits
    ratio = (naive / delta) if delta else 0.0
    row = {
        "nodes": int(server.info.get("nodes", 0)),
        "snapshot_bytes": snapshot,
        "window_bytes": delta,
        "edits": edits,
        "naive_bytes": naive,
        "ratio": round(ratio, 2),
        "delta_bytes_per_edit": round(delta / edits, 1),
        "edit_hz": round(edits / seconds, 1),
        "breakdown": client.opcode_breakdown(),
    }
    path = write_csv(f"e3-bandwidth{args.label}.csv", [row])
    print("E3 breakdown: %s" % row["breakdown"])
    print(
        "E3 nodes=%d snapshot=%.1fKiB window=%.1fKiB edits=%d (%.1fHz) naive=%.1fKiB "
        "ratio=%.1fx csv=%s"
        % (
            row["nodes"], snapshot / 1024, delta / 1024, edits, row["edit_hz"],
            naive / 1024, ratio, path,
        )
    )
    print(
        "E3 ok nodes=%d ratio=%.1fx delta_per_edit=%.0fB"
        % (row["nodes"], ratio, row["delta_bytes_per_edit"])
    )
    return 0


# ---------------------------------------------------------------------------
# E5: LOD triangle and bandwidth gain
# ---------------------------------------------------------------------------


def run_e5(args: argparse.Namespace) -> int:
    seconds = max(args.seconds, 5.0)
    server = BlenderServer(seconds + 10.0, args.mutation_hz, args.nodes, detail=args.detail)
    try:
        if not server.wait_ready():
            print("E5 fail server did not start")
            return 2
        client = HarnessClient("127.0.0.1", server.port, ack_interval=args.ack_interval)
        client.connect()
        # Full resolution first: every mesh arrives as MESH_REPLACE.
        client.pump_until_idle()
        for node_id in list(client.meshes):
            client.request_lod(node_id, 1)
        deadline = time.monotonic() + 10.0
        while time.monotonic() < deadline and len(client.variants) < len(client.meshes):
            client.pump(0.005)
        client.close()
    finally:
        server.stop()

    common = [node_id for node_id in client.meshes if node_id in client.variants]
    unavailable = [
        node_id for node_id in common
        if client.variants[node_id]["triangles"] == 0
    ]
    usable = [node_id for node_id in common if node_id not in unavailable]
    lod0_tri = sum(client.meshes[node_id]["triangles"] for node_id in usable)
    lod1_tri = sum(client.variants[node_id]["triangles"] for node_id in usable)
    lod0_bytes = sum(client.meshes[node_id]["bytes"] for node_id in usable)
    lod1_bytes = sum(client.variants[node_id]["bytes"] for node_id in usable)
    tri_gain = 1.0 - (lod1_tri / lod0_tri) if lod0_tri else 0.0
    byte_gain = 1.0 - (lod1_bytes / lod0_bytes) if lod0_bytes else 0.0

    row = {
        "meshes": len(client.meshes),
        "variants": len(client.variants),
        "reduced": len(usable),
        "unavailable": len(unavailable),
        "lod0_triangles": lod0_tri,
        "lod1_triangles": lod1_tri,
        "triangle_reduction": round(tri_gain, 4),
        "lod0_bytes": lod0_bytes,
        "lod1_bytes": lod1_bytes,
        "byte_reduction": round(byte_gain, 4),
    }
    path = write_csv(f"e5-lod-gain{args.label}.csv", [row])
    passed = usable and tri_gain >= 0.20 and byte_gain >= 0.25
    print(
        "E5 %s meshes=%d reduced=%d unavailable=%d triangles=%d->%d (%.1f%%) "
        "bytes=%d->%d (%.1f%%) csv=%s"
        % (
            "ok" if passed else "fail", row["meshes"], row["reduced"], row["unavailable"],
            lod0_tri, lod1_tri, 100 * tri_gain,
            lod0_bytes, lod1_bytes, 100 * byte_gain, path,
        )
    )
    if not usable:
        print("E5 fail: the server produced no reduced variant (scene too low-poly?)")
        return 2
    return 0 if passed else 2


# ---------------------------------------------------------------------------
# E4: soak
# ---------------------------------------------------------------------------


def run_e4(args: argparse.Namespace) -> int:
    seconds = args.minutes * 60.0
    server = BlenderServer(seconds, args.mutation_hz, args.nodes)
    samples: list[dict] = []
    try:
        if not server.wait_ready():
            print("E4 fail server did not start")
            return 2
        client = HarnessClient("127.0.0.1", server.port)
        client.connect()
        start = time.monotonic()
        next_sample = start
        reconnect_at = start + seconds / 2.0
        reconnects = 0
        logged_out = False
        deadline = start + seconds + 5.0
        while time.monotonic() < deadline:
            client.pump(0.002)
            now = time.monotonic()
            if not logged_out and now >= reconnect_at:
                # Reconnect once: the server must drop every per-client table.
                client.close()
                time.sleep(0.2)
                client = HarnessClient("127.0.0.1", server.port, client_uuid="kanca-bench-2")
                client.connect()
                reconnects += 1
                logged_out = True
            if now >= next_sample:
                next_sample = now + 5.0
                samples.append(
                    {
                        "t_s": round(now - start, 1),
                        "rss_mb": round(server.rss_mb(), 1),
                        "nodes": int(server.info.get("nodes", 0)),
                        "frames": sum(client.frames_by_op.values()),
                        "transforms": sum(client.transforms_by_node.values()),
                        "reconnects": reconnects,
                    }
                )
        client.close()
    finally:
        server.stop()

    path = write_csv("e4-soak.csv", samples)
    if len(samples) < 2:
        print("E4 fail: not enough samples")
        return 2
    first, last = samples[0], samples[-1]
    growth = last["rss_mb"] - first["rss_mb"]
    print(
        "E4 soak %.0fs rss=%.1f->%.1fMB (delta=%.1fMB) nodes=%d reconnects=%d csv=%s"
        % (
            last["t_s"], first["rss_mb"], last["rss_mb"], growth,
            last["nodes"], last["reconnects"], path,
        )
    )
    print("E4 ok rss_delta_mb=%.1f reconnects=%d" % (growth, last["reconnects"]))
    return 0


# ---------------------------------------------------------------------------


EXPERIMENTS = {"e1": run_e1, "e2": run_e2, "e3": run_e3, "e4": run_e4, "e5": run_e5}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--exp", nargs="+", choices=["e1", "e2", "e3", "e4", "e5", "all"], default=["e1"]
    )
    parser.add_argument("--reps", type=int, default=5)
    parser.add_argument("--seconds", type=float, default=10.0)
    parser.add_argument("--minutes", type=float, default=30.0, help="soak length for e4")
    parser.add_argument("--nodes", type=int, default=100)
    parser.add_argument(
        "--detail", type=int, default=1,
        help="icosphere subdivision for the bench scene (3 = 1280 tris, needed for LOD)",
    )
    parser.add_argument(
        "--label",
        default="",
        help="suffix for the result files, e.g. --label=-ack0 writes e1-latency-ack0.csv",
    )
    parser.add_argument("--mutation-hz", type=float, default=20.0)
    parser.add_argument(
        "--ack-interval",
        type=float,
        default=0.05,
        help="seconds between ACK flushes; 0 acknowledges every frame",
    )
    args = parser.parse_args()

    if shutil.which(BLENDER) is None:
        print(f"HARNESS skip: '{BLENDER}' not found")
        return 3

    wanted = args.exp
    if "all" in wanted:
        # The soak is 30 minutes by default: it is never part of "all".
        wanted = ["e1", "e2", "e3", "e5"]
    status = 0
    for name in wanted:
        code = EXPERIMENTS[name](args)
        status = status or code
    return status


if __name__ == "__main__":
    raise SystemExit(main())
