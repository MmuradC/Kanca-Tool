#!/usr/bin/env python3
"""Live smoke test: fake Blender-free server + headless Godot runtime.

Starts ``fake_server.py`` on a free loopback port, points the demo project at
it, and lets the Godot ``main.gd`` harness drive the connection, then checks
that both sides agree.  Exit code 0 means the wire path works end to end.
"""

from __future__ import annotations

import argparse
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "demo" / "godot_project"
CLASS_CACHE = PROJECT / ".godot" / "global_script_class_cache.cfg"


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def run_godot(args: list[str], timeout: float) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env.setdefault("GODOT_SILENCE_ROOT_WARNING", "1")
    return subprocess.run(
        ["godot", "--headless", "--path", str(PROJECT), "--"] + args,
        capture_output=True,
        text=True,
        timeout=timeout,
        env=env,
    )


def ensure_class_cache() -> None:
    if CLASS_CACHE.exists():
        return
    print("[smoke] building global class cache ...", flush=True)
    subprocess.run(
        ["godot", "--headless", "--editor", "--path", str(PROJECT), "--quit"],
        capture_output=True,
        text=True,
        timeout=120,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--duration", type=float, default=6.0, help="seconds the Godot client runs")
    parser.add_argument("--server-seconds", type=float, default=14.0)
    parser.add_argument("--keep-output", action="store_true")
    args = parser.parse_args()

    ensure_class_cache()
    port = free_port()

    fake = subprocess.Popen(
        [sys.executable, str(ROOT / "tests" / "integration" / "fake_server.py"),
         "--port", str(port), "--seconds", str(args.server_seconds)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    assert fake.stdout is not None

    # Wait for READY so the client never races the listen socket.
    ready = False
    started = time.monotonic()
    while time.monotonic() - started < 10.0:
        line = fake.stdout.readline()
        if not line:
            break
        if args.keep_output:
            print(line, end="")
        if line.startswith("READY"):
            ready = True
            break
    if not ready:
        fake.kill()
        print("[smoke] fake server never reported READY", file=sys.stderr)
        return 1

    print(f"[smoke] server on 127.0.0.1:{port}, running Godot for {args.duration}s", flush=True)
    godot = run_godot(
        [
            "--kanca-host", "127.0.0.1",
            "--kanca-port", str(port),
            "--kanca-connect",
            "--kanca-quit-after", str(args.duration),
        ],
        timeout=args.duration + 60.0,
    )
    print("--- godot ---")
    print(godot.stdout)
    if godot.stderr.strip():
        print("--- godot stderr ---")
        print(godot.stderr)

    fake_out, _ = fake.communicate(timeout=30)
    print("--- fake server ---")
    print(fake_out)

    godot_ok = "KANCA_SMOKE ok" in godot.stdout
    clips_ok = False
    for line in godot.stdout.splitlines():
        if line.startswith("KANCA_SMOKE") and "clips=" in line:
            try:
                clips_ok = int(line.split("clips=")[1].split()[0]) > 0
            except (IndexError, ValueError):
                clips_ok = False
    server_ok = "FAKE_SERVER ok" in fake_out and "lod=True" in fake_out
    engine_errors = [
        line for line in godot.stderr.splitlines()
        if "ERROR:" in line or "SCRIPT ERROR" in line
    ]
    if engine_errors:
        print("[smoke] engine errors:", *engine_errors, sep="\n  ")

    ok = godot_ok and clips_ok and server_ok and not engine_errors
    print(f"[smoke] {'PASS' if ok else 'FAIL'} godot={godot_ok} clips={clips_ok} "
          f"server={server_ok} engine_errors={len(engine_errors)}")
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
