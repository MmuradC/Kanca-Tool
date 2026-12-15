#!/usr/bin/env python3
"""Build the Word draft of the whole thesis.

    python3 archive/tools/make_thesis_docx.py

Two steps:

1. A reference DOCX is derived from pandoc's stock template: A4, 2.5 cm margins, Times New Roman 12 pt, 1.5 line spacing, black headings, centered italic figure captions and a hanging-indent bibliography.
2. ``main.tex`` (chapters 1-5 plus the bibliography) is converted with ``--number-sections`` and pandoc's citeproc, using ``references.bib`` and the IEEE CSL file. Pandoc numbers headings per chapter and resolves cross-reference labels to ``3.1``-style numbers. Figure and table captions, however, arrive without a prefix, so they are prefixed here (``Figure 3.1:`` / ``Table 3.1:`` / ``Code 4.1:``), tracking the chapter number as the document is walked.

Writes ``archive/thesis/reference.docx`` and ``archive/thesis/kanca-thesis-draft.docx``.
"""

from __future__ import annotations

import html
import re
import subprocess
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
THESIS = ROOT / "archive" / "thesis"
REFERENCE = THESIS / "reference.docx"
OUTPUT = THESIS / "kanca-thesis-draft.docx"
BIB = THESIS / "references.bib"
CSL = THESIS / "ieee.csl"

# The only lstlisting lives in chapter 4; pandoc drops its caption.
LISTING_CHAPTER = 4
LISTING_SOURCE = THESIS / "chapter-implementation.tex"

# A4 in twips, 2.5 cm margins.
PAGE = (
    '<w:pgSz w:w="11906" w:h="16838"/>'
    '<w:pgMar w:top="1417" w:right="1417" w:bottom="1417" w:left="1417" '
    'w:header="708" w:footer="708" w:gutter="0"/>'
)


def style(sid: str, name: str, body: str, *, kind: str = "paragraph",
          based_on: str | None = None, link: str | None = None,
          extra: str = "") -> str:
    parts = [f'<w:style w:type="{kind}" w:styleId="{sid}">',
             f'<w:name w:val="{name}"/>']
    if based_on:
        parts.append(f'<w:basedOn w:val="{based_on}"/>')
    if link:
        parts.append(f'<w:link w:val="{link}"/>')
    parts.append(extra)
    parts.append(body)
    parts.append("</w:style>")
    return "".join(parts)


FONT = ('<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" '
        'w:cs="Times New Roman"/>')

