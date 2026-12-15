#!/usr/bin/env python3
"""Kanca logo - produces black and white vector variants from a single source.

Geometry is defined in one place; The presentation generator also imports from this module.
Outputs: archive/images/logo/*.svg (mark, negative, horizontal, vertical)

    python3 archive/tools/make_kanca_logo.py
    rsvg-convert -w 1024 archive/images/logo/kanca-mark.svg -o /tmp/mark.png
"""
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "images" / "logo"

# --- geometry -------------------------------------------------------------------------------
# 512x512 box. Kanca: left sleeve long (upright), bowl lower bow, right sleeve short -> J silhouette.
# Bowl arc: (176,296) -> (344,296), r=84 => full semicircle, sweep=1 to the bottom.
HOOK = "M 176 72 V 296 A 84 84 0 0 1 344 296 V 190"
SW = 40.0                       # line thickness
NODE = (228, 206, 64, 64)       # knot carried in the mouth of the hook
SHIFT = "translate(0 30)"       # optical mean


def mark(fill="#000000", bg=None, pad=0):
    """Kanca sign: hook + knot. If bg is given, the background is filled."""
    x, y, w, h = NODE
    parts = [f'<path d="{HOOK}" fill="none" stroke="{fill}" stroke-width="{SW}" '
             f'stroke-linecap="round" stroke-linejoin="round" transform="{SHIFT}"/>',
             f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" '
             f'stroke="none" rx="8" transform="{SHIFT}"/>']
    rect_bg = (f'<rect x="0" y="0" width="512" height="512" fill="{bg}"/>' if bg else "")
    return rect_bg + "".join(parts)


def svg(w, h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}">\n{body}\n</svg>\n')


def write(name, text):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(text, encoding="utf-8")
    print(f"  {OUT.name}/{name}")


def wordmark(x, y, size, fill, tracking=0.14, family="Space Grotesk"):
    ls = round(size * tracking, 2)
    return (f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" '
            f'font-weight="700" letter-spacing="{ls}" fill="{fill}">KANCA</text>')


def main():
    print("Kanca logo variants:")
    write("kanca-mark.svg", svg(512, 512, mark()))
    write("kanca-mark-negative.svg", svg(512, 512, mark(fill="#ffffff", bg="#000000")))

    # horizontal: mark on left, word mark on right
    hy = 512
    body = mark() + wordmark(596, 312, 150, "#000000")
    body += ('<line x1="596" y1="352" x2="1330" y2="352" stroke="#000000" '
             'stroke-width="2"/>')
    body += ('<text x="596" y="400" font-family="JetBrains Mono" font-size="30" '
             'letter-spacing="3.4" fill="#000000">BLENDER &#8594; GODOT</text>')
    write("kanca-logo-horizontal.svg", svg(1400, hy, body))

    # vertical: sign on top, word on bottom
    body = mark() + wordmark(96, 656, 118, "#000000")
    body += ('<line x1="100" y1="694" x2="412" y2="694" stroke="#000000" '
             'stroke-width="2"/>')
    write("kanca-logo-vertical.svg", svg(512, 760, body))

    # single color, transparent (for printing/engraving)
    write("kanca-mark-monochrome.svg", svg(512, 512, mark()))


if __name__ == "__main__":
    main()
