# TÜBİTAK 2209-A - Program analysis and application draft for Kanca

> **Status:** employment certificate. **Based on S2 scope (3 months, IP1+IP2) on 5 November 2026
> revised.** The texts to be pasted into TYBS are drafts; advisor approval and official
> It will be finalized with the call text.
>
> **Sources:** 2209-A 2026 Call Announcement and *2209-A Application Content
> Information Note* (TÜBİTAK, October 2026). Links are in §10.



## 1. Summary judgment

Kanca is eligible for 2209-A: software research, single student, consultant
It can be carried out with support and does not require an industrial partner. But two calendar problems
There are and the form should not be frozen without clarifying both with the consultant:

1. **Graduation and registration requirement.** 2209-A, at the time of application and throughout the project
   It requires being enrolled in an associate/undergraduate program. Thesis due on January 15, 2027
   delivered, once support is finalized (typically months from application
   later) the student may have graduated. In this case, project management
   may fall.
2. **Retroactive funding ban (implicit).** Support before application
   cannot finance completed work. If the thesis core will be finished in January 2027,
   2209-A project is not "same as the thesis", **post-thesis scaling and
   It should be structured as an evaluation**.

The first question was answered as **K1: graduation February 2027** - hence the scope
downsized. Two options are presented in this document (§5). **Selected: Option B, S2
by scope** - the current prototype is presented as “preliminary work”; support, measurement
It is required to establish the infrastructure and conduct E1/E2 experiments.
Consolidation (IP4) and packaging (IP5) will be completed in this period due to the graduation date.
is out of its scope and is clearly written as such in the text.

**Evidence and plan:** "existing today / will be done during the support period" distinction and recording
calendar by window [`preliminary-work-support-boundary.md`](preliminary-work-support-boundary.md)
in the file; Daily schedule until November 11 [`checklist.md`](checklist.md)
in the file.



## 2. Verified conditions of the 2026 call

| Topic | 2026 rule |
|---|---|
| Application window | 7 October – **11 November 2026, 17.30** |
| Advisor approval | Application by November 11 |
| Institution official e-signature | **16 – 23 November 2026** |
| Support upper limit | **12,000 TL** |
| Duration | Maximum **12 months**; must be completed within 1 year at the latest after the support decision |
| Team | 1 executive + up to 4 partners + 1 academic advisor |
| Advisor burden | In the same period, maximum **5** 2209-A projects |
| Industry partner | **Not required** (main difference from 2209-B) |
| Application location | **TYBS** (`tybsng.tubitak.gov.tr`) only, online |
| Form | It occurs automatically in the system; no separate files are uploaded |
| Transcript | To be confirmed from the call text; ARBİS and student certificate should be kept ready |
| Same period 2209-B | **Cannot be applied together**; can take part in a single project |
| Evaluation | Scientific quality 35% · Method 25% · Project management 20% · Widespread impact 20% |

**Eligible expenses:** machinery/equipment, consumables, travel, service procurement.
**Out of scope:** congress/conference participation, publication/patent, accommodation,
casual/food and drink. The IBAN must belong to the student executive.

**Supplementary document specific to 2026:** Conditional acceptance stage *Generative Artificial Intelligence
Bibliography Commitment* is required (notified in university announcements).
If artificial intelligence was used in text production, it must be declared; bibliography
It should not be made up.



## 3. Difference between 2209-A and 2209-B

| | 2209-A | 2209-B |
|---|---|---|
| Industry partner | None | Mandatory (eligible company + industry consultant) |
| Industry approval letter | None | Mandatory, signed-stamped |
| Support | 12,000 TL | 16,000 TL (2026) |
| Focus | Research question and scientific method | Industry focused output and application |
| Evaluation | Same four criteria | Same four metrics + industry size |
| Application | TYBS | TYBS + adds |

Practical consequence for Kanca: 2209-A, scientific content if no industrial partner can be found
It does not produce any loss in terms of instead of just the "industry focused output" section
The "widespread influence" part is strengthened.



## 4. Mandatory nature of the application content

The order and lower limits in the Information Note should be preserved as they are:

