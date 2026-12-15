---
title: "Kanca"
subtitle: "Live cutscene transfer from Blender to Godot"
author: "Muhammed Murad Chamaa · 27 October 2026 · Graduation project status presentation"
lang: en-US
---

# Kanca

**Edit in Blender, see it in action in Godot**

The only source of truth is Blender; The Godot scene is updated without reloading.
Live iteration + deterministic glTF bake, two outputs of the same protocol.

::: notes
This presentation is not a product promotion, but a presentation of the status and plan of the graduation project.
Two-minute primer: the problem, the working prototype today, and the next 12 weeks
I will explain the measurement plan. The emphasis is not on "I made a live connection"; "what data
How much delay and how much error is it going, I measured" will be on it.
:::

# Problem: each change is a full round

Loop repeated today to see a cutscene in Godot:

1. Export in Blender (glTF/GLB)
2. Wait for Godot's import process
3. Reload the scene
4. Reset animation timing and camera transitions
5. Check camera, light, material again

Camera cuts and NLA strips are **manually re-established** this cycle.
Feedback between artist and developer is based on rounds, not minutes.

::: notes
The critical point here is not just the duration: the hand held by Godot in each round.
The corrections are lost on the next import. So the iteration is both slow and
produces losses. Available tools (Meridian, Blender-Godot Pipeline, Simple Blender
Pipeline, GodotFlow Pro) automate part of this cycle; none
It does not carry the interrupt timing as protocol data.
:::

# What does Kanca do?

**Live path**

- Blender opens a TCP server; The `KancaRuntime` client on Godot connects.
- Only changed nodes are sent with a per-node revision number.
- Animation clips are transferred once; playback is native to Godot.

**Bake path**

- The same scene is exported as GLB+`cutscene.json` with headless Blender.
- Godot import permanently installs the cut list and clips.

The two paths share the same scene model and the same time semantics.

::: notes
The importance of the hybrid approach for the thesis: live path fast iteration, bake path
It represents deterministic delivery. The measurable claim of the thesis is that these two
showing that they converge in cutoff timing. So "live preview
Saying "beautiful" is not enough; the same camera in the same frame with the bake output of the same scene
I need to show you what you chose.
:::

# Live preview

![Godot 4.7 Forward+, 1920×1080. HUD: connection, FPS, latency, node and LOD counter.](../images/02-godot-live-preview.png){height=4.6in}

::: notes
This shot was taken from within the application itself: Godot viewport `frame_post_draw`
Then it reads and writes to PNG. So it's not a screenshot, it's what the engine draws.
real square. The meters visible in the HUD are the protocol's live stats; in the presentation
I will show these by enlarging them.
:::

# Free review

![`C` with review camera left click orbit right click/scroll pan wheel zoom `F` frame](../images/03-godot-free-view.png){height=4.6in}

::: notes
This camera is not part of the thesis, but a verification tool: the artist is on Godot's side
Added so you can rotate the model and compare it to the one in Blender. at the same time
The fastest way to visually check that the normals and winding direction are correct.
:::

# Kanca Studio

![From a single window: start server · open Godot preview · bake · stop all.](../images/04-kanca-studio.png){height=4.6in}

::: notes
This is the operating shell around the kernel. Starting Blender headless,
When the port is opened, it connects Godot and collects the output in a single log. Contribution of the thesis
not; Infrastructure that enables demo and measurement harness to operate with a single command.
It's not a screenshot, as it was taken with `grab()` on Qt's offscreen platform.
actual drawing of the interface.
:::

# Architecture

![](../images/05-architecture.png){height=5.25in}

::: notes
Blender on the left: `bpy` runs on the main thread only; depsgraph and frame
just marks the hooks as "dirty", `bpy.app.timers` combines at 30 Hz
serializes, two-threaded server writes/reads. Godot on the right: autoload runtime,
codec, registry, applier, director and LOD manager. Middle wire protocol:
little-endian framework, per-node revision, ACK, and two priority classes.
:::