STYLES = {
    "Normal": style(
        "Normal", "Normal",
        '<w:pPr><w:spacing w:after="120" w:line="360" w:lineRule="auto"/></w:pPr>'
        f'<w:rPr>{FONT}<w:sz w:val="24"/><w:szCs w:val="24"/>'
        '<w:lang w:val="tr-TR"/></w:rPr>',
    ),
    "BodyText": style(
        "BodyText", "Body Text",
        '<w:pPr><w:spacing w:before="0" w:after="120" w:line="360" '
        'w:lineRule="auto"/><w:ind w:firstLine="709"/><w:jc w:val="both"/></w:pPr>'
        f'<w:rPr>{FONT}<w:sz w:val="24"/></w:rPr>',
        based_on="Normal", link="BodyTextChar",
    ),
    "FirstParagraph": style(
        "FirstParagraph", "First Paragraph",
        '<w:pPr><w:spacing w:before="0" w:after="120" w:line="360" '
        'w:lineRule="auto"/><w:ind w:firstLine="0"/><w:jc w:val="both"/></w:pPr>'
        f'<w:rPr>{FONT}<w:sz w:val="24"/></w:rPr>',
        based_on="BodyText",
    ),
    "Compact": style(
        "Compact", "Compact",
        '<w:pPr><w:spacing w:before="0" w:after="60" w:line="360" '
        'w:lineRule="auto"/><w:ind w:firstLine="0"/></w:pPr>'
        f'<w:rPr>{FONT}<w:sz w:val="24"/></w:rPr>',
        based_on="BodyText",
    ),
    "Heading1": style(
        "Heading1", "heading 1",
        '<w:pPr><w:keepNext/><w:keepLines/><w:spacing w:before="480" '
        'w:after="240"/><w:jc w:val="center"/><w:outlineLvl w:val="0"/></w:pPr>'
        f'<w:rPr>{FONT}<w:b/><w:bCs/><w:color w:val="000000"/>'
        '<w:sz w:val="32"/><w:szCs w:val="32"/></w:rPr>',
        based_on="Normal", link="Heading1Char",
    ),
    "Heading2": style(
        "Heading2", "heading 2",
        '<w:pPr><w:keepNext/><w:keepLines/><w:spacing w:before="360" '
        'w:after="120"/><w:outlineLvl w:val="1"/></w:pPr>'
        f'<w:rPr>{FONT}<w:b/><w:bCs/><w:color w:val="000000"/>'
        '<w:sz w:val="28"/><w:szCs w:val="28"/></w:rPr>',
        based_on="Normal", link="Heading2Char",
    ),
    "Heading3": style(
        "Heading3", "heading 3",
        '<w:pPr><w:keepNext/><w:keepLines/><w:spacing w:before="240" '
        'w:after="80"/><w:outlineLvl w:val="2"/></w:pPr>'
        f'<w:rPr>{FONT}<w:b/><w:bCs/><w:color w:val="000000"/>'
        '<w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>',
        based_on="Normal", link="Heading3Char",
    ),
    "Caption": style(
        "Caption", "Caption",
        '<w:pPr><w:spacing w:before="120" w:after="120"/><w:jc w:val="center"/></w:pPr>'
        f'<w:rPr>{FONT}<w:i/><w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr>',
        based_on="Normal",
    ),
    "ImageCaption": style(
        "ImageCaption", "Image Caption",
        '<w:pPr><w:spacing w:before="120" w:after="180"/><w:jc w:val="center"/></w:pPr>'
        f'<w:rPr>{FONT}<w:i/><w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr>',
        based_on="Caption", extra='<w:qFormat/>',
    ),
    "TableCaption": style(
        "TableCaption", "Table Caption",
        '<w:pPr><w:keepNext/><w:spacing w:before="120" w:after="60"/><w:jc w:val="left"/></w:pPr>'
        f'<w:rPr>{FONT}<w:i w:val="0"/><w:sz w:val="20"/><w:szCs w:val="20"/></w:rPr>',
        based_on="Caption", extra='<w:qFormat/>',
    ),
    "CaptionedFigure": style(
        "CaptionedFigure", "Captioned Figure",
        '<w:pPr><w:keepNext/><w:jc w:val="center"/></w:pPr>',
        based_on="Figure", extra='<w:qFormat/>',
    ),
    "Bibliography": style(
        "Bibliography", "Bibliography",
        '<w:pPr><w:spacing w:before="0" w:after="80" w:line="276" '
        'w:lineRule="auto"/><w:ind w:left="567" w:hanging="567"/>'
        '<w:jc w:val="both"/></w:pPr>'
        f'<w:rPr>{FONT}<w:sz w:val="21"/><w:szCs w:val="21"/></w:rPr>',
        based_on="Normal",
    ),
    "Hyperlink": style(
        "Hyperlink", "Hyperlink",
        '<w:rPr><w:color w:val="000000"/><w:u w:val="none"/></w:rPr>',
        kind="character", based_on="BodyTextChar",
    ),
    "Table": (
        '<w:style w:type="table" w:default="1" w:styleId="Table">'
        '<w:name w:val="Table"/><w:basedOn w:val="TableNormal"/>'
        '<w:qFormat/>'
        '<w:tblPr><w:tblInd w:w="0" w:type="dxa"/>'
        '<w:tblBorders>'
        '<w:top w:val="single" w:sz="6" w:color="000000"/>'
        '<w:bottom w:val="single" w:sz="6" w:color="000000"/>'
        '<w:insideH w:val="none"/><w:insideV w:val="none"/>'
        '</w:tblBorders>'
        '<w:tblCellMar><w:top w:w="60" w:type="dxa"/>'
        '<w:left w:w="108" w:type="dxa"/><w:bottom w:w="60" w:type="dxa"/>'
        '<w:right w:w="108" w:type="dxa"/></w:tblCellMar></w:tblPr>'
        '<w:tblStylePr w:type="firstRow"><w:rPr><w:b/></w:rPr>'
        '<w:tcPr><w:tcBorders><w:bottom w:val="single" w:sz="6" w:color="000000"/>'
        '</w:tcBorders></w:tcPr></w:tblStylePr>'
        '</w:style>'
    ),
}

