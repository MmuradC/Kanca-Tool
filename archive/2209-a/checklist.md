#2209-A Application Checklist and 6-Day Plan

> **Status:** November 5, 2026. This document replaces `docs/2209-b-checklist.md`.
> The binding documents are the TÜBİTAK call text and university TTO/BAP instructions; every item
> It is confirmed from the official source before application.

## 1. Decision record

- 2209-B's industrial partner go/no-go date (**November 3, 2026**) passed without a signed partner.
- Therefore 2209-B was abandoned; Kanca is being applied with **2209-A**.
  Rationale: 2209-A does not require an industrial partner, evaluation criteria are the same
  (scientific quality 35% method 25% project management 20% widespread impact 20%)
  There is no loss of scientific content.
- **2209-B applications will not be made in the same period** (call rule: cannot be applied together,
  can be included in a single project).
- Documents written for 2209-B are archive: `docs/2209-b-checklist.md`,
  `docs/industry-partner-brief.md`.

## 2. Countdown - deadline 11 November 2026, 17:30 (6 days)

| Date | Day | Business | Output |
|---|---|---|---|
| 5 Nov | Thu | Consultant meeting - decision brief `advisor-meeting.md` (D1–D6) | D1 decision: S1 / S2 / S3 |
| 6 Nov | Fri | Budget + eligibility questions to TTO/BAP (§6); ARBIS registration check | Written response/preflight |
| 7-8 Nov | weekend | Final version of TYBS texts: summary, 1.1, 1.2, 2, work packages, risk table | `analysis.md` §6-§8 current |
| 9 Nov | Mon | The consultant reads the text; corrections; bibliography DOI check | Advisor comment closed |
| 10 Nov | Tue | Login to TYBS, preview (image/table overflow), **consultant approval completed** | Approved draft in the system |
| 11 Nov | Wed | Last check (§7) + dispatch - destination **15:00**, last limit 17:30 | Application printout (PDF) |

> Consultant approval is not left until the last day: If the approval flow is blocked in TYBS, 11 November 17:30
> is an irreversible loss. **Approval should be completed by the evening of November 10th.**

## 3. Decisions that need to be closed (blocking)

> Complete list of things to be done with consultant: [`advisor-tasks.md`](advisor-tasks.md).

| # | Decision | Who answers | Why blocking |
|---|---|---|---|
| K1 | **Graduation–project calendar** | Consultant | ✅ **Answered (Nov 5): graduation February 2027** → 6 month fiction did not fit. **S2 selected: 3 months, IP1+IP2.** Remaining: D1 confirmation of consultant - `advisor-tasks.md` §A/D1 |
| K2 | **Academic advisor approval** (Is there TYBS authorization, ≤5 project quota in the same period) | Consultant | Application cannot be completed without approval |
| K3 | **Adequacy of budget items** (equipment / service procurement) | TTO/BAP | Improper pen form will lead to rejection; amount is shifted to consumables/equipment |

## 4. TYBS format rules (Information Note)

| Rule | Border | Status in this application |
|---|---|---|
| Summary | 25–450 words, covering four subheadings | Draft ~215 words ✅ |
| 1.1 Importance of the topic | ≥ 350 characters, literature citation + ARQ/hypothesis | There is a draft ✅ |
| 1.2 Aims and objectives | ≥ 350 characters, measurable | There is a draft ✅ (H2 threshold corrected) |
| Method 2 | ≥ 350 characters, design/variables/statistics/**preliminary work** | Draft available ✅ + preliminary working paragraph added |
| 3.1 Work schedule | ≥ 1 work step; duration **≤ 12 months**; total of success criteria **100** | **3 months / 100** ✅ (S2: IP1+IP2) |
| 3.2 Risk management | Plan B for every risk | There is a table ✅ |
| 3.3 Research opportunities | Institutional infrastructure/equipment | To be written ⬜ |
| 4. Widespread effect | Measurable, realistic | There is a draft ✅ |
| References | TÜBİTAK bibliographic rule, DOI is mandatory | DOI must be added ⬜ |
| Prohibited work steps | Literature review, final report, result sharing, material purchase **cannot be separate work steps** | Compliant ✅ |

## 5. Consistency rules applicable to this repo

1. **Single threshold source** is `docs/acceptance.md`. Thesis, 2209-A text and presentation have the same numbers
   uses: p95 ≤ 100 ms delta ≥ 3× byte reduction truncation error ≤ 1 frame
   LOD ≥ 20% triangles and ≥ 25% bytes · RSS boost < 50 MB · Recovery within 2 s.
2. **Preliminary / support period distinction** Defined by evidence in `preliminary-work-support-boundary.md`;
   This distinction is written in the TYBS text.
3. Work packages `analysis.md` match exactly the five packages in §7 (IP1–IP5).

## 6. Questions to be asked to TTO/BAP (2209-A)

- What are the 2026 2209-A support upper limit and eligible expense items? (Hardware: memory/SSD;
  service acquisition: is cloud GPU/CI really viable?)
- Is quotation/market research mandatory for budget items, how many bids?
- In which month the support decision is typically announced; project start-end dates
  How is the decision determined based on date?
- **What happens if there is graduation within the project period?** (Official answer of K1)
- How to check consultant TYBS authority and same period quota (≤5 projects)?
- Should industrial partner documents prepared for 2209-B be attached to this application or not?
  Should it be kept completely separate?
- Is the Productive Artificial Intelligence Bibliography Commitment required in this period?

## 7. Final check before shipping

- [ ] K1–K3 decisions were closed in writing (consultant + TTO).
- [ ] Abstract 25–450 words; It covers four subheadings.
- [ ] 1.1 / 1.2 / 2 chapters ≥ 350 characters.
- [ ] Work packages total **100** points; duration ≤ 12 months and fits within the registration window.
- [ ] Every risk has a plan B; The "graduation/enrollment" risk was written with the current plan B.
- [ ] Bibliography DOIs ok; There is a reference within the text; No fake imprint.
- [ ] Budget items passed TTO pre-check.
- [ ] Previewed; No table/image overflow.
- [ ] **Consultant approval was completed in the system** (evening of November 10).
- [ ] The application output was downloaded as PDF and backed up.
