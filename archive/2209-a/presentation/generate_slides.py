#!/usr/bin/env python3
"""Kanca 2209-A presentation - black/white vector slide generator.

One source: this script. Output: slide-01..12.svg (1600x900, 16:9, pure vector).
PDF: build.sh (rsvg-convert + pdfunite).

Note: 1600x900 px @ 96dpi = 16.667x9.375 in; The PDF is scaled to 13.333x7.5 in.
"""
import os
import itertools
import base64

W, H = 1600, 900
ML, MR = 96, 96
CW = W - ML - MR          # 1408
FOOT = 822                # underline
SANS = "Noto Sans, sans-serif"
MONO = "JetBrains Mono, monospace"
INK = "#000000"
PAPER = "#ffffff"

PAGE = itertools.count(1)
TOTAL = 12

def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))

def t(x, y, s, size=22, w=400, fam=SANS, anchor="start", ls=0, fill=INK):
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    l = f' letter-spacing="{ls}"' if ls else ""
    return (f'<text x="{x}" y="{y}" font-family="{fam}" font-size="{size}" '
            f'font-weight="{w}"{l} fill="{fill}"{a}>{esc(s)}</text>')

def mono(x, y, s, size=13, anchor="start", ls=2, fill=INK, w=400):
    return t(x, y, s, size=size, w=w, fam=MONO, anchor=anchor, ls=ls, fill=fill)

def rule(x1, y1, x2, y2=None, sw=1.4, color=INK):
    if y2 is None:
        y2 = y1
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{sw}"/>'

def box(x, y, w, h, fill="none", sw=1.6, rx=0):
    r = f' rx="{rx}"' if rx else ""
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}"{r} fill="{fill}" '
            f'stroke="{INK}" stroke-width="{sw}"/>')

def arrow_h(x1, x2, y, sw=1.6):
    head = f'<path d="M{x2} {y} L{x2-11} {y-5.5} L{x2-11} {y+5.5} Z" fill="{INK}"/>'
    return f'<line x1="{x1}" y1="{y}" x2="{x2-8}" y2="{y}" stroke="{INK}" stroke-width="{sw}"/>' + head

def arrow_v(x, y1, y2, sw=1.6):
    head = f'<path d="M{x} {y2} L{x-5.5} {y2-11} L{x+5.5} {y2-11} Z" fill="{INK}"/>'
    return f'<line x1="{x}" y1="{y1}" x2="{x}" y2="{y2-8}" stroke="{INK}" stroke-width="{sw}"/>' + head

def bullets(x, y, items, size=22, lh=38, mark="-"):
    out = []
    for i, it in enumerate(items):
        yy = y + i * lh
        out.append(t(x, yy, f"{mark}  {it}", size=size))
    return "".join(out)

def frame(sec):
    page = next(PAGE)
    out = []
    out.append(micro(ML, 50, "KANCA", ls=3.6))
    out.append(mono(ML + 78, 50, "", 11, ls=0))
    out.append(micro(ML + 96, 50, sec, ls=3.2))
    out.append(mono(W - MR, 50, f"{page:02d} / {TOTAL:02d}", 11, ls=1.4, anchor="end"))
    out.append(rule(ML, 72, W - MR))
    out.append(rule(ML, FOOT, W - MR))
    out.append(mono(ML, FOOT + 30, "Muhammed Murad Chamaa · TÜBİTAK 2209-A · 5 November 2026", 11, ls=0.9))
    return "".join(out)

def doc(body, bg=PAPER):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{W}" height="{H}" viewBox="0 0 {W} {H}">\n'
            f'<rect width="{W}" height="{H}" fill="{bg}"/>\n' + body + "\n</svg>\n")

def mark(x, y, s=1.0, stroke=INK, fill=None):
    """Kanca sign. (x,y) upper-left corner; will die; native box ~90x166."""
    fill = stroke if fill is None else fill
    g = []
    g.append(f'<g transform="translate({x} {y}) scale({s}) translate(-94 -24)">')
    g.append(f'<g fill="none" stroke="{stroke}" stroke-linejoin="round">')
    g.append(f'<circle cx="110" cy="40" r="13" stroke-width="6"/>')
    g.append(f'<path d="M110 53 L110 150 A34 34 0 0 0 178 150 L171 122" stroke-width="12"/>')
    g.append('</g>')
    g.append(f'<path d="M165 122 L177 123 L161 99 Z" fill="{fill}"/>')
    g.append(f'<path d="M173 115 L181 116 L170 106 Z" fill="{fill}"/>')
    g.append('</g>')
    return "".join(g)

