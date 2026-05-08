# Plan: Daily Heat-Rate Analysis from MOR Excel — first notebook

**Status**: Stage 1 + Stage 2 done. First numerical deliverable for `asset_profile.md` §8 generated.
**Created**: 2026-05-08
**Last updated**: 2026-05-08
**Grain**: daily (the MOR Excel data grain). A future hourly version will live in [`cems_hourly_analysis.md`](./cems_hourly_analysis.md).

## Headline numbers (Stage 2 output, 2026-05-08)

| Mode | Operating days | Volume-weighted heat rate (Btu/kWh) | Median daily heat rate | Share of active days |
|---|---:|---:|---:|---:|
| **3×CC (full)** | 189 | **8,901** | 8,989 | 64.9% |
| **2×CC** | 76 | **9,598** | 9,611 | 26.1% |
| **1×CC** | 26 | **10,424** | 10,290 | 8.9% |

Cross-check vs renewablesinfo public-data placeholder (eGRID 2023, 9,228 Btu/kWh): our 2023-only volume-weighted HR is **9,293 Btu/kWh** — within 1% of the public placeholder, validating the parser, mode classifier, and convention.

Cold-start gas cost (separately reported, NOT in operating heat rate): 88,785 MMBtu over 5 years across 35 cold starts; ~2,700 MMBtu per cold start ahead of 2×CC or 3×CC; ~$5,400 per start at $2/MMBtu.

Provenance: notebook at `notebooks/daily_heat_rate_analysis.ipynb`, Stage 2 cells.
**Type**: analytical investigation — notebook-driven, NOT script work

## Context

First analytical investigation in service of [`outputs/lockport/asset_profile.md`](../asset_profile_schema.md) §8 (Modeling Inputs). The goal is to produce a real, observed plant-monthly heat-rate series for Lockport 2021–2025, computed from the seller's Monthly Operating Report (MOR) Excel files. This replaces the public-data placeholder (`9,228 Btu/kWh`, eGRID 2023 implied) with values that are deal-specific, time-resolved, and provenance-traceable.

The MOR Excel workbooks are catalogued in [`tabular_data_inventory.md`](../tabular_data_inventory.md) as the highest-value source for this asset class. This plan operationalizes Recipe 1 from that inventory — but as a **notebook investigation**, not as a script.

## Methodology — notebook first, script far later

This plan describes a NOTEBOOK, not a script. The full methodology is documented at [`docs/notebook_methodology.md`](../notebook_methodology.md) (project-level reference, applies to every analytical plan). Per that methodology:

- Each analytical task gets its own notebook. Heat rate is one task.
- **The notebook's job is to ANSWER analytical questions before any code gets hardened** — units, outliers, data shape, edge cases, conventions.
- Scripts in [`scripts/tabular/`](../../scripts/tabular/) only happen AFTER the notebook proves out a stable shape.
- Skipping the notebook → constant script rewrites as new data realities surface. Don't.

This applies to every future analysis (EFORd, capacity, steam delivery, OpEx breakdown, etc.) — each gets its own notebook before any production code.

## One-time setup

```
diligence-extractor/
├── notebooks/                          ← NEW folder at repo root
│   ├── .gitignore                      (ignore checkpoints + cached data)
│   └── daily_heat_rate_analysis.ipynb  (this analysis lives here)
└── ...
```

### Steps to do once

- [ ] Create `notebooks/` folder
- [ ] Add `notebooks/.gitignore` covering `.ipynb_checkpoints/`, `*.cache.parquet`, `*.tmp.csv`
- [ ] Install `nbstripout` and configure as a git pre-commit hook so notebook outputs (which may contain proprietary numbers) don't leak into git history
- [ ] Verify analytical deps available: `pandas`, `openpyxl`, `xlrd`, `matplotlib`, `jupyter` (most already in `requirements.txt`; add jupyter + matplotlib if missing)
- [ ] Add a brief `notebooks/README.md` describing the conventions (notebook-first methodology, what gets stripped before commit, naming convention `<analysis-name>.ipynb`)

These setup steps land *before* any analytical work; each future notebook reuses them.

## Analytical questions the notebook must answer

These are the questions the notebook investigates BEFORE any code is hardened. Each gets its own cell or section.

