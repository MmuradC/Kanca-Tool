# Kanca 2209-A presentation

13 slides, 16:9, black and white only. The text is derived from the 2209-A
documents; numbers match `docs/acceptance.md` and the files under
`archive/2209-a/`.

## Image policy

- The presentation contains no generated photographs, illustrations or
  artificial-intelligence artwork. Every graphic is a handwritten SVG path plus
  typography.
- Where screenshots would be useful, a dashed vector placeholder is shown
  (slide 04). The frame, corner marks and labels remain vectors.
- To replace a placeholder with a screenshot, name the files `visual-01.png`,
  `visual-02.png` and `visual-03.png` in this folder and run `./build.sh`.
  The script embeds them into the frames with
  `preserveAspectRatio="xMidYMid slice"`.
- Alternatively, replace the `image_slot(...)` call in `s_visual()` in
  `generate_slides.py` with an `<image>` element.

## Files

| File | Purpose |
|---|---|
| `generate_slides.py` | Single source: grid, typography helpers and 13 slide functions |
| `slide-01.svg` to `slide-13.svg` | Generated slides, 1600x900, pure vector |
| `kanca-2209a-presentation.pdf` | 13-page vector PDF, 960x540 pt |
| `build.sh` | Generates SVG files and merges the PDF |

```bash
./build.sh          # SVG and PDF
./build.sh svg      # SVG only
```

Requirements: `python3`, `rsvg-convert` and `pdfunite`.

## Slide list

| # | Slide | Source |
|---|---|---|
| 01 | Cover | - |
| 02 | A full cycle for every change | `docs/project-definition.md` section 2 |
| 03 | The prototype works: seven suites green | `./tests/smoke.sh` output |
| 04 | The visible face of the prototype | - |
| 05 | Two paths, one source of truth | `project-definition.md` section 5.1 |
| 06 | Three layers, two ends | `blender_addon/kanca/server.py` contract |
| 07 | Frame: 4 fields, 22 opcodes | `protocol/schema.json` |
| 08 | What exists today is preliminary work | `preliminary-work-support-boundary.md` sections 1-2 |
| 09 | Three goals, three measurable thresholds | `analysis.md` section 6.3 |
| 10 | Controlled measurement on a single machine | `analysis.md` section 6.4 |
| 11 | Three months, two work packages, 100 points | `analysis.md` section 7 (S2) |
| 12 | Every risk has a written Plan B | `analysis.md` section 8 |
| 13 | Budget: TRY 3,000 | `budget.md` |

## Notes

- Slide numbers and total pages are generated automatically. Edit the `SLIDES`
  list when adding or removing slides.
- Fields to fill: `[Department]` and `[Advisor]` on the cover footer.
- The SVG files are generated output. Do not edit them manually; change
  `generate_slides.py` instead.