| Section | Rule |
|---|---|
| Summary | **25–450 words**; It covers (1) scientific quality, (2) method, (3) project management, (4) widespread impact; is written last |
| 1.1 The importance and scientific quality of the subject | **At least 350 characters**; reference to literature, research question/hypothesis |
| 1.2 Aims and objectives | **At least 350 characters**; measurable, realistic |
| Method 2 | **At least 350 characters**; design, variables, statistics, preliminary study |
| 3.1 Work schedule | At least 1 work step; duration ≤ 12 months; total of success criteria **100** |
| 3.2 Risk management | Risk + plan B table |
| 3.3 Research opportunities | Infrastructure/equipment in the institution |
| 4. Widespread effect | Measurable, realistic outcomes |
| 5. Other | Only attachments that will contribute to the evaluation |
| 6. Appendices | Scale, survey etc. |
| References | TÜBİTAK bibliographic rules; DOI required |

**Prohibited work steps:** literature review, preparation of final report,
sharing and material purchasing cannot be shown as separate work steps. These are related
should be embedded in work packages.



## 5. Two project setups

### Option A - "Simultaneous with thesis"

Purpose: to finance the thesis itself. Advantage: text ready, scope clear.
Disadvantage: by the time the support decision is made the work will be largely finished; also
There is a risk of becoming an executive after graduation. **Not recommended.**

### Option B - “Post-thesis scaling” - **selected (S2: 3-month measurement package)**

Purpose: To develop the prototype developed within the scope of the thesis at scale during the supported period.
evaluate** - establish the measurement infrastructure and conduct two key experiments (E1, E2).
The thesis is presented as a preliminary study; support finances work that does not yet exist.

**Evidence against retroactive funding objection:** `preliminary-work-support-boundary.md` §2 -
`bench/` directory, measurement harness, three scale scenes, no CSV and no measurement result
**not** in the warehouse today.

**Calendar rule (registration requirement).** 2209-A, student registration for the duration of the project.
stipulates that it continues; The 12 months allowed by the call cannot be longer than the registration window.
Therefore, work packages are planned **backwards** according to graduation date:
`project_duration ≤ min(12 months, graduation_date - support_start - 1 month buffer)`.

**K1 confirmation (November 5, 2026):** Graduation **February 2027**. Six months of fiction to this date
**Scenario S2** was chosen because it did not fit: scope reduced to IP1 + IP2, duration **3 months**,
success criteria redistributed to 100. IP3–IP5 can be added back if graduation slips
(scenario table: `preliminary-work-support-boundary.md` §3).

**Scope limit (clearly written in text):** LOD quality measurement (E3), iteration cost
(E4), 30-minute soak and error injection, tagged packaging and demo video this support
is **outside** of its period; It is reported as thesis and future work. for three months
It is an honest scope adaptation - incomplete work is not hidden, its limit is written.

**Project title (suggestion):**

> Kanca: Measuring the Blender–Godot Live Cutscene Sync Protocol -
> An Experimental Evaluation on Delta Flow and Cutoff Timing



## 6. TYBS text drafts

### 6.1 Summary (25–450 words)

> This project is a live and live rendering of cinematic cutscenes edited in Blender to the Godot game engine.
> aims to measure the Kanca protocol, which provides incremental transfer. In preliminary study
> a working prototype has been developed: per node revision and ACK based delta
> synchronization, transport of shot timing as protocol data and
> deterministic glTF bake. Protocol is bilingual (Python/GDScript) with 24 golden vectors
> verified at the byte level and working end-to-end with a seven-suite smoke package
> shown. However, the available evidence is limited to a single demo scene; protocol is different
> scene complexities in terms of latency, bandwidth and cutoff timing
> not systematically measured.
> Within the scope of the project, (i) a single-command measurement infrastructure and three synthetic scenes
> (10/100/1000 nodes) to be developed; (ii) Delta flow with full snapshot in experiment E1
> in terms of latency (p50/p95), bytes/update and merged update
> to be compared; (iii) In the E2 experiment, the cutoff timing of the live pathway and the bake pathway
> convergence will be measured in squares and centimeters. Experiments were repeated 5–10 times,
> will be conducted with pre-registered thresholds and matched bootstrap confidence intervals.
> Outputs; open source measurement suite (harness, scene generators, raw CSV and analysis
> scripts), technical report and thesis section. The project was divided into two three-month work packages, each
> Measurable success criteria and risk plan of the package are defined. LOD quality measurement and
> endurance tests are outside the scope of this period.

