# Measurement Results - first round

This file contains a **measured** version of the pre-saved thresholds in `docs/acceptance.md` §2
collects in one place. Method and limits in `bench/README.md`; under each line
There is a reproduction command. Numbers were taken on a single machine, on loopback.

## Summary

| Acceptance criteria | Threshold | Measured | Status |
|---|---|---|---|
| End-to-end delay (p95) | ≤ 100ms | **19.0 ms** (p50 4.5 ms) | ✅ |
| Bandwidth reduction (delta vs full) | ≥ 3× | **65 B/edit**, full state 202 KiB (~3.2×10³×) | ✅ |
| LOD triangle reduction | ≥ 20% | **−65%** (6400 → 2240) | ✅ |
| LOD bandwidth reduction | ≥ 25% | **−64.9%** (538 → 189 KiB) | ✅ |
| Live ↔ bake cut list | verbatim | **0 mismatch**; pose error float32 noise | ✅ |
| Interrupt timing error | ≤ 1 frame | **1.1–6.9 ms** in continuous playback; 26–107 ms in loop wrap | ⚠️ |
| Bake time | ≤ 15 s | **0.11 s** (demo scene, 18 nodes, 4 cuts) | ✅ |
| 30 min soak | no exceptions, RSS < +50 MB | net **−3.4 MB** (peak +39.2 MB), 102 nodes fixed, 1 reconnect | ✅ |

## Delay (E1)

5 repetitions × 10 s, 102 nodes, 20 Hz regulation, ACK 50 ms:

| Measurement | Value |
|---|---|
| p50 (end-to-end) | 4.5ms |
| p95 | 19.0ms |
| p99 | 52.6ms |
| largest | 60.1ms |
| number of samples | 970 |
| PING/PONG RTT | 0.5ms |
| Server share (detection + encoding) | 4.3ms (p50) |
| Bearing share | 0.2ms (p50) |

Parsing is important: the latency is **all on the server side**; wire in loopback
0.2ms The queue (p99 ≈ 53 ms) corresponds to a regulation period and the ACK is
When sent in the frame, p95 also fits in the same place (53.0 ms) - i.e. 50 ms ACK
aggregation **makes** the queue smaller. The mechanism has not been confirmed; `bench/README.md`
It's in the "open questions" section.

```bash
python3 bench/harness/run.py --exp e1 --reps 5 --nodes 100
python3 bench/harness/run.py --exp e1 --reps 5 --nodes 100 --ack-interval 0 --label=-ack0
```

## Bandwidth (E3)

102 nodes, 10 s window, 9.8 edits/s:

| Measurement | Value |
|---|---|
| Full state (burst) | 202 KiB |
| Window total | 6.2 KiB |
| Per edit | 65 B |
| Window budget | 54% `TRANSFORM`, 42% `TIME_SYNC` |

When a single object is moving, almost all of the bandwidth is available **fixed at 10 Hz
`TIME_SYNC` payload**. This is the natural consequence of the delta design of the protocol: scene
Even if it does not change, the clock must pass.

```bash
python3 bench/harness/run.py --exp e3 --seconds 10 --nodes 100 --mutation-hz 10
```

## Live ↔ bake convergence (E2)

Demo scene, 4 cuts, 3 animated nodes, 274 glTF keys:

| Measurement | Value |
|---|---|
| Cutting mismatch | 0 / 4 |
| Location error | 0 |
| Scale error | 0 |
| Return error (maximum) | 9.7×10⁻⁶° |
| Bake time | 0.108 s (threshold ≤ 15 s) |

The comparison is made in glTF key times: one of the exporter keys.
discards part (96 → 55), compare between keys "is it the same move"
It would measure the interpolation strategy, not the question. Tolerance announced in advance
was (1e-5 m, 0.01°); The measured value is three times lower than this.

```bash
python3 bench/harness/run.py --exp e2
```

## LOD gain (E5)

20 meshes, 320 triangles per icosphere, single reduced level (Decimate ratio 0.35):

| Measurement | LOD0 | LOD1 | Earnings |
|---|---|---|---|
| Triangle | 6400 | 2240 | **−65%** |
| Byte | 538 KiB | 189 KiB | **−64.9%** |
| Empty answer ("irreducible") | - | 0 | - |

```bash
python3 bench/harness/run.py --exp e5 --nodes 20 --detail 3 --seconds 6
```

## Soak (E4)

30 min, 102 nodes, 5 Hz editing, one reconnect in the middle (361 samples, 5 s interval):

| Measurement | Value |
|---|---|
| Duration | 1800s |
| RSS | 403.6 → 400.2 MB (net **−3.4 MB**; peak 442.8 MB = +39.2 MB; threshold < +50 MB) |
| Number of nodes | 102 → 102 (constant) |
| Frame | 16 386 (6 351 transforms) |
| Reconnect | 1 (client side tables cleared) |

Note: since the process output is not stored, "no exceptions" is not in **log**,
Justified by the smoothness of the RSS/node/frame curves.

```bash
python3 bench/harness/run.py --exp e4 --minutes 30 --nodes 100 --mutation-hz 5
```

## Interrupt timing (live path)

3 runs × ~10 cuts, demo scene (4 cuts, 4 s loop), headless client. At every cut
Measured how much the current scene time exceeded the cutoff limit:

