# Troubleshooting

## Blender or Godot is not found

Make sure the `blender` and `godot` commands are on `PATH`:

```bash
blender --version
godot --version
```

Kanca Studio can use custom executable paths from its settings.
`verify.py --require-tools` reports a missing tool as an error.

## The Kanca dock is missing in Godot

1. Run `python3 install.py --godot-project /path/to/project`.
2. Enable **Kanca Live Sync** under `Project > Project Settings > Plugins` in Godot.
3. Check that the `KancaRuntime` autoload exists in `project.godot`.

## The live connection cannot be established

- Press **Start Live Sync** in Blender.
- The default address is `127.0.0.1` and the default port is `7777`.
- If another process uses the port, choose a different port in Studio.
- A firewall must not block the loopback connection.

## Baked animation does not play in Godot

- Verify that the `.glb` and `cutscene.json` files are in the same directory.
- Check that the Godot project's `importer_defaults` setting points to
  `res://addons/kanca/import/bake_post_import.gd`.
- Clear and regenerate the project's `.godot/` import cache.

## Kanca Studio does not open

```bash
python3 -c "import PySide6"
```

If this fails, install PySide6 with `python3 -m pip install PySide6`.

For a headless or Wayland test session, set `QT_QPA_PLATFORM=offscreen`. Normal
use requires a desktop session.

## Why are some tests skipped?

`tests/smoke.sh` reports a suite as `skip` when Blender or Godot is unavailable.
This is expected. A full verification requires both tools on `PATH`.

See [testing.md](testing.md) for detailed test commands.
