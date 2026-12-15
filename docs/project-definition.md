# Kanca - Graduation Project Description File

| | |
|---|---|
| **Project Name** | Kanca: Incremental and LOD-Aware Real-Time Synchronization Architecture for Cinematic Scene Transfer from Blender to Godot |
| **Student** | Muhammad Murad Chamaa |
| **Student Number** | [to be filled] |
| **Chapter** | [to be filled] |
| **Consultant** | [to be filled] |
| **Date** | October 27, 2026 |
| **Thesis Language** | English |

> This document defines the problem, research questions, scope, method and evaluation plan of the capstone project. It is a separate document from the TÜBİTAK 2209-A application form; Form 2209-A is derived from the same content.
>
> **Decision note (November 5, 2026):** Industrial partner required for 2209-B, November 3 go/no-go
> could not be provided by date; Application to the program is made with **2209-A**.
> `docs/2209-b-checklist.md` and `docs/industry-partner-brief.md` are archives;
> the current plan is in file `archive/2209-a/checklist.md`.



## 1. Summary

Kanca is a tool that enables the transfer of cinematic cutscenes edited in Blender to the Godot game engine in a **live and incremental** format. When the artist changes a camera, lighting, or animation key in Blender, the running Godot scene is updated without reloading; The "Bake" button converts the same scene to standard glTF output, providing a permanent and deterministic delivery path.

The project does not claim to be the “first live Blender–Godot connection.” In this area, there are tools such as Meridian, Blender-Godot Pipeline, Simple Blender Pipeline, Blendot and GodotFlow Pro. Contribution of the thesis; It is the design, implementation and measurement of an architecture that **models shot timing as first-class data at the protocol level**, uses **revision/ACK-based delta synchronization** and offers **LOD-aware variable streaming**. Measurements will also show that the live path and the bake path converge to each other in cutting timing.

**Keywords:** Blender, Godot, real-time synchronization, cutscene, glTF, delta coding, LOD, game production line.



## 2. Problem and Motivation

Game teams working with Godot often edit cinematic scenes in Blender. However, with each change, this manual cycle repeats:

1. Export the scene in Blender (glTF/GLB).
2. Wait for Godot's import process.
3. Reopen or reload the scene.
4. Recheck the animation timing, camera transitions, and materials.
5. Manually reinstall the camera cuts on the Godot side.

This loop is time-consuming and error-prone, especially when it comes to camera cuts and NLA (Non-Linear Animation) strips. Available tools automate part of this cycle:

| Vehicle | What does | Vacancy for this project |
|---|---|---|
| Meridian | Live mesh/camera/light connection over TCP, one-click export | Interrupt/time semantics and delta/backpress protocol not published |
| Blender-Godot Pipeline | Hot-reload, collider/multimesh/material configuration | Animation timeline and cutting model not top notch |
| Simple Blender Pipeline | Save in Blender → Update in Godot | Scene reload and state preservation unmetered |
| blender | Editing Godot assets in Blender | Cutscene timing and LOD flow out of scope |
| GodotFlow Pro | One click export, animation splitting, collision | No live delta sync and measured LOD policy |

**Problem statement:** A cutscene edit in Blender cannot be reflected in Godot without reloading the scene, preserving the cut timing and within limited bandwidth. Current solutions do this partially; However, it has not been systematically measured which data is transferred with what delay, with how much bandwidth and with what timing error.

**Motivation:** To reduce iteration time between artist and developer in small and medium-sized game studios; keeping Blender as the sole source of fidelity, without requiring cutscenes to be rebuilt in Godot.



## 3. Purpose and Research Questions

### 3.1 Purpose
Designing an incremental and scalable live sync architecture between Blender and Godot that preserves cutscene-specific time semantics; to realize it; Comparing live and bake paths in the same measurement setup.

### 3.2 Main research question (ARQ)
> In the cinematic scene transfer from Blender to Godot; Can an architecture that combines interrupt-based timing semantics, revision-based delta synchronization, and LOD-aware variable streaming into a single hybrid protocol produce measurably consistent result with deterministic glTF “bake” output under interactive latency and limited bandwidth?

