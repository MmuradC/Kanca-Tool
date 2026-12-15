"""Headless Blender smoke test for snapshot, LOD, and bake.

    blender -b --factory-startup -P tests/blender/smoke.py

Prints ``KANCA_BLENDER_SMOKE ok ...`` and exits 0 on success, 2 on failure.
"""

from __future__ import annotations

import json
import math
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "blender_addon"))
sys.path.insert(0, str(ROOT / "demo" / "blender"))

import bpy  # noqa: E402

import build_demo_scene  # noqa: E402
from kanca import anim, bake, blender_api as api, lod, snapshot  # noqa: E402


def rhr_normal(vertices, a: int, b: int, c: int):
    ax, ay, az = vertices[a]
    bx, by, bz = vertices[b]
    cx, cy, cz = vertices[c]
    ux, uy, uz = bx - ax, by - ay, bz - az
    vx, vy, vz = cx - ax, cy - ay, cz - az
    return (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)


def winding_is_godot(vertices, normals, indices, minimum_triangles: int = 3) -> float:
    """Fraction of triangles whose right-hand normal opposes the vertex normal.

    Godot treats clockwise winding as front-facing, so the right-hand-rule
    normal computed from the emitted order must point *into* the surface.
    """
    triangles = len(indices) // 3
    if triangles == 0:
        return 0.0
    inward = 0
    for tri in range(triangles):
        a, b, c = indices[tri * 3], indices[tri * 3 + 1], indices[tri * 3 + 2]
        n = rhr_normal(vertices, a, b, c)
        avg = (
            (normals[a][0] + normals[b][0] + normals[c][0]) / 3.0,
            (normals[a][1] + normals[b][1] + normals[c][1]) / 3.0,
            (normals[a][2] + normals[b][2] + normals[c][2]) / 3.0,
        )
        if sum(n[i] * avg[i] for i in range(3)) < 0.0:
            inward += 1
    if triangles < minimum_triangles:
        raise AssertionError(f"expected at least {minimum_triangles} triangles, got {triangles}")
    return inward / triangles


