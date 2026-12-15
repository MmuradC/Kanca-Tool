"""E2 — live/bake convergence, measured inside one Blender session.

The live path sends sampled clips over the wire; the baked path re-samples the
same scene through the glTF exporter.  Both are supposed to describe one
cutscene, so this experiment compares them at the source:

* **cut list**: frame, scene time, camera and shot name must be identical
  (they come from the same ``scene_shots()`` call, so any drift is a bug);
* **pose**: every animated node's translation, rotation and scale is compared
  at the glTF key times, against the live clip sample of the same frame.

  Only key times are compared, and that is deliberate: the exporter drops keys
  it considers redundant (96 samples become 55 for a rotation track), so
  comparing between keys would measure interpolation strategies (lerp vs slerp,
  Euler vs quaternion) rather than whether the two paths describe the same
  motion.  At the keys both paths are exact, and that is the claim.

The tolerance is stated rather than hoped for: poses are compared against
float32 rounding (glTF stores floats, the wire stores floats), and a quaternion
difference is reported as the rotation angle between the two orientations, with
the sign ambiguity removed (``q`` and ``-q`` are the same rotation).

    blender -b --factory-startup -P bench/harness/convergence.py -- --out /tmp/conv

Prints a single machine-readable line:
    E2 ok shots=4 animated=3 max_pos_m=... max_rot_deg=... max_scale=...
"""

from __future__ import annotations

import argparse
import json
import math
import struct
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "blender_addon"))
sys.path.insert(0, str(ROOT / "demo" / "blender"))

import bpy  # noqa: E402

import build_demo_scene  # noqa: E402
from kanca import anim, bake, blender_api as api  # noqa: E402

#: Positions in metres and scales are allowed this much absolute error: the
#: values travel as float32 through both paths.
POS_TOLERANCE = 1e-5
SCALE_TOLERANCE = 1e-5
#: Rotations are compared as the angle between orientations.
ROT_TOLERANCE_DEG = 0.01

COMPONENT = {5126: ("f", 4), 5123: ("H", 2), 5125: ("I", 4)}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="")
    return parser.parse_args(argv)


def glb_parts(path: Path) -> tuple[dict, bytes]:
    raw = path.read_bytes()
    _magic, _version, total = struct.unpack("<III", raw[:12])
    offset = 12
    doc: dict = {}
    blob = b""
    while offset < total:
        length, kind = struct.unpack("<II", raw[offset : offset + 8])
        chunk = raw[offset + 8 : offset + 8 + length]
        if kind == 0x4E4F534A:
            doc = json.loads(chunk.decode("utf-8"))
        else:
            blob = chunk
        offset += 8 + length
    return doc, blob


def accessor(doc: dict, blob: bytes, index: int) -> list:
    spec = doc["accessors"][index]
    view = doc["bufferViews"][spec["bufferView"]]
    fmt, size = COMPONENT[spec["componentType"]]
    width = WIDTH[spec["type"]]
    start = view.get("byteOffset", 0) + spec.get("byteOffset", 0)
    stride = view.get("byteStride") or size * width
    out = []
    for k in range(spec["count"]):
        values = struct.unpack_from("<" + fmt * width, blob, start + k * stride)
        out.append(values if width > 1 else values[0])
    return out


def gltf_animations(path: Path) -> dict[str, dict[str, list]]:
    """``{node_name: {path: [(time, value), ...]}}`` from the baked GLB."""
    doc, blob = glb_parts(path)
    nodes = [node.get("name", "") for node in doc.get("nodes", [])]
    out: dict[str, dict[str, list]] = {}
    for animation in doc.get("animations", []):
        for channel in animation["channels"]:
            sampler = animation["samplers"][channel["sampler"]]
            times = accessor(doc, blob, sampler["input"])
            values = accessor(doc, blob, sampler["output"])
            name = nodes[channel["target"]["node"]]
            out.setdefault(name, {})[channel["target"]["path"]] = list(zip(times, values))
    return out


def quat_angle_deg(a: tuple[float, ...], b: tuple[float, ...]) -> float:
    """Angle between two orientations, sign ambiguity removed.

    Computed from the norms of the sum and difference rather than as
    ``2*acos(dot)``: ``acos`` is infinitely steep near 1, so the conventional
    formula turns float32 rounding into apparent tenths of a degree and would
    swamp the comparison it is supposed to measure.
    """
    dot = sum(x * y for x, y in zip(a, b))
    sign = -1.0 if dot < 0.0 else 1.0
    diff = math.sqrt(sum((x - sign * y) ** 2 for x, y in zip(a, b)))
    total = math.sqrt(sum((x + sign * y) ** 2 for x, y in zip(a, b)))
    if total <= 0.0:
        return 0.0
    return math.degrees(2.0 * math.atan2(diff, total))