SOURCE_CODE_STYLE = style(
    "SourceCode", "Source Code",
    '<w:pPr><w:wordWrap w:val="off"/><w:spacing w:before="0" w:after="0" '
    'w:line="240" w:lineRule="auto"/><w:ind w:firstLine="0"/>'
    '<w:shd w:val="clear" w:color="auto" w:fill="F4F5F7"/></w:pPr>'
    '<w:rPr><w:rFonts w:ascii="Consolas" w:hAnsi="Consolas"/>'
    '<w:sz w:val="18"/><w:szCs w:val="18"/></w:rPr>',
    based_on="Normal", link="VerbatimChar",
)


def replace_style(xml: str, sid: str, block: str) -> str:
    pattern = re.compile(
        r'<w:style [^>]*w:styleId="%s".*?</w:style>' % re.escape(sid), re.S)
    xml, hits = pattern.subn(block, xml, count=1)
    if not hits:
        raise SystemExit(f"style not found: {sid}")
    return xml


def build_reference() -> None:
    REFERENCE.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        stock = subprocess.run(
            ["pandoc", "--print-default-data-file", "reference.docx"],
            check=True, capture_output=True,
        ).stdout
        (tmp_path / "stock.docx").write_bytes(stock)
        unpacked = tmp_path / "ref"
        with zipfile.ZipFile(tmp_path / "stock.docx") as archive:
            archive.extractall(unpacked)

        document = (unpacked / "word" / "document.xml")
        xml = document.read_text(encoding="utf-8")
        xml = re.sub(r'<w:pgSz[^>]*/>', "", xml)
        xml = re.sub(r'<w:pgMar[^>]*/>', "", xml)
        xml = xml.replace("<w:sectPr>", "<w:sectPr>" + PAGE, 1)
        document.write_text(xml, encoding="utf-8")

        styles_path = unpacked / "word" / "styles.xml"
        styles = styles_path.read_text(encoding="utf-8")
        for sid, block in STYLES.items():
            styles = replace_style(styles, sid, block)
        styles_path.write_text(styles, encoding="utf-8")

        if REFERENCE.exists():
            REFERENCE.unlink()
        with zipfile.ZipFile(REFERENCE, "w", zipfile.ZIP_DEFLATED) as archive:
            for file in sorted(unpacked.rglob("*")):
                if file.is_file():
                    archive.write(file, file.relative_to(unpacked))


def listing_caption(tex: str) -> str | None:
    """Pull the caption out of the single lstlisting in the chapter."""
    blocks = re.findall(r'\\begin\{lstlisting\}\[(.*?)\]', tex, re.S)
    if len(blocks) != 1:
        return None
    match = re.search(r'caption=\{(.*?)\},\s*label=', blocks[0], re.S)
    if not match:
        return None
    caption = re.sub(r'\\texttt\{([^{}]*)\}', r'\1', match.group(1))
    caption = caption.replace("\\,", " ").replace("~", " ").replace("\n", " ")
    return re.sub(r"\s+", " ", caption).strip()