### 3.3 Sub-questions
- **ARQ1 - Time accuracy:** How many frames of error can NLA/action timing and camera cutoffs be reproduced in the live stream and bake output?
- **ARQ2 - Efficiency:** What does revision-based delta and coalescing gain in latency, bytes, and update speed over a full snapshot stream and a manual glTF round; How does it scale with scene complexity?
- **ARQ3 - Scalability:** At what visual error limit does the client plundered LOD-variant stream (update rate + 2 levels of mesh) reduce triangle count, frame time, and bandwidth compared to LOD turned off?

### 3.4 Hypothesis and pre-registered thresholds
> **H1:** A Kanca protocol running on loopback with 30 Hz aggregation; edit→gives **p95 ≤ 100 ms** on apparent latency, **≥ 3× byte reduction** over full snapshot in a 100-node scene, **≤ 1 frame clipping error** in a 30 s / 6-cut scene, and **≥ 25% bandwidth** reduction with **≥ 20% triangle** with LOD on.

These thresholds are not claims, but **pre-registered success criteria**. If experimental results fall below or above thresholds, the thesis reports the actual measured values ​​and their reasons; The hypothesis is tested in this form.



## 4. Scope

### 4.1 MVP (to be delivered)
- Live sync core: transform, camera, light, mesh (full change), animation clips, camera cuts.
- Material bridge with Principled BSDF plain values ​​(base color, metallic, roughness, emission); One material per node, no textures.
- Revision/ACK based delta, merge, reconnect (`SCENE_RESET`).
- LOD: screen-space pixel radius + hysteresis, client plunder single reduced level (LOD1, Decimate). Multilevel LOD is future work.
- Bake: headless glTF + `cutscene.json` side file + Godot import.
- Godot dock: Connect / Bake / LOD / status; Live preview in the running game window.

### 4.2 Stretch (if time permits)
- Mesh region deltas (vertex-region).
- Credit based backpress.
- JSON codec vs binary codec.
- Live preview within the editor scene.

### 4.3 Future work
- GPU cloth bridge (a layer on top of the alien-life MIT plugin that does not corrupt animation data).
- Textured and multi-slot materials (texture atlas, UV, node graphics other than Principled BSDF).
- Multiple take/dock management and component system.
- Multiple user/remote machine scenarios.

### 4.4 Out of scope
Shader baking/procedural material, Geometry Nodes, triangle→quad (Quadify), Grover/quantum optimization, Unity compatibility, a new cloth solver, a new game engine.

**Justification:** With a single developer and a capacity of 10-15 hours per week, each of the above items is a separate thesis topic. The scope is reduced to a defensible and measurable core.



## 5. Method and Architecture

### 5.1 Hybrid approach
Kanca offers two ways:

1. **Live path:** Blender opens a TCP server; `KancaRuntime` autoload client on Godot connects. Changed data is sent as delta according to revision numbers. Animation clips are transferred once, playback is done locally in Godot; Blender is just the time authority.
2. **Bake path:** The same scene is exported to glTF/GLB and side file `cutscene.json` with headless Blender. After Godot import, the cut list and animation clips are permanently placed in the scene.

This hybrid constitutes the measurable claim of the thesis: the live path provides rapid iteration, the bake path provides deterministic delivery; The convergence of the two in cutoff timing is shown.

### 5.2 Components
```
Blender (server)                         Godot (client)
┌─────────────────────────┐             ┌──────────────────────────┐
│ depsgraph / frame hooks │             │ KancaRuntime (autoload)  │
│ dirty cluster + timer    │  TCP/binary │ registry + applier       │
│ snapshot + delta encode │ ──────────► │ director (clip + cut)    │
│ anim / shots / LOD      │ ◄────────── │ lod_manager              │
│ bake (glTF + sidecar)   │   ACK/PING  │ dock (connect/bake/status) │
└─────────────────────────┘             └──────────────────────────┘
```

- **Blender side:** `depsgraph_update_post` only flags dirty cluster; `bpy.app.timers` assembles and serializes; `bpy` runs only on the main thread. Network operations are done in separate threads.
- **Godot side:** Stable `kanca_id` → node mapping; The node is not recreated on the update. Animation is played locally with `AnimationPlayer`; Camera cuts are applied from the previous shot list.
- **Protocol:** `u32 uzunluk | u16 opcode | u32 seq | payload` framework; handshake, delta, ACK, time sync, LOD request, reconnect.
- **LOD:** Screen-space pixel radius metric; thresholds and hysteresis; background actors are updated less frequently; The mesh variant is sent only when the client requests it.
- **Bake:** `export_scene.gltf` (`GLB`, NLA tracks, camera/light) + `cutscene.json`; The shot list is set up with Godot `EditorScenePostImport`.

