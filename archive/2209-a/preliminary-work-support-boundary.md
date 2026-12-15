# Preliminary Study / Support Period Separation

> **Purpose:** To close two objections with evidence in the 2209-A evaluation:
> (1) “the work is already done, what will the support finance?” and
> (2) "work completed before the application is financed (retroactive financing)".
>
> **Status:** November 5, 2026. The "present/absent" tables below are not estimates, they are in the repository.
> based on file state; Each line has a proof command.



## 1. Completed BEFORE applying (preliminary study)

Since this job is completed before the application, it is **not within the scope of support** and is not included in the TYBS text.
It is presented as a "preliminary study / feasibility".

| Component | Evidence |
|---|---|
| Wire protocol + 24 golden vector, bilingual codec | `protocol/schema.json`, `protocol/golden/vectors.json`; `./tests/smoke.sh` → `python-codec 54 checks`, `gdscript-codec 24 vectors` |
| Revision/ACK based delta kernel | `blender_addon/kanca/dirty.py` (880 lines), `protocol.py` (932 lines) |
| Godot client runtime, applier, director, LOD manager | `godot_addon/addons/kanca/runtime/` (`kanca_runtime.gd` 674 lines, `protocol.gd` 961 lines) |
| Bake: GLB + `cutscene.json` + post-import | `blender_addon/kanca/bake.py`, `godot_addon/.../import/bake_post_import.gd` |
| Demo scene (18 nodes, 3 cameras, 4 cuts, 3 clips) | `demo/blender/build_demo_scene.py`; smoke: `nodes=18 cameras=3 shots=4 clips=3` |
| Kanca Studio control panel | `app/kanca_studio.py` (413 lines); smoke: `studio-app ... stopped=True` |
| Thesis Chapter 1–4 outline | `archive/thesis/chapter-*.tex`, `kanca-thesis-draft.docx/pdf` (56 pages) |

**Verified status of preliminary study (November 5, 2026):**

```
$ ./tests/smoke.sh
pass  python-codec         54 checks
pass  gdscript-codec       24 vectors
pass  gdscript-applier     camera=(-0.671492, -0.313364, -0.671492) ...
pass  blender-pipeline     nodes=18 ... hero_tris=2208 lod_tris=772 lod_ratio=0.350 glb=81732
pass  blender-server       shots=4 nodes=18 ... hero_transforms=1
pass  live-roundtrip       nodes=5 shots=2 lod1=1
pass  studio-app           port=33933 status='Sunucu: dinliyor' stopped=True
passed=7 skipped=0 failed=0
```

Environment: Blender 5.2.3 LTS · Godot 4.7.2 · Python 3.14.9.



## 2. NOT YET EXISTING at the time of application (work of the support period)

The output of the support period is files that **never exist** in the repository today. This is "job done"
It is a direct answer to your objection.

| Missing | How verified | Business package |
|---|---|---|
| Measurement infrastructure (harness, CSV schema, single-command running) | `bench/` directory **does not exist** (`ls bench` → No such file) | IP1 |
| Three complexity scenes (10 / 100 / 1000 nodes) | There is only an 18-node demo; no scale scenes | IP1 |
| No measurement results (p95 delay, bytes/update, interrupt error) | `bench/results/` and no CSV | IP2 |
| Live ↔ bake cutoff convergence measurement (E2) | No comparison script/data | IP2 |
| LOD quality measurement (triangle, frame time, silhouette IoU) | There is no IoU account at all; unchecked in acceptance criteria | IP3 |
| Iteration cost measurement: manual glTF round/bake/live (E4) | No script | IP3 |
| 30 min soak + error injection (broken package, break, version mismatch) | `docs/acceptance.md` unsigned in §3 `[ ]` | IP4 |
| User manual | `docs/manual.md` **none** | IP5 |
| Versioned (with tags) open source package, demo video | No tags; repository 12-byte README on GitHub | IP5 |
| Studio/developer feedback report | No interviews | IP5 |

> Note: Repository git status also supports this - 80-odd files in the working tree are not yet
> not committed (single commit: `Initial commit`, single tracked file: `README.md`).
> So there is no "released open source package" yet; IP5 is real business.



## 3. Calendar: backscheduling by recording window