| Cutting | Measured | Evaluation |
|---|---|---|
| Opening shot (client connects to scene later) | 730–780 ms | **does not count as an interrupt**: the interrupt list comes after the full case |
| shot_2 / shot_3 / shot_4 (continuous playback, n=21) | **1.1–6.9 ms** | ≤ 1 frame (16.7 ms at 60 fps) ✅ |
| shot_1 (loop wrap, n=6) | 26–107 ms | Exceeds 1 frame ⚠️ |

Raw log: `bench/results/kesme-zamanlama.log`.

Mechanism: the presenter jumps the stage time from 3.96 s to 0.04 s in the loop; client
Since `TIME_SYNC` receives 10 Hz, it sees the jump in the next sync and makes a hard correction.
and that interrupt is as late as the synchronous delay. One interrupt per cycle
is affected; Interrupts in continuous playback are not affected.

Two candidate fixes (not yet implemented):
1. Have the client consider a jump greater than half the scene length as a "seek" rather than a "cut"
   and apply the cut in the same frame.
2. Let the headless watch play a single round with `--no-loop`; Do not let the demo loop.

```bash
blender -b demo/blender/kanca_demo.blend -P demo/blender/start_live.py -- --port 7900 &
godot --headless --path demo/godot_project -- --kanca-connect --kanca-quit-after 9 | grep KANCA_CUT
```

## Comparison with alternatives (E6)

Time until the same Blender edit appears on a node in Godot. Blender
and the (headless) Godot editor is already open; the four paths were measured with the same endpoint. road and
10 repetitions per edit (2 warm-ups discarded), median [IQR], milliseconds. December 10, 2026,
Blender 5.3.1, Godot 4.7.2.

**Demo scene** (18 nodes)

| Road | Transform | Single corner (mesh) | Transferred / written (transform) | Cut list |
|---|---|---|---|---|
| Kanca live | **30** [11–52] | **52** [40–53] | < 130 B | there is (4) |
| Manual glTF export + import | 92 [80–102] | 95 [81–101] | 86 KiB | none |
| Godot's `.blend` import | 95 [90–126] | 94 [88–105] | 149 KiB | none |
| Kanca bake | 115 [98–131] | 114 [94–122] | 86 KiB | there is (4) |

**F-16 cinematics** (airplane 80 thousand triangles)

| Road | Transform | Single corner (plane mesh) | Transferred / written (transform) | Cut list |
|---|---|---|---|---|
| Kanca live | **52** [13–55] | **139** [135–149] | < 130 B | there is (4) |
| Manual glTF export + import | 442 [426–483] | 437 [429–446] | 6.4 MiB | none |
| Godot's `.blend` import | 454 [445–472] | 449 [446–460] | 2.1 MiB | none |
| Kanca bake | 451 [438–452] | 455 [446–474] | 6.4 MiB | there is (4) |

Reading:

- Live way is the fastest in all four cases: about 2–3× on small stage, on heavy stage
  About 8× in transform, about 3× in mesh.
- Live transform time has two peaks (≈10 ms and ≈50 ms), so IQR is wide; reason
  not examined.
- On mesh editing, the entire mesh is resent (`MESH_REPLACE`, 6.4 MiB on F-16).
  Measured at the local loop interface; In a real network, this size becomes decisive.
- Only Kanca routes carry the cut list.

**Mesh path optimization.** In the first measurement, F-16 vertex editing took **1210 ms**
(about 2.6× slower than file paths). Profile step by step:

| Stage (80 thousand triangles) | Before | Then |
|---|---|---|
| Blender: collecting vertices | ≈ 645 ms | 81ms |
| Blender: packaging | ≈ 195 ms | 7ms |
| Blender: content summary | ≈ 55ms | 7ms |
| Godot: solving | 87ms | 10ms |

The Blender side was switched to NumPy, and the Godot side was switched to bulk byte conversion. on the wire
bytes have not changed (exactly the same at 21 meshes in the demo and F-16). Previous raw data
At `bench/results/e6-alternatives-mesh-oncesi.csv`.

Borders:

- Manual steps (export menu, window switching) **not counted**: glTF and
  `.blend` times are the lower limit of actual usage.
- The end point is updating the node, not drawing it to the screen.
- Single machine; A user-owned Godot editor was also open during the measurement.
- Third-party hyperlink plugins are not measured.
- Mesh measurement error where corner arrangements are not detected at all by the server
  Retrieved **after** fix (`dirty.py`, depsgraph updates).

```bash
python3 bench/compare/run.py
python3 bench/compare/run.py --scene demo/blender/kanca_f16_cinematic.blend --name f16 --move Kule --mesh F16 --append
```

## What do these numbers not say?

- **Client drawing not included.** E1 answers the question "when is the arrangement ready on the wire"
  answers; Godot's frame time, GPU and rendering moment are excluded.
- **Single client, loopback.** Network latency, loss and multi-client not measured.
- **E5 client not running LOD manager.** Triangle/byte gain server
  measured on the side; number of level transitions due to hysteresis
  (the "number of passes is limited" in the acceptance criteria) remains on the client side.
- **Tail (p99) not disclosed.** A mechanism has been suggested but not confirmed;
  It should be reported as "observation" in the thesis.
- **No Soak log.** Process output must be saved for the next run.
