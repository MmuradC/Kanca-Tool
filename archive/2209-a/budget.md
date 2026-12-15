#2209-A Budget-Revised Draft

> **Status:** November 5, 2026. The previous draft was at 12,000 TL (cap); three pens
> contradicted the actual hardware of the measuring machine. This version is compatible with reality.
> **Binding:** list of eligible expenses in the call text and preliminary check of TTO/BAP.

## 1. Actual state of the measuring machine (sn1p, 5 November 2026)

| Component | Actual value | Previous budget claim | Conclusion |
|---|---|---|---|
| RAM | **31 GiB** total (`free -h`: 31Gi) | "Memory upgrade (32 GB) - 3,500 TL" | ❌ **Cancel**: machine already has 32 GB |
| Disc | 953 GB, **316 GB available** | "External SSD (measurement archive) - 2,500 TL" | ⚠️ Can be kept for backup, reason must change |
| GPU | RTX 5060 Laptop, **8 GB VRAM** | "Cloud GPU / CI - 3,000 TL" | ❌ **Cancel**: native GPU sufficient; Service availability is questionable |
| CPU | i9-13900H, 20 threads | - | Sufficient |
| OS | Arch Linux, kernel 7.2 | - | Fixed |

**Why this is important:** The "hardware shopping" view in a measurement/evaluation project,
It directly harms scientific quality (35%) and method (25%) scores. Also TTO front
control, the memory item is actually rejected (present in the machine).

## 2. Revised budget - proposed

| Pen | Genre | Amount (TL) | Justification |
|---|---|---|---|
| 2TB portable SSD | Consumables/backup | 2,000 | Raw trace + CSV archive and **backup**; prevents loss of measurement data in case of single device failure (30 min soak × 5 repetitions × 3 scenes) |
| Thermal stability equipment (cooling pad + external power) | Consumable | 700 | Reduces measurement variance; direct measure of the item "thermal variance" in the risk table |
| Consumables (labels, cable, media) | Consumable | 300 | Measurement layout and archive labeling |
| **Total** | | **3,000** | **25%** of the upper limit of 12,000 TL |

> **Note:** It is not mandatory to fill in 12,000 TL. Low and justified budget, inflated
> evaluated better than the budget; The support amount is not the upper limit anyway, it is the requested
> amount.

## 3. Items to be canceled / questioned

| Pen | Decision | Why |
|---|---|---|
| Memory upgrade (32 GB) | ❌ Cancel | 31 GiB available on the machine; reason is invalid |
| Cloud GPU/CI minutes | ❌ Cancel | Native RTX 5060 is sufficient for measurement; 2209-A "service purchase" eligibility unconfirmed |
| Additional hardware for 1000 node stage | ⏸️ No requests | VRAM 8GB limit in risk table: stage reduced to 500, scaling curve reported |
| External SSD (2,500 TL) | ✏️ Reduced to 2,000 TL | The reason was written as **"backup"**, not "archive" |

## 4. Questions to be asked to TTO/BAP

- Equipment/consumable distinction: Which item does portable SSD fall into?
- Is quotation/market research mandatory; How many bids are required?
- IBAN will belong to the executive student - is it accepted?
- Is the service procurement item suitable for this project? (If it is not suitable, the budget remains at 3,000 TL.)
- Is a statement of consistency required between the total budget items and the work packages?

## 5. Mapping - which item supports which work package

| Business package | Relevant budget item |
|---|---|
| IP1 Measurement infrastructure | Consumables (media/label) |
| IP2 E1/E2 experiments | Portable SSD (trace/CSV archive) |
| Thermal/variance control (E1-E2 measurements) | Thermal stability equipment |
| IP3 (LOD), IP4 (soak), IP5 (packaging) | **Out of scope (S2)** - no budget request |

> This mapping makes visible the principle of "each budget item is linked to a work package"; evaluator
> The table answers the most frequently asked question "What is this money going to?"