### 5.3 Why this architecture?
- Flowing the animation as a skeleton pose in each frame converts the delay into animation quality. Clip + local playback allocates bandwidth and latency.
- Generating delta based on the "last ACKed" revision rather than the "last sent" one ensures accuracy free of charge under packet loss and backpressure.
- Making the LOD "send when the client requests" rather than "send all variants" produces a measurable bandwidth gain.
- Preserving the bake path makes the live protocol testable against a deterministic reference.



## 6. Evaluation Plan

### 6.1 Metrics
| Metric | Description |
|---|---|
| End-to-end delay | `t_visible - t_edit`; p50/p95, depending on message class |
| Bandwidth | bytes/s, bytes per update, bytes/vertex for mesh |
| Synchronous error | World-position error (cm) at matching time; truncation error (frame) |
| Update rate | applied updates/s, merged/dropped count |
| Godot frame duration | `Performance.TIME_PROCESS`, 1% low |
| LOD quality | Number of triangles, frame time, silhouette IoU (L0 vs Lx) |
| Bake time | button→ready scene |
| Iteration time | Manuel glTF tour vs Bake vs live |
| Determination | 30 min soak: bug, RSS growth, node leak |

### 6.2 Experiments
- **E1 - Complexity × mode:** 3 scenes (S: 10 nodes/5k triangles, M: 100/100k, L: 1000/1M) × {full snapshot, delta} × 30 Hz × 5 repetitions.
- **E2 - Live vs bake:** 30 s / 24 fps / 6 cuts / 3 NLA strips × {live, bake} × 10 repeats.
- **E3 - LOD:** M and L × {off, 2 levels} × camera near→far × 5 repeats.
- **E4 - Iteration cost:** {manual glTF tour, Bake, live} × 10 iterations.

**Statistics:** 5-10 reps, 2 s warm-up; median + IQR; paired bootstrap 95% confidence interval; Wilcoxon secondary. t-test is not used at n=5.

**Controls:** fixed FPS, vsync off, 1280×720, same machine, same Blender instance, fixed seed. Loopback and single GPU family are clearly mentioned in the viability threats section.



## 7. Work-Timesheet

| Week | Date | Delivery | Door |
|---|---|---|---|
| 0 | 23-27 Oct | Definition file; consultant meeting; TTO/partner research | **27 Oct 16:00 file** |
| 1 | 28 Oct-3 Nov | draft form 2209-A; repo framework | **3 Nov go/no-go: no industrial partner → 2209-A** |
| 2 | 4-10 Nov | Form + attachments + signatures; protocol codec + golden vectors | Codec tests green |
| 3 | 11-17 Nov | **Application Nov 11**; Blender dirty cluster/timer; Godot runtime | **M1: transform live** |
| 4 | 18-24 Nov | Camera/light + full mesh; revision/ACK | **M2: mesh live** |
| 5 | 25 Nov-1 Dec | Animation clips + shot list + time sync | **M3: 6 cut scenes** |
| 6 | 2-8 Dec | LOD + Bake + sidecar | **M4: LOD + Bake** |
| 7 | 9-15 Dec | Dock, demo scene, bug fixing; feature ice cream | **M5: MVP ok** |
| 8 | 16-22 Dec | Benchmark harness; E1+E2; thesis Chapter 3-4 | **M6: first issues** |
| 9 | 23-29 Dec | E3+E4; thesis Chapter 1-2 | **M7: results** |
| 10 | 30 Dec-5 Jan | Result tables/figures; thesis Chapter 5; buffer | Draft 80% |
| 11 | 6-12 Jan | Complete thesis draft; consultant revision; demo video | Full draft |
| 12 | 13-15 Jan | Corrections, format, submission, presentation proof | **Delivery** |

