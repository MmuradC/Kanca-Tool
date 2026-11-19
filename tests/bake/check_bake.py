"""Bake -> Godot import -> baked player, verified in one command.

    python3 tests/bake/check_bake.py

Three things are checked, because each one used to fail silently:

1. the ``.glb`` actually carries the animation and the stable ``kanca_id``
   extras (an export without them still produced a valid file),
2. the sidecar agrees with the scene (shots, node count),
3. the imported scene plays: the post-import hook attaches ``KancaBakedPlayer``,
   the per-object animations are merged into one clip and seeking the shot list
   selects the right camera and pose.

Prints ``BAKE_SMOKE ok ...`` and exits 0 on success, 2 on failure, 3 when
Blender or Godot is missing (so ``smoke.sh`` can report a skip).
"""

from __future__ import annotations

import json
import os
import shutil
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "tests" / "godot_project" / "baked"
GODOT_PROJECT = ROOT / "tests" / "godot_project"
CONFORMANCE = "res://bake_conformance.gd"


def glb_json(path: Path) -> dict:
    raw = path.read_bytes()
    _magic, _version, total = struct.unpack("<III", raw[:12])
    offset = 12
    while offset < total:
        length, kind = struct.unpack("<II", raw[offset : offset + 8])
        chunk = raw[offset + 8 : offset + 8 + length]
        if kind == 0x4E4F534A:  # JSON
            return json.loads(chunk.decode("utf-8"))
        offset += 8 + length
    raise AssertionError("no JSON chunk in the GLB")


def run(cmd: list[str], label: str) -> subprocess.CompletedProcess:
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if result.returncode != 0:
        tail = "\n".join((result.stdout + result.stderr).strip().splitlines()[-12:])
        raise AssertionError(f"{label} failed (exit {result.returncode})\n{tail}")
    return result


def check_glb(glb: Path, sidecar: Path) -> dict:
    data = json.loads(sidecar.read_text(encoding="utf-8"))
    gltf = glb_json(glb)
    facts: dict[str, object] = {}

    animations = gltf.get("animations", [])
    assert animations, "the GLB carries no animation at all"
    animated_nodes = {
        gltf["nodes"][channel["target"]["node"]].get("name")
        for animation in animations
        for channel in animation["channels"]
    }
    facts["animations"] = len(animations)
    facts["animated"] = sorted(animated_nodes)

    nodes = gltf["nodes"]
    with_id = [node for node in nodes if isinstance(node.get("extras"), dict) and "kanca_id" in node["extras"]]
    assert len(with_id) == len(nodes), f"only {len(with_id)}/{len(nodes)} nodes carry a kanca_id"
    facts["nodes"] = len(nodes)

    ids = {(int(node["extras"]["kanca_id"]) & 0xFFFFFFFF) for node in with_id}
    sidecar_ids = {int(node["node_id"]) & 0xFFFFFFFF for node in data["nodes"]}
    assert ids == sidecar_ids, "GLB extras and sidecar disagree on node identity"

    assert len(data["shots"]) == 4, f"sidecar shots: {len(data['shots'])}"
    assert data["format"] == "kanca-cutscene", f"sidecar format: {data['format']}"
    facts["shots"] = len(data["shots"])
    return facts


def main() -> int:
    blender = os.environ.get("BLENDER", "blender")
    godot = os.environ.get("GODOT", "godot")
    missing = [name for name, tool in (("blender", blender), ("godot", godot)) if shutil.which(tool) is None]
    if missing:
        print(f"BAKE_SMOKE skip missing={'+'.join(missing)}")
        return 3

    try:
        shutil.rmtree(OUT_DIR, ignore_errors=True)
        run(
            [
                blender, "-b", "--factory-startup",
                "-P", str(ROOT / "tests" / "bake" / "bake_for_test.py"),
                "--", "--out", str(OUT_DIR),
            ],
            "bake",
        )
        glb = OUT_DIR / "KancaDemo.glb"
        sidecar = OUT_DIR / "cutscene.json"
        assert glb.exists() and sidecar.exists(), "bake did not write the GLB and sidecar"

        facts = check_glb(glb, sidecar)

        run([godot, "--headless", "--path", str(GODOT_PROJECT), "--import"], "godot import")
        result = run(
            [godot, "--headless", "--path", str(GODOT_PROJECT), "--script", CONFORMANCE],
            "bake conformance",
        )
        output = result.stdout + result.stderr
        if "KANCA_BAKE_CONFORMANCE ok" not in output:
            tail = "\n".join(output.strip().splitlines()[-15:])
            raise AssertionError(f"bake conformance reported a failure\n{tail}")
        checks = output.split("KANCA_BAKE_CONFORMANCE ok checks=")[1].split()[0]
    except AssertionError as exc:
        print(f"BAKE_SMOKE fail {exc}")
        return 2

    print(
        "BAKE_SMOKE ok nodes=%d shots=%d animations=%d animated=%s checks=%s"
        % (
            facts["nodes"], facts["shots"], facts["animations"],
            ",".join(facts["animated"]), checks,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
