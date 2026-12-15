#!/usr/bin/env python3
"""Generate the diagrams used in the slide deck and the thesis chapter.

    python3 archive/tools/make_diagrams.py

Writes ``.svg`` sources and 1920x1080 ``.png`` renders into archive/images/.
rsvg-convert does the rasterisation so the fonts match the deck.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "archive" / "images"

BG = "#0f131a"
PANEL = "#171d27"
PANEL_ALT = "#111722"
BORDER = "#2a3342"
TEXT = "#e8edf5"
MUTED = "#93a0b4"
BLUE = "#5aa7ff"
GREEN = "#55c98a"
AMBER = "#e0b355"
RED = "#e06767"

FONT = "DejaVu Sans"


def esc(value: str) -> str:
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def text(x: float, y: float, value: str, size: int = 22, fill: str = TEXT,
         weight: str = "normal", anchor: str = "start") -> str:
    return (
        f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" '
        f'fill="{fill}" font-weight="{weight}" text-anchor="{anchor}">{esc(value)}</text>'
    )


def box(x: float, y: float, w: float, h: float, fill: str = PANEL,
        stroke: str = BORDER, radius: float = 12, width: float = 1.5) -> str:
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>'
    )


def arrow(x1: float, y1: float, x2: float, y2: float, color: str = BLUE,
          width: float = 2.5, dashed: bool = False) -> str:
    dash = ' stroke-dasharray="8 7"' if dashed else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
        f'stroke-width="{width}"{dash} marker-end="url(#arrow-{color.strip("#")})"/>'
    )


def defs() -> str:
    colours = [BLUE, GREEN, AMBER, RED, MUTED]
    markers = "".join(
        f'<marker id="arrow-{c.strip("#")}" viewBox="0 0 10 10" refX="9" refY="5" '
        f'markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{c}"/></marker>'
        for c in colours
    )
    return f"<defs>{markers}</defs>"


def svg(width: int, height: int, body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">'
        f'{defs()}<rect width="{width}" height="{height}" fill="{BG}"/>{body}</svg>\n'
    )


def header(title: str, subtitle: str) -> str:
    return text(64, 78, title, 46, TEXT, "bold") + text(64, 116, subtitle, 22, MUTED)


# ---------------------------------------------------------------------------
# 05 · Architecture
# ---------------------------------------------------------------------------


def architecture() -> str:
    body = [header("Kanca architecture", "Editing in Blender → running Godot scene, live")]

    left_x, left_w = 64, 500
    right_x, right_w = 1036, 500
    top, height = 160, 640
    body.append(box(left_x, top, left_w, height, PANEL))
    body.append(box(right_x, top, right_w, height, PANEL))
    body.append(text(left_x + 24, top + 40, "Blender eklentisi", 26, TEXT, "bold"))
    body.append(text(right_x + 24, top + 40, "Godot eklentisi", 26, TEXT, "bold"))

    left_items = [
        ("depsgraph_update_post", "frame_change_post · dirty cluster (main thread)"),
        ("bpy.app.timers · 30 Hz", "merging · serialization · queuing"),
        ("KancaServer", "WriterThread · ReaderThread · limited queue"),
        ("LOD production (Decimate)", "MIN_TRIANGLES = 256 · cache · empty response"),
        ("Bake", "GLB + cutscene.json (headless)"),
    ]
    y = top + 66
    for title, subtitle in left_items:
        body.append(box(left_x + 20, y, left_w - 40, 86, PANEL_ALT))
        body.append(text(left_x + 40, y + 34, title, 20, TEXT, "bold"))
        body.append(text(left_x + 40, y + 62, subtitle, 16, MUTED))
        y += 104

    right_items = [
        ("KancaRuntime (autoload)", "connection · status · statistics"),
        ("KancaProtocol", "framing · codec · golden vectors"),
        ("KancaRegistry", "kanca_id → NodePath (referanslar korunur)"),
        ("KancaApplier", "mesh · transform · light · camera · material"),
        ("KancaDirector · LOD Manager", "shot list · clip · pixel radius"),
        ("Free examination camera", "C · orbit · shift · F"),
    ]
    y = top + 66
    for title, subtitle in right_items:
        body.append(box(right_x + 20, y, right_w - 40, 70, PANEL_ALT))
        body.append(text(right_x + 40, y + 30, title, 20, TEXT, "bold"))
        body.append(text(right_x + 40, y + 56, subtitle, 16, MUTED))
        y += 86

    band_x, band_w = 620, 360
    body.append(box(band_x, top, band_w, height, PANEL_ALT, BLUE, 12, 2))
    body.append(text(band_x + band_w / 2, top + 40, "Wire protocol", 26, TEXT, "bold", "middle"))
    body.append(text(band_x + band_w / 2, top + 72, "TCP · loopback · TCP_NODELAY", 16, MUTED, anchor="middle"))

    body.append(text(band_x + 24, top + 130, "frame", 17, BLUE, "bold"))
    body.append(text(band_x + 24, top + 162, "u32 length | u16 opcode", 16, TEXT))
    body.append(text(band_x + 24, top + 188, "u32 seq | payload", 16, TEXT))

    body.append(text(band_x + 24, top + 244, "reliability", 17, GREEN, "bold"))
    body.append(text(band_x + 24, top + 276, "revision per node", 16, TEXT))
    body.append(text(band_x + 24, top + 302, "ACK (node_id, revision, kind)", 16, TEXT))
    body.append(text(band_x + 24, top + 328, "only unacknowledged delta", 16, TEXT))

    body.append(text(band_x + 24, top + 384, "classes", 17, AMBER, "bold"))
    body.append(text(band_x + 24, top + 416, "control: never falls", 16, TEXT))
    body.append(text(band_x + 24, top + 442, "bulk: limited queue, last one wins", 16, TEXT))
    body.append(text(band_x + 24, top + 468, "PING / PONG · TIME_SYNC", 16, TEXT))

    body.append(text(band_x + 24, top + 524, "flow", 17, RED, "bold"))
    body.append(text(band_x + 24, top + 556, "LOD_REQUEST → LOD_VARIANT", 16, TEXT))
    body.append(text(band_x + 24, top + 582, "empty variant = no level", 16, TEXT))
    body.append(text(band_x + 24, top + 608, "MATERIAL · MESH_REPLACE", 16, TEXT))

    # Direction arrows between the columns and the band. Blue is server→client,
    # green is client→server; the legend below names them so the gap stays clean.
    body.append(arrow(left_x + left_w + 6, top + 250, band_x - 8, top + 250, BLUE))
    body.append(arrow(band_x - 8, top + 500, left_x + left_w + 6, top + 500, GREEN))

    body.append(arrow(band_x + band_w + 8, top + 250, right_x - 6, top + 250, BLUE))
    body.append(arrow(right_x - 6, top + 500, band_x + band_w + 8, top + 500, GREEN))

    body.append(text(64, 848, "blue: server → client (state, delta, clips) · green: client → server (ACK, PING, LOD request)", 18, MUTED))
    body.append(text(64, 880, "Bake exports the same scene as deterministic glTF + cutscene.json.", 18, MUTED))
    return svg(1600, 900, "".join(body))


# ---------------------------------------------------------------------------
# 06 · Handshake and steady state
# ---------------------------------------------------------------------------


def handshake() -> str:
    body = [header("Live stream: handshake and steady state", "Each arrow is a frame; the sequence number and ACK compensate for loss")]

    gx, bx = 360, 1240
    bottom = 770
    body.append(box(gx - 150, 150, 300, 58, PANEL, BLUE, 10, 2))
    body.append(text(gx, 188, "Godot istemcisi", 24, TEXT, "bold", "middle"))
    body.append(box(bx - 150, 150, 300, 58, PANEL, AMBER, 10, 2))
    body.append(text(bx, 188, "Blender server", 24, TEXT, "bold", "middle"))
    body.append(f'<line x1="{gx}" y1="218" x2="{gx}" y2="{bottom}" stroke="{BORDER}" stroke-width="2" stroke-dasharray="6 8"/>')
    body.append(f'<line x1="{bx}" y1="218" x2="{bx}" y2="{bottom}" stroke="{BORDER}" stroke-width="2" stroke-dasharray="6 8"/>')

    rows = [
        ("right", "HELLO  {client_uuid, last_generation}", BLUE),
        ("left", "HELLO_ACK  {version, fps, scene}", BLUE),
        ("left", "SCENE_RESET  {generation}  ·  SHOTS  ·  WELCOME", BLUE),
        ("left", "NODE_UPSERT · MESH_REPLACE · MATERIAL · LIGHT · CAMERA · CLIP", AMBER),
        ("right", "ACK  {node_id, revision, kind}", GREEN),
        ("left", "TRANSFORM (only changing nodes)", AMBER),
        ("right", "PING  (1 Hz)", GREEN),
        ("left", "PONG", BLUE),
        ("left", "TIME_SYNC  {time_s, frame, playing}  (10 Hz)", BLUE),
        ("right", "LOD_REQUEST  {node_id, level}", RED),
        ("left", "LOD_VARIANT  {mesh}  - if empty, no level", RED),
        ("left", "TRANSFORM (new revision after ACK)", AMBER),
    ]
    y = 262
    for direction, label, colour in rows:
        if direction == "right":
            body.append(arrow(gx + 8, y, bx - 8, y, colour, 2.2))
            body.append(text((gx + bx) / 2, y - 11, label, 17, TEXT, anchor="middle"))
        else:
            body.append(arrow(bx - 8, y, gx + 8, y, colour, 2.2))
            body.append(text((gx + bx) / 2, y - 11, label, 17, TEXT, anchor="middle"))
        y += 44

    body.append(box(64, 794, 1472, 82, PANEL_ALT, GREEN, 10, 1.5))
    body.append(text(88, 826, "If ACK does not come, the revision is sent again.", 18, TEXT, "bold"))
    body.append(text(88, 854, "The server difference is generated according to the last ACKed revision, not the last sent revision.", 16, MUTED))
    return svg(1600, 900, "".join(body))


# ---------------------------------------------------------------------------
# 07 · LOD hysteresis
# ---------------------------------------------------------------------------


def lod() -> str:
    body = [header("Client-side LOD", "Screen-space radius + hysteresis: no flickering when the camera moves at the edge")]

    body.append(box(64, 160, 1472, 96, PANEL_ALT, BORDER))
    body.append(text(88, 200, "r_px = r_world · viewport_h / (2 · tan(fov/2) · d)", 24, TEXT, "bold"))
    body.append(text(88, 232, "world radius from AABB; d camera–center distance; viewport_h logical height", 17, MUTED))

    axis_x, axis_y, axis_w = 120, 560, 1360
    body.append(f'<line x1="{axis_x}" y1="{axis_y}" x2="{axis_x + axis_w}" y2="{axis_y}" stroke="{MUTED}" stroke-width="2"/>')

    def x_of(px: float) -> float:
        return axis_x + (px / 320.0) * axis_w

    zones = [
        (0, 170, "LOD1", "low triangle", BLUE),
        (170, 230, "histerezis", "150 ms", AMBER),
        (230, 320, "LOD0", "tam mesh", GREEN),
    ]
    for lo, hi, title, subtitle, colour in zones:
        x1, x2 = x_of(lo), x_of(hi)
        body.append(box(x1 + 3, axis_y - 150, x2 - x1 - 6, 150, PANEL, colour, 8, 2))
        body.append(text((x1 + x2) / 2, axis_y - 96, title, 28, colour, "bold", "middle"))
        body.append(text((x1 + x2) / 2, axis_y - 64, subtitle, 16, MUTED, anchor="middle"))

    # Transitions sit above the bands so they never cross the band labels.
    body.append(arrow(x_of(245), 330, x_of(155), 330, BLUE, 2.4))
    body.append(text((x_of(245) + x_of(155)) / 2, 312, "LOD0 → LOD1: r < 170 px", 18, TEXT, anchor="middle"))
    body.append(arrow(x_of(155), 376, x_of(245), 376, GREEN, 2.4))
    body.append(text((x_of(155) + x_of(245)) / 2, 358, "LOD1 → LOD0: r > 230 px", 18, TEXT, anchor="middle"))

    for px, label in ((170, "170 px"), (200, "200 px threshold"), (230, "230 px")):
        x = x_of(px)
        body.append(f'<line x1="{x}" y1="{axis_y - 158}" x2="{x}" y2="{axis_y + 12}" stroke="{TEXT}" stroke-width="2" stroke-dasharray="6 6"/>')
        body.append(text(x, axis_y + 44, label, 18, TEXT, "bold" if px == 200 else "normal", "middle"))

    body.append(text(axis_x, axis_y + 86, "0 px", 16, MUTED))
    body.append(text(axis_x + axis_w, axis_y + 86, "320 px", 16, MUTED, anchor="end"))
    body.append(text(axis_x + axis_w / 2, axis_y + 86, "screen-space radius", 16, MUTED, anchor="middle"))
    body.append(text(axis_x + axis_w / 2, axis_y + 120,
                     "Hysteresis band: the level does not change between two thresholds; at least 150 ms is waited after each transition.",
                     17, AMBER, anchor="middle"))

    body.append(box(64, 720, 1472, 132, PANEL_ALT, BORDER))
    body.append(text(88, 756, "If the server cannot produce it, it returns an empty LOD_VARIANT", 20, TEXT, "bold"))
    body.append(text(88, 788, "Meshes below MIN_TRIANGLES = 256 are meaninglessly distorted with Decimate; the client stays at LOD0.", 17, MUTED))
    body.append(text(88, 816, "The client stays on full mesh even after the 3-second timeout; it does not request the same level again.", 17, MUTED))
    return svg(1600, 900, "".join(body))


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    diagrams = {
        "05-architecture": architecture(),
        "06-handshake": handshake(),
        "07-lod-hysteresis": lod(),
    }
    for name, content in diagrams.items():
        svg_path = OUT / f"{name}.svg"
        png_path = OUT / f"{name}.png"
        svg_path.write_text(content, encoding="utf-8")
        subprocess.run(
            ["rsvg-convert", "-w", "1920", "-h", "1080", "-o", str(png_path), str(svg_path)],
            check=True,
        )
        print(f"wrote {png_path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
