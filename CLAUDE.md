# diligence-extractor — project context for Claude

> **You are reading this because you cold-opened this folder.** This file is the wayfinder. Read it once, then dive into [`README.md`](./README.md) for the user-facing description, [`docs/architecture.md`](./docs/architecture.md) for the PDF pipeline design, and [`docs/asset_profile_schema.md`](./docs/asset_profile_schema.md) for the deliverable-shape design target.

---

## What this project is

A diligence-data extractor. Takes a seller's M&A data room (proprietary PDFs + Excel / CSV files for an energy asset) and produces one combined `asset_profile.md` per asset that summarizes everything the data room says about it, with every claim provably traceable back to a source document or cell.

**Subject matter:** energy assets (currently natural-gas thermal plants like Lockport; eventually any energy asset that comes through diligence).

**Audience:** the deal team / investment committee / lender reviewing the asset.

**Deliverable:** [`outputs/<asset>/asset_profile.md`](./docs/asset_profile_schema.md) — one markdown file per asset, immediately readable in Obsidian.

---

## What this project is NOT — important boundaries

These are decisions made deliberately. Don't drift back into them.

| Not this | Because |
|---|---|
| **Not a public-data ETL platform.** | The user already has [`renewablesinfo`](https://github.com/Divi-patel) for that (in `~/code/personal/renewablesinfo/` and `~/code/personal/renewablesinfo_org/`). Different scale (fleet vs single-deal), different format (standardized schemas vs arbitrary contracts), different audience. **Do not propose merging the two.** They're cousins, not siblings. |
| **Not a RAG / chat interface.** | The deliverable is a structured Markdown profile, not a vector store. RAG can be built downstream of this; it isn't this. |
| **Not a dispatch model.** | This produces inputs *for* downstream models. The actual modeling happens elsewhere. |
| **Not a generic PDF tool.** | We built `scripts/pdf/` specifically to handle diligence-document failure modes. Don't generalize it without a clear use case. |

---

## Two source dimensions, one deliverable

```
            ┌─────────────────────────┐
            │   Seller's data room    │
            │   data/<asset>/         │  (gitignored — confidential)
            └──────────┬──────────────┘
                       │
         ┌─────────────┴──────────────┐
         ▼                            ▼
  ┌───────────────┐            ┌───────────────┐
  │ Dimension 1:  │            │ Dimension 2:  │
  │ Document-     │            │ Born-         │
  │ locked PDFs   │            │ structured    │
  │               │            │ Excel / CSV   │
  │ scripts/pdf/  │            │ scripts/      │
  │ (built)       │            │   tabular/    │
  │               │            │ (planned)     │
  └───────┬───────┘            └───────┬───────┘
          │                            │
          ▼                            ▼
  ┌───────────────────────────────────────────┐
  │ outputs/<asset>/                          │
  │   ├── catalog/                            │
  │   ├── query_runs/<query>/                 │
  │   ├── analytics/<analysis_slug>/          │
  │   └── evidence_store/      (future)       │
  └─────────────────────┬─────────────────────┘
                        │
                        ▼
                 ┌──────────────┐
                 │ scripts/     │
                 │   profile/   │
                 │ (planned)    │  Reads both, assembles per schema
                 └──────┬───────┘
                        │
                        ▼
        ┌──────────────────────────────────┐
        │ outputs/<asset>/asset_profile.md │  ← the deliverable
        └──────────────────────────────────┘
```

---

## Repo layout

```
diligence-extractor/
├── README.md                  ← user-facing description
├── CLAUDE.md                  ← this file
├── .gitignore                 ← keeps data/ + outputs/ out of git
├── requirements.txt
│
├── scripts/
│   ├── pdf/                   ← Dimension 1 pipeline (BUILT)
│   │   ├── triage.py          (classify scanned vs native, doc class, watermark)
│   │   ├── convert.py         (dispatcher: markitdown for prose, docling for tables)
│   │   ├── validate.py        (content-level checks; catches silent failures)
│   │   ├── pipeline.py        (CLI orchestrator)
│   │   └── README.md
│   ├── tabular/               ← Dimension 2 pipeline (PLANNED — README only)
│   └── profile/               ← Dimension 3 assembler (PLANNED — README only)
│
├── docs/
│   ├── architecture.md        ← PDF pipeline design (Dimension 1)
│   ├── asset_profile_schema.md← deliverable design target (THE NORTH STAR)
│   ├── learning_logs/         ← generic diligence-extractor methodology
│   ├── nuances.md             ← 19 catalogued PDF failure modes
│   ├── findings/              ← per-asset experiment evidence
│   │   ├── README.md
│   │   └── lockport/
│   │       ├── notes.md
│   │       ├── 01_markitdown_mor_2025_jan.md
│   │       ├── 02_markitdown_audited_fs_2021.md
│   │       ├── 03_markitdown_dmr_2024.md
│   │       └── pipeline-run-findings.md
│   └── plans/
│       ├── improvements.md            ← active 10-phase roadmap
│       └── completed/initial-pipeline.md (archived)
│
├── data/                      ← GITIGNORED — confidential
│   ├── lockport/              (~714 MB, 1,096 files; was ~/Downloads/Allen-Diligence)
│   ├── deal_2/                (~493 MB, 360 files)
│   └── portfolio/             (~93 MB, 110 files)
│
├── outputs/                   ← GITIGNORED — generated
│   └── <asset>/
│       ├── catalog/           ← asset-wide inventory and navigation
│       ├── query_runs/        ← one self-contained package per diligence question
│       ├── analytics/         ← model-input analyses and reports
│       ├── evidence_store/    ← future cross-query facts/entities
│       └── asset_profile.md   ← THE DELIVERABLE
│
└── tests/                     ← regression fixtures (planned)
```

---

## Current status

- ✅ **PDF pipeline (`scripts/pdf/`)** — built and validated end-to-end on 6 Lockport docs. Docling fixed the financial-table column shatter; triage caught 3 scanned-doc silent failures.
- ✅ **Navigator inventory (`scripts/navigator/`)** — Phase 1 data-room catalog and metadata navigation. Reads seller index files, matches them to local numbered folders, writes `outputs/<asset>/catalog/`, and stores metadata-only LTSA candidates under `outputs/<asset>/query_runs/ltsa/01_candidates/`. Architecture note: [`docs/navigator_architecture.md`](./docs/navigator_architecture.md). First domain playbook: [`docs/playbooks/gas_thermal_diligence.md`](./docs/playbooks/gas_thermal_diligence.md). First question register: [`docs/plans/lockport_question_register.md`](./docs/plans/lockport_question_register.md).
- ✅ **Focused search surface (`scripts/navigator/search_surface.py`)** — Phase 2 LTSA/O&M search surface. Selects focused candidates from Phase 1, converts native PDFs when dependencies are installed, records scanned/encrypted blockers, profiles candidate workbooks, and writes the query-run search index plus `02_search_surface/search_surface.md`.
- ✅ **Targeted OCR unblock (`scripts/navigator/ocr_unblock.py`)** — Phase 3 LTSA/O&M unblock path. Selects model-facing blocked/failed candidates from the Phase 2 manifest, runs local docling/RapidOCR OCR on CPU, merges OCR snippets back into the query-run search index, and writes `03_ocr_unblock/ocr_unblock.md`.
- ✅ **OCR quality audit (`scripts/navigator/ocr_quality_audit.py`)** — Phase 3 review layer over OCR outputs. Labels orientation, watermark/stamp bleed, watermark-only risk, barcode/visual-artifact review, signature/stamp image review, table-layout risk, and numeric-integrity review before Phase 4 fact extraction.
- ✅ **Contract-stack assessment (`scripts/navigator/service_structure_assessment.py`)** — Phase 4A Lockport LTSA/O&M assessment. Keeps OEM LTSA/OEM CSA, NAES O&M operator, GE/HGP major-maintenance, GMCH/Delphi ESA, and CCI/CCES commercial context as separate layers; writes draft evidence/model-export artifacts under `outputs/<asset>/query_runs/<query>/04a_contract_stack/`.
- ✅ **Clause review (`scripts/navigator/clause_review.py`)** — Phase 4B Lockport clause-candidate package. Groups NAES O&M term/fee clauses, OEM LTSA scoped non-findings, HGP evidence, GMCH ESA terms, CCI/CCES false-positive context, and fee magnitude sources; writes review-required facts and draft model exports under `outputs/<asset>/query_runs/<query>/04b_clause_review/`.
- ✅ **Source validation (`scripts/navigator/source_validation.py`)** — Phase 4C Lockport source-validation package. Re-opens workbook rows with `openpyxl`, checks native PDF text layers with `pdfplumber`, and keeps OCR/image-heavy contract facts queued for source-page review; writes validated facts and draft model exports under `outputs/<asset>/query_runs/<query>/04c_source_validation/`.
- ✅ **Page citations (`scripts/navigator/page_citations.py`)** — Phase 4D Lockport source-review packet. Preserves seller/original/local paths, snippet anchors, quality labels, and candidate values, then renders exact native-PDF page hits or clearly labeled OCR page-review windows under `outputs/<asset>/query_runs/<query>/04d_page_citations/`.
- ⏸ **Tabular pipeline (`scripts/tabular/`)** — not started. Folder + README placeholder only.
- ⏸ **Profile assembler (`scripts/profile/`)** — not started. Folder + README placeholder only.
- 📋 **Improvements roadmap** — 10 prioritized phases in [`docs/plans/improvements.md`](./docs/plans/improvements.md). Recommended P0 triple: OCR + data-integrity validator + triage robustness (~3-4 hours).
- 🌟 **North-star framework vision** — [`docs/plans/framework_north_star.md`](./docs/plans/framework_north_star.md). The longer-horizon vision: turn this from a Lockport-specific extractor into a repeatable framework for querying complex diligence datasets across deals. Phased roadmap (α: finish Lockport → β: second deal → γ: extract abstraction → δ: interactive Q&A). 8 open research questions logged. Three guiding principles at the top.
- 🧭 **Model-facing navigator roadmap** — [`docs/plans/model_facing_diligence_navigator.md`](./docs/plans/model_facing_diligence_navigator.md). Concrete execution plan that makes Lockport `gt_models` placeholders, especially `ltsa_terms.yaml`, the first hard acceptance harness for the generic diligence navigator. Phases 0-4D now exist for the LTSA/O&M path; the next hard task is human review of OCR-heavy source pages before applying values to `gt_models`.
- 📚 **Diligence extractor learning logs** — [`docs/learning_logs/`](./docs/learning_logs/). Durable methodology layer for use-case-first/platform-second extraction, questionnaires, evidence backbone, tooling boundaries, OCR failure modes, and Lockport as a case study rather than a universal default.
- 💬 **Strategic discussion docs** — [`docs/discussions/`](./docs/discussions/). Pre-decision exploration; first discussion argues for "use-case-first, platform-second" AI extraction: reusable evidence backbone plus domain playbooks, with gas thermal / Lockport LTSA as the first acceptance case.
- 🧪 **Notebook methodology** — [`docs/notebook_methodology.md`](./docs/notebook_methodology.md). Project-level guide for analytical work: notebook-first (always), the question/why/method table pattern, generic dimensions §A-§F (schema, units, outliers, conventions, cross-source, reproducibility), notebook hygiene with `nbstripout`, decision criteria for "graduate to a script."
- 🔬 **Daily heat-rate analysis** — [`docs/plans/daily_heat_rate_analysis.md`](./docs/plans/daily_heat_rate_analysis.md), notebook at [`notebooks/daily_heat_rate_analysis.ipynb`](./notebooks/daily_heat_rate_analysis.ipynb). **Stage 1 + Stage 2 done.** Headline result: heat rate by mode (volume-weighted): **3×CC 8,901 Btu/kWh** (189 days, 65% of active operation), 2×CC 9,598 (76 days), 1×CC 10,424 (26 days). 2023-only proprietary HR (9,293) reproduces public eGRID placeholder (9,228) to within 1% — strong validation. Cold-start gas cost reported separately: ~2,700 MMBtu per cold start. First numerical deliverable for `asset_profile.md` §8 ready.
- ⏸ **Hourly CEMS analysis plan** — [`docs/plans/cems_hourly_analysis.md`](./docs/plans/cems_hourly_analysis.md). Queued. 5+ years of hourly emissions data is in the data room (PDF). Stage 1 unblocked (extract `3.6.9.1` native-text); Stage 3 (heat input + gross load from quarterlies) blocked on OCR (improvements Phase 1). Caveat: check user's existing CEMS pipelines before extracting from PDF.
- 📋 **Asset profile schema** — drafted at [`docs/asset_profile_schema.md`](./docs/asset_profile_schema.md). v0; will iterate after the first Lockport profile is generated.
- 📋 **Tabular data inventory** — catalogued at [`docs/tabular_data_inventory.md`](./docs/tabular_data_inventory.md). Maps the 760+ Excel/CSV files in the Lockport data room to specific modeling inputs (heat rate, EFORd, DMNC capacity, GL-level OpEx) and shows which renewablesinfo §11 gaps each closes. Recipes included for direct computation before `scripts/tabular/` exists.

## What's next when you (or future-Claude) jump in

Three paths, depending on what the user asks for:

1. **"Let's assess the Lockport LTSA/O&M documents"** → use Phases 4A-4D of [`docs/plans/model_facing_diligence_navigator.md`](./docs/plans/model_facing_diligence_navigator.md). The Phase 1 catalog, Phase 2 search surface, Phase 3 targeted OCR unblock, Phase 3 OCR quality audit, Phase 4A contract-stack assessment, Phase 4B clause-review package, Phase 4C source-validation package, and Phase 4D page-citation packet now exist. Next step is human source-page review for OCR-heavy NAES O&M and GMCH/Delphi ESA pages before promoting any values to `gt_models`.

2. **"Let's start the tabular module"** → the inventory is already done at [`docs/tabular_data_inventory.md`](./docs/tabular_data_inventory.md). Next step: design `scripts/tabular/triage.py` (analogous to the PDF triage but for Excel) plus per-source ingestors for the highest-priority files (MOR Excel → heat rate, GADS Rollup → EFORd, DMNC → capacity). Output should go under either `outputs/lockport/analytics/<analysis_slug>/` or the relevant `query_runs/<query>/05_tabular_inputs/`.

3. **"Let's draft the first Lockport asset_profile.md"** → start a `scripts/profile/` module that reads `outputs/lockport/catalog/`, `outputs/lockport/query_runs/`, and future `outputs/lockport/evidence_store/` artifacts and produces a section-by-section asset_profile against [`docs/asset_profile_schema.md`](./docs/asset_profile_schema.md). The schema is the design target; iterate it once we know what's hard.

If the user's prompt is ambiguous, **ask which** — the three paths are real fork points.

---

## Conventions to honor

- **Provenance over convenience.** Every fact in `asset_profile.md` traces to a source. Don't synthesize values — even when they'd be "obvious." Mark `Not in data room` rather than imputing.
- **`data/` and `outputs/` are gitignored.** Never `git add` them. The `.gitignore` is configured correctly; if you add a new gitignore-able output dir, update it.
- **Filenames in query-run extraction folders** are auto-numbered by the pipeline run. Don't hand-rename them; if you need stable references, index by manifest entry.
- **Don't pull from public datasets into the asset profile.** This profile must be provably proprietary. Public-data integration (joining to renewablesinfo) is a separate downstream concern.
- **Watermarks are everywhere.** Lockport docs are stamped "Confidential Infrasure"; assume the same for other deals. The pipeline mostly handles this but watermark bleed-through into numeric cells is a known issue (see `nuances.md` §3.15).

---

## Memory references in `~/.claude/projects/...memory/`

Three feedback / project memories about this work persist across sessions:

- `feedback_document_conversion_tooling.md` — validated tool preferences (docling for tables, markitdown for prose, never markitdown for PDFs with tables) and points to this repo as canonical
- `feedback_planning_workflow.md` — use `Learning/plans/` (or this repo's `docs/plans/`) for persistent multi-phase plans, not ephemeral Claude plans
- `user_profile.md` — Divy's role across energy / finance / risk / ML; uses Obsidian; GitHub `Divi-patel`

If you find yourself rediscovering decisions documented in these, point at the memory rather than re-litigating.

---

## Quick reference — common commands

```bash
# Convert a single PDF
python scripts/pdf/pipeline.py "data/lockport/<path>.pdf" --out outputs/lockport/analytics/pdf_smoke_test/run_$(date +%Y%m%d)

# Convert a folder of PDFs (recursively)
python scripts/pdf/pipeline.py data/lockport --out outputs/lockport/analytics/pdf_smoke_test/run_$(date +%Y%m%d)

# Inspect the manifest of the last run
cat outputs/lockport/analytics/pdf_smoke_test/run_YYYYMMDD/manifest.json | python3 -m json.tool

# Sanity-check that gitignore is keeping data/outputs out of git
git status                                # should NOT list data/ or outputs/ as untracked

# Audit OCR quality after targeted OCR
.venv/bin/python scripts/navigator/ocr_quality_audit.py lockport --query ltsa --out outputs/lockport

# Assess the Lockport LTSA/O&M contract stack without mutating gt_models
.venv/bin/python scripts/navigator/service_structure_assessment.py lockport --query ltsa --out outputs/lockport --gt-models-root /Users/divy/code/work/infrasure_git_codes/gt_models/data/assets/lockport

# Build clause-review candidates and draft model review artifacts without mutating gt_models
.venv/bin/python scripts/navigator/clause_review.py lockport --query ltsa --out outputs/lockport --gt-models-root /Users/divy/code/work/infrasure_git_codes/gt_models/data/assets/lockport

# Validate source rows/pages where possible without mutating gt_models
.venv/bin/python scripts/navigator/source_validation.py lockport --query ltsa --out outputs/lockport --gt-models-root /Users/divy/code/work/infrasure_git_codes/gt_models/data/assets/lockport

# Render page-image citation packets for source review
.venv/bin/python scripts/navigator/page_citations.py lockport --query ltsa --out outputs/lockport
```
