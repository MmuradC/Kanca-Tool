# Kanca - brand files

Black and white, pure vector. All files use font-independent path geometry
(except for the wordmark on the horizontal lock; that requires Noto Sans).

| File | Usage |
|---|---|
| `kanca-mark.svg` | Main sign. Transparent background, black. Title, document, slide. |
| `kanca-icon.svg` | App icon: white sign, black rounded square. For `Kanca Studio`. |
| `kanca-logo.svg` | Horizontal lock: mark + KANCA + comment line. Cover, letterhead, README. |

## Rules

- **Single color:** black (#000000) or white (#FFFFFF) only. No midtones, gradients, shadows.
- **Space:** A blank space equal to the thickness of the kanca body (≈12 units) is left on all sides of the sign.
- **Minimum size:** sign 16 px; horizontal lock 120 px width.
- **Background:** black on a light background, white on a dark background (see `kanca-icon.svg`).
- **Don't:** stretch the sign, rotate it, add a stroke, give it a third color.

## Regenerate

SVGs are hand-written geometry; no script required. If you need PNG:

```bash
rsvg-convert -w 512 archive/brand/kanca-icon.svg -o kanca-icon-512.png
```

## Geometry note

The sign is the silhouette of a kanca: ring (eye) → stem → elbow → incurved tip and barb.
The name "Kanca" carries the idea of ​​the scene *stuck* from Blender to Godot; also between two extremes
It represents the bond (eye and tip).
