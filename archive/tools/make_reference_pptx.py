#!/usr/bin/env python3
"""Build the PowerPoint reference deck used by pandoc.

    python3 archive/tools/make_reference_pptx.py

pandoc's stock reference deck is 10x5.625 in with 24 pt body text, which makes
every content slide overflow.  This rewrites it to 13.33x7.5 in, moves the
placeholders, and drops the body text to 20 pt so a full slide of English
prose fits.  Fonts are set to Arial: present on every machine the deck will be
opened on, and substituted by Liberation Sans on Linux.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "archive" / "presentation" / "reference.pptx"

WIDE_CX = 12_192_000
WIDE_CY = 6_858_000

MASTER_REPLACEMENTS = [
    # title placeholder
    (r'<a:off x="457200" y="205979"/><a:ext cx="8229600" cy="857250"/>',
     '<a:off x="609600" y="320040"/><a:ext cx="10972800" cy="914400"/>'),
    # body placeholder
    (r'<a:off x="457200" y="1200151"/><a:ext cx="8229600" cy="3394472"/>',
     '<a:off x="609600" y="1280160"/><a:ext cx="10972800" cy="5303520"/>'),
    # footer row
    (r'<a:off x="457200" y="4767263"/><a:ext cx="2133600" cy="273844"/>',
     '<a:off x="609600" y="6400800"/><a:ext cx="2133600" cy="273844"/>'),
    (r'<a:off x="3124200" y="4767263"/><a:ext cx="2895600" cy="273844"/>',
     '<a:off x="4114800" y="6400800"/><a:ext cx="3962400" cy="273844"/>'),
    (r'<a:off x="6553200" y="4767263"/><a:ext cx="2133600" cy="273844"/>',
     '<a:off x="9875520" y="6400800"/><a:ext cx="1706880" cy="273844"/>'),
    # master text styles: 33/24/21/18 -> 30/20/18/16
    (r'(<p:titleStyle>.*?<a:defRPr sz=")3300(")', r'\g<1>3000\g<2>'),
    (r'(<p:bodyStyle>.*?<a:lvl1pPr[^>]*>.*?<a:defRPr sz=")2400(")', r'\g<1>2000\g<2>'),
    (r'(<a:lvl2pPr[^>]*>.*?<a:defRPr sz=")2100(")', r'\g<1>1800\g<2>'),
    (r'(<a:lvl3pPr[^>]*>.*?<a:defRPr sz=")1800(")', r'\g<1>1600\g<2>'),
    (r'(<a:lvl4pPr[^>]*>.*?<a:defRPr sz=")1500(")', r'\g<1>1400\g<2>'),
]

LAYOUT1_REPLACEMENTS = [
    (r'<a:off x="685800" y="1597819"/><a:ext cx="7772400" cy="1102519"/>',
     '<a:off x="914400" y="2011680"/><a:ext cx="10363200" cy="1188720"/>'),
    (r'<a:off x="1371600" y="2914650"/><a:ext cx="6400800" cy="1314450"/>',
     '<a:off x="1524000" y="3383280"/><a:ext cx="9144000" cy="1600200"/>'),
]

# Arial > Calibri: LibreOffice resolves Arial to Liberation Sans, PowerPoint
# has Arial everywhere, and neither needs a bundled font.
THEME_REPLACEMENTS = [
    ('<a:majorFont><a:latin typeface="Calibri"/>',
     '<a:majorFont><a:latin typeface="Arial"/>'),
    ('<a:minorFont><a:latin typeface="Calibri"/>',
     '<a:minorFont><a:latin typeface="Arial"/>'),
]


def apply(path: Path, replacements: list[tuple[str, str]], *, count: int = 1) -> None:
    text = path.read_text(encoding="utf-8")
    for pattern, replacement in replacements:
        text, hits = re.subn(pattern, replacement, text, count=count, flags=re.S)
        if hits == 0:
            raise SystemExit(f"pattern not found in {path.name}: {pattern[:60]}")
    path.write_text(text, encoding="utf-8")


def main() -> int:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        stock = tmp_path / "stock.pptx"
        stock.write_bytes(
            subprocess.run(
                ["pandoc", "--print-default-data-file", "reference.pptx"],
                check=True, capture_output=True,
            ).stdout
        )
        unpacked = tmp_path / "ref"
        with zipfile.ZipFile(stock) as archive:
            archive.extractall(unpacked)

        presentation = unpacked / "ppt" / "presentation.xml"
        text = presentation.read_text(encoding="utf-8")
        text = re.sub(
            r'<p:sldSz cx="9144000" cy="5143500"[^/]*/>',
            f'<p:sldSz cx="{WIDE_CX}" cy="{WIDE_CY}" type="screen16x9"/>',
            text,
        )
        presentation.write_text(text, encoding="utf-8")

        apply(unpacked / "ppt" / "slideMasters" / "slideMaster1.xml", MASTER_REPLACEMENTS)
        apply(unpacked / "ppt" / "slideLayouts" / "slideLayout1.xml", LAYOUT1_REPLACEMENTS)
        apply(unpacked / "ppt" / "theme" / "theme1.xml", THEME_REPLACEMENTS)

        if OUT.exists():
            OUT.unlink()
        with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as archive:
            for file in sorted(unpacked.rglob("*")):
                if file.is_file():
                    archive.write(file, file.relative_to(unpacked))

    print(f"wrote {OUT.relative_to(ROOT)} ({WIDE_CX // 914400}x{WIDE_CY // 914400} in)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