**Problem:** 2209-A requires being enrolled in an associate/undergraduate program for the duration of the project.
runs. The call gives a maximum of 12 months, but the actual upper limit is the **enrollment window**.
Since the support decision is announced months after the application, "6 months after the thesis is completed"
Its fiction collapses if the student graduates.

**Rule:**

```
project_duration ≤ min( 12 months , graduation_date − support_start − 1 month buffer )
```

Work packages are scheduled **backwards** against this upper limit; If it does not fit, the scope is reduced
(priority: IP1 → IP2 → IP4 → IP3 → IP5).

> **K1 confirmation (November 5, 2026):** Graduation reported as **February 2027**; accordingly
> **Scenario A** is valid and the current 6-month setup cannot be applied with this date. B/C/D
> scenarios only come into play if graduation slips. Decision `advisor-meeting.md` in §2
> S1 (skip this call) / S2 (reduce scope to 2-3 months) / S3 (shift graduation) is one of the options.
>
> **Selection (November 5, 2026): S2** - scope **IP1 + IP2**, duration **3 months**, success criteria to 100
> redistributed. IP3 (LOD), IP4 (soak), IP5 (packaging) are outside this period; in the text
> is explicitly written as out of scope. Detail: `analysis.md` §7.

| Scenario | Graduation | Possible start of support | Applicable period | Fiction |
|---|---|---|---|---|
| **A** | February 2027 | March-April 2027 | ~0–1 month → **does not fit** | Do not apply in this call; Either postpone the thesis submission or wait for the 2027 call according to your graduate plan. K1 decision with consultant. |
| **B** | June-July 2027 | March 2027 | ~3-4 months | IP1+IP2+IP4 (IP3 abbreviated, IP5 minimal) - 100 points redistributed |
| **C** | June-July 2027 | April-May 2027 | ~2-3 months | IP1+IP2 only; scope narrowed to "measurement package" |
| **D** | 2028 or postgraduate | - | 6 months | `analysis.md` The five packages in §7 apply exactly (target fiction) |

> **The form is not frozen before the K1 response arrives.** Scenario D is the target fiction; A–C only
> comes into play if the recording window is narrow. This table is taken from the "support decision" in the call text.
> should be completed within 1 year at the latest".



## 4. Ready paragraphs to be pasted into the TYBS text

### 4.1 - "Preliminary study" paragraph (end of section 2 · Method)

> As preliminary work, a working prototype between Blender and Godot has been developed:
> A bilingual (Python/GDScript) byte-level verified string with 24 golden vectors
> protocol, per-node revision and ACK-based delta synchronization, interrupt
> transport of timing as protocol data, client capture LOD and deterministic
> glTF bake. The prototype runs end-to-end on a single demo stage with 18 nodes and
> verified with seven-suite smoke package. This prototype is the **input** of the project;
> is not the output of the project. Measurement infrastructure, scale scenes, experimental results,
> hardening and open source packaging are not yet available and this project
> creates the scope.

### 4.2 - Corrected H2 target (threshold in section 1.2)

> (H2) Cutting timing in squares and exposure error in centimeters on live and bake paths
> measure in terms of; error in interrupt timing of live path relative to bake reference
> Keeping it at **1 frame at most**.

*(The previous draft said "reduce to less than 5%"; this was in `docs/acceptance.md`
It contradicted the "≤ 1 square" criterion. Percentage cannot be confused with square - the only criterion is square.)*



## 5. Threshold compliance table (single source: `docs/acceptance.md`)

| Criterion | Thesis (`project-definition.md`) | 2209-A text | Acceptance criteria |
|---|---|---|---|
| End-to-end delay | p95 ≤ 100 ms | p95 ≤ 100 ms | ✅ same |
| Delta gain | ≥ 3× byte reduction (100 nodes) | ≥ 3× | ✅ same |
| Truncation error | ≤ 1 frame (10/10 runs) | ≤ 1 frame (corrected) | ✅ same |
| LOD triangle reduction | ≥ 20% | ≥ 20% | ✅ same |
| LOD bandwidth | ≥ 25% | ≥ 25% | ✅ same |
| Soak | 30 min, RSS < 50 MB | same | ✅ same |
| Reconnect | correct case, no duplicate nodes | Recovery within 2 s | ✅ same |

This table is rechecked with every text change; number in a text
If it changes, `docs/acceptance.md` and the thesis are updated at the same time.