# Wire protocol: why a custom protocol?

- **Transport:** TCP, loopback, `TCP_NODELAY` - order preserved, latency low.
- **Framework:** `u32 uzunluk | u16 opcode | u32 seq | payload` (little-endian).
- **ID:** stable `kanca_id`; On the Godot side, it maps to `NodePath`.
- **Accuracy:** each node carries `revision` per `(node_id, kind)`; client returns `ACK`.
- **Classes:** control (never drops) / bulk (limited tail, last wins).
- **Version:** Python and GDScript codecs are tested with the same 24 golden vectors.

::: notes
Why isn't it a ready-made format? glTF is a file format; revision in live stream,
No ACK, reconnect and backpress semantics. WebSocket/JSON is easier
would be but byte cost and allocation cost per frame in mesh payload
high. The binary frame can be verified with the same codec, byte-by-byte, in two languages.
All 24 vectors are inside `protocol/golden/vectors.json` and on both sides in tests
is also running.
:::

# Handshake and steady state

![](../images/06-handshake.png){height=5.25in}

::: notes
The order is important: with HELLO, the client reports the last seen `generation`; server
If it is the same session, it sends delta, otherwise it sends `SCENE_RESET` + full status. From the first complete state
then only the revisions that have not been ACKed go away. TIME_SYNC 10 Hz, PING 1 Hz.
The LOD request comes from the client; If the server cannot produce it, an empty variant is returned.
:::

# Delta accuracy: "last ACKed", not "last sent"

- The server keeps the **last ACKed revision** for each node.
- The new revision overwrites the non-ACKed revision (coalescing).
- If ACK is not received, the same revision goes again in the next round.
- If the connection is lost, full status is restored with `last_generation`.

So packet loss, backpressure and reconnection are solved by the same rule:
**The client tells what it receives, the server produces the difference accordingly.**

::: notes
This is the most defensible engineering decision of the thesis. "Delta from last post"
approach silently produces permanent bias when the packet drops; this in the test
I can show it. In the ACK-based approach, the dropped message is picked up in the next round.
is automatically compensated. Also re-applying the same revision
Since it is idempotent, retransmission is harmless.
:::

# Timing and camera cuts

- Action/NLA f-curves are sampled **once** in FPS, going as `CLIP`.
- Plays Godot clip locally; network latency does not translate into animation quality.
- `TIME_SYNC` 10 Hz: Hard `seek` error above 40 ms, 20% soft correction below.
- Blender timeline markers → `SHOTS` → `Camera3D.current` in Godot.
- Visible if the clipping boundary shifts even by one frame; so it is at the center of measurement.

::: notes
Send the animation once and play it locally instead of sending it over the network every frame,
It makes latency less of an "animation quality" thing. Server time only
authority The cut-off list is a separate post (`SHOTS`) because that's exactly what the thesis claims
first class of data: trim name, frame, time_s and camera ID.
:::

# LOD: ask for what is needed

![](../images/07-lod-hysteresis.png){height=5.25in}

::: notes
LOD decision in client: world radius from AABB, screen-space radius from viewport
It is calculated by height and FOV. Single threshold 200 px; with hysteresis 0.85/1.15
It opens to 170/230 px, the level does not change in between. 150 ms wait, camera at limit
It blocks the storm of desires while traveling. Single sublevel with Server Decimate
produces; Since it is not meaningful under 256 triangles, the empty variant is returned and
client remains at LOD0.
:::

# Bake: same scene, permanent output

```bash
blender -b sahne.blend -P blender_addon/kanca/bake.py -- --out demo/bake
```

- `scene.glb`: GLB, NLA strips, cameras, lights (`export_apply`, `export_yup`).
- `cutscene.json`: cut list, clip manifest, version and manufacturer information.
- Godot `EditorScenePostImport`: reads sidecar, installs node `KancaBakedPlayer`.

