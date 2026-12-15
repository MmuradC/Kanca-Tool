> **ARCHIVE - November 5, 2026.** This information note is for 2209-B (industrial partnership) application
> was written. Since the project is carried out with 2209-A, it is not up to date. The document is still
> Template for stakeholder interview to be used in the *widespread impact* section of 2209-A
> can be used as.

# Kanca - Industry Partner Fact Sheet (1 page)

## One sentence
An open source production line tool that transfers cinematic scenes edited in Blender to Godot **live, incrementally and with cutting timing preserved**, while also producing standard glTF "bake" output.

## The studio's problem today
Whenever the camera angle, lighting, or animation key changes in a cutscene, the team repeats this cycle:
Export in Blender → import in Godot → reload scene → manually control camera cuts and timing.
This loop takes hours, especially in scenes with lots of camera cuts and NLA strips; creating a constant "rebuild" cost between artist and developer.

## What does Kanca do?
- **Live preview:** Change made in Blender appears in running Godot scene without reloading.
- **Cut-based scheduling:** Camera cuts, NLA strips and shot list are carried at the protocol level; It is not reinstalled on Godot's side.
- **LOD-aware streaming:** Background actors are updated less frequently; Mesh variants are sent only when necessary.
- **Bake:** The same scene is delivered as deterministic glTF + `cutscene.json` with one click.
- **Open source:** MIT licensed plugin + benchmark suite; The studio can adapt it to its own line.

## What does the studio earn?
- Measurable reduction in artist–developer iteration time.
- Preventing cutscenes from being reinstalled in Godot.
- Measurable control over LOD and bandwidth.
- Possibility to give input to the early design of the project and determine its own demo scene.

## Expected from the studio for 2209-B
TUBITAK 2209-B supports industry-focused undergraduate graduation projects. For reference:
1. **Industrial advisor** (a person other than the academic advisor).
2. **Signed and stamped industrial approval letter** (in TÜBİTAK format).
3. Linking the project to a need of the studio (cutscene/animation production line is sufficient).
4. Eligibility: R&D/design center within the scope of Law No. 5746, technopark company within the scope of 4691, OIZ company within the scope of 4562 **or** a private sector organization that has completed at least one TUBITAK-supported project.

> Note: Eligibility must be confirmed with the university TTO/BAP and TÜBİTAK call text prior to application. A small independent studio may not fall within the scope of 2209-B unless it is a technopark company or has not completed a TUBITAK project before.

## Calendar
| Date | Step |
|---|---|
| October 27, 2026 | School project definition file; consultant meeting |
| November 3, 2026 | Industry partner go/no-go |
| 11 November 2026, 17:30 | 2209-B application (form + approval letters) |
| 16-23 November 2026 | Institution authorized signature window |
| December 2026 | Prototype + measurements |
| January 2027 | Graduation thesis submission |
| 12 months | 2209-B project duration |

## Contact
Muhammed Murad Chamaa · [Phone] · [Email] · [GitHub]



## Attachment - Short email draft to send

**Subject:** 2209-B industry collaboration for Blender→Godot cutscene production line

Dear [Authorized],

I am Muhammad Murad Chamaa, a senior student at [University] [Department]. In my graduation project, I am developing an open source tool called "Kanca", which allows cinematic scenes edited in Blender to be transferred to Godot live and with the cutting timing preserved.

I want to apply to TÜBİTAK 2209-B program; This program requires an industry partner and industry consultant. I would like to discuss whether there is a suitable collaboration for this project that could shorten the iteration time in your studio's cutscene/animation production line.

In the attached one-page information note, you can find the scope of the project, its contribution to the studio and the requirements for 2209-B. Do you have a convenient time for a short 15-minute meeting?

Best regards,
Muhammad Murad Chamaa
[Phone] · [Email]