def prefix_captions(xml: str) -> str:
    """Prefix captions with chapter-relative numbers.

    Pandoc resolves ``\\ref`` labels per chapter already (``3.1``), but
    leaves DOCX captions as bare text, so the two must be numbered
    identically: walk paragraphs in order, track the chapter from the
    ``SectionNumber`` run of each Heading 1, and keep one counter per
    caption style per chapter.
    """
    counters: dict[tuple[int, str], int] = {}
    chapter = 0
    labels = {"ImageCaption": "Figure", "TableCaption": "Table"}
    heading_number = re.compile(
        r'<w:rStyle w:val="SectionNumber"\s*/>.*?<w:t[^>]*>(\d+)</w:t>', re.S)

    def add_prefix(match: re.Match[str]) -> str:
        nonlocal chapter
        paragraph = match.group(0)
        style_match = re.search(r'<w:pStyle w:val="([^"]+)"', paragraph)
        if not style_match:
            return paragraph
        sid = style_match.group(1)
        if sid == "Heading1":
            number = heading_number.search(paragraph)
            if number:
                chapter = int(number.group(1))
                counters.clear()
            return paragraph
        if sid not in labels:
            return paragraph

        key = (chapter, sid)
        counters[key] = counters.get(key, 0) + 1
        run = (f'<w:r><w:t xml:space="preserve">{labels[sid]} '
               f'{chapter}.{counters[key]}: </w:t></w:r>')
        if "</w:pPr>" in paragraph:
            return paragraph.replace("</w:pPr>", "</w:pPr>" + run, 1)
        return re.sub(r'(<w:p(?:\s[^>]*)?>)', r'\1' + run, paragraph, count=1)

    return re.sub(r'<w:p[ >].*?</w:p>', add_prefix, xml, flags=re.S)


def adjust_tables(xml: str) -> str:
    """Give table columns widths proportional to their content.

    Pandoc writes every column at the same width (``l l X`` becomes three
    equal columns), which forces long module names and paragraphs into
    narrow cells and makes rows spill across pages.  Column width is
    derived here from the mean cell text length, with a floor so short
    columns stay readable.  Rows also get ``cantSplit`` so a row never
    breaks across a page boundary.
    """
    total_twips = 9072  # A4 minus 2.5 cm margins on both sides
    min_twips = 1500

    def fix_table(match: re.Match[str]) -> str:
        table = match.group(0)
        grid = re.search(r'<w:tblGrid>.*?</w:tblGrid>', table, re.S)
        if not grid:
            return table
        columns = re.findall(r'<w:gridCol[^>]*/>', grid.group(0))
        count = len(columns)
        if not count:
            return table
        rows = re.findall(r'<w:tr[ >].*?</w:tr>', table, re.S)

        means = []
        for index in range(count):
            lengths = []
            for row in rows:
                cells = re.findall(r'<w:tc[ >].*?</w:tc>', row, re.S)
                if len(cells) != count:
                    continue
                text = html.unescape(re.sub(r'<[^>]+>', '', cells[index]))
                lengths.append(len(text.strip()))
            means.append(sum(lengths) / len(lengths) if lengths else 1)

        weights = [max(6.0, mean + 6.0) for mean in means]
        widths = [total_twips * w / sum(weights) for w in weights]

        # Water-filling: pin the narrowest column at the floor and share the
        # remainder among the others, one column at a time.  Fixing every
        # A narrow column at once can leave the free columns below the floor
        # again, which is what made short first columns wrap mid-word.
        fixed: set[int] = set()
        for _ in range(count):
            free = [i for i in range(count) if i not in fixed]
            if not free:
                break
            smallest = min(free, key=lambda i: widths[i])
            if widths[smallest] >= min_twips:
                break
            fixed.add(smallest)
            widths[smallest] = min_twips
            rest = [i for i in range(count) if i not in fixed]
            remaining = total_twips - min_twips * len(fixed)
            rest_weight = sum(weights[i] for i in rest)
            if not rest or rest_weight <= 0:
                break
            for i in rest:
                widths[i] = remaining * weights[i] / rest_weight

        table = table.replace(
            grid.group(0),
            '<w:tblGrid>'
            + ''.join(f'<w:gridCol w:w="{int(w)}" />' for w in widths)
            + '</w:tblGrid>', 1)
        table = table.replace(
            '<w:tblW w:type="auto" w:w="0" />',
            f'<w:tblW w:type="dxa" w:w="{total_twips}" />', 1)

        def fix_row(row: re.Match[str]) -> str:
            content = row.group(0)
            cells = list(re.finditer(r'<w:tc[ >].*?</w:tc>', content, re.S))
            if len(cells) == count:
                pieces, last = [], 0
                for index, cell in enumerate(cells):
                    pieces.append(content[last:cell.start()])
                    body = cell.group(0)
                    width = (f'<w:tcW w:w="{int(widths[index])}" '
                             'w:type="dxa"/>')
                    if "<w:tcPr />" in body:
                        body = body.replace(
                            "<w:tcPr />", f"<w:tcPr>{width}</w:tcPr>", 1)
                    elif "<w:tcPr>" in body:
                        body = body.replace(
                            "<w:tcPr>", "<w:tcPr>" + width, 1)
                    else:
                        body = body.replace(
                            "<w:tc>", f"<w:tc><w:tcPr>{width}</w:tcPr>", 1)
                    pieces.append(body)
                    last = cell.end()
                pieces.append(content[last:])
                content = "".join(pieces)
            if "<w:trPr>" in content:
                return content.replace("<w:trPr>",
                                       "<w:trPr><w:cantSplit/>", 1)
            return content.replace("<w:tr>",
                                   "<w:tr><w:trPr><w:cantSplit/></w:trPr>", 1)

        return re.sub(r'<w:tr[ >].*?</w:tr>', fix_row, table, flags=re.S)

    return re.sub(r'<w:tbl>.*?</w:tbl>', fix_table, xml, flags=re.S)


