# Minimal cutscene example

This example builds a procedural cutscene in Blender without downloading a
model, bakes it to GLB plus `cutscene.json`, and creates a runnable Godot project.

## Run

Blender must be available on `PATH`:

```bash
./examples/minimal-cutscene/build.sh
```

Choose a different output directory with:

```bash
./examples/minimal-cutscene/build.sh /tmp/kanca-example
```

When Godot is available on `PATH`, the script also performs a headless import as
a smoke check.

## Output

```text
out/
├── minimal.blend
└── godot_project/
    ├── addons/kanca/             Godot add-on
    ├── bake/
    │   ├── KancaDemo.glb
    │   └── cutscene.json
    ├── minimal_cutscene.tscn
    ├── live.tscn
    └── project.godot
```

Open `out/godot_project` in Godot 4.7, select `minimal_cutscene.tscn` and press
**F6**. The scene plays automatically and shows an approximately four-second
cutscene with four camera cuts.

## What it demonstrates

- A procedural Blender scene with 18 nodes, 3 cameras, 4 cuts and animated nodes.
- GLB bake plus a `cutscene.json` sidecar.
- `bake_post_import.gd` creating `KancaBakedPlayer`.
- Persistent Godot output that does not require a live server.
