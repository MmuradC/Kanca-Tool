# Measuring harness

Scripts that measure Kanca's acceptance criteria (`docs/acceptance.md` §2). Every experiment
runs the real `dirty.KancaRuntime` server on a 100-node stage
and writes the result as CSV under `bench/results/`.

```bash
python3 bench/harness/run.py --exp e1 --reps 5      # editing → square on the wire
python3 bench/harness/run.py --exp e2               # live ↔ convergence of bake
python3 bench/harness/run.py --exp e3               # full snapshot vs delta
python3 bench/harness/run.py --exp e5 --nodes 20 --detail 3   # LOD gain
python3 bench/harness/run.py --exp e4 --minutes 30   # soak (long: default 30 min)
```

`--exp all` runs E1 and E3; **never** in `all` because the soak takes 30 minutes
It is not. If Blender is not available, the harness gives `skip` (output 3).

## What is measured (and what is not measured)

**E1 - edit → frame on wire.** The presenter sends a probe object at 20 Hz.
moves and stamps each mutation with `CLOCK_MONOTONIC`. client too
stamps every `TRANSFORM` that arrives with the same time; two are system-wide on Linux
is directly comparable. Delay, **value of each mutation
It is defined as the moment it is first seen**: an issue may be delayed for several minutes until the ACK arrives.
can be resent times; counting duplicate squares would inflate the distribution.

The measurement is divided into three parts: `server_ms` (sensing + coding + tail),
`transport_ms` (socket → client) and their sum end-to-end `p50_ms`.
Additionally, PING/PONG `rtt_ms` is reported.

**Excludes**: client art (Godot's frame time), GPU, networking
latency (loopback), multiple clients. So this issue is "edited by Godot
The answer to the question is "when is the arrangement ready on the wire" rather than "until it appears".

**E2 - live ↔ bake convergence.** In a single Blender session, client/server
without: the cutlist and sampled clips produced by the live path, bake's
Compared to glTF output. The cut list must be exactly the same (frame, time,
camera id, name); poses are compared at **glTF key times** -
exporter discards unnecessary keys (96 instances → 55), between keys
Comparing the interpolation strategy is not a question of "is it the same move?"
It measured (lerp/slerp, Euler/quaternion). Tolerance declared from the beginning: float32
storage noise (1e-5 m/scale, 0.01°). Return difference, instead of `2·acos(dot)`
calculated from sum/difference norms: `acos` where it is infinitely steep near 1
It apparently translated float32 rounding to an offset of 0.3°.

**E3 - full snapshot vs delta.** First burst after connection (full
case), the bytes of the passing window are compared as the single object moves.
`WELCOME` is a **start** sign (see `docs/protocol.md` §3.3), so
snapshot size is measured "when the stream is silent for 150 ms". `ratio` in each embodiment
It's a win for the policy of resending the entire scene - it's an aggressive base;
the actual significant number is `delta_bytes_per_edit`.

**E5 - LOD gain.** Reduced level is requested for each mesh and the same node
Compared to its full resolution `MESH_REPLACE` in triangles and bytes. scene
Made with `--detail 3` (320 triangles per icosphere): Decimate base of the server
Since there are 256 triangles, smaller meshes return the empty response "irreducible" and
These are **counted**, not dropped silently.

**E4 - soak.** RSS of Blender process, node/frame counters and **someone in the middle
reconnect**. Reconnection is particularly important: per-client
tables (mesh/transform/clip postmarks) used to be broken
It wasn't being cleaned.

## First measurement (single machine, loopback, 100+2 nodes)

| Experiment | Setting | Conclusion |
|---|---|---|
| E1 | 5 repetitions × 10 s, 20 Hz, ACK 50 ms | **p50 4.1 ms, p95 19.3 ms**, p99 52.4 ms, RTT 0.4 ms (n=969) |
| E1 | same, ACK in every frame | p50 4.2 ms, **p95 52.7 ms**, p99 53.1 ms (n=970) |
| E2 | demo scene, 4 cuts / 3 animations | truncation mismatch **0**, position/scale error **0**, rotation **9.7×10⁻⁶°** (274 keys); bake **0.13 s** |
| E3 | 10 s, 10 Hz | snapshot **202 KiB**, **68 K/edit**, rate ~3.0×10³ |
| E5 | 20 mesh × 320 triangles, single LOD level (ratio 0.35) | triangle 6400 → 2240 (**−65 %**), byte 538 → 189 KiB (**−64.9 %**), null response 0 |
| E4 | 60 s (verification), 5 Hz | RSS 353.7 → 355.4 MB (**+1.7 MB**) |
| E4 | **30 min**, 5 Hz, 1 reconnect in the middle | RSS 345.5 → 379.8 MB (**+34.3 MB**, threshold < 50 MB), 102 nodes fixed, 16 589 frames |

Acceptance threshold p95 ≤ 100 ms; measured 19.3 ms. 62% of windows budget at E3
`TRANSFORM`, 37% `TIME_SYNC` (10 Hz constant load).

## Known limits and open questions

- 30 minute soak was run (+34.3 MB) but **log not stored**: "no exceptions"
  The expression is extracted from the RSS/node/frame curves, not from the process output.
  The next run should output `run.py` to file.
- E5 measures a single LOD level and a single ratio (0.35); multilevel LOD
  Since it is a future study, there is nothing to measure. Due to hysteresis
  number of passes occurring ("passes limited" in the acceptance criteria) client
  on the side; This harness client does not run the LOD manager.
- The tail of E1 (p99 ≈ 53 ms) corresponds to a mutation period and the ACK
  When sent in the frame, p95 also fits in the same place. The mechanism has not been confirmed;
  candidate description is the same as the increasing ACK traffic of the server's reading thread
  producing jitter in the process. `--ack-interval` and `BENCH_TICK` to measure
  The output is ready.
- Mutations are made on a single probe object at 20 Hz; re mesh
  submission is not triggered (geometry does not change). Mesh heavy scenario is a separate
  It should be added as an experiment.

**E6 - comparison with alternatives** (`compare/run.py`, separate script). Same edit
ported to Godot in four ways: Kanca live, glTF export, Godot `.blend` import
transfer, Kanca bake. Results in `docs/measurements.md`, raw data
In `results/e6-alternatives.csv`.

## Files

```
bench/scene_bench.py            procedural benchmark scene (N icosphere + probe)
bench/harness/blender_server.py server side: KancaRuntime + mutation + stamps
bench/harness/wire_client.py    protocol client: ACK, PING, registration
bench/harness/run.py            orchestrator: process, matching, CSV, summary
bench/results/*.csv             measurement outputs (versioned)
```
