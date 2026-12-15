<p align="center">
  <img src="docs/images/logo.svg" alt="Kanca logo" width="112">
</p>

<h1 align="center">Kanca-Tool</h1>

<p align="center">
  <b>Live cutscene transfer from Blender to Godot and deterministic glTF bake</b>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="MIT license"></a>
  <a href="https://github.com/MmuradC/Kanca-Tool/releases/latest"><img src="https://img.shields.io/badge/version-v0.1.1-success" alt="Version 0.1.1"></a>
  <img src="https://img.shields.io/badge/Blender-5.2%2B-orange" alt="Blender 5.2 or newer">
  <img src="https://img.shields.io/badge/Godot-4.7%2B-blue" alt="Godot 4.7 or newer">
</p>

<p align="center">
  <a href="#features">Features</a> |
  <a href="#showcase">Showcase</a> |
  <a href="#installation">Installation</a> |
  <a href="#quick-start">Quick Start</a> |
  <a href="#documentation">Documentation</a> |
  <a href="#tests">Tests</a> |
  <a href="CHANGELOG.md">Changelog</a>
</p>

## What is Kanca?

Kanca transfers cinematic scenes authored in Blender to a running Godot scene
without a reload. It preserves camera cuts, NLA timing and core scene data. The
same scene can also be exported as a deterministic GLB plus `cutscene.json`.

Kanca has three components:

- **Blender add-on:** collects scene changes, generates LOD variants and streams
  them over a binary TCP connection.
- **Godot add-on:** applies the incoming scene live, synchronizes time and plays
  baked output through `KancaBakedPlayer`.
- **Kanca Studio:** controls the Blender server, Godot preview and bake workflow
  from one desktop window.

> **Version 0.1.1.** Live synchronization, LOD, bake, the Godot runtime, Studio,
> protocol tests and the E1-E6 measurement harness work. Known open issues are
> listed in `docs/acceptance.md` and `bench/README.md`.

## Features

- **Live cutscene transfer.** Transforms, meshes, lights, cameras, materials and
  animation clips authored in Blender appear in Godot without reloading the scene.
- **Camera cuts.** Blender timeline markers change the active Godot camera; live
  and bake paths share the same shot list.
- **Delta and ACK.** Every node carries a revision, and only unacknowledged
  changes are sent.
- **Time synchronization.** 10 Hz `TIME_SYNC`, PING/PONG RTT measurement, hard
  seeks above 40 ms and soft correction below it.
- **LOD.** Decimation is requested by the client; LOD0, LOD1 and LOD2 use pixel
  radius thresholds with hysteresis.
- **Deterministic bake.** GLB plus `cutscene.json`, with a Godot post-import
  script that creates `KancaBakedPlayer`.
- **Kanca Studio.** Starts Blender and Godot, waits for ports, runs bakes and
  shows logs in one window.
- **Asset-free demo.** A procedural scene and a one-command minimal Godot example.

## Showcase

### Scene in Blender

![Kanca scene in Blender](docs/images/blender-scene.png)

### Live preview in Godot

![Kanca live preview in Godot](docs/images/godot-live.png)

### Free review camera

![Godot free camera view](docs/images/godot-review.png)

### Kanca Studio

![Kanca Studio control panel](docs/images/kanca-studio.png)

### Architecture

![Kanca architecture diagram](docs/images/architecture.png)

The Blender add-on collects changes; the Godot runtime distributes incoming
messages to the registry, director and LOD manager. The protocol specification
is in [`docs/protocol.md`](docs/protocol.md), and the machine-readable schema is
in [`protocol/schema.json`](protocol/schema.json).

## Installation

There are two installation paths:

| | Ready package | From source |
|---|---|---|
| Best for | Trying the tool immediately | Development or customization |
| Requirements | Blender, Godot, Python 3.11+ | Same tools plus Git |
| Output | Versioned archive and installer scripts | Direct working copy |

### Option 1: Ready package