def main() -> int:
    args = parse_args()
    scene = build_demo_scene.build()
    fps = api.scene_fps(scene)

    live_shots = [
        {
            "frame": int(shot["frame"]),
            "time_s": float(shot["time_s"]),
            "camera_id": api.object_id(shot["camera"]),
            "name": str(shot["name"]),
        }
        for shot in api.scene_shots(scene)
    ]
    live_clips = {}
    for obj in scene.objects:
        clip = anim.extract(obj, scene)
        if clip is not None:
            live_clips[obj.name] = clip

    out_dir = Path(args.out) if args.out else Path(tempfile.mkdtemp(prefix="kanca-e2-"))
    result = bake.bake_scene(scene, str(out_dir))
    baked_animations = gltf_animations(Path(result["glb"]))
    sidecar = json.loads(Path(result["sidecar"]).read_text(encoding="utf-8"))

    # -- cut list ------------------------------------------------------
    baked_shots = [
        {
            "frame": int(shot["frame"]),
            "time_s": float(shot["time_s"]),
            "camera_id": int(shot["camera_id"]),
            "name": str(shot["name"]),
        }
        for shot in sidecar["shots"]
    ]
    shot_mismatches = [
        (live, baked)
        for live, baked in zip(live_shots, baked_shots)
        if live["frame"] != baked["frame"]
        or live["camera_id"] != baked["camera_id"]
        or live["name"] != baked["name"]
        or abs(live["time_s"] - baked["time_s"]) > 1e-9
    ]
    if len(live_shots) != len(baked_shots):
        shot_mismatches.append(("count", len(live_shots), len(baked_shots)))

    # -- poses ---------------------------------------------------------
    # Compare at the glTF key times: both paths are exact there, so any
    # difference is a real disagreement instead of an interpolation artifact.
    max_pos = 0.0
    max_rot = 0.0
    max_scale = 0.0
    worst_node = ""
    worst_key: dict = {}
    compared = 0
    for name, clip in live_clips.items():
        tracks = baked_animations.get(name)
        if not tracks:
            shot_mismatches.append(("missing animation", name))
            continue
        first_frame = int(clip["frame_start"])
        samples = clip["samples"]
        for path_name, points in tracks.items():
            for when, value in points:
                index = int(round(float(when) * fps)) - first_frame
                if index < 0 or index >= len(samples):
                    continue
                sample = samples[index]
                if path_name == "translation":
                    error = max(abs(a - b) for a, b in zip(sample[0:3], value))
                    if error > max_pos:
                        max_pos, worst_node = error, name
                elif path_name == "rotation":
                    error = quat_angle_deg(sample[3:7], value)
                    if error > max_rot:
                        max_rot = error
                        worst_key = {
                            "node": name,
                            "frame": index + first_frame,
                            "time_s": float(when),
                            "live": [round(v, 6) for v in sample[3:7]],
                            "baked": [round(float(v), 6) for v in value],
                        }
                elif path_name == "scale":
                    error = max(abs(a - b) for a, b in zip(sample[7:10], value))
                    max_scale = max(max_scale, error)
                compared += 1

    ok = (
        not shot_mismatches
        and max_pos <= POS_TOLERANCE
        and max_rot <= ROT_TOLERANCE_DEG
        and max_scale <= SCALE_TOLERANCE
        and compared > 0
    )
    detail = json.dumps(
        {
            "shots": len(live_shots),
            "animated": len(live_clips),
            "samples": compared,
            "max_pos_m": max_pos,
            "max_rot_deg": max_rot,
            "max_scale": max_scale,
            "worst_node": worst_node,
            "worst_rotation": worst_key,
            "tolerances": {
                "pos_m": POS_TOLERANCE,
                "rot_deg": ROT_TOLERANCE_DEG,
                "scale": SCALE_TOLERANCE,
            },
            "shot_mismatches": shot_mismatches,
            "glb": str(result["glb"]),
            "bake_seconds": float(result["seconds"]),
        },
        indent=2,
    )
    (out_dir / "e2-convergence.json").write_text(detail, encoding="utf-8")
    print(
        "E2 %s shots=%d mismatches=%d animated=%d samples=%d "
        "max_pos_m=%.3g max_rot_deg=%.3g max_scale=%.3g bake_s=%.3f worst=%s json=%s"
        % (
            "ok" if ok else "fail",
            len(live_shots), len(shot_mismatches), len(live_clips), compared,
            max_pos, max_rot, max_scale, float(result["seconds"]), worst_node or "-",
            out_dir / "e2-convergence.json",
        ),
        flush=True,
    )
    if worst_key and max_rot > ROT_TOLERANCE_DEG:
        print("  worst rotation:", json.dumps(worst_key), flush=True)
    if not ok and shot_mismatches:
        for entry in shot_mismatches[:5]:
            print("  mismatch:", entry, flush=True)
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
