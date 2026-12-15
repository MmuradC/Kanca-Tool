# F-16 model - source and license

| Area | Value |
|---|---|
| Model | F-16 Fighting Falcon |
| Author | idan kuzi (Sketchfab) - **must be verified** |
| License | CC BY 4.0 (attribution required, commercial use permitted) |
| Page | https://sketchfab.com/3d-models/f-16-fighting-falcon-29a221830f434c0282bd1e2d972da99c |
| Downloaded file | `f-16-fighting-falcon.snapshot.5.zip` (Downloads, 26 Nov 2026) |
| Original format | `F16.IGS` (IGES/CAD) + `F16.SLDPRT` (SolidWorks) + render JPGs |
| Transformation chain | IGES → Triangulation with VTK/pyiges (4 456 530 triangles) → Blender Decimate → GLB |

> **Warning:** There is no license/imprint file in the Sketchfab download package; author name and
> page URL should be **confirmed** on the model's Sketchfab page. Attribution, CC BY 4.0
> compulsory.

## Derived assets (not repo, at `.gitignore`)

| File | Triangle | Size | Purpose |
|---|---|---|---|
| `/tmp/f16/F16_bake.glb` | 311 957 | 24.6 MiB | bake trail source |
| `/tmp/f16/F16_live.glb` | 80 217 | 6.4 MiB | live trace source |
| `demo/blender/kanca_aircraft_bake.blend` | 311 957 | 11.8 MiB | bake scene (3 cuts, 3 cameras) |
| `demo/blender/kanca_aircraft_live.blend` | 80 217 | 3.1 MiB | live stage |
| `demo/godot_project/bake/aircraft/KancaModel.glb` | 311 957 | 25.2 MiB | Godot imported bake output |

## Reproduction

```bash
# 1) IGES -> OBJ (isolated venv; does not touch the system Python)
unzip -o ~/Downloads/f-16-fighting-falcon.snapshot.5.zip F16.IGS -d /tmp/f16
python3 -m venv /tmp/igesenv && /tmp/igesenv/bin/pip install "pyiges[full]" vtk

# 2) OBJ -> two GLB (decimate rates: bake 0.07, live 0.018)
blender -b --factory-startup -P /tmp/f16/to_glb.py -- 0.07  /tmp/f16/F16_bake.glb
blender -b --factory-startup -P /tmp/f16/to_glb.py -- 0.018 /tmp/f16/F16_live.glb

# 3) Kanca scenes + look
blender -b --factory-startup -P demo/blender/import_model.py -- \
  --model /tmp/f16/F16_bake.glb --out demo/blender/kanca_aircraft_bake.blend
blender -b --factory-startup -P demo/blender/import_model.py -- \
  --model /tmp/f16/F16_live.glb --out demo/blender/kanca_aircraft_live.blend
blender -b demo/blender/kanca_aircraft_bake.blend -P demo/blender/bake_demo.py -- \
  --out demo/godot_project/bake/aircraft
```

## Known limits

- CAD source **UV and material free**: the plane appears solid grey. If you want texture
  Download **glTF** (autoconverted) from Sketchfab and install it with `import_model.py --model`;
  The line is the same, only the file changes.
- Kanca's demo smoke benchmarks (`lod1+lod2 > 0`, `clips > 0`) **fail** in this scene
  gives: since the single mesh is large on the screen, it stays at LOD0 and the animation clip on the scene
  There is no. This isn't a bug, it's the nature of the scene.
