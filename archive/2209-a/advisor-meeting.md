# Consultant Meeting - Decision Brief

> **Date:** 5 November 2026 · **Target:** 11 November 2026, 17:30 application · **Interview:** ~20 min
> **Status summary:** Prototype running (7/7 smoke green), 2209-B no industrial partner → 2209-A.
> **Critical hurdle:** Graduation **February 2027** → 6 months of fiction does not fit (§2).
> **Decision (November 5, 2026): S2** - scope reduced to 3 months (IP1+IP2).



## Agenda 1 - 6 decisions that need to be closed

| # | Decision | Why now | Requested from the consultant |
|---|---|---|---|
| **D1** | Does Q2 (3-month coverage: IP1+IP2) fit into the registration window? | Decided: **S2**; all that remains is application confirmation | "Appropriate/unsuitable" + justification |
| **D2** | TYBS approval and quota | The application is not completed without approval; approval should be completed **by the evening of November 10** | Does TYBS have the authority, is it suitable for ≤5 quotas in the same period, when does it give the approval |
| **D3** | Thesis ↔ 2209-A limit | The objection "Already finished work is being financed" drops the project | Confirmation of distinction between prototype "preliminary work", measurement/packaging "project deliverable" |
| **D4** | Budget items | 9,000 TL out of 12,000 TL contradicted reality (RAM is already 32 GB) | Approval of revised budget + joint inquiry to TTO |
| **D5** | Scientific framework of the text | Scientific qualification 35% - highest weight | Critique of ARQ/hypothesis/pre-registered thresholds |
| **D6** | Documents and statements | Missing documents create deadline crisis | Whether Transcript, ARBİS, Generative AI Bibliography Commitment is required |



## 2. Most critical item - February 2027 graduation

**Arithmetic:**

| Step | Date | Note |
|---|---|---|
| Application | 11 Nov 2026 | Advisor approval + institution e-signature (16-23 Nov) |
| Support decision | typically **months** after application | To be confirmed from the call text |
| Project duration | maximum 12 months, **during registration** | 6 month plan → decision + 6 months |
| **Graduation** | **February 2027** | No student registration after this date |

**Conclusion:** If the decision is announced after February 2027, the project cannot **start**; Even if it is announced early
Doesn't fit into the 6 month registration window. In other words, the current 6-month fiction cannot be applied with this graduation date.

> **Election (November 5, 2026): Q2.** The table below has been retained as justification for the decision.

**Three options - one approved (S2):**

| Option | What to do | Risk | When does it make sense |
|---|---|---|---|
| **S1 - Skip this call** | There is no application; is completed quickly. If you transfer to graduate school, 2209-A eligibility ends and different programs are evaluated with an advisor | Loss of support; but it's better than the lame application | Graduation is certain to be February 2027 and if there is no extension |
| **S2 - Reduce scope (2-3 months)** | IP1 + IP2 only: measurement infrastructure + E1/E2 experiments; points are redistributed to 100 | If the decision is announced late, it will still not fit; narrow scope | If the advisor says the registration window could extend to at least April 2027 |
| **S3 - Move graduation to June-July 2027** | The course/thesis calendar is planned accordingly; 4-6 month fiction is possible | There are academic/administrative consequences; decision student | If there is already a course/extension possibility |

> **TYBS form will not be frozen until a decision is made between S1 and S3.** This is the only session of the meeting.
> is the actual output; Other items are written accordingly.



## 3. What the consultant should do in TYBS

> Complete list of things to do: [`advisor-tasks.md`](advisor-tasks.md) §B.

- [ ] Check if TYBS account/authorization is active (`tybsng.tubitak.gov.tr`).
- [ ] Number of 2209-A projects in the same period **≤ 5** - is the quota available?
- [ ] Read the application and **approve** - deadline **evening of November 10, 2026** (absolute limit of 17:30 November 11).
- [ ] Department correspondence / internal approval, if any - Is there any document required by TTO?
- [ ] After the meeting: Confirm the D1–D6 decisions to the student in writing (e-mail is sufficient).



## 4. Budget - figure to be discussed

Detail: [`budget.md`](budget.md). Summary: machine already has 31 GiB of RAM → memory item aborted;
cloud GPU cancel; **~3,000-3,500 TL** realistic pen remains.
**Requested from the consultant:** to approve the revised budget and ask TTO "is the service procurement appropriate?"
Asking the question together.



## 5. Things to bring to the interview

1. This brief (1 page).
2. `analysis.md` §6 - TYBS text drafts (summary, 1.1, 1.2, 2).
3. `preliminary-work-support-boundary.md` §1-§2 - “present / absent today” evidence tables.
4. `./tests/smoke.sh` output (`passed=7 skipped=0 failed=0`) - proof that the prototype works.
5. `budget.md` §2 - revised budget.



## 6. Within 24 hours after meeting

- [ ] D1 decision `checklist.md` is processed into §3 (K1 is closed).
- [ ] According to D2's answer, the approval schedule becomes clear.
- [ ] TYBS texts are revised in line with D3–D5.
- [ ] Budget + availability questions are sent to TTO.
