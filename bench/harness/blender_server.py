"""Blender side of the benchmark harness.

Runs the real ``dirty.KancaRuntime`` server on a benchmark scene and, on a fixed
schedule, moves one probe object.  Every mutation is timestamped with
``time.monotonic()`` and printed as a machine-readable line, so the client side
can turn "mutation" and "frame on the wire" into one latency number.  Both
processes are on the same host, where ``CLOCK_MONOTONIC`` is system wide, which
is what makes the two timestamps comparable.

    blender -b --factory-startup -P bench/harness/blender_server.py -- \
        --scene bench --nodes 100 --seconds 10 --mutation-hz 20 --port 7800

Prints:
    BENCH_READY host=<h> port=<p> scene=<name> nodes=<n> probe=<name>
    MUT <index> <monotonic_seconds> <godot_y>
    BENCH_DONE mutations=<n>
"""

from __future__ import annotations

import argparse
import signal
import struct
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "blender_addon"))
sys.path.insert(0, str(ROOT / "bench"))
sys.path.insert(0, str(ROOT / "demo" / "blender"))

import scene_bench  # noqa: E402
from kanca import blender_api as api  # noqa: E402
from kanca import dirty, protocol as p, snapshot  # noqa: E402

DEFAULT_PROBE = {"bench": scene_bench.PROBE_NAME, "demo": "Pillar_0"}

#: Blender does not stop a running script on SIGTERM, so the harness would have
#: to SIGKILL it — and the extra seconds would silently extend the measurement
#: window.  The loop checks this flag instead.
_STOP = False


def _handle_signal(_signum, _frame) -> None:
    global _STOP
    _STOP = True


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene", choices=["bench", "demo"], default="bench")
    parser.add_argument("--nodes", type=int, default=scene_bench.DEFAULT_NODES)
    parser.add_argument("--detail", type=int, default=1, help="icosphere subdivision level")
    parser.add_argument("--seconds", type=float, default=10.0)
    parser.add_argument("--mutation-hz", type=float, default=20.0)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=7800)
    parser.add_argument("--probe", default="")
    return parser.parse_args(argv)


def build_scene(args: argparse.Namespace):
    if args.scene == "bench":
        return scene_bench.build(args.nodes, args.detail)
    import build_demo_scene

    return build_demo_scene.build()


def main() -> int:
    args = parse_args()
    signal.signal(signal.SIGTERM, _handle_signal)
    signal.signal(signal.SIGINT, _handle_signal)
    scene = build_scene(args)
    probe_name = args.probe or DEFAULT_PROBE[args.scene]
    probe = bpy.data.objects.get(probe_name)
    if probe is None:
        print(f"BENCH_FAIL probe '{probe_name}' missing", flush=True)
        return 2

    prefs = SimpleNamespace(
        host=args.host,
        port=args.port,
        tick_hz=30,
        mesh_hz=10,
        lod_ratio=0.35,
    )
    runtime = dirty.KancaRuntime(scene, prefs)
    runtime.start()
    node_count = len(snapshot.scan(scene))
    print(
        f"BENCH_READY host={args.host} port={args.port} scene={scene.name} "
        f"nodes={node_count} probe={probe_name}",
        flush=True,
    )

    # Decompose the latency: the orchestrator needs the moment this process put
    # the probe's TRANSFORM on the wire, so the part the server is responsible
    # for (detect + encode + queue) can be told apart from the transport.
    probe_id = api.object_id(probe)
    sent: list[tuple[float, float]] = []
    original_send = runtime.server.send

    def spy_send(client, opcode, payload=b"", bulk=False):
        result = original_send(client, opcode, payload, bulk=bulk)
        if opcode == p.Op.TRANSFORM and len(payload) >= 25:
            node_id = struct.unpack_from("<I", payload, 0)[0]
            mask = payload[12]
            if node_id == probe_id and mask & 1:
                y = struct.unpack_from("<3f", payload, 13)[1]
                stamp = time.monotonic()
                sent.append((stamp, float(y)))
                # Printed live: a SIGTERM from the orchestrator kills the
                # process before any ``finally`` block could flush a summary.
                print(f"SEND {stamp:.6f} {y:.6f}", flush=True)
        return result

    runtime.server.send = spy_send

    base_z = float(probe.location.z)
    interval = 1.0 / max(args.mutation_hz, 0.1)
    deadline = time.monotonic() + max(args.seconds, 0.0)
    next_mutation = time.monotonic()
    index = 0
    #: Tick cost is reported because it, not the transport, sets the latency
    #: floor: every tick rescans the whole scene to find what changed.
    tick_times: list[float] = []
    try:
        while time.monotonic() < deadline and not _STOP:
            tick_started = time.monotonic()
            runtime.tick()
            tick_times.append(time.monotonic() - tick_started)
            now = time.monotonic()
            if now >= next_mutation:
                # A ramp with a wrap keeps every step a distinct value, so the
                # client can match a TRANSFORM back to the mutation that caused
                # it without trusting frame order.
                z = base_z + 0.002 * (index % 200)
                probe.location.z = z
                bpy.context.view_layer.update()
                print(f"MUT {index} {now:.6f} {z:.6f}", flush=True)
                index += 1
                next_mutation = now + interval
            time.sleep(0.002)
    finally:
        runtime.stop()
        ordered = sorted(tick_times) or [0.0]
        p95 = ordered[min(len(ordered) - 1, int(0.95 * (len(ordered) - 1)))]
        print(
            "BENCH_TICK ticks=%d p50_ms=%.2f p95_ms=%.2f max_ms=%.2f"
            % (
                len(tick_times),
                1000.0 * ordered[len(ordered) // 2],
                1000.0 * p95,
                1000.0 * ordered[-1],
            ),
            flush=True,
        )
        print(f"BENCH_SENT frames={len(sent)}", flush=True)
        print(f"BENCH_DONE mutations={index}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
