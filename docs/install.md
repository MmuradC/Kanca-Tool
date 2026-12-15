# Installation

Kanca can be used either from a versioned release archive or directly from source.

## Requirements

| Component | Requirement | Notes |
|---|---|---|
| Blender | 4.2+ add-on API, 5.2+ recommended | Verified with 5.3.1 |
| Godot | 4.7+ | Verified with 4.7.2 |
| Python | 3.11+ | Required for Kanca Studio and tests |
| PySide6 | 6.x | Optional; required only for Kanca Studio |
| Operating system | Linux | The desktop installer script is Linux-only |

Blender and Godot executables should be available on `PATH`. Studio can also use
custom paths configured in its settings.

## Option 1: Release package

Download `kanca-tool-0.1.1.zip` from the GitHub releases page and extract it:

```bash
unzip kanca-tool-0.1.1.zip
cd kanca-tool-0.1.1
python3 verify.py
```

Install the Blender add-on into Blender's user folder:

```bash
python3 install.py --blender-addon
```

Open Blender and enable **Kanca Live Sync** under `Edit > Preferences > Add-ons`.
Alternatively, install `kanca-blender-addon-0.1.1.zip` with Blender's
`Install from Disk` command.

Install the Godot add-on into a project:

```bash
python3 install.py --godot-project /path/to/project
```

Then enable **Kanca Live Sync** under `Project > Project Settings > Plugins` in
Godot. The add-on registers the `KancaRuntime` autoload itself.

Install the Linux desktop entries:

```bash
./app/install_desktop.sh
```

Remove them with:

```bash
./app/install_desktop.sh --remove
```

## Option 2: From source

```bash
git clone https://github.com/MmuradC/Kanca-Tool.git
cd Kanca-Tool
python3 verify.py
```

Build a Blender add-on archive:

```bash
mkdir -p dist
cd blender_addon
zip -r ../dist/kanca-blender-addon.zip kanca
```

Install the resulting zip through `Install from Disk` in Blender.

Install the Godot add-on into a project:

```bash
python3 install.py --godot-project /path/to/project
```

Kanca Studio requires PySide6:

```bash
python3 -m pip install PySide6
python3 app/kanca_studio.py
```

Use `./app/install_desktop.sh` to add the desktop shortcut.

## First-run checks

```bash
python3 verify.py
./examples/minimal-cutscene/build.sh
```

`verify.py` checks the project files, Python version, PySide6 availability and
the Blender/Godot toolchain. Missing tools are reported as warnings unless
`--require-tools` is supplied.

## Building release archives

Rebuild the versioned archives and SHA-256 checksums with:

```bash
python3 build_package.py --out dist
```

Outputs are written to `dist/`.
