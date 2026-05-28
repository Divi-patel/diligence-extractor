# Asset Profile Schema

The **single per-asset deliverable** that summarizes everything the diligence data room says about one energy asset, in a form a reviewer can read end-to-end and trace every claim back to its source. Lives at `outputs/<asset>/asset_profile.md`. Both the [`pdf/`](../scripts/pdf/) and [`tabular/`](../scripts/tabular/) pipelines feed into this; [`profile/`](../scripts/profile/) assembles it.

> **Companion doc:** [`tabular_data_inventory.md`](./tabular_data_inventory.md) catalogues every Excel/CSV in the Lockport data room and maps them to specific modeling-input gaps. Read it before tackling §3 (Financial), §4 (Operational), or §8 (Modeling Inputs) of the profile.

## Inspiration vs scope

Modeled after the public-data plant profile at `~/code/personal/renewablesinfo_org/docs/extra/data_samples/plant_54041_lockport_equipment_profile.md` (excellent reference for *what a complete asset profile looks like*), but **proprietary-diligence-data driven, not public-data-driven**:

| Renewablesinfo profile | Diligence asset profile |
|---|---|
| Sourced from EIA, EPA, NYISO, NREL — public datasets | Sourced from the seller's data room — PDFs + Excel |
| Industry-comparable, fleet-wide context | Single-deal / single-asset context |
| Generic schemas (EIA-860 etc.) | Heterogeneous proprietary documents |
| Refresh = re-run public ETL | Refresh = re-run extraction over the data room |
| Audience: energy modelers, public users | Audience: deal team, IC, lender |

The two profiles are **complementary**. For the same asset, you'd ultimately want a third "merged" view that joins both, but that's a future concern — keep the proprietary profile self-contained for now.

## Top-level structure

Every asset profile has the same 12 sections. Sections may be empty if a data room doesn't cover that area; never omit the section header — instead, mark it `Not in data room` so reviewers know what's missing.

```
asset_profile.md
├── 0. Header & at-a-glance summary
├── 1. Asset & ownership
├── 2. Commercial agreements
├── 3. Financial profile
├── 4. Operational profile
├── 5. Environmental & compliance
├── 6. Real estate & easements
├── 7. Counterparties & dependencies
├── 8. Modeling inputs (bridge to dispatch / financial models)
├── 9. Risk flags
├── 10. Open items / gaps
└── 11. Source map (provenance index)
```

---

## Section specifications

### 0. Header & at-a-glance summary

**Purpose:** orient a reviewer in 30 seconds.

```markdown
# <Asset Name> — Asset Profile

> Generated <date> from data room at `data/<asset>/`. Run id: `<run_id>`.
> Sources: <N> PDFs (<M> after OCR), <K> Excel workbooks. Pipeline version: <git sha>.

## At a glance

| Field | Value | Source |
|---|---|---|
| Legal entity | … | <doc>:<page> |
| Asset type | (e.g. Combined-cycle gas, 3-on-1) | … |
| Nameplate / net summer / net winter | … | … |
| Location | … | … |
| Operator | … | … |
| Status | … | … |
| Year operating | … | … |
| Primary fuel | … | … |
| Off-taker(s) | … | … |
```

Source-of-truth markers in the right column are **mandatory** — every fact must trace back.

### 1. Asset & ownership

What it is and who owns it. Includes:

- Legal entity (LP / LLC / Inc) + parent
- Ownership percentages and any minority partners
- Effective date of current ownership structure
- Address, county, coordinates
- Regulatory designation (merchant, regulated, qualifying facility under PURPA, etc.)
- Entity type for tax/regulatory purposes
- Federal/state/ISO IDs (FERC ID, EIA Plant ID if known, ISO Resource ID, ORISPL)

> **Cross-source note:** EIA Plant ID, ORISPL, ISO Resource ID — these appear in both diligence docs (e.g. on permits, environmental filings) and in public datasets. Capture them here so they can be used as join keys later, but **do not pull values from public datasets into this profile** — provenance must be diligence-room only.

### 2. Commercial agreements

Heart of the diligence read. Per-agreement summary table + a deeper subsection for each material contract.

```markdown
| Agreement | Counterparty | Effective | Term / expiry | Termination triggers | Source |
|---|---|---|---|---|---|
| PPA / EMA | <off-taker> | … | … | … | <doc>:<pages> |
| O&M Agreement | <O&M provider> | … | … | … | … |
| ISDA Master + Schedule | <counterparty> | … | (n/a) | … | … |
| Credit / Guarantee | <guarantor> | … | … | … | … |
```

