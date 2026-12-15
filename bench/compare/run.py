#!/usr/bin/env python3
"""E6: Kanca against the other ways of getting a Blender edit into Godot.

    python3 bench/compare/run.py                 # demo scene
    python3 bench/compare/run.py --scene demo/blender/kanca_f16_cinematic.blend \
        --move Kule --mesh F16 --name f16 --append

Writes ``bench/results/e6-alternatives.csv`` and prints median [IQR] per path.
Godot runs headless with a throwaway config, so user settings are untouched.
"""

from __future__ import annotations

import argparse
import csv
import os
import shutil
import socket
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "bench" / "results" / "e6-alternatives.csv"
HEADER = ["scene", "path", "edit", "rep", "total_ms", "write_ms", "bytes", "shots", "clips", "ok"]

PROJECT = """config_version=5
[application]
config/name="Kanca E6"
config/features=PackedStringArray("4.7", "Forward Plus")
[editor_plugins]
enabled=PackedStringArray("res://addons/probe/plugin.cfg")
[importer_defaults]
scene={{"import_script/path": "res://addons/kanca/import/bake_post_import.gd"}}
"""

PLUGIN = '[plugin]\nname="probe"\ndescription="E6"\nauthor="kanca"\nversion="1"\nscript="probe.gd"\n'


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene", default="demo/blender/kanca_demo.blend")
    parser.add_argument("--name", default="demo")
    parser.add_argument("--move", default="Pillar_0", help="static object to translate")
    parser.add_argument("--mesh", default="Hero", help="object whose vertex is dragged")
    parser.add_argument("--reps", type=int, default=10)
    parser.add_argument("--append", action="store_true")
    args = parser.parse_args()
    blender, godot = shutil.which("blender"), shutil.which("godot")
    if not blender or not godot:
        print("E6 skip blender/godot PATH'te yok")
        return 3

    OUT.parent.mkdir(parents=True, exist_ok=True)
    if not args.append or not OUT.exists():
        with OUT.open("w", newline="") as handle:
            csv.writer(handle).writerow(HEADER)

    with tempfile.TemporaryDirectory(prefix="kanca-e6-") as tmp:
        base = Path(tmp)
        project, exchange = base / "project", base / "exchange"
        for folder in (project / "gltf", project / "blend", project / "bake",
                       project / "addons" / "probe", exchange):
            folder.mkdir(parents=True)
        shutil.copytree(ROOT / "godot_addon" / "addons" / "kanca", project / "addons" / "kanca")
        (project / "project.godot").write_text(PROJECT.format())
        (project / "addons" / "probe" / "plugin.cfg").write_text(PLUGIN)
        shutil.copy(HERE / "godot_probe.gd", project / "addons" / "probe" / "probe.gd")
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        env = dict(os.environ, KANCA_E6_DIR=str(exchange), KANCA_E6_PORT=str(port),
                   KANCA_E6_BLENDER=blender, XDG_CONFIG_HOME=str(base / "config"),
                   XDG_DATA_HOME=str(base / "data"), XDG_CACHE_HOME=str(base / "cache"))
        # Builds the class cache the runtime scripts need.
        subprocess.run([godot, "--headless", "--path", str(project), "--import"],
                       env=env, capture_output=True, timeout=180)
        with (base / "godot.log").open("w") as log:
            editor = subprocess.Popen([godot, "--headless", "--editor", "--path", str(project)],
                                      env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            result = subprocess.run(
                [blender, "-b", str(ROOT / args.scene), "-P", str(HERE / "blender_edit.py"), "--",
                 "--scene-name", args.name, "--project", str(project), "--exchange", str(exchange),
                 "--out", str(OUT), "--move", args.move, "--mesh", args.mesh,
                 "--port", str(port), "--reps", str(args.reps)],
                capture_output=True, text=True, timeout=1500)
        finally:
            editor.terminate()
            editor.wait(timeout=30)
        for line in (result.stdout + result.stderr).splitlines():
            if line.startswith("E6") or "Error" in line or "Traceback" in line:
                print(line)
        errors = [line for line in (base / "godot.log").read_text().splitlines() if "ERROR" in line]
        print("\n".join(errors[:8]))

    summarise()
    return 0


def summarise() -> None:
    with OUT.open() as handle:
        rows = list(csv.DictReader(handle))
    groups: dict[tuple, list[dict]] = {}
    for row in rows:
        groups.setdefault((row["scene"], row["path"], row["edit"]), []).append(row)
    print(f"{'scene':6} {'path':6} {'edit':10} {'n':>3} {'median_ms':>10} {'IQR':>17} "
          f"{'write_ms':>9} {'bytes':>10} shots clips ok")
    for key, items in groups.items():
        totals = sorted(float(r["total_ms"]) for r in items)
        low, _, high = statistics.quantiles(totals, n=4) if len(totals) > 1 else (totals[0],) * 3
        print(f"{key[0]:6} {key[1]:6} {key[2]:10} {len(items):3d} {statistics.median(totals):10.1f} "
              f"{low:8.1f}-{high:<8.1f} {statistics.median(float(r['write_ms']) for r in items):9.1f} "
              f"{statistics.median(int(r['bytes']) for r in items):10.0f} "
              f"{items[-1]['shots']:>5} {items[-1]['clips']:>5} {sum(int(r['ok']) for r in items)}")


if __name__ == "__main__":
    sys.exit(main())