> Assumed capacity of 10-15 hours per week. The first three weeks are document-heavy; The software accelerates after November 11th. A 3-4 day buffer is reserved for exam weeks.



## 8. Expected Outputs

1. **Open source Kanca add-on:** Blender add-on (Python) + Godot add-on (GDScript).
2. **Protocol specification:** Versioned message format and test vectors.
3. **Benchmark package:** Stage makers, measuring harness, CSV/shape generation.
4. **Graduation thesis:** English, 55-70 pages, measurement results and discussion.
5. **Demo:** 3 minute video + working demo scene (Kenney/Quaternius CC0 assets; Mixamo in native video only).
6. **2209-A outputs:** Measurement package (harness, raw CSV, shapes), English technical
   Open source version with documentation and tags.



## 9. Risks and Cutting Order

| Risk | Probability | Impact | Precaution |
|---|---|---|---|
| Graduation/enrollment window restricts project duration in 2209-A | Medium | High | Backschedule work packages according to the posting window (see `archive/2209-a/preliminary-work-support-boundary.md` §3); K1 confirmation from advisor |
| Blender 5.2 API replacement | High | High | All `bpy` in one adapter; verify glTF parameters at runtime |
| Godot 4.7 API replacement | Medium | High | Adapter layer; full mesh replacement replacement |
| Solo load / illness | Medium | High | Week 7 feature ice cream; buffer weeks |
| Consultant scope edition | High | Medium | Out of scope table + "future work" list |
| Demo failure | Medium | High | Recorded video + replay trace |
| Timeout | High | High | The following cutting order |

**Cutting order (falling first):** (1) Cloth, (2) JSON codec/E5, (3) mesh region deltas, (4) LOD 2 level → update rate LOD only, (5) dock trim, (6) reconnect resume → `SCENE_RESET` only, (7) multi-take metadata.

**Never will interrupt:** revision/ACK accuracy, interrupt timing measurement, bake path, benchmark harness.



## 10. Bibliography

1. Khronos Group. *glTF 2.0 Specification*. https://www.khronos.org/gltf/
2. Blender Foundation. *Blender Python API - Dependency Graph, NLA, Application Handlers, Timers*. https://docs.blender.org/api/current/
3. Godot Engine. *Godot 4 Documentation – EditorPlugin, StreamPeerTCP, ArrayMesh, RenderingServer, Visibility Ranges*. https://docs.godotengine.org/
4. Meridian - Blender to Godot Pipeline. https://naxela.github.io/Meridian_Web/
5. michaeljared. *Blender-Godot Pipeline*. https://store.godotengine.org/asset/michael-jared/blender-godot-pipeline/
6. XelophCode. *Simple Blender Pipeline*. https://github.com/XelophCode/simple-blender-pipeline
7. *Blendot*. Godot Asset Library. https://godotengine.org/asset-library/asset/5504
8. *GodotFlow Pro*. Blender Extensions. https://extensions.blender.org/approval-queue/godotflow-pro/
9. Luebke, D. et al. *Level of Detail for 3D Graphics*. Morgan Kaufmann, 2003.
10. Müller, M. et al. "Position Based Dynamics." *Journal of Visual Communication and Image Representation*, 18(2), 2007.
11. Gregory, J. *Game Engine Architecture*, 3rd ed., CRC Press, 2018.
12. Wohlin, C. et al. *Experimentation in Software Engineering*. Springer, 2012.



## Appendix A - Questions to Ask the Advisor

1. Subject and scope approval; Whether this scope is sufficient/appropriate for the final thesis.
2. Effect of graduation date and registration window on project duration in 2209-A (how many months should the project be planned?).
3. Compliance of budget items (equipment/service procurement) within the scope of 2209-A.
4. Thesis template, language, page limit, deadline and evaluation criteria.
5. Weekly meeting/report schedule; demo and measurement expectation.
6. How to present "future work" items such as cloth/textured material in the thesis.

## Appendix B - Abbreviations

| Abbreviation | Description |
|---|---|
| ARQ | Research Question |
| NLA | Non-Linear Animation (Blender) |
| LOD | Level of Detail |
| glTF | GL Transmission Format |
| ACK | Acknowledgment (confirmation message) |
| PBD | Position Based Dynamics |
| DCC | Digital Content Creation |
