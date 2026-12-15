# TYBS Refill Package - 2209-A

> The form was written in order. Each section is **copy-paste** text; with square brackets
> fields are only information you have (`[IBAN]`, `[Department]`, `[Advisor]`).
> Source: `analysis.md` (S2 scope), `budget.md`, `preliminary-work-support-boundary.md`.



## 1. Budget items (4 amount fields)

| Area | Amount (TL) | What |
|---|---|---|
| **Machine Equipment Expenses** | **2,000** | 2TB portable SSD - raw trace/CSV archive and backup (prevents measurement data loss in case of single device failure) |
| **Service Procurement Expenses** | **0** | Not requested (no cloud GPU/CI required; native RTX 5060 is sufficient) |
| **Consumable Expense** | **1,000** | Thermal stability equipment (heat pad, external power) 700 + media/cable/label 300 |
| **Transportation Expenses** | **0** | No travel planned |
| **TOTAL** | **3,000** | 25% of the upper limit of 12,000 TL |

**Note 1:** It is not mandatory to fill in 12,000 TL; A low and justified budget is an advantage in evaluation.
**Note 2:** If TTO says "portable SSD is considered consumable" → Machinery Equipment **0**, Consumable **3,000**. The total does not change.
**Note 3:** If the machinery/equipment item requires a quote, get 2 quotes; The bid amount is written into this cell.



## 2. Project Title (up to 495 characters)

```
Kanca: Measurement of the Blender–Godot Live Cutscene Synchronization Protocol - An Experimental Evaluation on Delta Flow and Cut Timing
```

*(~155 characters. Difference from the thesis title: LOD/scaling claim removed because it is not within the scope of S2.)*



## 3. Project Summary (25–450 words; should include 4 subheadings)

```
This project aims to measure the Kanca protocol, which enables the live and incremental transfer of cinematic cutscenes scripted in Blender to the Godot game engine. A working prototype has been developed in the preliminary study: per-node revision and ACK-based delta synchronization, carrying the shot timing as protocol data, and deterministic glTF bake. The protocol has been verified at the byte level in two languages (Python/GDScript) with 24 golden vectors; it has been demonstrated to work end-to-end with a seven-suite smoke package. However, the current evidence is limited to a single demo scene; the protocol has not been systematically measured for latency, bandwidth, and shot timing across different scene complexities. Similar tools in the literature are also product-focused.
introduced, these quantities have not been published. Within the scope of the project, (i) a measurement infrastructure that works with a single command and three synthetic scenes (10/100/1000 nodes) will be developed; (ii) in the E1 experiment, it will be compared in terms of delta stream latency (p50/p95), bytes/update, and merged update with a full instantaneous snapshot; (iii) in the E2 experiment, the convergence in the cutover timing of the live path and bake path will be measured in frames and centimeters. The experiments will be conducted with 5–10 repetitions, pre-registered thresholds, and matched bootstrap confidence intervals. The project is divided into two three-month work packages; each package has measurable success criteria and a risk plan defined. Outputs; MIT-licensed measurement package (harness, scene generators, raw CSV and analysis scripts), English
It is a section of a technical report and thesis. The common impact is based on a repeatable, open-source tool that shortens the artist–developer iteration in small and medium-sized game studios.
```



## 4. Keywords (3–5 words, with commas)

```
Blender, Godot, real-time synchronization, delta coding, cutscene timing
```



## 5. Scientific and Technological Fields of Activity

"Add Scientific and Technological Field" → from the opened tree:

| Row | Election |
|---|---|
| 1 (mandatory) | **Engineering and Technology → Computer Science and Engineering → Software Engineering** |
| 2 (optional) | **Engineering and Technology → Computer Science and Engineering → Information Systems** |

> Names in the tree may vary depending on the call period; "Software" / "Computer Science"
Select the nearest node containing >. Art/a hybrid field (visualization, game technologies)
> If available, it can be added as a second field next to software engineering.



## 6. Priority Areas - Yes / No

**Check: ☐ No**

Rationale: Kanca is a software architecture and measurement effort; TÜBİTAK's priority area
in the list (artificial intelligence, big data, cyber security, robotics, energy, health, etc.)
It does not go directly into the headlines. **Nonetheless** before applying you should list "digital game
Check for a title like "technologies/software" -
`https://tubitak.gov.tr/sites/default/files/2025-07/Oncelikli_Alanlar_2025-2.pdf`.
Marking "Yes", if available, may provide a score advantage; in that case a sentence is added to 1.1.



## 7. 1.1 Importance of the Topic and Scientific Quality of the Research Proposal (≥ 350 characters)

