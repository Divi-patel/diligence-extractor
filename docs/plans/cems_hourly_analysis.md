# Plan: Hourly CEMS Analysis — second analytical notebook (queued)

**Status**: queued (not yet started; depends on later prioritization)
**Created**: 2026-05-08
**Last updated**: 2026-05-08
**Type**: analytical investigation — notebook-driven, NOT script work

## Context

The data room contains **5+ years of hourly Continuous Emissions Monitoring System (CEMS) data** for Lockport, in PDF form. This is the data the renewablesinfo public-data profile §11 listed as "EPA CEMS Air Markets API (not ingested)" — but the seller has provided it directly in the data room.

CEMS unlocks several modeling capabilities the daily MOR cannot:

- **Part-load heat-rate curve** — CCGT heat rate varies +5–15% between 50% and 100% load. Daily averages collapse this; hourly resolves it. (Renewablesinfo §13.2 explicitly flagged this as the highest-leverage missing piece for dispatch-grade modeling.)
- **Real ramp rate** — MW/min, derivable from hourly deltas
- **Hot-start time** — actual observed (vs the EIA design placeholder of 12 h)
- **Cycling profile** — count of starts/stops per year, MWh per start, drives O&M wear modeling
- **Hourly LMP-based dispatch validation** — joinable to NYISO LMP data (when external) to verify the plant ran when economic
- **Hourly emissions** — NOx, CO per HRSG, useful for permit-window analysis (Title V)

## Caveat — check user's existing CEMS / EPA pipelines first

The user runs other CEMS-related and EPA-Air-Programs-related ingestion pipelines outside this repo, which **may already have this asset's hourly data in a structured form** (parquet, DB table, or similar). Before starting Stage 1 (PDF extraction):

- [ ] Check whether any of the user's existing pipelines already ingest Lockport CEMS hourly data
- [ ] If yes, ask whether they're sourced from this proprietary PDF (acceptable — same provenance) or from the public EPA AMPD API (NOT acceptable for this profile per the "no public-data merge" boundary)
- [ ] If structured CEMS exists with proprietary provenance, consume it directly. The PDF extraction in Stage 1 becomes redundant.
- [ ] If structured CEMS exists but is sourced from public AMPD, document its existence but use the PDF as the proprietary source.

This caveat applies to every analytical plan in this repo: don't re-extract data the user has already pipelined upstream — but verify the provenance matches the proprietary boundary before consuming.

## Source files in the data room

Located at `data/lockport/3.0 Lockport/3.6 Other/3.6.9 CEMS/`:

