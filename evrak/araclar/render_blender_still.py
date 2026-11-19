#!/usr/bin/env python3
"""Render the demo cutscene to a still for slides and the thesis.

    blender -b demo/blender/kanca_demo.blend -P evrak/araclar/render_blender_still.py -- \
        --out evrak/gorseller/01-blender-sahnesi.png

Uses the scene's own CAM_Wide and lights; adds a dark sky world because the
procedural demo scene is built with an empty world (it was made for live sync,
not for rendering).
"""

from __future__ import annotations

import argparse
import sys

import bpy


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="evrak/gorseller/01-blender-sahnesi.png")
    parser.add_argument("--frame", type=int, default=1)
    parser.add_argument("--samples", type=int, default=64)
    return parser.parse_args(argv)


def main() -> int:
    args = parse_args()
    scene = bpy.context.scene

    scene.camera = bpy.data.objects.get("CAM_Wide") or scene.camera
    scene.frame_set(args.frame)
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.render.filepath = args.out

    eevee = scene.eevee
    for attribute, value in (
        ("taa_render_samples", args.samples),
        ("use_gtao", True),
        ("use_raytracing", True),
        ("use_shadows", True),
    ):
        if hasattr(eevee, attribute):
            setattr(eevee, attribute, value)

    world = bpy.data.worlds.get("KancaSlides") or bpy.data.worlds.new("KancaSlides")
    world.use_nodes = True
    background = world.node_tree.nodes.get("Background")
    if background is not None:
        background.inputs["Color"].default_value = (0.035, 0.048, 0.075, 1.0)
        background.inputs["Strength"].default_value = 0.8
    scene.world = world

    # The demo's 900 W spot is tuned for the viewport; through AgX it clips the
    # sand and desaturates the hero. Dial it back for the still.
    spot = bpy.data.objects.get("Spot")
    if spot is not None and spot.data.type == "SPOT":
        spot.data.energy = 380.0
    scene.view_settings.exposure = -0.45

    bpy.ops.render.render(write_still=True)
    print(f"KANCA_STILL ok {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
