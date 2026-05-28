# Tabular Data Inventory — Lockport Data Room

The "born-structured" side of the diligence data room: Excel, CSV, and structured-text files that don't need PDF extraction. This document inventories what's there, what each file gives us, and **where to compute or look up each missing modeling input** that the public-data side (the renewablesinfo `plant_54041_lockport_equipment_profile.md`) flagged as gaps.

> **Reference design target:** every entry below ultimately feeds into [`asset_profile.md`](./asset_profile_schema.md) sections §3 (Financial), §4 (Operational), §8 (Modeling Inputs).
>
> **Counterpart for the public-data side:** the renewablesinfo profile at `~/code/personal/renewablesinfo_org/docs/extra/data_samples/plant_54041_lockport_equipment_profile.md` lists explicit gaps in §11 ("What we do NOT have") and §13 (heat-rate gap analysis). Most of those gaps are **closed by data already in this folder**.

---

## High-value sources — quick map (shareable)

The five sources that cover the bulk of modeling needs. Use this table as the team-shareable summary.

| Source (data room path) | What's in it | Gap it fills |
|---|---|---|
| `3.4 O&M Reports / 3.4.20 Monthly Operating Reports / <year> / monthly_report_data <year>.xls` (5 yearly files, 60 monthly sheets) | Daily ambient temp, net/gross output per CTG, gas usage, **steam delivery to host (DHTS)** — covers 2021–2025 | **Heat rate calculation, monthly fuel burn, steam delivery to host** |
| `3.6 Other / 3.6.3 GADS / 3.6.3.7 LEA GADS Rollup_2020_2025.xlsx` | NERC GADS rollup — event hours, performance metrics, capacity factor — 2020–2025 | **Forced outage rate (EFORd), capacity factor** |
| `3.6 Other / 3.6.1 Historical UCAP / 3.6.1.5 Lockport DMNC CC 1-3 Winter 2025.xls` + historical UCAP images | Seasonal capacity test results (DMNC / PMPC) | **NYISO ICAP capacity input** |
| `3.2 Financial Statements / 3.2.6 Trial Balances / 3.2.6.4 Lockport Trial Balances 2024-Feb 2026.xlsx` | Monthly GL detail (84 accounts × 26 months) | **OpEx breakdown, fuel cost, distributions, A/R aging** |
| `index-2026-04-19T01:03:48.171Z.xlsx` (data room root) | Seller's own catalog — 1,138 entries with stable doc IDs | **Master navigation map of the data room** |

### Lower-priority sources (also in the room)

| Source | What's in it | Use when |
|---|---|---|
| `3.6 Other / 3.6.3 GADS / 3.6.3.9 GADS Event Data / *.TXT` (5 years) | NERC GADS event records with cause codes | Outage cause analysis (scheduled vs forced split) |
| `3.6 Other / 3.6.3 GADS / 3.6.3.8 2025 Daily Logs / *.xls` (100+ files) | Daily operational snapshots | Higher-resolution daily analysis (Polar Vortex, startup-event detail) |
| `3.6 Other / 3.6.2 LEA <year> spare parts inventory.xlsx` (2024, 2025) | Equipment-level inventory | Maintenance reserve / insurance basis modeling |
| `3.6 Other / 3.6.12.1 PRC-005 Testing program / 3.6.12.1.2 RCP-NERC-PRC-005-ATT-A.r6_2025.xls` | Compliance testing schedule | Compliance reporting only |

### Tabular data locked in PDFs (CEMS hourly)

The data room contains **hourly CEMS** (Continuous Emissions Monitoring System) data — same data the public-data path would source from EPA AMPD API, but proprietary here. **Tabular in content; PDF in container.** Listed here for completeness; full plan at [`plans/cems_hourly_analysis.md`](./plans/cems_hourly_analysis.md).