*(Approximately 205 words.)*

### 6.2 1.1 Importance and scientific quality of the subject (≥350 characters)

> In game production, cinematic scenes are edited in Blender and Godot.
> is consumed. With each change, glTF export, import wait, scene
> cycle of reloading and manually resetting camera cuts
> is repeated. Tools like Meridian, Blender-Godot Pipeline and GodotFlow Pro
> automates part of this cycle; but interrupt timing
> per node, which models first-class data at the protocol level
> guaranteeing delta correctness with revision/ACK and client detecting LOD
> An architecture that manages it in this way has not been published. Live connection in literature
> Tools introduced in a product-oriented, latency and bandwidth systematic way
> not measured. The research question of this project is: interrupt-based scheduling
> semantics, revision-based delta synchronization and LOD-aware streaming
> an architecture that combines interactive latency and
> measurable with deterministic bake throughput under limited bandwidth
> Can it produce consistent results? Hypothesis with 30 Hz coupling
> edit→where the apparent latency will remain below 100 ms on p95, with 100 nodes
> at least 3 times byte reduction will be achieved in the scene compared to the full snapshot, and
> In a scene with six cuts lasting 30 seconds, the cutting error will be at most 1 frame.
It is in the > direction. These thresholds are recorded prior to results.
> criteria.

### 6.3 1.2 Purpose and objectives (≥350 characters)

> The aim of the project is to establish the measurement infrastructure of the Kanca prototype and to perform delta flow cutting
> to conduct two basic experiments regarding timing. Targets: (H1) 10, 100 and 1000
> Delay delta stream (p50/p95) with full snapshot in three node scenes
> compare in terms of bytes/update and merged update; 100 knots
> keeping p95 latency below 100ms in the scene and at least 3x that of a full snapshot
> providing byte reduction. (H2) Adjust the cutting timing in live and bake paths by frame, pose
> measuring the error in centimeters; live path truncation error relative to bake reference
> keeping it to 1 frame at most (10/10 runs). (H3) Measurement package-harness, three scene generators,
> raw CSV and analysis scripts - reproducibly available under the MIT license and with a single command
> publish. Each goal is tied to a measurable measure of success and a work package.
> LOD quality measurement, durability tests and packaging are covered in this quarter
> and is reported as future work in the thesis.

### 6.4 Method 2 (≥350 characters)

> The research will be carried out with the design science method: artifact
> (measurement infrastructure) design, controlled measurement and iterative improvement. independent
> variables scene complexity (10/100/1000 nodes), streaming mode (full snapshot/delta)
> and output path (live/bake); dependent variables are end-to-end delay (p50/p95),
> bytes/update, merged/dropped update, truncation error (frame) and pose error
> (cm). Measurements on a single machine (i9-13900H, 31 GiB RAM, RTX 5060), constant FPS and vsync off
>, it will be taken with 5-10 repetitions after a 2-second warm-up; median and interquartile range
> will be reported, 95% confidence interval will be calculated with paired bootstrap. reruns
> and temperature log will be kept to control variance, regulatory events will be recorded and
> (replay) the reproducibility of the same run will be tested.
> Preliminary working prototype and bilingual codec testing with 24 golden vectors
> is offered; The prototype is the input of the project, not the output. With method work packages
> exactly matched: IP1 the measurement infrastructure and scene generators, IP2 E1 and E2
> Includes experiments.

## 7. Work schedule (3 months, total of 100 success criteria)

| IP | Activity | Duration | Success criteria | Score |
|---|---|---|---|---|
| IP1 | Measurement infrastructure: harness (`run.py --exp e1/e2 --reps N`), CSV schema, three synthetic scene generators (10/100/1000 nodes), replay recording | 1 month | CSV + digest generation with a single command; three scenes are ready; replay gives the same result | 40 |
| IP2 | E1 (complexity × flow mode) and E2 (live × bake cutoff timing) experiments; statistical analysis | 2 months | 5 repetitions × 3 scenes; p95 ≤ 100 ms; ≥ 3× byte reduction (100 nodes); truncation error ≤ 1 frame (10/10) | 60 |
| | **Total** | **3 months** | | **100** |

**Out of scope (clearly stated in text):** E3 (LOD quality), E4 (iteration cost),
30 min soak and error injection, tagged packaging, demo video, stakeholder interviews.
These are reported in the thesis and future work; It is not included in the success criteria of this period.