The live path and the bake path are generated from the **same scene model**; interrupt timing
are compared in the same measurement setup.

::: notes
Bake's being deterministic is the "permanent delivery" leg of the thesis. Sidecar to glTF
keeping separate files rather than embedding them, both human-readable and
It makes it versionable. `EditorScenePostImport` on the import side
Using it does not require a single line change in the game code.
:::

# Visual fidelity: normals and winding

![Blender's **split normals** are preserved; The triangle winding of Godot is turned clockwise. The flat shaded cube goes as 24 separate corners.](../images/01-blender-scene.png){height=4.6in}

::: notes
This was the most concrete class of errors we encountered in the project: the mesh wasn't looking right
because the corner normals were centered. Solution to pair `(vertex_index, normal)`
welding accordingly and turning the winding direction. Regression testing also measures this:
flat cube should be divided into 24 corners, in soft model the number of corners is less than the number of triangles
should stay. The frame on the left is Blender's own render of EEVEE; as reference image
is being used.
:::

# What works today

| Area | Status |
|---|---|
| Codec | Python and GDScript are the same byte-for-byte in 24 golden vectors |
| Live stage | Transform, mesh, light, camera, material, clip, cut list |
| Delta | Revision + ACK; unACKed revision only |
| Time | 10 Hz TIME_SYNC, PING/PONG, 40 ms threshold correction |
| LOD | Pixel radius + hysteresis + null variant |
| Bake | GLB + `cutscene.json` + Godot post-import |
| Tests | Codec, headless Blender, live server ↔ Godot tour |

Measurement harness and thesis writing are the next step.

::: notes
This table is a summary of the status table in the README. Honestly what's missing
partial measurement: we have a working system, but we have not yet completed the E1-E4 experiments.
They don't have numbers. The rest of the presentation is about how to fill this gap.
:::

# Research question

> In the cinematic scene transfer from Blender to Godot; interrupt-based scheduling
> semantics, revision-based delta synchronization, and LOD-aware variable
> an architecture that combines streaming into a single hybrid protocol, interactive latency and
> under limited bandwidth, measurable with deterministic glTF bake output
> Can it produce consistent results?

- **ARQ1 - Time accuracy:** How many frame errors are the cutoff and NLA boundaries reproduced?
- **ARQ2 - Efficiency:** What does delta + merge gain over full snapshot?
- **ARQ3 - Scalability:** At what visual error limit does LOD reduce triangles and bytes?

::: notes
The three sub-questions correspond to three separate experiments: E2 time accuracy, E1 efficiency,
E3 LOD. E4 is the iteration cost: manual glTF tour, bake and live path
wall clock time. The easiest experiment to explain in defense will be E4.
:::

# Hypothesis and pre-registered thresholds

| Criterion | Target |
|---|---|
| Edit → visible delay (p95) | ≤ 100ms |
| Byte reduction in 100 node scene | ≥ 3× |
| Cutting error in scene with 30 s / 6 cuts | ≤ 1 frame |
| Triangle reduction with LOD | ≥ 20% |
| Bandwidth reduction with LOD | ≥ 25% |

Thresholds are not claims, they are **pre-registered measures of success**. If not, the measured value and reason are reported.

::: notes
I'm writing the thresholds now so I don't have to move them based on the results. This is your thesis
will be clearly included in the method section. Especially 3× byte reduction is ambitious; 100
It depends on how much of the full snapshot has actually changed in the node scene.
If it doesn't work, I will write it as a measurement result, not a failure.
:::

# Evaluation plan

| Experiment | Comparison | Measurement |
|---|---|---|
| **E1** | full snapshot ↔ delta, 3 scene sizes | delay, bytes, message dropped |
| **E2** | live ↔ bake, 30 s / 6 cuts | cropping error (square), exposure error (cm) |
| **E3** | LOD off ↔ on, M and L scenes | triangle, frame time, byte, IoU |
| **E4** | manual tour ↔ bake ↔ live | wall clock time |

5-10 repetitions, 2 s warm-up; median + IQR, matched bootstrap 95% CI.

::: notes
I can only do so much with one person and 10-15 hours a week; that's why
I scaled down the experiments but kept them statistically defensible. at n=5
I will not use t-test. All CSVs in one schema: run_id, mono_us, source, event,
class, node_id, bytes, seq. This scheme will also be in the thesis appendix.
:::

# Calendar and milestones

| Week | Date | Milestone |
|---|---|---|
| 0 | 23-27 Oct | Definition file, consultant meeting |
| 1 | 28 Oct-3 Nov | 2209 form, partner go/no-go |
| 3 | 11-17 Nov | **Application** · M1: transform live |
| 4-5 | 18 Nov-1 Dec | M2: mesh live · M3: scene with 6 cuts |
| 6-7 | 2-15 Dec | M4: LOD + bake · M5: MVP ice cream |
| 8-9 | 16-29 Dec | E1-E4 · first results tables |
| 10-12 | 30 Dec-15 Jan | Thesis draft, revision, submission |

::: notes
The critical threshold is November 3: if the industrial partner has no intention to sign, we proceed to 2209-A.
On the software side, there is a feature freeze on December 15; then just error
correction and measurement. Thesis writing proceeds in Friday blocks, without writing code.
:::

# 2209-B/2209-A case

- **2209-B:** industrial partner and industrial consultant mandatory; Intention to sign by November 3.
- **2209-A:** no industrial partners; same deadline, 12,000 TL, 12 months.
- Deadline for application **November 11, 2026, 17:30**; e-signature window **16-23 November**.
- 2209-A and 2209-B cannot be applied together in the same period.
- Evaluation: scientific quality 35%, method 25%, project management 20%, widespread impact 20%.

Decision: On **November 3**, a single program will be selected based on partner status.

::: notes
The move to 2209-A is not a retreat; If an industrial partner cannot be found, the same research
With the question, it means continuing with the same calendar. Sections of the form
almost the same; The difference is industry-focused outputs and budget items. this decision
I would like to clarify with the consultant at the October 27 meeting.
:::

# Risks and cutting order

| Risk | Precaution |
|---|---|
| Lack of finding an industrial partner | November 3 go/no-go, transition to 2209-A |
| Blender/Godot API replacement | All `bpy` in one module; daily smoke |
| Solo load, disease | Feature freeze, bumper week on December 15 |
| Demo failure | Recorded video + replay trace |

**Cutting order:** cloth → JSON codec → region deltas → second LOD level → dock decoration.
**Never cut:** revision/ACK accuracy, cut measurement, bake path, harness.

::: notes
Writing the cutting order now answers the "why didn't you do that" question in defense
gives. Cloth is already future work; I don't claim to have a working simulation,
There is only an interface sketch. The never-to-be-cut list is the backbone of the thesis.
:::

# Questions to the consultant

1. Subject and scope approval; Is a single reduced LOD level sufficient?
2. 2209-B industry partner process: Should TTO or department direct it?
3. Thesis template, language and page expectations; evaluation criteria.
4. Weekly progress report format and frequency.
5. Is it appropriate to present clothing and textured material as "future work"?

::: notes
I will note the answers to these questions after the meeting and enter them into the definition file.
Particularly critical are 1 and 2: form 2209 without the consultant approving the scope
I don't want to freeze it.
:::

# Thanks

**Demo:** `python3 app/kanca_studio.py` → *Start live preview*

Code, protocol specification and tests: repository `Kanca-Tool`.

::: notes
I plan a 3 minute live demo at the meeting: Open Studio, start the server,
Rotate the camera in Godot, change the lighting in Blender, play the cut, get bake.
There is a backup of recorded video and replay trace in case the demo fails.
:::