BASE = os.path.dirname(os.path.abspath(__file__))

def image_slot(x, y, w, h, idx, label):
    """Vector frame. If visual-NN.png or .jpg exists it is embedded; otherwise the placeholder remains."""
    for ext, mime in (("png", "image/png"), ("jpg", "image/jpeg"), ("jpeg", "image/jpeg")):
        path = os.path.join(BASE, f"visual-{idx:02d}.{ext}")
        if os.path.exists(path):
            data = base64.b64encode(open(path, "rb").read()).decode("ascii")
            return (f'<image x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid slice" '
                    f'xlink:href="data:{mime};base64,{data}"/>'
                    + f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="{INK}" stroke-width="1.4"/>')
    return placeholder(x, y, w, h, f"VISUAL {idx:02d}")

def slide_title(title, sub=None):
    s = [disp(ML, 144, title, size=46, ls=-1.5)]
    if sub:
        s.append(t(ML, 182, sub, size=20, w=400, ls=-0.1))
    return "".join(s)


def disp(x, y, s, size=46, w=700, ls=-1.4, fill=INK):
    """Display: large, tight letter spacing."""
    return t(x, y, s, size=size, w=w, ls=ls, fill=fill)

def micro(x, y, s, ls=3.2, size=11, fill=INK):
    """Micro label: capital letter, wide letter spacing."""
    return mono(x, y, s.upper(), size, ls=ls, fill=fill)

def num(x, y, s, size=56, w=800, fill=INK, anchor="start"):
    """Numerical emphasis: mono, ExtraBold, negative spacing."""
    return t(x, y, s, size=size, w=w, fam=MONO, ls=-2, fill=fill, anchor=anchor)

def cap(x, y, s, size=15):
    """Description: italics, lowercase."""
    return (f'<text x="{x}" y="{y}" font-family="{SANS}" font-size="{size}" '
            f'font-style="italic" fill="{INK}">{esc(s)}</text>')

def placeholder(x, y, w, h, label="VISUAL"):
    """Empty vector placeholder: dashed frame + corner tabs + label."""
    o = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="{INK}" '
         f'stroke-width="1.4" stroke-dasharray="8 7"/>']
    k = 18
    for cx, cy, dx, dy in ((x, y, 1, 1), (x + w, y, -1, 1), (x, y + h, 1, -1), (x + w, y + h, -1, -1)):
        o.append(f'<path d="M{cx+dx*k} {cy} L{cx} {cy} L{cx} {cy+dy*k}" fill="none" '
                 f'stroke="{INK}" stroke-width="2.6"/>')
    o.append(mono(x + w / 2, y + h / 2 + 4, label, 11, ls=2.4, anchor="middle"))
    return "".join(o)

# ---------------------------------------------------------------- 01 caps
def s01():
    page = next(PAGE)
    b = []
    b.append(mark(ML, 112, 1.0))
    b.append(mono(W - MR, 130, "5 NOVEMBER 2026", 11, ls=2.6, anchor="end"))
    b.append(micro(ML, 338, "TÜBİTAK 2209-A · 2026 term · undergraduate graduation project", ls=2.6))
    b.append(disp(ML, 456, "Kanca", size=132, ls=-5))
    b.append(t(ML, 508, "Blender → Godot live cutscene synchronization and measurement",
               size=24, ls=-0.2))
    b.append(rule(ML, 548, W - MR, sw=2))

    cols = [(96, "APPLICATION", "11 November 2026 17:30"),
            (560, "SCOPE", "3 months · IP1 + IP2"),
            (1024, "BUDGET", "3,000 TL")]
    for x, k, v in cols:
        b.append(micro(x, 602, k, ls=2.8))
        b.append(t(x, 642, v, size=21, w=700, ls=-0.3))

    b.append(box(ML, 690, CW, 96, fill=INK, sw=0))
    b.append(micro(ML + 28, 724, "Output of the support period", ls=2.6, fill=PAPER))
    b.append(t(ML + 28, 760, "Measurement infrastructure · three scale stages (10/100/1000 nodes) · E1 and E2 experiments",
               size=19, fill=PAPER))

    b.append(mono(ML, FOOT + 30, "Muhammed Murad Chamaa · [Department] · Advisor: [Consultant]", 11, ls=0.9))
    b.append(mono(W - MR, 50, f"{page:02d} / {TOTAL:02d}", 11, ls=1.4, anchor="end"))
    return doc("".join(b))