```
In game production, cinematic cutscenes are edited in digital content creation tools like Blender and consumed in game engines like Godot (Blender Foundation, n.d.; Godot Engine, n.d.; Gregory, 2018). When the camera angle, lighting, or animation key changes in a scene, the following loop is repeated: export as glTF (Khronos Group, n.d.), wait for import in Godot, reload the scene, and manually reconfigure the camera cuts. Tools such as Meridian, Blender-Godot Pipeline, Simple Blender Pipeline, Blendot, and GodotFlow Pro (Blendot, n.d.; Blender-Godot Pipeline, n.d.; GodotFlow Pro, n.d.; Meridian, n.d.; XelophCode, n.d.) automate part of this loop; however, the shot timing at the protocol level is the first
There is no architecture in the literature that models classes as data, guarantees delta accuracy with per-node revision and ACK, and systematically measures and publishes these quantities. Existing tools are focused on product promotion; end-to-end delay, bandwidth, and cut timing error have not been published. The Kanca prototype developed in the preliminary study fills this gap at the architectural level: a wire protocol verified in two languages with 24 golden vectors, a design that carries revision/ACK-based delta and cut list as protocol data. However, the quantitative evidence of the prototype is limited to a single demo scene; the benefits of the architecture under different scene complexities have not been measured. The research question of this project is: cut-based timing
Can an architecture that combines semantics and revision-based delta synchronization in a single hybrid protocol produce measurably consistent results with deterministic bake output under interactive latency and limited bandwidth? Hypothesis: With 30 Hz merging, editing → visible latency remains under 100 ms at the p95; in a 100-node scene, at least a 3-fold reduction in bytes is achieved compared to full real-time snapshot streaming; in live and bake paths, the cut error is at most 1 frame. These thresholds were recorded before the results, and the experimental design complies with the pre-registration principle in the literature (Wohlin et al., 2012).
```

> Citation format **author-year** (TÜBİTAK rule): `(Author, Year)` in the text, in the bibliography
> **alphabetical** list. The numbered `[1]` system does not comply with the TÜBİTAK format.



## 8. 1.2 Purpose and Objectives (≥ 350 characters)

```
The aim of the project is to establish the measurement infrastructure for the Kanca prototype and to demonstrate the measurable benefits of the architecture by conducting two key experiments related to delta streaming and cut timing. Objectives: (H1) To compare full snapshot streaming with revision/ACK-based delta streaming in terms of latency (p50/p95), bytes per update, and merged update count across three synthetic scenes with 10, 100, and 1000 nodes; to keep p95 latency under 100 ms in the 100-node scene and achieve at least a 3x reduction in bytes compared to the full snapshot. (H2) To measure the convergence of live path and bake path in cut timing; to report cut error in frames and positional error in centimeters, and to keep the cut error of the live path within 1 frame relative to the bake reference (10
throughout the run). (H3) Publish the measurement package - harness, three-stage generator, raw CSV, and analysis scripts - in a reproducible manner under the MIT license with a single command. Each goal is linked to a measurable success criterion and a work package (see 3.1). LOD quality measurement, durability/soak tests, and packaging are outside the scope of this three-month period; they are reported as future work in the thesis.
```



## 9. Method 2 (≥ 350 characters)

```
The research will be conducted using the design science method: artifact design (measurement infrastructure), controlled measurement, and iterative improvement (Wohlin et al., 2012). The research design is an experimental comparison: two flow modes and two output paths are compared under the same scene, the same hardware, and fixed conditions. Independent variables: scene complexity (10/100/1000 nodes), flow mode (full snapshot / delta), and output path (live / bake). Dependent variables: end-to-end delay (p50/p95), bytes per update, number of merged and dropped updates, cut error (frame), pose error (cm), and frame time. Measurements are conducted on a single machine (i9-13900H, 31 GiB RAM, RTX 5060 8 GB), with fixed FPS and vsync off, after a 2-second warm-up, for 5–10
 will be repeated. Statistical method: the median and interquartile range (IQR) will be reported for each run; a 95% confidence interval will be calculated using matched-pairs bootstrap between run pairs, and secondarily, the Wilcoxon signed-rank test will be used. The t-test will not be used because n=5–10. A temperature log will be kept to control measurement variance, and adjustment events will be recorded (replay) to test the reproducibility of the same run. As a preliminary study, a working prototype and a two-language codec test with 24 golden vectors are presented; the prototype is the input of the project, not the output. The method is directly matched with work packages: WP1 (month 1) covers the measurement infrastructure and scene generators, WP2 (months 2–3) covers experiments E1 and E2 and the analysis
 (see 3.1).
```