| # | Question | Why it matters | Method |
|---|---|---|---|
| 1 | **Units** — what does each MOR column give us? | Mixing Btu/kWh with MMBtu/MWh produces silently wrong numbers | Read column-header row + units row; spot-check magnitude against eGRID-implied 9,228 Btu/kWh |
| 2 | **Header detection** — which row is the real header? Is it the same across all 5 years × 12 months? | We saw header at row 3-4 in our peek; varies | Loop through 60 sheets, locate the "Date" cell, infer header row per sheet |
| 3 | **Column-name consistency across years** — is `Gas to CTG #1` named identically in 2021 vs 2025? | Real-world Excel rename happens silently | Diff column-name set year-over-year; document any drift |
| 4 | **Sheet-to-month mapping** — 12 sheets per workbook, all named January..December? | One year may use abbreviations or numerics | List sheet names per year; verify all 12 present |
| 5 | **Per-CTG vs plant-grain** — is gas reported per CTG or only at plant total? | Per-CTG enables generator-level heat rate; plant-grain is coarser | Inspect column count + sums; check if per-CTG sums = plant total |
| 6 | **Outlier / zero-day handling** — 2024 had 11 months of zeros (mothballed) | Average heat rate including zero days is undefined; must be explicit | Flag days with `net_mwh==0`; compute heat rate only on non-zero days; report both raw and filtered series |
| 7 | **Steam-side cross-talk (CHP convention)** — gas burned drives both electricity AND steam to host. How do we apportion? | "Heat rate" alone is ambiguous for a CHP plant. IPP convention: charge all gas to electric. CHP convention: avoided-fuel credit for steam. | Compute both ways; flag for analyst decision; include in decision log |
| 8 | **Implied heat rate sanity** — does the result match plant-class expectations? | 1992 F-class CCGT should be 8,000–12,000 Btu/kWh. If we get 50,000, something's wrong | Compare per-month result against expected range; flag outliers |
| 9 | **Calendar effects** — leap years, partial months, missing days? | Daily-grain data may have gaps; affects monthly aggregates | Validate every day-of-month present per sheet; flag missing |
| 10 | **Steam-delivery column behavior** — DHTS columns are MMBtu net thermal | This is rare data not in EIA; we want to read it correctly | Plot DHTS over time; spot-check magnitudes against known facility heat-host scale |

## Deliverables — all inside the notebook

(Not separate files. Outputs live in cells; a future script consumes them.)

- **Clean DataFrame** with columns: `date`, `year`, `month`, `day`, `plant_net_mwh`, `plant_gas_mmbtu`, `plant_heat_rate_btu_per_kwh`, `dhts_mmbtu`, `ambient_f`, `is_zero_day` (flag), `is_outlier` (flag)
- **Visualization cells**:
  - Heat rate time-series 2021-2025 (with zero-days excluded marked)
  - Heat rate distribution (histogram + boxplot, by year)
  - Monthly aggregates (average heat rate per month, generation, fuel burn)
  - DHTS steam delivery time-series
  - Ambient-temp vs heat-rate correlation
- **Markdown summary at bottom** — the actual numbers: monthly heat rate 2021-2025 with caveats and convention notes
- **"What surprised us" / "Open items for seller"** — anything the notebook couldn't resolve and needs human input
- **Decision log** — explicit record of which conventions were chosen (e.g., "heat rate excludes zero-MWh days; gas allocation 100% to electric, no steam credit; outliers > 15,000 Btu/kWh excluded as data errors")

## Decision criteria — "notebook done, ready to consider scripting"

Only when ALL of these are true does it make sense to extract logic to `scripts/tabular/`:

- [ ] All 60 sheets parseable without manual intervention in the notebook
- [ ] Monthly heat-rate values fall within plausible CCGT range (8,000–12,000 Btu/kWh) for active (non-zero-MWh) months
- [ ] Outliers identified and explicitly handled with documented conventions
- [ ] Cross-year column-name variations identified and bridged
- [ ] Output schema (DataFrame columns) stable across 3 consecutive notebook re-runs
- [ ] Decision log filled in (no "TBD" conventions)

If we hit problems at any step, **stay in the notebook and iterate**. Going to a script before the notebook proves itself = constant rework.

## Anti-patterns this plan explicitly forbids

- ❌ Don't write to `.parquet` from this notebook yet (output stays in cells for review)
- ❌ Don't generalize to other Excel sources (capacity factor, steam-only, GADS) — those get their own notebooks
- ❌ Don't put any logic in `scripts/tabular/` — that module stays empty until at least 2 notebooks have stabilized
- ❌ Don't optimize for performance — this is exploration, not production
- ❌ Don't auto-fix outliers without flagging them in the decision log — silent fixes hide problems

## Open questions to surface in the notebook

These are questions that will need analyst judgment, NOT auto-decisions:

| Open question | Where surfaced | Resolution path |
|---|---|---|
| Heat rate convention: 100% gas to electric, or steam credit? | §7 above | Flag both options; analyst chooses; log decision |
| 2024 mothball treatment: exclude or report with N/A? | §6 above | Likely report both raw and filtered series |
| Per-CTG attribution: feasible? | §5 above | Depends on column availability; if no per-CTG gas split, plant-grain only |
| What's an acceptable outlier threshold? | §6, §8 above | Start with > 15,000 or < 6,000 Btu/kWh as flagged-for-review; refine |

## What this plan is NOT

- Not a script-writing plan. The script is far down the line.
- Not a complete asset_profile generator. This produces ONE row of §8 (Modeling Inputs).
- Not a generic Excel ingestor. This is heat-rate-specific.
- Not a multi-analysis plan. Other analyses (EFORd, capacity, steam delivery) get their own notebooks and their own plans.

## Connection to other plans

| Plan | Relationship |
|---|---|
| [`framework_north_star.md`](./framework_north_star.md) | This is one concrete step toward Phase α (finish Lockport). Validates the notebook-first methodology that the framework relies on. |
| [`improvements.md`](./improvements.md) | Independent — improvements is the PDF-pipeline roadmap; this is the tabular side. They progress in parallel. |
| Future analysis plans (EFORd, capacity, steam delivery, OpEx) | Each will follow this same structure (one notebook per analysis). This plan is the template. |

## Log

- **2026-05-08**: drafted as the first notebook plan after the user pushed back on premature scripting. Methodology principle ("notebook first, script later") persisted to memory. Notebook not yet started.