def check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    facts: dict[str, object] = {}
    try:
        scene = build_demo_scene.build()
        check(scene.render.fps == 24, "fps should be 24")
        check(len(scene.timeline_markers) == 4, f"expected 4 markers, got {len(scene.timeline_markers)}")

        depsgraph = bpy.context.evaluated_depsgraph_get()
        infos = snapshot.scan(scene)
        cameras = [i for i in infos.values() if i.node_type == 3]
        lights = [i for i in infos.values() if i.node_type == 4]
        meshes = [i for i in infos.values() if i.node_type == 2]
        check(len(infos) >= 15, f"expected >= 15 nodes, got {len(infos)}")
        check(len(cameras) == 3, f"expected 3 cameras, got {len(cameras)}")
        check(len(lights) == 2, f"expected 2 lights, got {len(lights)}")
        check(len(meshes) >= 10, f"expected >= 10 meshes, got {len(meshes)}")
        # Every id must be unique and non-zero; the parent map must resolve.
        check(len(set(infos.keys())) == len(infos), "duplicate node ids")
        check(all(node_id != 0 for node_id in infos), "node id 0 is reserved")
        hero = bpy.data.objects["Hero"]
        hero_id = int(api.object_id(hero))
        check(hero_id in infos, "hero must be in the snapshot")

        shots = api.scene_shots(scene)
        check(len(shots) == 4, f"expected 4 shots, got {len(shots)}")
        check([s["camera"].name for s in shots] == ["CAM_Wide", "CAM_Close", "CAM_Orbit", "CAM_Wide"], "shot camera order")

        # Animation clips: sampled TRS at scene fps, in Godot axis order.
        animated = [obj for obj in scene.objects if anim.sources(obj, scene)]
        check(len(animated) == 3, f"expected 3 animated objects, got {[o.name for o in animated]}")
        hero_clip = anim.extract(hero, scene)
        check(hero_clip is not None, "hero has no clip")
        check(hero_clip["name"] == "HeroAction", f"clip name: {hero_clip['name']}")
        check(hero_clip["fps"] == 24.0, f"clip fps: {hero_clip['fps']}")
        check(hero_clip["frame_start"] == 1 and hero_clip["frame_end"] == 96, "clip range")
        check(len(hero_clip["samples"]) == 96, f"clip samples: {len(hero_clip['samples'])}")
        first = hero_clip["samples"][0]
        check(all(abs(a - b) < 1e-4 for a, b in zip(first[:3], (0.0, 1.0, 0.0))), f"clip start: {first}")
        for sample in hero_clip["samples"]:
            length = math.sqrt(sum(c * c for c in sample[3:7]))
            check(abs(length - 1.0) < 1e-3, f"clip quaternion not unit: {length}")
        hero_fp = anim.fingerprint(hero, scene)
        check(hero_fp is not None, "hero fingerprint is None")

        # A keyframe edit must invalidate the clip; an edit to a channel that
        # has no f-curve (hero scale) must too, because clips bake statics.
        action = hero.animation_data.action
        channelbag = action.layers[0].strips[0].channelbag(hero.animation_data.action_slot)
        channelbag.fcurves[2].keyframe_points[1].co[1] += 1.0
        channelbag.fcurves[2].update()
        check(anim.fingerprint(hero, scene) != hero_fp, "keyframe edit did not change the fingerprint")
        check(anim.extract(hero, scene)["action_hash"] != hero_clip["action_hash"], "clip hash unchanged")
        hero_fp = anim.fingerprint(hero, scene)
        hero.scale = (1.25, 1.25, 1.25)
        check(anim.fingerprint(hero, scene) != hero_fp, "static channel edit did not change the fingerprint")
        facts["clips"] = len(animated)
        facts["clip_samples"] = len(hero_clip["samples"])

        vertices, normals, indices = api.mesh_data(hero, depsgraph)
        check(len(vertices) > 0 and len(indices) > 0, "hero mesh is empty")
        check(max(indices) < len(vertices), "index out of range")
        hero_ratio = winding_is_godot(vertices, normals, indices)
        check(hero_ratio > 0.98, f"hero winding not Godot-CW: {hero_ratio:.3f}")
        # Smooth geometry keeps sharing corners: splitting is by (position,
        # normal), so a smooth sphere must not explode into per-corner vertices.
        check(
            len(vertices) < len(indices) // 3,
            f"smooth hero normals were split unnecessarily: {len(vertices)} vertices",
        )
        facts["hero_vertices"] = len(vertices)
        facts["hero_triangles"] = len(indices) // 3

        pillar = bpy.data.objects["Pillar_0"]
        pv, pn, pi = api.mesh_data(pillar, depsgraph)
        pillar_ratio = winding_is_godot(pv, pn, pi)
        check(pillar_ratio == 1.0, f"flat faces must be exactly clockwise: {pillar_ratio:.3f}")

        # A flat-shaded cube must arrive with split (corner) normals: each of
        # its 6 faces keeps 4 unique position+normal pairs, so 8 shared corners
        # become 24 vertices. Averaged vertex normals would collapse them to 8
        # and draw gradients across flat faces in Godot.
        check(len(pv) == 24, f"flat cube should split to 24 vertices, got {len(pv)}")
        for tri in range(len(pi) // 3):
            n0, n1, n2 = pn[pi[tri * 3]], pn[pi[tri * 3 + 1]], pn[pi[tri * 3 + 2]]
            check(
                all(abs(n0[axis] - other[axis]) < 1e-6 for other in (n1, n2) for axis in range(3)),
                f"flat triangle {tri} carries smooth corner normals",
            )

        lod_result = lod.build_decimated(scene, hero, depsgraph, 0.35)
        check(lod_result is not None, "LOD1 generation returned None")
        lv, ln, li, lhash = lod_result
        ratio = len(li) / max(len(indices), 1)
        check(ratio <= 0.6, f"LOD1 should at least halve triangles, ratio={ratio:.2f}")
        lod_winding = winding_is_godot(lv, ln, li)
        check(lod_winding > 0.95, f"LOD winding not Godot-CW: {lod_winding:.3f}")
        facts["lod_triangles"] = len(li) // 3
        facts["lod_ratio"] = round(ratio, 3)

        # LOD2 is decimated from the full mesh with a smaller ratio and must be
        # strictly coarser than LOD1, with the same winding.
        depsgraph = bpy.context.evaluated_depsgraph_get()
        lod2_result = lod.build_decimated(scene, hero, depsgraph, lod.DEFAULT_RATIOS[2])
        check(lod2_result is not None, "LOD2 generation returned None")
        l2v, l2n, l2i, _ = lod2_result
        check(len(l2i) < len(li), f"LOD2 not coarser than LOD1: {len(l2i) // 3} >= {len(li) // 3}")
        lod2_winding = winding_is_godot(l2v, l2n, l2i)
        check(lod2_winding > 0.95, f"LOD2 winding not Godot-CW: {lod2_winding:.3f}")
        facts["lod2_triangles"] = len(l2i) // 3

        with tempfile.TemporaryDirectory(prefix="kanca-bake-") as tmp:
            result = bake.bake_scene(scene, tmp, log=lambda _m: None)
            glb = Path(result["glb"])
            sidecar_path = Path(result["sidecar"])
            check(glb.exists() and glb.stat().st_size > 0, "GLB not written")
            check(glb.read_bytes()[:4] == b"glTF", "GLB magic missing")
            check(sidecar_path.exists(), "sidecar not written")
            sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
            check(sidecar["format"] == "kanca-cutscene", "sidecar format")
            check(len(sidecar["shots"]) == 4, f"sidecar shots: {len(sidecar['shots'])}")
            check(len(sidecar["nodes"]) == len(infos), "sidecar node count")
            names = {shot["camera_name"] for shot in sidecar["shots"]}
            check(names == {"CAM_Wide", "CAM_Close", "CAM_Orbit"}, f"sidecar cameras: {names}")
            for shot in sidecar["shots"]:
                check(shot["camera_id"] in infos, "sidecar camera id not in snapshot")
                check(0.0 <= shot["time_s"] <= 10.0, "shot time out of range")
            facts["glb_bytes"] = result["glb_bytes"]
            facts["sidecar_shots"] = len(sidecar["shots"])

        # Headless playback clock ------------------------------------------
        # ``blender -b`` has no timeline playback, so without this clock
        # TIME_SYNC reports one frozen instant, the Godot director never
        # advances and the preview never leaves the first shot.
        check(api.headless_clock() is None, "clock active before it was started")
        check(api.time_sync(scene)["playing"] is False, "background Blender claims playback")
        clock = api.start_headless_clock(scene, loop=True)
        try:
            check(api.is_playing() is True, "clock did not take over the play state")
            started = api.time_sync(scene)
            check(started["playing"] is True, "clock is not playing")
            sleep_started = time.monotonic()
            time.sleep(0.2)
            moved = api.time_sync(scene)
            wall = time.monotonic() - sleep_started
            delta = float(moved["time_s"]) - float(started["time_s"])
            check(
                0.5 * wall <= delta <= 2.0 * wall,
                f"clock advanced {delta:.3f}s of scene time in {wall:.3f}s",
            )
            check(api.playstate(scene)["playing"] is True, "playstate reports no playback")
            check(int(moved["frame"]) > int(started["frame"]), "frame number did not advance")
            for _ in range(50):
                t = float(api.time_sync(scene)["time_s"])
                check(
                    clock.start_time - 1e-6 <= t <= clock.end_time + 1e-6,
                    f"clocked time {t:.3f} left the scene range",
                )
        finally:
            api.stop_headless_clock()
        check(api.headless_clock() is None, "clock still installed after stop")
        check(api.time_sync(scene)["playing"] is False, "play state survived the clock")
        facts["clock"] = clock.describe()
    except AssertionError as exc:
        print(f"KANCA_BLENDER_SMOKE fail: {exc}", flush=True)
        return 2
    except Exception as exc:  # noqa: BLE001 - report any Blender-side failure
        print(f"KANCA_BLENDER_SMOKE fail: {type(exc).__name__}: {exc}", flush=True)
        raise

    print(
        "KANCA_BLENDER_SMOKE ok nodes=%d cameras=%d lights=%d meshes=%d shots=%d "
        "clips=%d clip_samples=%d hero_tris=%d lod_tris=%d lod2_tris=%d lod_ratio=%.3f glb=%d" % (
            len(infos), len(cameras), len(lights), len(meshes), len(shots),
            facts["clips"], facts["clip_samples"],
            facts["hero_triangles"], facts["lod_triangles"], facts["lod2_triangles"],
            facts["lod_ratio"], facts["glb_bytes"],
        ),
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