> Note: If the form asks for "submission of any preliminary work", the last two sentences are complete.
> meets this; deletion.



## 10. 3.1 Work Schedule - 2 lines with “+ Add”

**Line 1 - Project Duration: 1 (month)**

| Area | Text |
|---|---|
| Activities | Development of measurement infrastructure: `bench/harness/run.py` (one-command run, `--exp e1/e2 --reps N`, CSV output, fixed seed and FPS, vsync off, 2 s warm-up), CSV scheme, three synthetic scene generators (10/100/1000 nodes; ~5k/100k/1M triangles), recording and replay of editing events. The literature search is conducted within this package. |
| By Whom(s) | Executor (Muhammad Murad Chamaa); academic advisor review |
| Success Criteria and Contribution | CSV + digest generation with a single command; three scenes are ready; The same replay gives the same result. Contribution: ensures that all measurements are repeatable and auditable. **(40/100)** |

**Line 2 - Project Duration: 2 (months)**

| Area | Text |
|---|---|
| Activities | Conducting experiments E1 (complexity × flow mode) and E2 (live × bake cutoff timing); 5–10 repetitions; analysis with median/IQR and paired bootstrap 95% confidence interval; generation of raw CSVs, summary tables, and figures; technical report draft. |
| By Whom(s) | Executive; academic advisor evaluation |
| Success Criteria and Contribution | 5 repetitions × 3 scenes completed; p95 ≤ 100 ms; ≥ 3× byte reduction in 100-node scene; truncation error ≤ 1 frame (10/10 runs). Contribution: numerical answer to the research question and hypothesis. **(60/100)** |

> Total points **100**. "Literature scanning", "report writing", "material purchasing" are separate tasks.
> step as **unopened** (Annotation rule) - embedded in relevant packages.



## 11. 3.2 Risk Management - 5 lines with “+ Add”

| Top Risks | Measures to be Taken (Plan B) |
|---|---|
| Delay in support decision and narrowing of the registration window | The scope is reduced to IP1: the harness and three scenes are delivered again; E2 is reported limited to the data available in the thesis. Scope reduction is clearly written in the scope section of the report. |
| High variance in measurements (thermal, background load) | Increase to 10 repetitions; median and IQR are reported; temperature log and constant power profile are applied; thermal stability equipment is included in the budget. |
| Blender or Godot version/API change | Versions are fixed (Blender 5.2.3 LTS, Godot 4.7.2); all `bpy` access is concentrated in a single adapter module; A smoke run is held before each measurement day. |
| 1000 node scene exceeding 8 GB VRAM limit | The stage size is reduced to 500 nodes; the result is reported as a scaling curve (the breakpoint is already a finding). |
| Corruption or loss of measurement data | Replay recording is kept; raw CSVs are written in duplicate to external SSD (budget item); The manifest (version, date, hash) of each run is stored. |



## 12. 3.3 Research Possibilities - Rows with “+ Add”

| Infrastructure/Equipment Type - Model in the Organization | Purpose of Use in the Project |
|---|---|
| Personal workstation: Intel i9-13900H, 31 GiB RAM, NVIDIA RTX 5060 8 GB, Arch Linux | Running Blender 5.2.3 and Godot 4.7.2; carrying out all measurement conditions |
| Open source software: Blender 5.2.3 LTS, Godot 4.7.2, Python 3.14 | Development of the prototype and measurement infrastructure, execution of experiments |
| Departmental computer laboratory (`[laboratory name]`) | Verification of measurements in a second environment, possibility of backup running |
| Kanca open source repository (preliminary work output: Blender plugin, Godot plugin, protocol scheme, 24 golden vectors) | Input of the project; system to be measured |

> Fill `[laboratory name]` field with real name; If you don't have lab access **delete that line**.
> Writing off non-existent equipment is one of the fastest returns in evaluation.



## 13. 4. Widespread Impact of the Research Proposal - 3 areas

**Scientific/Academic Outputs**

```
A paper presenting the method and measurement results is aimed to be presented at a peer-reviewed/national conference. The graduation thesis will be completed along with the measurement section. The open-source measurement package (harness, three scene generator, raw CSV, analysis scripts) will be published under the MIT license, enabling the same experiments to be replicated by other researchers; thus, a published quantitative reference point will be established in the literature on Blender–game engine transfer.
```

**Economic/Commercial/Social Outcomes**

```
An MIT-licensed, engine-independent open source prototype will emerge in small and medium-sized game studios that shortens the artist–developer iteration loop. Seeing cutscene changes without reloading the scene reduces the manual glTF→import→rebuild loop. The measurement package provides a published answer to the industry question 'which data goes with how much delay'; this also offers usable evidence for tool selection and production line decisions.
```