Per major agreement, capture:
- Parties + their roles
- Term length, extensions, automatic renewals
- Pricing mechanism (tolling, fixed, indexed, swap, capacity-based)
- Performance obligations (capacity, availability, heat rate)
- Liquidated damages / caps / liability provisions
- Change-of-control clauses
- Termination triggers
- Notable exhibits / schedules

For each numeric value (rates, caps, fees), include the **clause reference** alongside the doc:page.

### 3. Financial profile

What the audited statements say.

- Multi-year audit summary (revenue, EBITDA, net income, partners' capital, cash flows)
- Balance-sheet snapshots
- Footnote highlights (going-concern, related-party, deferred maintenance, hedge accounting)
- Distributions to LPs / parents
- Debt structure (if any) — amount, lender, rate, maturity, covenants
- CapEx history and capitalized improvements
- OpEx breakdown if available (fuel, O&M, SG&A, taxes, insurance)

Numbers in a table should ALWAYS link to the source PDF page where the number lives. Where docling extracted tables, link to the relevant query-run or analysis extraction, such as `outputs/<asset>/query_runs/<query>/02_search_surface/extraction/pdf_native/<file>.md` line numbers.

### 4. Operational profile

What the MORs and operations data show.

- Generation history (annual + monthly summary; tabular detail in extraction/)
- Capacity factor by year
- Availability / outage history
- Heat rate (observed if available; design otherwise)
- Major maintenance events
- Outage reports (forced + planned, with root cause)
- Equipment inventory (turbines, transformers, balance-of-plant)
- Operator-reported KPIs

Tabular MOR data (when seller provides Excel versions) goes into `outputs/<asset>/analytics/<analysis_slug>/tabular/` and is summarized here.

### 5. Environmental & compliance

The harder section because it's mostly scanned regulatory filings.

- Permits held (Title V, water, wastewater, GHG) with renewal dates
- DMR (Discharge Monitoring Report) summary — exceedances if any
- NOVs (Notices of Violation) — when, what, resolution
- CBS / facility inspections
- Air compliance reports
- Greenhouse gas reports
- Pending or potential environmental liabilities

> **Heads-up:** environmental docs are frequently scanned. This section will often be sparse on first extraction pass; budget OCR as a separate workstream.

### 6. Real estate & easements

- Site ownership (fee / leasehold)
- Lease terms (if leasehold)
- Easements (gas pipeline, transmission, water, road access)
- Surveys
- Title reports
- Encumbrances and recorded liens

Often heavy on scanned docs and maps. Noted here, OCR treats it as a low-priority unless deal-critical.

### 7. Counterparties & dependencies

Who does the asset depend on for what?

- Off-taker (revenue counterparty)
- Fuel supplier (gas / oil)
- Steam / thermal host (for CHP / cogen)
- O&M contractor
- Insurance providers
- Major suppliers (parts, services)
- Interconnection (utility / ISO)

Per counterparty: legal name, role, exposure ($, MWh, % of operating cost), contract reference back to §2.

### 8. Modeling inputs (bridge to dispatch / financial models)

The "one place an analyst looks to plug numbers into the model." Curated, not raw.

- Capacity ratings (nameplate / summer / winter / per-fuel)
- Heat rate (best available)
- Variable O&M, fixed O&M
- Min load, ramp rate, startup time, startup cost (if disclosed)
- Fuel cost mechanism (tolled, market, indexed)
- Capacity revenue mechanism (NYISO ICAP, PJM RPM, none)
- Property tax / PILOT
- Insurance cost
- Major maintenance reserve

Where the data room doesn't disclose a number, mark it as a gap and pull from the renewablesinfo profile (or other public-data tools) **separately, never silently** — proprietary profile must remain provably proprietary.

### 9. Risk flags

A short, sharp list. Each flag = one line + source. Categories:

- **Operational:** deferred maintenance, recurring outages, equipment past design life
- **Commercial:** expired contracts not renewed, change-of-control triggers near a deal close, off-taker creditworthiness
- **Financial:** going-concern qualifications, covenant breaches, distribution restrictions
- **Environmental:** NOVs, permit renewals due, contamination disclosures
- **Real estate:** lease expirations, encroachments, easement disputes
- **Counterparty:** concentration risk, related-party transactions
- **Data-room hygiene:** missing critical documents (e.g. no PPA, no audited FS for a year)

Three to ten flags is typical. More than that = the deal is a mess; fewer than that = the data room is incomplete.

### 10. Open items / gaps

What you don't know yet, ranked by how much it matters for the diligence verdict.

```markdown
| Item | Why it matters | Where to look | Status |
|---|---|---|---|
| Last 3 years of CEMS data | Validates operator's heat-rate claims | EPA CEMS API (public) or ask seller | Not requested |
| Title V permit current status | Informs environmental risk | Permit certificate in data room (not found) | Asked |
| Steam-host current contract | Determines cogen revenue durability | Host disclosures (not in data room) | Out of scope |
```

### 11. Source map (provenance index)

The audit trail. Every doc that contributed, listed with what it provided.

```markdown
| Source | Type | Pages / sheets | Sections fed |
|---|---|---|---|
| 3.1.1.4 CCES CSA - Lockport... | PDF (contract) | all | §2, §7 |
| 3.1.2.12 LEA O&M Agreement | PDF (contract) | all | §2, §3, §7 |
| 3.2.1.4 Audited FS 2021 | PDF (financial) | all | §3 |
| 3.4.20.5.1 MOR Jan 2025 | PDF (operational) | all | §4 |
| financial_model.xlsx | Excel (tabular) | sheets: assumptions, dispatch, P&L | §3, §8 |
| 3.3.10.1 DMR 2024 | PDF (regulatory, scanned) | all (OCR) | §5 |
```

This becomes the index for "where did fact X come from?" — every claim in §0–§10 references back to a row here.

---

## Provenance-marker conventions

Every claim ties back to a source. Three forms:

```markdown
[<doc-stem>:p<page>]                                  # PDF reference
[<doc-stem>:p<page>:cl<clause>]                       # PDF with clause ref
[<doc-stem>:<sheet>!<cell-or-range>]                  # Excel reference
```

Examples:

```markdown
| Nameplate | 221.3 MW | [LEA-OM-Agreement:p3] |
| Tolling rate | $4.50/MWh | [CCES-CSA:p7:cl3.2(a)] |
| 2021 EBITDA | $5.61M | [Audited-FS-2021:p4] |
| 2024 Jan generation | 39,516 MWh | [model.xlsx:dispatch!C24] |
```

The `<doc-stem>` matches the filename slug used in the relevant query-run extraction folder or analytics tabular folder.

---

## Required vs optional fields

| Section | Always required | Conditional | Optional |
|---|---|---|---|
| 0. Header | All fields | — | — |
| 1. Asset & ownership | Legal entity, address, status | Regulatory designation (only for U.S.) | … |
| 2. Commercial agreements | Summary table; deep-dive per material agreement | … | non-material agreements optional |
| 3. Financial profile | Multi-year revenue/EBITDA + balance sheet | Debt / covenants if debt exists | OpEx breakdown |
| 4. Operational profile | Generation history annual | Capacity factor monthly | hourly profile |
| 5. Environmental | Permits + NOVs (if any) | DMR summary | Voluntary disclosures |
| 6. Real estate | Ownership type + lease terms | Easements | Survey detail |
| 7. Counterparties | Off-taker + fuel + O&M | Steam host (CHP) | minor suppliers |
| 8. Modeling inputs | Capacity / heat rate / OpEx | Startup cost, ramp | … |
| 9. Risk flags | All identified | … | … |
| 10. Open items | All | … | … |
| 11. Source map | Every doc used | … | … |

If a required field has no source, write `Not in data room` rather than leaving blank.

---

## Output format conventions

- Single Markdown file
- Tables for tabular data (don't squeeze into prose)
- Code blocks for ASCII diagrams (topology) and structured value lookups
- Footnotes for any narrative that needs supporting detail
- One file per asset; named `asset_profile.md`
- Sit in `outputs/<asset>/asset_profile.md`

The output should be **immediately readable in Obsidian or any Markdown viewer** — no special preprocessing.

---

## Versioning

Each profile generation is a new run; old profiles archive to `outputs/<asset>/archive/asset_profile_<run_id>.md`. The current `asset_profile.md` always reflects the latest run.

---

## What this schema is NOT

- Not a UI / web format — that's downstream
- Not a database — joins / queries happen in the modeling layer
- Not a substitute for opening source PDFs — it's a **navigable index plus summary**
- Not a public-data integration — entity resolution to public datasets happens elsewhere

---

## Schema status

**Status:** draft. First profile to be generated against this schema is Lockport. The schema will iterate based on what's hard or unclear once we try to fill it in. Treat this v0; expect a v1 after the Lockport profile run.