def add_listing_caption(xml: str, caption: str | None) -> str:
    if not caption:
        return xml
    blocks = list(re.finditer(
        r'<w:p[ >](?:(?!</w:p>).)*?<w:pStyle w:val="SourceCode"\s*/>.*?</w:p>',
        xml, flags=re.S))
    if not blocks:
        return xml
    paragraph = (f'<w:p><w:pPr><w:pStyle w:val="TableCaption"/></w:pPr>'
                 f'<w:r><w:t xml:space="preserve">Code {LISTING_CHAPTER}.1: '
                 f'{caption}</w:t></w:r></w:p>')
    end = blocks[-1].end()
    return xml[:end] + paragraph + xml[end:]


def patch_output() -> None:
    caption = listing_caption(LISTING_SOURCE.read_text("utf-8"))

    with zipfile.ZipFile(OUTPUT) as archive:
        items = [(info, archive.read(info.filename)) for info in archive.infolist()]

    def patch_document(data: bytes) -> bytes:
        xml = data.decode("utf-8")
        xml = prefix_captions(xml)
        xml = adjust_tables(xml)
        xml = add_listing_caption(xml, caption)
        return xml.encode("utf-8")

    def patch_styles(data: bytes) -> bytes:
        xml = data.decode("utf-8")
        xml = replace_style(xml, "SourceCode", SOURCE_CODE_STYLE)
        return xml.encode("utf-8")

    with zipfile.ZipFile(OUTPUT, "w", zipfile.ZIP_DEFLATED) as archive:
        for info, data in items:
            if info.filename == "word/document.xml":
                data = patch_document(data)
            elif info.filename == "word/styles.xml":
                data = patch_styles(data)
            archive.writestr(info, data)


def main() -> int:
    build_reference()
    subprocess.run(
        ["pandoc", "main.tex", "-o", str(OUTPUT),
         f"--resource-path=.:{THESIS.parent / 'images'}",
         f"--reference-doc={REFERENCE}",
         "--number-sections",
         "--citeproc",
         f"--bibliography={BIB}",
         f"--csl={CSL}",
         "-M", "reference-section-title=References"],
        cwd=THESIS, check=True,
    )
    patch_output()
    print(f"wrote {OUTPUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