| File | Format | Pages | Grain | What's in it | Blocker |
|---|---|---|---|---|---|
| `3.6.9.1 HOURLY EMISSION_PLANT EMISSION_2020_2025.pdf` | **Native text**, 21 MB | 922 | hourly | NOx + CO per HRSG (#1, #2, #3, plant), 2020-01-01 to 2025-12-26, ~52,560 hours, with OFF/CAL status | None — extractable with our existing PDF pipeline |
| `3.6.9.2 ... copy 1.pdf` | likely duplicate of above | 27 MB | — | — | Skip |
| `3.6.9.3 2024 Q2 Lockport CEMS Report.pdf` | **Scanned**, watermark-only on page 1 | 36 | likely hourly | likely heat input + gross load + emissions (full CEMS) | OCR (Phase 1 of `improvements.md`) |
| `3.6.9.4 Lockport 2025 2nd QTR Report.pdf` | **Scanned** | 38 | likely hourly | same as above | OCR |
| `3.6.9.5 Lockport 4qtr 2024 part A.pdf` | **Scanned** | 47 | likely hourly | same as above | OCR |
| `3.6.9.6 Lockport 4qtr 2024 part B.pdf` | **Scanned** | 108 | likely hourly | same as above | OCR |

**Important asymmetry:** the 922-page native-text PDF (3.6.9.1) has emissions only — **no heat input or gross load**. Heat input and gross load are likely in the scanned quarterly reports (3.6.9.3-6) but those are blocked on OCR. Confirming this requires either OCR or an external comparison.

## Methodology — same as heat-rate

Notebook first. See [`../notebook_methodology.md`](../notebook_methodology.md). Each analytical task gets its own notebook. Notebook lives at `notebooks/cems_hourly_analysis.ipynb`.

## Two-stage approach

### Stage 1 — Extract `3.6.9.1` (native-text)

Get the hourly emissions data into a pandas DataFrame. **In the notebook**, not a script. Likely uses `pdfplumber` to walk all 922 pages, locate the date+hour rows, and parse the 8 numeric columns (NOx HRSG#1/#2/#3/PLANT + CO HRSG#1/#2/#3/PLANT). Status values (OFF, CAL) become `None` in the parquet with a separate status column.

### Stage 2 — Notebook investigation

Same flow as heat-rate: schema audit → exploration → computation. Specific to hourly:

- Hour-of-day patterns (peak vs off-peak operation)
- Day-of-week patterns
- Cycling counts (define a "start" as transition from OFF → numeric)
- Cross-validate against the daily MOR (hourly emissions × 24 should roughly match daily emissions if available; daily on/off pattern should match the MOR's "Plant Run Time Hours")
- Per-HRSG analysis (which CT runs most, which least, balanced rotation?)
- Emissions-rate calculation (lb NOx / MWh — IF we get gross load)

### Stage 3 — Tackle the scanned quarterlies (BLOCKED on Phase 1 OCR)

Once OCR is integrated (improvements.md Phase 1), feed `3.6.9.3-6` through it. If the quarterly reports contain heat input + gross load tables, extract them. Then heat-rate-vs-load curves become possible.

If the OCR'd quarterlies don't have those columns either, the data room's hourly heat-rate gap stays open and external sources (EPA AMPD API) become the only path — but that violates the "don't merge with public data" boundary, so we'd flag rather than pull.

## Analytical questions for the notebook (first cut)

Apply the §A-§F generic dimensions from [`../notebook_methodology.md`](../notebook_methodology.md), plus CEMS-specific:

| # | Question | Why it matters | Method |
|---|---|---|---|
| 1 | **Page-to-page consistency** — does every page of the 922-page PDF have the same column layout? | If the layout drifts, the extractor must adapt | Spot-check pages 1, 200, 500, 900; verify column structure |
| 2 | **Status handling** — OFF, CAL, blank, numeric — what's the full taxonomy? | Status code semantics affect aggregation (CAL hours often excluded from emissions totals) | Inspect status values; cross-reference EPA CEMS reporting standards |
| 3 | **Per-HRSG vs PLANT consistency** — does HRSG#1 + HRSG#2 + HRSG#3 = PLANT? | If yes, simplifies aggregation; if no, PLANT may include sources we haven't accounted for | Compute the diff per row; flag systematic discrepancies |
| 4 | **Timezone & DST** — is the timestamp local time, GMT, or some EPA standard? | Joins to NYISO LMP (which IS local time with DST) require knowing the convention | Check 24-hour cycles around DST transitions; spot-check against MOR daily aggregation |
| 5 | **Calendar coverage** — every hour of every day present? Or gaps? | Missing hours skew aggregates; need to know explicit | Generate complete hourly timestamp index; left-join CEMS; count missing |
| 6 | **Cycling — start/stop event detection** | Required for hot-start/cold-start modeling | Define a start as "OFF → numeric"; count per year per HRSG |
| 7 | **Cross-validation against daily MOR** | The MOR's "Plant Run Time Hours" should match hours where any HRSG is non-OFF | Agg hourly to daily; diff against MOR run-time |
| 8 | **NOx + CO emissions rates** | Useful for §5 (Environmental) of asset_profile.md | Sum lb / period; compare against permit limits |

## Notebook deliverables (in the cells, not separate files)

- **Hourly emissions DataFrame**: `(timestamp, hrsg1_nox_lb, hrsg2_nox_lb, hrsg3_nox_lb, plant_nox_lb, hrsg1_co_lb, …, status_per_hrsg)` — 50K+ rows
- **Visualizations**:
  - Hourly emissions time-series 5 years
  - Hour-of-day average (peak vs off-peak operating profile)
  - Cycling timeline (which HRSG was on at each hour)
  - Daily aggregates for MOR cross-validation
- **Cross-validation table**: hourly-aggregated daily emissions vs. MOR daily — discrepancies flagged
- **Annual emissions summary**: per-HRSG and plant total
- **Decision log**: status handling, missing-hour treatment, cycling-event definition

## Decision criteria — "ready to consider scripting"

- [ ] All 922 pages parse without manual intervention
- [ ] Status taxonomy fully understood and documented
- [ ] Per-HRSG sums reconcile with PLANT column (or discrepancies explained)
- [ ] Timezone confirmed
- [ ] No unexplained missing hours
- [ ] Hourly aggregated matches daily MOR run-time pattern
- [ ] Decision log complete

## Anti-patterns this plan forbids

- ❌ Don't write to scripts/ until the notebook stabilizes
- ❌ Don't mix this notebook with heat-rate analysis
- ❌ Don't use the public EPA AMPD API as a substitute (violates "no public-data merge")
- ❌ Don't OCR the scanned quarterlies until improvements.md Phase 1 is implemented (avoid one-off OCR pipelines)
- ❌ Don't re-extract from PDF if user's existing CEMS / EPA pipelines already produce a structured version with matching provenance (see Caveat above)

## Open questions to flag to the user / analyst

| Question | Resolution path |
|---|---|
| Should `OFF` hours be treated as "0 emissions" or "missing"? | EPA convention is generally `0`; document choice |
| Are the quarterly reports likely to have heat input + gross load, or are they redundant with 3.6.9.1? | Confirm via OCR sample once Phase 1 lands |
| If hourly heat input remains missing from this room, do we cross-reference public AMPD anyway as a courtesy? | User has explicitly said no — flag in `asset_profile.md` open items instead |

## What this plan is NOT

- Not a daily heat-rate plan (that's `daily_heat_rate_analysis.md`)
- Not a generic CEMS-extractor for any plant
- Not a dispatch model (that's downstream of this)
- Not a NOx/CO compliance audit (though the data could support one — different deliverable)

## Connection to other plans

| Plan | Relationship |
|---|---|
| [`daily_heat_rate_analysis.md`](./daily_heat_rate_analysis.md) | Sibling notebook (daily grain). If hourly heat input + gross load eventually become available via this CEMS plan, hourly heat-rate analysis can be added to *this* notebook (Stage 4) rather than reopening the daily one |
| [`improvements.md`](./improvements.md) Phase 1 (OCR) | Stage 3 of this plan is BLOCKED on Phase 1 |
| [`framework_north_star.md`](./framework_north_star.md) Phase α | This is part of the Lockport-end-to-end deliverable |

## Log

- **2026-05-08**: queued. Notebook not started. Stage 1 (extract 3.6.9.1) is unblocked and can begin whenever the heat-rate notebook (Stage 1 + Stage 2) is fully done.
