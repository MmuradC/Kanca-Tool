# Kanca - Acceptance Criteria (Definition of Done)

This file defines the measurable conditions required for the MVP to be considered "done". Each item is proven by a test or harness output; Visual assessment alone is not sufficient.

## 1. Functional acceptance

- [ ] **Demo cutscene:** 30 s, 120+ nodes, 6 camera cuts, 3 NLA strips; In a running Godot window, the scene plays without reloading.
- [ ] **Live editing:** Transform, mesh vertex and NLA key change in Blender appears in Godot.
- [x] **Camera cuts:** Same shot list in live and bake tracks; cutoff limits match.
      Timing detail: `docs/measurements.md` - continuous playback ≤ 1 frame, loop wrap on.
      Evidence: E2 (`bench/harness/run.py --exp e2`) - interrupt mismatch 0, position/scale error 0,
      rotation 9.7×10⁻⁶°; also `tests/bake/` verifies the camera at every cutoff limit.
- [x] **Bake:** `.glb` + `cutscene.json` are produced; The scene plays after Godot import.
      Proof: `tests/bake/check_bake.py` (animation in GLB + `kanca_id` extras, side file consistency,
      Addition of `KancaBakedPlayer`, merging of animations into a single clip, camera and pose matching at 4-cut limit).
- [x] **LOD:** Level changes when camera movement near→far; the number of triangles decreases; The number of passes is limited.
      Evidence: E5 (triangle −65 %, byte −64.9 %), `live-roundtrip` (client loot level change, `lod1=1`),
      `blender-pipeline` (LOD1 production). The number of hysteresis transitions was not measured.
- [ ] **Reconnect:** The scene becomes correct when the Godot client is closed and opened; no duplicate nodes are formed.

## 2. Acceptance of performance

| Criterion | Target | Measurement |
|---|---|---|
| End-to-end delay (p95) | ≤ 100ms | Harness, 30 Hz combining, loopback |
| Interrupt timing error | ≤ 1 frame | 10/10 running, live and bake - measured: continuous playback 0.6–7.2 ms ✅, loop wrap 3.7–121 ms ⚠️ |
| Bandwidth reduction | ≥ 3× (delta vs full snapshot) | 100 knot scene |
| LOD triangle reduction | ≥ 20% | M/L scenes |
| LOD bandwidth reduction | ≥ 25% | M/L scenes |
| Bake time | ≤ 15 s | Demo scene |
| 30 min soak | No errors, RSS boost < 50 MB | Automatic - measured: +34.3 MB |

> These thresholds are pre-registered. If it doesn't work, the result is reported again; The only condition for acceptance is that the measurement be honest and reproducible.

**First measurement (E1/E2/E3).** Single machine, loopback, 102 nodes, 20 Hz editing:
end-to-end delay p50 4.1 ms / p95 19.3 ms (threshold ≤ 100 ms); full state 202 KiB,
delta 68 B/regulation (threshold ≥ 3×, model-based ratio ~3.0×10³); live↔bake convergence
float32 noise level at clipping and exposure; LOD triangle −65 %, byte −64.9 %
(thresholds 20% / 25%) bake 0.13 s (threshold ≤ 15 s).
Cutting timing measured for the first time (3 runs): ≤ 1 frame in continuous playback, loop
can exceed 1 frame in its wrapping - the mechanism and two candidate corrections are in the report. Definitions and limits: `bench/README.md`.

## 3. Stability and quality

- [x] `tests/smoke.sh` green on clean checkout.
- [x] Protocol codec compatible with the same golden vectors in Python and GDScript.
- [x] 30 min soak: no exceptions, no node leaks, limited memory growth.
      Proof: E4 (`bench/results/e4-soak.csv`) - 1800 s, RSS +34.3 MB (< 50 MB), 102 nodes fixed,
      1 reconnection. "No exceptions" were removed from the curves because the process log was not stored.
- [ ] Error situations (disconnection, version mismatch, corrupted package) are notified to the user with a clear message.
- [ ] `bpy` access is centralized in `blender_api.py`; other modules use `bpy` only for type and node data (lint rule).
- [ ] No access to network threads `bpy`.

## 4. Thesis and reproducibility

- [ ] The thesis is compiled with `latexmk`; Figures and tables are produced from `bench/results/` outputs.
- [ ] Experiments run with a single command like `bench/harness/run.py --exp e1 --reps 5`.
- [ ] CSV + summary + figure is generated for each experiment.
- [ ] Repo tag, Blender/Godot versions and replay traces are specified in the thesis appendix.
- [ ] Demo video and backup replay recording are ready.

## 5. Teslim paketi

- [ ] Source code (MIT license, `LICENSES.md`).
- [ ] Protocol specification (`docs/protocol.md`).
- [ ] User manual (`docs/manual.md`).
- [ ] Benchmark results and raw CSVs.
- [ ] Thesis PDF and LaTeX resources.
- [ ] 3 minute demo video.