# ---------------------------------------------------------------- 02 problems
def s02():
    b = [frame("PROBLEM")]
    b.append(slide_title("Full circle with every change",
                         "Today's cycle requires five steps for a single camera angle change."))
    steps = [("01", ["In Blender", "arrangement"]),
             ("02", ["glTF outward", "aktarma"]),
             ("03", ["Import to Godot", "bekleme"]),
             ("04", ["Sahneyi", "reload"]),
             ("05", ["Kesmeleri", "handmade"])]
    y, h, w, gap = 262, 104, 240, 32
    for i, (num, lines) in enumerate(steps):
        x = ML + i * (w + gap)
        b.append(box(x, y, w, h))
        b.append(mono(x + 14, y + 26, num, 12, ls=1.5))
        b.append(t(x + 14, y + 62, lines[0], size=17))
        b.append(t(x + 14, y + 86, lines[1], size=17))
        if i < len(steps) - 1:
            b.append(arrow_h(x + w + 3, x + w + gap - 3, y + h // 2))

    b.append(mono(ML, 424, "LOSS", 12, ls=2.5))
    b.append(rule(ML, 436, W - MR))
    lost = [(96, "Interrupt timing", "not data, manual installation"),
            (546, "Stage every round", "reloading"),
            (996, "Which data and how much?", "going with delay: unmeasured")]
    for x, l1, l2 in lost:
        b.append(t(x, 480, l1, size=22, w=700))
        b.append(t(x, 508, l2, size=22))

    b.append(box(ML, 596, CW, 76, fill=INK, sw=0))
    b.append(t(ML + 28, 640, "Result: iteration time gets longer, timing error cannot be measured.",
               size=22, fill=PAPER))
    b.append(t(ML, 726, "Kanca translates this cycle into live, incremental synchronization - the scene is edited without reloading.",
               size=19))
    return doc("".join(b))

# ---------------------------------------------------------------- 03 evidence
def s03():
    b = [frame("CURRENT SITUATION")]
    b.append(slide_title("Prototype works: seven suites green",
                         "Preliminary work has been completed. This is the input to the project - not the output (→ 08)."))
    stats = [(96, "24", "golden vector", "same bytes in both languages"),
             (430, "7/7", "smoke suite", "codec · Blender · live tour · Studio"),
             (764, "18", "knotted demo", "3 cameras · 4 cuts · 3 clips")]
    for x, big, label, sub in stats:
        b.append(box(x, 236, 300, 168, fill=INK, sw=0))
        b.append(num(x + 20, 306, big, size=62, fill=PAPER))
        b.append(mono(x + 22, 330, label, 12, ls=1.8, fill=PAPER))
        b.append(t(x + 22, 366, sub, size=14, fill=PAPER))
        b.append(t(x + 22, 388, "", size=14, fill=PAPER))

    b.append(box(1120, 236, 384, 168))
    code = ["$ ./tests/smoke.sh", "pass python-codec 54", "pass gdscript-codec 24",
            "pass live-roundtrip", "passed=7 skipped=0", "failed=0"]
    for i, line in enumerate(code):
        b.append(mono(1140, 264 + i * 24, line, 12, ls=0, fill=INK))

    b.append(mono(ML, 470, "MEASURED", 12, ls=2.5))
    b.append(rule(ML, 482, W - MR))
    b.append(bullets(ML, 526, [
        "The protocol is the same at the byte level in both languages ​​- 24 golden vectors",
        "LOD ratio 0.350: 2208 → 772 triangles (Decimate)",
        "Live tour: ACK, cut list, clip playback, time alignment < 40 ms",
    ], size=21, lh=40))

    b.append(mono(ML, 700, "ENVIRONMENT", 12, ls=2.5))
    b.append(rule(ML, 712, W - MR))
    b.append(mono(ML, 742, "Blender 5.2.3 LTS  ·  Godot 4.7.2  ·  Python 3.14.9  ·  i9-13900H / 31 GiB / RTX 5060",
                  13, ls=0.5))
    return doc("".join(b))

# ---------------------------------------------------------------- 03b images
def s_visual():
    b = [frame("IMAGES")]
    b.append(slide_title("The visible face of the prototype",
                         "Three screens: source scene, live preview, single-pane management."))
    slots = [(96, "01", "Demo cutscene in Blender"),
             (572, "02", "Godot live preview HUD on"),
             (1048, "03", "Kanca Studio · diary and status")]
    for i, (x, n, label) in enumerate(slots, start=1):
        b.append(image_slot(x, 232, 440, 248, i, label))
        b.append(micro(x, 512, n, ls=2.4))
        b.append(t(x + 30, 512, label, size=16, ls=-0.2))
    b.append(rule(ML, 556, W - MR))
    b.append(mono(ML, 588, "SQUARE RATIO 16:9 · RECOMMENDED 1600×900 · FRAME AND LABELS REMAIN VECTOR",
                  11, ls=1.4))
    b.append(t(ML, 640, "These three images prove the three faces of the protocol: source scene, live transmission, management.",
               size=19, w=700))
    b.append(cap(ML, 672, "Screenshots are placed in these frames; the rest of the slide is pure vector."))
    b.append(t(ML, 736, "The demo scene is procedural: 18 nodes · 3 cameras · 4 cuts · 3 clips.", size=18))
    return doc("".join(b))

# ---------------------------------------------------------------- 04 solutions
def s04():
    b = [frame("SOLUTION")]
    b.append(slide_title("Two paths, one source of truth",
                         "The same scene is delivered in two forms: fast iteration and deterministic output."))
    b.append(box(ML, 226, CW, 54, fill=INK, sw=0))
    b.append(mono(ML + 24, 259, "THE ONLY SOURCE OF TRUTH: THE BLENDER STAGE", 13, ls=2.2, fill=PAPER))

    panels = [(96, "LIVE ROAD", ["Blender opens a TCP server;", "Client on Godot connects",
                                 "Changing data with revision/ACK", "flows as a delta",
                                 "The clip goes once, at Godot", "local plays (TIME_SYNC 10 Hz)"]),
              (884, "BAKE ROAD", ["Headless Blender → GLB +", "cutscene.json side file",
                                  "KancaBakedPlayer in Godot import", "Sets the cut list",
                                  "Deterministic, versionable", "delivery printout"])]
    for x, label, lines in panels:
        b.append(box(x, 306, 620, 300))
        b.append(mono(x + 24, 342, label, 12, ls=2.5))
        b.append(rule(x + 24, 356, x + 596))
        for i, line in enumerate(lines):
            b.append(t(x + 24, 396 + i * 30 + (i // 2) * 14, line, size=18))

    b.append(arrow_h(724, 876, 456))

    b.append(mono(ML, 660, "CLAIM OF THE THESIS", 12, ls=2.5))
    b.append(rule(ML, 672, W - MR))
    b.append(t(ML, 712, "The live path and the bake path give the same result in interrupt timing - and this can be measured.",
               size=24, w=700))
    b.append(t(ML, 748, "Under S2, this convergence is measured in squares over 10 runs (E2).", size=19))
    return doc("".join(b))

def arrow_lr(x1, x2, y, sw=1.6):
    d = 1 if x2 > x1 else -1
    head = (f'<path d="M{x2} {y} L{x2-d*11} {y-5.5} L{x2-d*11} {y+5.5} Z" fill="{INK}"/>')
    return (f'<line x1="{x1+d*8}" y1="{y}" x2="{x2-d*8}" y2="{y}" stroke="{INK}" '
            f'stroke-width="{sw}"/>') + head

# ---------------------------------------------------------------- 05 architecture
def s05():
    b = [frame("ARCHITECTURAL")]
    b.append(slide_title("Three layers, two ends",
                         "bpy on main thread only; network threads only move bytes."))
    bx = [(96, "BLENDER ADD-ON", ["depsgraph → dirty cluster", "timer → merge",
                                     "KancaServer · 2 threads", "revision / ACK table",
                                     "LOD generation with Decimate", "bake → GLB + sidecar"]),
          (584, "WIRE PROTOCOL", ["TCP · loopback", "little-endian binary framework",
                                  "HANDshake/delta/ACK", "time sync/LOD request",
                                  "One specification, two codecs", "24 golden vectors"]),
          (1072, "GODOT PLUG-ON", ["KancaRuntime (autoload)", "Protocol · Registry",
                                     "Applier · Director", "LodManager",
                                     "Dock · BakedPlayer", "scene won't reload"])]
    for x, label, lines in bx:
        b.append(box(x, 226, 432, 336))
        b.append(mono(x + 22, 262, label, 12, ls=2))
        b.append(rule(x + 22, 276, x + 410))
        for i, line in enumerate(lines):
            b.append(t(x + 22, 316 + i * 34, line, size=17))
    b.append(arrow_lr(536, 576, 350))
    b.append(arrow_lr(1016, 1064, 350))
    b.append(arrow_lr(1064, 1016, 430))
    b.append(mono(606, 534, "→ data ← ACK/PING/LOD request", 11, ls=0.6))

    b.append(box(ML, 606, CW, 96))
    b.append(mono(ML + 22, 636, "THREAD AGREEMENT", 11, ls=2))
    b.append(mono(ML + 22, 664, "bpy → main thread only reader/writer → byte only control/bulk queues maintain global order",
                  12, ls=0))
    b.append(mono(ML + 22, 686, "bulk frame cannot pass NODE_UPSERT queued before it", 12, ls=0))

    b.append(t(ML, 760, "The state is not lost if the connection is lost: the full state is resent with SCENE_RESET.", size=19))
    return doc("".join(b))

# ---------------------------------------------------------------- 06 protocols
def s06():
    b = [frame("PROTOCOL")]
    b.append(slide_title("Framework: 4 fields, 22 opcodes",
                         "Cutting timing and animation are first class data in the protocol for the first time."))
    parts = [(96, 250, "u32", "uzunluk"), (346, 170, "u16", "opcode"),
             (516, 200, "u32", "seq"), (716, 788, "payload", "≤ 16 MB")]
    for x, w, big, small in parts:
        filled = (big == "payload")
        b.append(box(x, 236, w, 72, fill=(INK if filled else "none"), sw=(0 if filled else 1.6)))
        b.append(t(x + w / 2, 268, big, size=20, w=700, anchor="middle",
                   fill=(PAPER if filled else INK)))
        b.append(mono(x + w / 2, 290, small, 11, ls=1, anchor="middle",
                      fill=(PAPER if filled else INK)))
    b.append(mono(ML, 336, "monotonic increasing seq frame merging (FrameDecoder.feed) bounds-controlled Reader", 12, ls=0))

    b.append(mono(ML, 404, "OPCODE", 12, ls=2.5))
    b.append(rule(ML, 416, W - MR))
    chips = ["HELLO", "HELLO_ACK", "SCENE_RESET", "NODE_UPSERT", "TRANSFORM", "MESH_REPLACE",
             "SHOTS", "CLIP", "TIME_SYNC", "LOD_VARIANT", "ACK", "ERROR"]
    for i, c in enumerate(chips):
        col, row = i % 6, i // 6
        x = ML + col * 236
        y = 448 + row * 46
        b.append(box(x, y - 24, 210, 34, sw=1.2))
        b.append(mono(x + 12, y, c, 12, ls=0.5))

    b.append(mono(ML, 578, "THREE DESIGN DECISIONS", 12, ls=2.5))
    b.append(rule(ML, 590, W - MR))
    cols = [(96, "DELTA", ["not last sent,", "the last ACKed revision", "is based on"]),
            (546, "ANIMATION", ["the clip goes once,", "It plays locally on Godot;", "TIME_SYNC 10 Hz"]),
            (996, "LOD", ["client loot: pixel", "radius + hysteresis,", "variant on request"])]
    for x, label, lines in cols:
        b.append(mono(x, 630, label, 12, ls=2))
        for i, line in enumerate(lines):
            b.append(t(x, 664 + i * 26, line, size=16))
    b.append(t(ML, 762, "Change rule: schema release + specification + new golden vector + bilingual green test.", size=18))
    return doc("".join(b))

# ---------------------------------------------------------------- 07 yes / no
def s07():
    b = [frame("PRELIMINARY STUDY / SUPPORT PERIOD")]
    b.append(slide_title("What exists today is not the work of the support era",
                         "Answer to the retroactive funding objection: the listing on the right is not in storage today."))
    vy = 232
    b.append(box(96, vy, 684, 406))
    b.append(mono(118, vy + 34, "AVAILABLE TODAY - PRELIMINARY STUDY", 12, ls=2))
    b.append(rule(118, vy + 46, 758))
    left = ["Bilingual codec with 24 golden vectors", "revision/ACK based delta kernel",
            "Godot runtime: applier, director", "bake: GLB + cutscene.json",
            "18 node procedural demo", "Kanca Studio control panel"]
    for i, it in enumerate(left):
        b.append(t(118, vy + 88 + i * 52, "-", size=17))
        b.append(t(136, vy + 88 + i * 52, it, size=17))

    b.append(box(820, vy, 684, 406, fill=INK, sw=0))
    b.append(mono(842, vy + 34, "NONE TODAY - SUPPORT PERIOD", 12, ls=2, fill=PAPER))
    b.append(rule(842, vy + 46, 1482, color=PAPER))
    right = ["bench/ measurement index and harness", "three scale stage: 10 / 100 / 1000 nodes",
             "no measurement results - no CSV", "E1 and E2 experimental setup",
             "30 min soak, error injection", "versioned package and user manual"]
    for i, it in enumerate(right):
        b.append(t(842, vy + 88 + i * 52, "-", size=17, fill=PAPER))
        b.append(t(860, vy + 88 + i * 52, it, size=17, fill=PAPER))

    b.append(mono(ML, 682, "EVIDENCE", 12, ls=2.5))
    b.append(rule(ML, 694, W - MR))
    b.append(mono(ML, 724, "ls bench → none · bench/results → none · docs/manual.md → none · git ls-files → 1 file",
                  12, ls=0.3))
    b.append(t(ML, 776, "The support funds work that does not yet exist, not work that has been completed before the application.",
               size=23, w=700))
    return doc("".join(b))

# ---------------------------------------------------------------- 08 targets
def s08():
    b = [frame("GOALS")]
    b.append(slide_title("Three goals, three measurable thresholds",
                         "Thresholds are recorded before the results: if they do not meet, they are reported honestly."))
    rows = [("H1", "Comparing delta flow with full snapshot in three scene sizes",
             "delay, bytes/update, merged update", "p95 ≤ 100 ms · ≥ 3× bytes"),
            ("H2", "Measuring the convergence of live and bake paths in interrupt timing",
             "cropping error in square, exposure error in centimeters", "≤ 1 frame · 10/10 runs"),
            ("H3", "Publishing measurement suite reproducibly with MIT, with a single command",
             "harness, three scene generator, raw CSV, analysis scripts", "tag + README + CSV")]
    for i, (tag, l1, l2, chip) in enumerate(rows):
        y = 248 + i * 150
        b.append(box(96, y, 56, 56, fill=INK, sw=0))
        b.append(t(124, y + 34, tag, size=20, w=700, anchor="middle", fill=PAPER))
        b.append(t(180, y + 28, l1, size=22, w=700))
        b.append(t(180, y + 56, l2, size=17))
        b.append(box(1048, y + 8, 456, 48, sw=1.4))
        b.append(mono(1070, y + 38, chip, 13, ls=0.8))

    b.append(mono(ML, 716, "OUT OF SCOPE (this period)", 12, ls=2.5))
    b.append(rule(ML, 728, W - MR))
    b.append(t(ML, 762, "LOD quality measurement (E3) · iteration cost (E4) · 30 min soak · packaging - reported in the thesis and future work.",
               size=18))
    return doc("".join(b))

# ---------------------------------------------------------------- 09 methods
def s09():
    b = [frame("METHOD")]
    b.append(slide_title("Controlled measurement, single machine, constant conditions",
                         "Design science: artifact (harness) design, controlled measurement, iterative improvement."))
    b.append(box(96, 226, 660, 300))
    b.append(mono(118, 260, "VARIABLES", 12, ls=2))
    b.append(rule(118, 272, 738))
    b.append(mono(118, 302, "INDEPENDENT", 11, ls=1.5))
    for i, line in enumerate(["scene complexity: 10 / 100 / 1000 nodes",
                              "flow mode: full instantaneous image / delta",
                              "output path: live / bake"]):
        b.append(t(118, 330 + i * 28, line, size=17))
    b.append(mono(118, 428, "ADDICTED", 11, ls=1.5))
    for i, line in enumerate(["latency (p50/p95) · bytes/update",
                              "cutting error (square) · positioning error (cm)",
                              "frame duration · merged/dropped update"]):
        b.append(t(118, 456 + i * 28, line, size=17))

    b.append(box(844, 226, 660, 300))
    b.append(mono(866, 260, "DESIGN", 12, ls=2))
    b.append(rule(866, 272, 1482))
    for i, line in enumerate(["5-10 reps · 2 sets of warm-up are done",
                              "median + interquartile range (IQR)",
                              "paired bootstrap, 95% confidence interval",
                              "temperature log, constant power profile",
                              "replay: the same run can be reproduced",
                              "vsync off · fixed FPS · same machine"]):
        b.append(t(866, 306 + i * 34, line, size=17))

    ex = [(96, "E1", "complexity × flow mood", "5 repetitions × 3 scenes × 2 moods"),
          (596, "E2", "live × bake cutting timing", "Comparison of 10 runs, cut-off limit")]
    for x, tag, name, how in ex:
        b.append(box(x, 570, 456, 116))
        b.append(mono(x + 20, 600, tag, 13, ls=2))
        b.append(t(x + 20, 632, name, size=19, w=700))
        b.append(t(x + 20, 660, how, size=16))
    b.append(box(1092, 570, 412, 116, fill=INK, sw=0))
    b.append(mono(1112, 600, "PRELIMINARY WORK", 11, ls=2, fill=PAPER))
    b.append(t(1112, 632, "Prototype is input:", size=17, fill=PAPER))
    b.append(t(1112, 660, "It is a measurement output.", size=17, fill=PAPER))

    b.append(t(ML, 762, "The validity threat is explicitly stated: loopback, single GPU family, single machine.", size=18))
    return doc("".join(b))

# ---------------------------------------------------------------- 10 calendar
def s10():
    b = [frame("CALENDAR")]
    b.append(slide_title("Three months, two work packages, 100 points",
                         "According to the scope registration window, it was scheduled backward (graduation: February 2027)."))
    x0, mw = 96, CW / 3.0
    for i, m in enumerate(["1st MONTH", "2nd MONTH", "3rd MONTH"]):
        b.append(mono(x0 + i * mw + 8, 232, m, 11, ls=2))
    for i in range(4):
        b.append(rule(x0 + i * mw, 244, x0 + i * mw, 560, sw=0.8))

    rows = [(268, "IP1 · measurement infrastructure", 1, "40 points",
             "CSV + summary with a single command · three scenes · replay"),
            (400, "IP2 · E1 and E2 experiments", 2, "60 points",
             "p95 ≤ 100 ms · ≥ 3× bytes · cutting error ≤ 1 frame")]
    for y, label, months, pts, crit in rows:
        b.append(box(x0, y, mw * months - 6, 62, fill=INK, sw=0))
        b.append(t(x0 + 18, y + 28, label, size=18, w=700, fill=PAPER))
        b.append(mono(x0 + 18, y + 50, pts, 11, ls=1.4, fill=PAPER))
        b.append(t(x0, y + 92, crit, size=15))

    b.append(mono(ML, 604, "TOTAL", 12, ls=2.5))
    b.append(t(ML + 96, 604, "3 months  ·  100 points", size=18, w=700))
    b.append(rule(ML, 616, W - MR))

    b.append(mono(ML, 664, "OUT OF SCOPE", 12, ls=2.5))
    b.append(t(ML + 120, 664, "E3 (LOD quality) · E4 (iteration cost) · 30 min soak · packaging · demo video",
               size=16))
    b.append(mono(ML, 704, "PLAN B", 12, ls=2.5))
    b.append(t(ML + 104, 704, "If the support decision is delayed, the scope drops to IP1: harness + three scenes will still be delivered.",
               size=16))
    b.append(t(ML, 772, "The 3-month period was chosen to fit within the registration window with the February 2027 graduation.", size=18))
    return doc("".join(b))

# ---------------------------------------------------------------- 11 risks
def s11():
    b = [frame("RISKS")]
    b.append(slide_title("Every risk has a written Plan B",
                         "In the measurement project, risk management is to preemptively prevent data loss and schedule slippage."))
    risks = [("The support decision is delayed, the registration window narrows",
              "scope drops to IP1; harness + three-stage delivery again, E2 is limited to the data in the thesis appendix"),
             ("High variance in measurements (thermal, background load)",
              "10 repetitions, median/IQR, temperature log, constant power profile, thermal equipment"),
             ("Blender / Godot API change",
              "versions are fixed (5.2.3 / 4.7.2), all bpy access on a single adapter, daily smoke"),
             ("A scene with 1000 nodes exceeds 8 GB of VRAM",
              "the stage is reduced to 500, the scaling curve is reported"),
             ("Measurement data is corrupted or lost",
              "replay recording + two copies on an external SSD (budget item)")]
    b.append(mono(96, 250, "RISK", 11, ls=2))
    b.append(mono(756, 250, "PLAN B", 11, ls=2))
    b.append(rule(96, 262, W - MR))
    for i, (r, plan) in enumerate(risks):
        y = 300 + i * 86
        b.append(t(96, y, r, size=18, w=700))
        b.append(t(756, y, plan, size=16))
        b.append(rule(96, y + 26, W - MR, sw=0.8))
    b.append(t(ML, 762, "Those that will not be cut: revision/ACK accuracy and measurement integrity - these are not subject to plan B.", size=18))
    return doc("".join(b))

# ---------------------------------------------------------------- 12 budget
def s12():
    b = [frame("BUDGET AND CLOSURE")]
    b.append(slide_title("Budget: 3,000 TL",
                         "The pens are compatible with the actual hardware of the measuring machine; each pen is linked to a work package."))
    items = [("2 TB portable SSD", "2.000", "trace / CSV archive and backup"),
             ("thermal stability equipment", "700", "reduces measurement variance"),
             ("consumable: media, cable, label", "300", "measurement system and archive")]
    b.append(mono(96, 250, "PEN", 11, ls=2))
    b.append(mono(756, 250, "AMOUNT (TL)", 11, ls=2))
    b.append(mono(916, 250, "JUSTIFICATION", 11, ls=2))
    b.append(rule(96, 262, 1482))
    for i, (n, p, why) in enumerate(items):
        y = 300 + i * 62
        b.append(t(96, y, n, size=18))
        b.append(mono(756, y, p, 15, ls=0))
        b.append(t(916, y, why, size=16))
        b.append(rule(96, y + 24, 1482, sw=0.8))
    b.append(box(96, 492, 780, 64, fill=INK, sw=0))
    b.append(t(118, 532, "TOTAL", size=18, w=700, fill=PAPER))
    b.append(mono(756, 532, "3.000", 18, ls=0, anchor="end", fill=PAPER))

    b.append(box(916, 492, 566, 64))
    b.append(mono(938, 522, "25% OF THE UPPER LIMIT · filling is not mandatory", 12, ls=1.2))

    b.append(mono(96, 616, "CANCELED ITEMS", 11, ls=2))
    b.append(rule(96, 628, 1482))
    b.append(t(96, 662, "memory upgrade - there is already 31 GiB in the machine", size=16))
    b.append(t(96, 694, "cloud GPU / CI - sufficient for local RTX 5060 measurement", size=16))

    b.append(rule(96, 736, 1482, sw=2))
    b.append(t(96, 782, "Kanca: measurable, reproducible, open source.", size=24, w=700))
    b.append(mono(1482, 782, "github.com/MmuradC/Kanca-Tool", 12, ls=0, anchor="end"))
    return doc("".join(b))

SLIDES = [s01, s02, s03, s_visual, s04, s05, s06, s07, s08, s09, s10, s11, s12]

def main():
    global PAGE, TOTAL
    out = os.path.dirname(os.path.abspath(__file__))
    TOTAL = len(SLIDES)
    PAGE = itertools.count(1)
    for i, fn in enumerate(SLIDES, start=1):
        name = f"slide-{i:02d}.svg"
        with open(os.path.join(out, name), "w", encoding="utf-8") as fh:
            fh.write(fn())
        print("wrote", name)
    print(f"total {len(SLIDES)} slides")

if __name__ == "__main__":
    main()
