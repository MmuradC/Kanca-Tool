# Archive

Presentation, thesis and TUBITAK 2209-A sources for Kanca. Every figure and slide
can be regenerated with the scripts in this directory.

| Document | Files | Status |
|---|---|---|
| Status presentation | [`presentation/presentation.pptx`](presentation/presentation.pptx), [`presentation/presentation.pdf`](presentation/presentation.pdf) | 22 slides including the cover, with speaker notes |
| Thesis Chapter 1: Introduction | [`thesis/chapter-introduction.tex`](thesis/chapter-introduction.tex) | Problem, ARQ1-3, hypothesis, contributions and scope |
| Thesis Chapter 2: Background | [`thesis/chapter-background.tex`](thesis/chapter-background.tex) | Blender/Godot internals, glTF, related tools and LOD literature |
| Thesis Chapter 3: Design | [`thesis/chapter-design.tex`](thesis/chapter-design.tex) | Scenarios, R1-R10/N1-N8, architecture, protocol, LOD and bake |
| Thesis Chapter 4: Implementation | [`thesis/chapter-implementation.tex`](thesis/chapter-implementation.tex) | Thread model, delta flow, Godot client and bake |
| Thesis Chapter 5: Evaluation | [`thesis/chapter-evaluation.tex`](thesis/chapter-evaluation.tex) | Measurements and discussion |
| Thesis draft: Word/PDF | [`thesis/kanca-thesis-draft.docx`](thesis/kanca-thesis-draft.docx), [`thesis/kanca-thesis-draft.pdf`](thesis/kanca-thesis-draft.pdf) | A4, Times New Roman 12 pt, 1.5 spacing and IEEE bibliography |
| LaTeX wrapper | [`thesis/main.tex`](thesis/main.tex) | Chapters 1-5 plus bibliography; compiles with `biber` |
| Bibliography | [`thesis/references.bib`](thesis/references.bib) | Verified entries; IEEE CSL |
| 2209-A analysis and application | [`2209-a/analysis.md`](2209-a/analysis.md) | Draft; TYBS texts prepared |

## Folder layout

```text
archive/
├── images/          # application screenshots and generated diagrams
├── presentation/    # presentation.md source plus PPTX/PDF output
├── thesis/          # chapter sources, bibliography, main.tex and Word/PDF
├── 2209-a/          # program analysis, TYBS drafts and checklist
└── tools/           # image, diagram and document generators
```

## Images

| File | Contents | Source |
|---|---|---|
| `01-blender-scene.png` | Demo cutscene in Blender | `tools/render_blender_still.py` |
| `02-godot-live-preview.png` | Live synchronized Godot window with HUD | Godot demo screenshot |
| `03-godot-free-view.png` | Free review camera without HUD | Godot demo screenshot |
| `04-kanca-studio.png` | Kanca Studio with a running server and log | `tools/capture_studio.py` (offscreen Qt) |
| `05-architecture.png` | Blender-protocol-Godot architecture | `tools/make_diagrams.py` |
| `06-handshake.png` | HELLO to WELCOME to delta/ACK flow | `tools/make_diagrams.py` |
| `07-lod-hysteresis.png` | 170/200/230 px thresholds and hysteresis | `tools/make_diagrams.py` |

The SVG sources for generated diagrams live in the same folder. PNGs are
rendered at 1920x1080 with `rsvg-convert`.

## Reproduction

### Diagrams

```bash
python3 archive/tools/make_diagrams.py
```

### Presentation

```bash
python3 archive/tools/make_reference_pptx.py

pandoc archive/presentation/presentation.md -o archive/presentation/presentation.pptx \
  --slide-level=1 \
  --resource-path=archive/presentation \
  --reference-doc=archive/presentation/reference.pptx

soffice --headless --convert-to pdf \
  --outdir archive/presentation archive/presentation/presentation.pptx
```

`reference.pptx` is generated from pandoc's stock template. Images in
`presentation.md` use `{height=...}` attributes so they fit on one slide with
their captions. Speaker notes are stored in `::: notes` blocks.

### Application images

Blender scene:

```bash
blender -b demo/blender/kanca_demo.blend \
  -P archive/tools/render_blender_still.py -- \
  --out archive/images/01-blender-scene.png
```

Kanca Studio, without opening a visible window:

```bash
python3 archive/tools/capture_studio.py
```

Godot screenshots are captured by the demo window while it is connected to a
live server:

```bash
blender -b demo/blender/kanca_demo.blend \
  -P demo/blender/start_live.py -- --port 7791

# 02: HUD visible
godot --path demo/godot_project -- \
  --kanca-connect --kanca-port 7791 \
  --kanca-screenshot archive/images/02-godot-live-preview.png \
  --kanca-screenshot-after 8 --kanca-quit-after -1

# 03: free view, HUD hidden
godot --path demo/godot_project -- \
  --kanca-connect --kanca-port 7791 \
  --kanca-screenshot archive/images/03-godot-free-view.png \
  --kanca-screenshot-after 8 --kanca-quit-after -1 \
  --kanca-screenshot-review --kanca-screenshot-no-hud
```

### Thesis: Word, PDF and LaTeX

Word version:

```bash
python3 archive/tools/make_thesis_docx.py

soffice --headless --convert-to pdf \
  --outdir archive/thesis archive/thesis/kanca-thesis-draft.docx
```

The script builds an A4 `reference.docx` from pandoc's stock template with
2.5 cm margins, Times New Roman 12 pt, 1.5 line spacing and a hanging-indent
bibliography. It converts the chapters referenced by `main.tex`, runs citeproc
with `references.bib` and `ieee.csl`, and prefixes figure, table and code
captions with their chapter numbers.

Manual edits in Word are lost on regeneration. Permanent changes belong in the
`.tex` files or `references.bib`. Every `\cite{key}` must match a key in
`references.bib`.

LaTeX version, on a machine with a TeX distribution:

```bash
cd archive/thesis && latexmk -pdf main.tex
```

`main.tex` includes chapters 1-5 and the bibliography; `biber` runs through
`latexmk`. Figure paths resolve through `\graphicspath{{../images/}}`.

## Notes

- The presentation PDF is produced with LibreOffice. Arial falls back to
  Liberation Sans on Linux; PowerPoint opens it as Arial without changing the
  text flow.
- All numbers in the presentation use the same values as `docs/protocol.md` and
  the implementation.
- The 2026 calendar and limits in the 2209-A document come from the official
  TUBITAK call text and information note; re-check them before applying.
