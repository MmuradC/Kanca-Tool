# Third Party Licenses

Kanca's own code is under the MIT license (see `LICENSE`). The following components and assets are subject to their own licenses.

## Planned/evaluated components

| Component | License | Status | Note |
|---|---|---|---|
| alien-life / GPU Cloth Simulation | MIT | Future work | Godot 4.5+, Vulkan compute; if integrated, under `third_party/gpu_cloth/`, with license text |
| Kenney / Quaternius assets | CC0 | Demo | It can be committed; source and version in `demo/ASSETS.md` |
| Mixamo animations | Adobe terms | Local demo video only | Not redistributed, not committed to repo |

## Rule

- Before adding a new third-party component, its license is processed into this file.
- MIT/BSD/Apache-2.0 compatible licenses are preferred.
- Assets with uncertain licenses are not added to the repo.

## Demo assets

- **F-16 Fighting Falcon** - Sketchfab, author *idan kuzi* (verified) - **CC BY 4.0**
  https://sketchfab.com/3d-models/f-16-fighting-falcon-29a221830f434c0282bd1e2d972da99c
  Triangulated from IGES/CAD source and derived for two traces with Decimate; detail:
  `demo/godot_project/assets/aircraft/SOURCE.md`