Note: Literature review, report writing and material purchasing are done as separate work steps.
not shown; are included in the relevant packages (Note rule).

## 8. Risk management

| Risk | Impact | Plan B |
|---|---|---|
| Support decision delay / registration window narrowing | Failure to complete E2 | The scope is reduced to IP1: harness + three scenes are delivered again; E2 is reported limited to the data available in the thesis supplement |
| High variance in measurements (thermal, background load) | Reliability of results | 10 replicates, median/IQR, temperature log, constant power profile, thermal stability equipment (budget item) |
| Blender/Godot API replacement | Measurement interruption | Fix versions (Blender 5.2.3, Godot 4.7.2); all `bpy` access in one adapter; daily smoke run |
| 1000 node scene exceeds 8 GB VRAM | Point L of E1 | Reduce scene size to 500; report scaling curve |
| Graduation/registration problem | Fall of executive power | With S2, the period was reduced to 3 months; If the decision is delayed, switch to IP1-only editing |
| Corruption/loss of measurement data | Failure to reproduce results | Replay recording + two copies to external SSD (budget item) |

## 9. Widespread impact and budget

**Outputs**

- MIT licensed open source **measurement suite**: harness, three scene generators, raw CSVs,
  analysis scripts - reproducible with a single command.
- Blender plugin, Godot plugin and protocol specification (24 golden vectors) -
  The existing open source kernel is versioned with measurement.
- English technical report and thesis section (measurement results).
- Goal: paper at a national conference.
- Reported as future work: LOD quality measurement, durability/soak tests,
  stakeholder interviews, demo video.

**Budget**

The revised budget and its justifications are in a separate document: [`budget.md`](budget.md).
Summary: **3,000 TL** (25% of the 12,000 TL upper limit) - 2 TB portable SSD (trace/CSV
archive and backup), thermal stability equipment, consumables. The machine has 31 GiB of RAM
Since there is a memory upgrade, the native RTX 5060 is enough because the cloud GPU pens
has been cancelled.

## 10. Resources

- TÜBİTAK, *2209-A 2026 Call Announcement*:
  <https://tubitak.gov.tr/sites/default/files/2026-10/2209-A_2026_Yili_Cagri_Duyurusu.pdf>
- TÜBİTAK, *2209-A Application Content Information Note*:
  <https://tubitak.gov.tr/sites/default/files/2026-10/2209-A_Basvuru_Icerigi_Bilgi_Notu.pdf>
- 2209-A program page:
  <https://tubitak.gov.tr/tr/burslar/lisans-onlisans/destek-programlari/2209-universite-ogrencileri-arastirma-projeleri-destekleme-programi>
- TYBS: <https://tybsng.tubitak.gov.tr/> · ARBIS: <https://arbis.tubitak.gov.tr/>
- Priority areas:
  <https://tubitak.gov.tr/sites/default/files/2025-07/Oncelikli_Alanlar_2025-2.pdf>
- glTF 2.0 specification: <https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html>
- Godot 4 documentation: <https://docs.godotengine.org/en/stable/>
- Blender Python API: <https://docs.blender.org/api/current/>

While adding the bibliography to TYBS, TÜBİTAK's bibliographic order rules are followed.
to be obeyed; DOI will be added to every resource that has a DOI.



## 11. Pre-application checklist

- [ ] Graduation date and registration requirements were clarified with the advisor.
- [ ] 2209-A / 2209-B preference has been finalized; There are no two applications in the same period.
- [ ] ARBIS record is up to date; The consultant has TYBS authority.
- [ ] Abstract 25–450 words; It covers four subheadings.
- [ ] Chapters 1.1, 1.2 and 2 are over 350 characters.
- [ ] At least 1 work step in the work schedule; duration ≤ 12 months and fit within the registration window
      (plan: **3 months, S2**); points 100.
- [ ] There is a plan B for each risk in the risk table.
- [ ] Bibliography DOIs ok; There is a reference in the text.
- [ ] Generative Artificial Intelligence Bibliography Commitment is ready if required.
- [ ] Budget items were verified by TTO.
- [ ] Previewed; No image/table overflow.
- [ ] Deadlines for consultant approval and institution e-signature are marked on the calendar.