**Outputs for Creating New Project(s)**

```
The measurement infrastructure serves as a foundation for expanding the same architecture with LOD quality measurement (silhouette IoU, frame time), 30-minute endurance/soak tests, and multi-user scenarios; these expansions could be topics for a graduate thesis or a new 2209/TÜBİTAK application. The protocol schema and golden vectors provide a reusable starting point for teams developing clients for other engines (e.g., Unity).
```



## 14. 5. Other Issues You Want to Specify

```
This study does not require ethics committee approval because it does not involve human participants, personal data, or live subjects. Generative artificial intelligence was used in editing the project text and English terminology; all source citations and DOIs were additionally verified, and no citations were generated. The code and measurement data will be open under the MIT license.
```

> ⚠️ Correct the generative AI sentence **according to reality**: since I wrote these texts
> It would be appropriate not to remove the statement (A Bibliography Commitment is requested in the call).



## 15. 6. Attachments

It can be left blank. If you want to add something **that will only contribute to the evaluation**:
One-page summary of the protocol schema (`protocol/schema.json` field list). Thesis, presentation,
adding a screenshot - if it doesn't contribute as per the rule, it won't be added.



## 16. References - alphabetical, TÜBİTAK format

```
Blender Foundation. "Blender Python API - Dependency Graph, Application Handlers, Timers." Blender Documentation, https://docs.blender.org/api/current/ Last accessed: November 5, 2026.

Blender-Godot Pipeline. "Blender-Godot Pipeline." Godot Asset Store, https://store.godotengine.org/asset/michael-jared/blender-godot-pipeline/ Last accessed: November 5, 2026.

Blendot. "Blendot." Godot Asset Library, https://godotengine.org/asset-library/asset/5504 Last accessed: November 5, 2026.

Godot Engine. "Godot 4 Documentation - EditorPlugin, StreamPeerTCP, ArrayMesh, Visibility Ranges." Godot Documentation, https://docs.godotengine.org/en/stable/ Last accessed: November 5, 2026.

GodotFlow Pro. "GodotFlow Pro." Blender Extensions, https://extensions.blender.org/approval-queue/godotflow-pro/ Last accessed: November 5, 2026.

Gregory, J. 2018. Game Engine Architecture (3rd Edition). Boca Raton: CRC Press.
Khronos Group. "glTF 2.0 Specification." The Khronos Group, https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html Last accessed: November 5, 2026.

Meridian. "Meridian - Blender to Godot Pipeline," https://naxela.github.io/Meridian_Web/ Last accessed: November 5, 2026.

Wohlin, C., Runeson, P., Höst, M., Ohlsson, M. C., Regnell, B., Wesslén, A. 2012. Experimentation in Software Engineering. Berlin: Springer. DOI: 10.1007/978-3-642-29044-2

XelophCode. "Simple Blender Pipeline." GitHub, https://github.com/XelophCode/simple-blender-pipeline Last accessed: November 5, 2026.
```

> **Validation status (November 5, 2026):** Wohlin et al. DOI **verified** via Crossref.
> ISBN for Gregory **unintentional** (unconfirmed); from the title page of the book
> you can complete it. Rule: writing an unverified DOI/ISBN is riskier than writing none at all.
> Don't forget to update the **last access date** on internet resources.



## 17. Ethics Committee Approval Certificate

**Leave blank.** No human participants, personal data, live subjects; The form also says "not required".



## 18. Bank Account Information of the Project Manager

Enter the IBAN of the account registered in your name. Form warnings:
- Payment cannot be made to bank accounts that do not have a physical branch → Enter IBAN.
- If the account owner is different from the applicant, payment is not made → **must have your own account**.



## 19. 10 checks before shipping

- [ ] Title ≤ 495 characters, Abstract 25–450 words, including four subheadings.
- [ ] 1.1 / 1.2 / 2 ≥ 350 characters (all comfortably above).
- [ ] Each reference to (Author, year) in the text has its equivalent in the bibliography; The opposite is also true.
- [ ] References alphabetically; The last access date is written on internet resources.
- [ ] DOI/ISBNs in sources have been verified; No fake imprint.
- [ ] There are two lines in 3.1; total of points 100; duration 3 months.
- [ ] In 3.2, each of the 5 risks has a plan B.
- [ ] 3.3 only says equipment that you **actually have access to**.
- [ ] Total budget is 3,000 TL; TTO approved the item classification.
- [ ] Priority Areas question marked after list check.
- [ ] Advisor approval was completed in the system (evening of November 10), IBAN was entered.