| Source | What's in it | Container | Status |
|---|---|---|---|
| `3.6 Other / 3.6.9 CEMS / 3.6.9.1 HOURLY EMISSION_PLANT EMISSION_2020_2025.pdf` (922 pages) | Hourly NOx + CO per HRSG (#1, #2, #3, plant), 2020–2025 (~52,560 hours) | **Native-text PDF** | Extractable now via PDF pipeline. Heat input + gross load NOT in this file. |
| `3.6 Other / 3.6.9 CEMS / 3.6.9.3-6 Quarterly Reports` (4 PDFs) | Likely full CEMS (heat input + gross load + emissions) per quarter | **Scanned PDFs** | BLOCKED on OCR — Phase 1 of [`plans/improvements.md`](./plans/improvements.md) |

**Caveat**: the user runs other CEMS / EPA-Air-Programs pipelines that may already produce structured Lockport CEMS. Before extracting from these PDFs, verify whether a structured version exists with matching proprietary provenance. See [`plans/cems_hourly_analysis.md`](./plans/cems_hourly_analysis.md) Caveat section.

**Modeling-input gaps these CEMS PDFs *would* close** (assuming OCR succeeds on the quarterlies):

| Gap | Closed by | Why daily MOR can't |
|---|---|---|
| Part-load heat-rate curve (8K Btu/kWh @ 100% vs ~10.5K @ 50%) | Hourly heat input + gross load | Daily averages collapse load distribution |
| Real ramp rate (MW/min) | Hourly gross-load deltas | Daily resolution loses sub-day ramp |
| Hot/cold start time (vs design 12 h placeholder) | Hourly gross-load transitions | Daily on/off binary loses startup detail |
| Cycling count (starts/stops per year, MWh per start) | Hourly OFF→numeric transitions | Daily can't see start events |
| Hourly emissions for permit-window analysis (Title V) | Already extractable from 3.6.9.1 | Daily emissions don't show peak-hour rates |

---

## Detailed inventory by source

### 1. MOR Excel files — `3.4 O&M Reports/3.4.20 Monthly Operating Reports/`

**Layout:** five yearly files, one Excel workbook per year (2021–2025). Each workbook has 12 sheets (one per month). Sheets are heterogeneous in size (39–369 rows × up to 117 cols) but the data lives in rows ~5 onward; trailing rows are formatting blanks.

**Per-month sheet columns** (verified from January 2024):

| Column | Unit | What it is |
|---|---|---|
| Date | (day-of-month) | 1–28/29/30/31 |
| Avg Amb Temp GT #2 | °F | Ambient temperature (combustion-relevant) |
| Net Output (103/104) | MWh | Net electrical output (the meter pair 103/104) |
| Gross Output (Meters) | MWh | Gross output by plant meter |
| Station Load (off-line) | MWh | Auxiliary load when not generating |
| Station Load (on-line) | MWh | Auxiliary load when generating |
| Net Station Output (Calc) | MWh | Computed net output |
| **DHTS Steam Load** | MMBtu | **Steam delivered to host industrial customer** |
| **DHTS Cond Return** | MMBtu | Condensate return from host |
| **Net Thermal to DHTS** | MMBtu | Net thermal delivery |
| **Steam Mass Flow** | KLBS | Mass flow to host |
| CTG #1 Output | MWh | Per-turbine output |
| CTG #2 Output | MWh | Per-turbine output |
| CTG #3 Output | MWh | Per-turbine output |
| ... | ... | (gas usage, fuel oil usage, run time, capacity factor, heat rate ratios — extending to col 117) |

**The DHTS columns are a big deal.** EIA and EPA do not collect host-steam delivery data; the renewablesinfo profile §11 explicitly lists this as "Not collected by EIA." The MOR Excel files have it daily for 5 years. This is rare proprietary information.

**Heat rate is computable directly:**

```
plant_heat_rate(Btu/kWh) = (Total Gas Usage MMBtu × 1,000,000) / (Net Output MWh × 1000)
                        = (gas_MMBtu / net_MWh) × 1000
```

Per day, per month, per year. Closes the renewablesinfo §13 gap "plant-monthly observed heat rate."

**Per-CTG heat rate** is harder — gas consumption isn't always allocated per-turbine in the MOR. Need to spot-check whether columns like "Gas to CTG #1/#2/#3" exist (we saw them in the PDF version). If yes, gen-level heat rates also computable.

---

### 2. GADS Rollup — `3.6.3 GADS/3.6.3.7 LEA GADS Rollup_2020_2025.xlsx`

**Layout:** 6 sheets following NERC GADS schema:

| Sheet | Rows × Cols | What it is |
|---|---|---|
| `mgRepsetEvent` | 108 × 40 | Event records (event ID, type, cause, dates) |
| `mgRepSetEventHrs` | 160 × 26 | Per-event interval hours and EFOR contribution |
| `mgRepSetPerf` | 70 × 88 | Performance metrics per (year, month) — NMC, GMC, GDC, NDC, GAG, NAG, UnitLoading |
| `mgRepSetPerHrs` | 73 × 104 | Performance hours per (year, month) |
| `mgUnit` | 2 × 6 | Unit metadata: UnitID 26, UtilCode 1B9, UnitCode 800, UnitAbbreviation LECC1, "Lockport CC Block" |
| `mgPlant` | 2 × 3 | Plant metadata |

**Key fields for modeling (`mgRepSetPerf`):**

| Code | Definition | Modeling use |
|---|---|---|
| GMC | Gross Maximum Capacity | Plant capacity baseline |
| **NMC** | **Net Maximum Capacity** | Capacity factor denominator |
| GDC | Gross Dependable Capacity | — |
| NDC | Net Dependable Capacity | — |
| **GAG** | **Gross Actual Generation** | Total MWh generated |
| **NAG** | **Net Actual Generation** | Total MWh sent to grid |
| UnitLoading | Loading status code | (interpret per GADS) |

**Capacity factor (monthly) is computable:**

```
capacity_factor_monthly = NAG / (NMC × hours_in_month)
```

**EFOR / EFORd computation** lives in `mgRepSetEventHrs` — each event interval has columns `intervalEqEFOR`, `intervalEFOR` (truncated in our sample), `AttStart`, `ActStart`. Standard NERC GADS forced-outage rate formula:

```
EFOR  = forced_outage_hours / (forced_outage_hours + service_hours) × 100%
EFORd = forced_outage_hours_demand / (forced_outage_hours_demand + service_hours) × 100%
```

The renewablesinfo profile §11 lists EFORd as "NERC GADS (paid + restricted)" — but it's right here in the data room, courtesy of the seller.

**One caveat:** the rollup represents the unit as a single CC block (UnitID 26 = LECC1, one plant per the schema). Per-generator (CT1 / CT2 / CT3 / ST) breakdown isn't in the rollup — for that you'd go to the daily logs.

---

### 3. DMNC test data — `3.6.1 Historical UCAP/3.6.1.5 Lockport DMNC CC 1-3 Winter 2025.xls`

**Layout:** 6 sheets (NYISO standard DMNC template). The relevant one: **"Combined Cycle"**.

**What it tells us** (Winter 2025 test, conducted 2024-12-13 at 19°F ambient):

| Field | Lockport CC1 | Lockport CC2 | Lockport CC3 |
|---|---|---|---|
| PTID | 323769 | 323770 | 323771 |
| Test date | 2024-12-13 | 2024-12-13 | 2024-12-13 |
| Avg ambient (°F) | 19 | 19 | 19 |
| Capability at test (MW) | 26.41 | 26.41 | 26.41 |
| Demonstrated PMPC (MW, hourly avg #1) | 74.54 | 74.54 | 74.54 |

The 74.54 MW figure is **plant-level Demonstrated PMPC (Post-test Maximum Power Capacity)** for Winter 2025, used directly by NYISO as the asset's seasonal capacity rating. The 26.41 MW per CC unit is at-test temperature; PMPC reflects the post-test certified value the ISO uses.

> **Cross-source comparison.** The renewablesinfo profile lists `Net Winter (MW): 230` from EIA-860. The DMNC tested PMPC of 74.54 is **dramatically lower** — suggesting either (a) the DMNC test was a per-block test with the 74.54 representing one block's capability, (b) Lockport's degraded operating state in 2024 produced a low test result, or (c) the EIA-860 value is the design rating that the actual plant can no longer hit. **This needs verification by reading the sheet's notes / talking to the seller** before using either number for modeling. Flag as an open item in `asset_profile.md` §10.

**Adjacent files in `3.6.1 Historical UCAP/`** are JPGs and an MSG (Outlook email) covering Summer 24, Winter 22-23, Winter 23-24, Winter 24-25, Summer 25 — historical UCAP / DMNC test results. The JPGs likely have similar data; OCR them later if needed.

---

### 4. Index file — `index-2026-04-19T01:03:48.171Z.xlsx`

**Layout:** single sheet, 1,138 rows × 5 cols. Columns:

| Column | Example values |
|---|---|
| Kind | `FOLDER`, `FILE` |
| Index | `F-XX` (folder), `D-XXXX` (document) |
| Name | filename or folder name |
| Original Path | seller's path within the data room |
| Updated Path | (present only when renamed; usually NaN) |

**This is the seller's own catalog of the entire 1,096-file data room.** It's the canonical source for `outputs/<asset>/catalog/navigation.md` and should be parsed first when building any per-asset profile. Every entry has a stable seller-issued identifier (the `D-XXXX` or `F-XX` index).

---

### 5. Trial Balances — `3.2 Financial Statements/3.2.6 Trial Balances/3.2.6.4 Lockport Trial Balances 2024- Feb 2026.xlsx`

**Layout:** 26 monthly sheets (`<MMYYYY> LEA`), each ~84 rows × 7 columns. Columns:

| Column | What it is |
|---|---|
| Account | GL account number (e.g. `10010-000-000-00000`) |
| Description | Account description (e.g. `Cash-Operating Account`, `A/R - GM Steam Sales`) |
| Beginning Balance | Start of period |
| Debit | Period debits |
| Credit | Period credits |
| Net Change | Beginning + Debit − Credit (usually) |
| Ending Balance | End of period |

**Sample lines (Feb 2026):**

```
12010 — A/R - GM Steam Sales              Beg: 226,501.52   End: 307,483.61
12015 — A/R - Energy & Capacity Sales    Beg: 4,445,623.98  End: 1,112,372.66
13000 — Spare Parts Inventory              Beg: 1,651,992.63  End: 1,651,992.63
14001 — Prepaid Insurance                  Beg: 601,457.54   End: 550,596.18
14002 — Prepaid Real Estate Taxes          Beg: 77,709.84    End: 143,620.12
```

**This is way more granular than the audited FS** — 84 GL accounts per month vs. ~15 line items in audited statements. Closes a gap the audited FS leaves: actual OpEx breakdown by category (insurance, real estate taxes, fuel, O&M reserve, etc.), receivables aging, distributions, related-party balances.

**For modeling, the highest-leverage uses:**

| Modeling input | Trial-balance accounts to consult |
|---|---|
| Fuel cost ($/MWh) | Fuel-related expense accounts × month, divided by net MWh from MOR |
| Variable O&M | O&M expense accounts × month, deducted variable share, divided by net MWh |
| Fixed O&M | Insurance, property tax, base fees |
| Distributions to LP partners | Equity / distribution accounts |
| Receivables aging | A/R account balances; flag if aging trend deteriorates |

---

### 6. GADS Event Data TXT — `3.6.3.9 GADS Event Data/`

**Layout:** 5 plain-text files (TXT), one per GADS year (2020-21, 2021-22, 2022-23, 2024-25, 2025-26). Note the gap — 2023-24 not present.

**Format:** standard NERC GADS event-data flat file (fixed-width). Each line is one event with cause code, start/end times, type, etc. Useful for:

- Cross-checking the rollup
- Trending forced-outage cause codes over time
- Distinguishing scheduled vs forced vs maintenance events

Lower priority than the rollup (which already aggregates these) unless a specific question needs event-level detail.

---

### 7. GADS Daily Logs — `3.6.3.8 2025 Daily Logs/`

**Layout:** ~100+ daily Excel files for 2025 (one per operating day). Each has 2 sheets (`Sheet3`, `Sheet1`). Sheet 1 is the operational log with daily KPIs:

- Avg Ambient Temperature (with high/low)
- Capacity Factor (% and weighted)
- Plant Run Time hrs
- Scheduled / Forced / Dispatched Outages (MW × hrs)
- Power Sales to Others
- Station Service
- Plant HL MW (heat load?)
- Net Output, Net Production On-Peak / Off-Peak
- Gross MW (formula: Net + station service)
- Gross MW (Meter reading)
- Plant Meters Gross MW

**These are essentially daily summaries** of what the MOR aggregates monthly. Don't ingest all 100+ files unless you need daily granularity — start with the MOR Excel and the GADS Rollup. Daily logs become valuable when:

- Looking at startup events (date-stamped)
- Polar Vortex / extreme-weather case studies
- Per-day generation pattern analysis

---

### 8. Spare Parts Inventory — `3.6.2 LEA <year> spare parts inventory.xlsx`

**Layout:** equipment-level inventory (not yet examined in detail). Useful for:

- Maintenance reserve modeling (what spares does the plant carry?)
- Insurance modeling (replacement cost basis)
- Understanding deferred-maintenance risk if inventory is shrinking year over year

Lower priority for dispatch / financial modeling. Useful for §6 and §9 of `asset_profile.md`.

---

### 9. NERC PRC-005 Testing — `3.6.12.1.2 RCP-NERC-PRC-005-ATT-A.r6_2025.xls`

Standard NERC compliance testing schedule template. Compliance only — not directly modeling-relevant.

---

## Modeling-input map — gaps closed by this data room

The renewablesinfo profile §11 listed gaps. Here's what this data room can close:

| Gap (renewablesinfo §11) | Status | Source in this data room | Computation path |
|---|---|---|---|
| Monthly fuel burn + observed heat rate | ✅ **CLOSED** | MOR Excel files | `heat_rate = (Total Gas MMBtu / Net MWh) × 1000` per month |
| Forced outage rate (EFORd) | ✅ **CLOSED** | GADS Rollup `mgRepSetEventHrs` | NERC GADS formula on event-hours data |
| NYISO ICAP value ($/kW-yr) | ⚠️ **PARTIAL** | DMNC + UCAP files give certified MW | Need NYISO ICAP auction $/kW data (external) for the $ side |
| Steam delivery to host (MMBtu) | ✅ **CLOSED** | MOR DHTS columns | Direct read |
| Hourly generation / heat input | ❌ **NOT IN ROOM** | Only daily-grain available | Stays an EPA CEMS query (external) |
| Startup cost ($/start) | ❓ **UNCLEAR** | May be in financial model if seller provided one | Check for an unobserved Excel financial model first |
| Min up / min down time | ❓ **UNCLEAR** | May be in MOR or operating-procedure docs | Spot-check; otherwise NREL ATB tech-class proxy |

**New things this data room provides that the renewablesinfo profile lacks:**

| New capability | Source |
|---|---|
| Granular OpEx breakdown by GL account | Trial balances |
| Distributions to LP partners by month | Trial balances |
| Receivables aging (A/R - GM Steam Sales, A/R - Energy Sales, etc.) | Trial balances |
| Per-CC-unit DMNC test results at known ambient | DMNC Excel + UCAP images |
| GADS event records 2020-2025 with cause codes | GADS Event Data TXT |
| Spare parts inventory year-over-year | Spare parts inventory |
| Detailed station service / aux load patterns | MOR + GADS Daily Logs |

**Things still NOT in the room (truly external for any source):**

| Still missing | Where it actually lives |
|---|---|
| Hourly CEMS data | EPA Air Markets API (public) — could be added to renewablesinfo platform |
| NYISO LMP time series | NYISO public data (not in either room) |
| Gas price time series | NYMEX / Henry Hub (public) |
| NREL ATB tech-class operating defaults | NREL ATB CSV (public) |
| Original PURPA filings (if cogen vintage matters) | NYS PSC archives |

---

## Pipeline implications — what `scripts/tabular/` should do

When the [`scripts/tabular/`](../scripts/tabular/) module is built, it should:

1. **Ingest the index file first** to produce `outputs/<asset>/catalog/navigation.md`. This becomes the single source of truth for "what's in the data room."
2. **Process the MOR Excel files** to produce a long-format parquet with `(date, year, month, ctg_id, gas_mmbtu, net_mwh, gross_mwh, dhts_steam_load, …)` — daily-grain operational time series.
3. **Process the GADS Rollup** into event-level + performance-level parquets.
4. **Process the DMNC sheet** into a small structured record per (season, year).
5. **Process the Trial Balances** into a long-format `(account, description, period, beg_balance, debit, credit, end_balance)` parquet.
6. **Skip** the spare parts inventory and PRC-005 unless explicitly needed.
7. **Daily GADS logs** are optional — only ingest if a use case needs daily granularity.

Each reusable model-input analysis should write to `outputs/<asset>/analytics/<analysis_slug>/tabular/<source-slug>.parquet` plus a `manifest.json` recording what was ingested and from where. If the tabular work is tied to a specific diligence question, write it under `outputs/<asset>/query_runs/<query>/05_tabular_inputs/` instead.

Then [`scripts/profile/`](../scripts/profile/) reads these parquets and assembles the `asset_profile.md` per the schema.

---

## Computation recipes — derive these now (no module yet)

While `scripts/tabular/` doesn't exist yet, you can compute the highest-value modeling inputs directly with a notebook or one-off script:

### Recipe 1: Plant-monthly heat rate (closes renewablesinfo §13.4 placeholder)

```python
import pandas as pd
from pathlib import Path

mor_dir = Path("data/lockport/3.0 Lockport/3.4 O&M Reports/3.4.20 Monthly Operating Reports")
results = []
for year_dir in sorted(mor_dir.glob("3.4.20.* 20*")):
    year = int(year_dir.name.split()[-1])
    xls_files = list(year_dir.glob("*monthly_report_data*.xls"))
    if not xls_files: continue
    xl = pd.ExcelFile(xls_files[0])
    for month_name in xl.sheet_names:
        df = pd.read_excel(xl, sheet_name=month_name, header=None)
        # Heat rate computation — column indices need verification per workbook
        # Look for: gas_total_col (MMBtu) and net_output_col (MWh)
        # Sum gas_total / sum net_output × 1000 = Btu/kWh
        ...
        results.append({"year": year, "month": month_name, "heat_rate_btu_per_kwh": hr, "net_mwh": ng, "gas_mmbtu": gas})
```

### Recipe 2: EFORd from GADS rollup

```python
events = pd.read_excel(GADS_PATH, sheet_name="mgRepSetEventHrs")
forced_events = events[events["EventType"].isin(["FO", "U1", "U2", "U3"])]  # NERC forced codes
service_events = events[events["EventType"] == "SE"]  # service hours

efor = forced_events["intervalDuration"].sum() / (
    forced_events["intervalDuration"].sum() + service_events["intervalDuration"].sum()
) * 100
```

(Note: NERC GADS event types — `RS` = Reserve Shutdown, `FO` = Forced Outage, `MO` = Maintenance Outage, `SE` = Service. Exact code list and EFORd formula at [NERC GADS Data Reporting Instructions](https://www.nerc.com/pa/RAPA/gads/Pages/default.aspx).)

### Recipe 3: Steam delivery — annual MMBtu to host

```python
df_jan = pd.read_excel(MOR_2024_PATH, sheet_name="January", header=4)  # header at row 4
total_dhts_mmbtu = df_jan["Net Thermal to DHTS"].sum()  # column may be named differently
# Sum across all 12 months × 5 years for full picture
```

These three recipes alone close the largest gaps the renewablesinfo profile flagged — and unlock real modeling-grade dispatch / margin analysis.

---

## Status

**Current:** inventoried; recipes documented; nothing actually ingested into parquet form yet.

**Next:** when `scripts/tabular/` is built, start with the index file (Recipe 0 — `catalog/navigation.md`) and the MOR Excel files (Recipe 1 — heat rate) since those are the highest-leverage. GADS Rollup second. Trial Balances third.

**Schema status:** v0. Will iterate after the first time we actually parse one of these files end-to-end and discover the inevitable column-naming / merged-cell / date-format surprises.