Download the archive for your system from the
[latest release](https://github.com/MmuradC/Kanca-Tool/releases/latest):

| File | Contents |
|---|---|
| `kanca-tool-0.1.1.zip` | Complete source, add-ons, demo, tests and documentation |
| `kanca-blender-addon-0.1.1.zip` | Blender add-on for `Install from Disk` |
| `kanca-godot-addon-0.1.1.zip` | Godot add-on for a project's `addons/` folder |

Extract and verify the full package:

```bash
unzip kanca-tool-0.1.1.zip
cd kanca-tool-0.1.1
python3 verify.py
```

Install the Blender add-on into the user folder:

```bash
python3 install.py --blender-addon
```

Enable **Kanca Live Sync** from `Edit > Preferences > Add-ons` in Blender. To
install the Godot add-on into a project:

```bash
python3 install.py --godot-project /path/to/project
```

Then enable the add-on in `Project > Project Settings > Plugins` in Godot. The
add-on registers the `KancaRuntime` autoload itself.

On Linux, install the application-menu shortcuts with:

```bash
./app/install_desktop.sh
```

### Option 2: From source

```bash
git clone https://github.com/MmuradC/Kanca-Tool.git
cd Kanca-Tool
python3 verify.py
```

Build a Blender add-on archive for `Install from Disk`:

```bash
mkdir -p dist
cd blender_addon
zip -r ../dist/kanca-blender-addon.zip kanca
```

Kanca Studio requires PySide6:

```bash
python3 -m pip install PySide6
python3 app/kanca_studio.py
```

For detailed steps, Windows/macOS notes and removal instructions, see
[`docs/install.md`](docs/install.md).

## Quick Start

### 1. Minimal cutscene example

Generate a Blender scene, bake it into a Godot project and, when Godot is
available, verify the generated project with a headless import:

```bash
./examples/minimal-cutscene/build.sh
```

The output is written to `examples/minimal-cutscene/out/`. Open the
`godot_project` folder in Godot 4.7, select `minimal_cutscene.tscn` and press
**F6** to play it.

### 2. Procedural demo

```bash
blender -b --factory-startup -P demo/blender/build_demo_scene.py -- \
  --out demo/blender/kanca_demo.blend
```

The demo contains 18 nodes, 3 cameras, 4 cuts and animated objects. It does not
download an external model.

### 3. Live preview

1. Open Kanca Studio: `python3 app/kanca_studio.py`
2. Select `demo/blender/kanca_demo.blend` as the scene.
3. Press **Start live preview**.
4. The Godot project opens with `live.tscn` and shows Blender edits live.

Without Studio, use two terminals:

```bash
blender -b demo/blender/kanca_demo.blend -P demo/blender/start_live.py
godot --path demo/godot_project -- --kanca-connect
```

### 4. Bake

Use the **Bake** button in the Blender panel or run:

```bash
blender -b demo/blender/kanca_demo.blend -P demo/blender/bake_demo.py -- \
  --out demo/godot_project/bake
```

When Godot imports the `.glb`, `bake_post_import.gd` reads the sibling
`cutscene.json` and creates a `KancaBakedPlayer` node.

### F-16 cinematic demo

The 12-second, four-camera takeoff demo uses an optional aircraft model. The
model is not stored in the repository; its source and preparation steps are
documented in
[`demo/godot_project/assets/aircraft/SOURCE.md`](demo/godot_project/assets/aircraft/SOURCE.md).

```bash
blender -b --factory-startup -P demo/blender/build_aircraft_cinematic.py
blender -b demo/blender/kanca_f16_cinematic.blend -P demo/blender/bake_demo.py -- \
  --out demo/godot_project/bake
```

## Kanca Studio

Studio starts Blender in the background, opens the Godot preview when the port
is ready, runs bakes and collects output in a single log.

| Button | Action |
|---|---|
| Start live preview | Starts the headless Blender server and opens the Godot editor |
| Open Godot preview | Connects to an already running server |
| Godot editor | Opens `live.tscn` in the editor |
| Open Blender | Opens the scene in a normal Blender window |
| Bake | Produces the GLB and `cutscene.json` |
| Build demo scene | Generates the procedural demo `.blend` file |
| Stop everything | Stops processes started by Studio |

With a headless Blender server, wall-clock time is authoritative. In the
artist's own Blender window, the Blender timeline is authoritative and playback
must be running for animations to advance.

## Feature Status

| Area | Status |
|---|---|
| Wire protocol | Python and GDScript codecs produce byte-identical output on 24 golden vectors |
| Handshake | `HELLO`, `HELLO_ACK`, scene reset, shot list and full state |
| Delta | Per-node and per-kind revisions, ACK and unacknowledged-only resend |
| Live scene | Transform, mesh, light, camera, Principled BSDF and animation clips |
| Animation | Action/NLA f-curves are sampled once at scene FPS and sent as a `CLIP` |
| Time | 10 Hz `TIME_SYNC`, RTT measurement and hard seek above 40 ms |
| Camera cuts | Blender markers change `Camera3D.current` in Godot |
| LOD | Client-side decimation, LOD0/LOD1/LOD2, hysteresis and a 150 ms hold |
| Bake | GLB plus `cutscene.json` and `KancaBakedPlayer` |
| Tests | Codec, headless Blender, GDScript conformance, live, Studio and bake |

Cloth, textured/multi-slot materials and a component system are future work.
Shader baking, Geometry Nodes, Quadify and Unity compatibility are out of scope.

## Compatibility

| Component | Verified | Notes |
|---|---|---|
| Blender | 5.3.1 | Add-on `bl_info` minimum is 4.2; 5.2+ recommended |
| Godot | 4.7.2 | Project uses Godot `4.7` and Forward+ features |
| Python | 3.14.10 | Minimum 3.11 for tests and Studio |
| PySide6 | 6.12.1 | Optional; required only for Kanca Studio |
| Operating system | Linux | The desktop installer script is Linux-only |

If Blender or Godot is not on `PATH`, set their paths in Studio or run
`verify.py --blender /path/to/blender --godot /path/to/godot`.

## Documentation

- [Installation](docs/install.md)
- [Troubleshooting](docs/troubleshooting.md)
- [Tests](docs/testing.md)
- [Protocol specification](docs/protocol.md)
- [Acceptance criteria](docs/acceptance.md)
- [Measurement results](docs/measurements.md)
- [Benchmark harness](bench/README.md)
- [Security](SECURITY.md)
- [Changelog](CHANGELOG.md)

## Tests

```bash
./tests/smoke.sh
./tests/smoke.sh --quick
```

`./tests/smoke.sh` runs nine suites:

| Suite | What it verifies |
|---|---|
| `python-codec` | Python codec, golden bytes and boundary cases |
| `gdscript-codec` | GDScript codec produces identical bytes for the same vectors |
| `gdscript-applier` | Camera/light orientation and mesh transformation |
| `gdscript-lod` | LOD levels and hysteresis |
| `blender-pipeline` | Snapshot, normals, winding, LOD and bake |
| `blender-server` | Live server full state, delta, clip and PING behavior |
| `live-roundtrip` | Real-socket server/Godot round trip and time alignment |
| `studio-app` | Studio process startup, port wait and clean shutdown |
| `bake-roundtrip` | GLB, sidecar, import and `KancaBakedPlayer` verification |

If Blender or Godot is missing, the corresponding suite is reported as `skip`.
Packaging and release tests can also be run separately:

```bash
python3 -m unittest tests/test_release.py -v
```

## Measurements

The harness under `bench/` measures the acceptance criteria. Definitions, limits
and raw data live in `bench/README.md` and `bench/results/`.

| Experiment | Result |
|---|---|
| E1 latency | p50 **4.1 ms**, p95 **19.3 ms** (target: p95 <= 100 ms), RTT 0.4 ms |
| E1, ACK every frame | p50 4.2 ms, p95 52.7 ms; ACK batching reduces the queue |
| E2 live/bake | 0 cut mismatches, 0 position/scale error, 9.7e-6 deg rotation error; bake 0.13 s |
| E3 bandwidth | Full state 202 KiB; delta 68 B/edit; ratio about 3.0e3 |
| E4 soak | 60 s check: RSS +1.7 MB. 30 min: RSS +34.3 MB, 102 nodes stable |
| E5 LOD | Triangles -65%, bytes -64.9%; 0 unavailable responses |
| E6 alternatives | Comparison data in `bench/results/e6-alternatives.csv` |

Known limitations: loop-wrap cut timing can exceed one frame; the 30-minute
soak process log was not stored; E5 measures a single LOD ratio. These items are
marked in the acceptance document.

## Repository Layout

```text
app/                       Kanca Studio desktop control panel
blender_addon/kanca/       Blender add-on
godot_addon/addons/kanca/  Godot add-on and runtime
protocol/                  JSON schema and golden vectors
demo/                      Procedural Blender and Godot demo
examples/                  Minimal cutscene example
tests/                     Codec, Blender, Godot, live, Studio and bake tests
bench/                     E1-E6 harness and raw results
docs/                      Installation, protocol, test, acceptance and measurement docs
archive/                     Thesis, presentation and 2209-A sources
.github/workflows/         CI and release workflows
```

## Packaging and Releases

The release version is read from `VERSION`. Rebuild the release archives with:

```bash
python3 build_package.py --out dist
```

The command produces three archives and `SHA256SUMS`. Pushing a `v*` tag makes
GitHub Actions build the same archives and upload them to the release. See
[`CHANGELOG.md`](CHANGELOG.md) for release notes.

## Contributing and Support

Use GitHub issues for bug reports and suggestions. Before submitting a change,
run `python3 verify.py`, `./tests/smoke.sh` and
`python3 -m unittest tests/test_release.py -v`.

## License

MIT. Third-party components and asset licenses are listed in
[`LICENSES.md`](LICENSES.md).
