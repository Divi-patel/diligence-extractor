# diligence-extractor

A staged pipeline for converting heterogeneous diligence PDFs (contracts, financial statements, operational reports, scanned regulatory forms, real estate records) into clean Markdown + queryable structured tables, with a per-doc manifest and silent-failure detection.

> **Status:** prototype migrated from `Learning/coding/extra/markitdown_pdf_experiments/`. Validated end-to-end on 6 Lockport diligence docs (2026-04-22). Active improvement work in [`docs/plans/improvements.md`](docs/plans/improvements.md).

## What this does

For each PDF you feed it:

1. **Triage** — classify scanned vs native, doc class, page count, watermark presence, orientation
2. **Route & convert** — dispatch to markitdown (prose) or docling (tables); flag scanned docs for OCR
3. **Validate** — content-level checks (unique-token count, line length, repeat ratio) to catch silent failures
4. **Store** — write per-doc Markdown + a manifest.json with full provenance

## Repo layout

```
diligence-extractor/
├── CLAUDE.md                 # project context for Claude (read this first)
├── scripts/
│   ├── pdf/                  # PDF pipeline (built)
│   ├── navigator/            # data-room inventory + metadata navigation
│   ├── tabular/              # Excel/CSV pipeline (planned)
│   └── profile/              # asset_profile.md assembler (planned)
├── docs/
│   ├── architecture.md       # PDF pipeline design
│   ├── navigator_architecture.md # evidence backbone + playbook boundary
│   ├── asset_profile_schema.md  # design target — what good output looks like
│   ├── learning_logs/       # generic diligence-extractor methodology
│   ├── playbooks/            # domain-specific diligence playbooks
│   ├── nuances.md            # 19 documented PDF failure modes
│   ├── findings/             # per-asset experiment results
│   └── plans/                # active + completed plans
├── data/                     # ◾ GITIGNORED — confidential source data rooms
└── outputs/                  # ◾ GITIGNORED — generated, per asset
    └── <asset>/
        ├── catalog/          # asset-wide inventory and navigation
        ├── query_runs/       # one self-contained folder per diligence question
        ├── analytics/        # model-input analysis runs
        ├── evidence_store/   # future cross-query fact store
        └── asset_profile.md  # the deliverable
```

## Quick start

```bash
# install deps (markitdown, docling, pdfplumber)
pip install -r requirements.txt

# convert a single PDF or a folder for an ad-hoc analysis
python scripts/pdf/pipeline.py /path/to/pdfs --out outputs/<asset>/analytics/pdf_smoke_test/pdf_extraction

# build Phase 1 data-room navigation artifacts
.venv/bin/python scripts/navigator/inventory.py lockport --data-root data --out outputs/lockport

# build Phase 2 focused LTSA searchable surface
.venv/bin/python scripts/navigator/search_surface.py lockport --query ltsa --scope focused --data-root data --out outputs/lockport

# run Phase 3 targeted OCR on blocked/failed LTSA candidates
.venv/bin/python scripts/navigator/ocr_unblock.py lockport --query ltsa --scope targeted --out outputs/lockport

# label OCR quality risks before using OCR text as evidence
.venv/bin/python scripts/navigator/ocr_quality_audit.py lockport --query ltsa --out outputs/lockport

# assess Lockport's service / operating / risk contract stack
.venv/bin/python scripts/navigator/service_structure_assessment.py lockport --query ltsa --out outputs/lockport --gt-models-root /Users/divy/code/work/infrasure_git_codes/gt_models/data/assets/lockport

# build Phase 4B clause-review candidates and model review drafts
.venv/bin/python scripts/navigator/clause_review.py lockport --query ltsa --out outputs/lockport --gt-models-root /Users/divy/code/work/infrasure_git_codes/gt_models/data/assets/lockport

# validate source rows/pages where possible and keep OCR-heavy facts review-gated
.venv/bin/python scripts/navigator/source_validation.py lockport --query ltsa --out outputs/lockport --gt-models-root /Users/divy/code/work/infrasure_git_codes/gt_models/data/assets/lockport

# render page-image citation packets for review-gated PDF evidence
.venv/bin/python scripts/navigator/page_citations.py lockport --query ltsa --out outputs/lockport
```

Navigator outputs use the v2 query-run structure: asset-wide inventory under `outputs/<asset>/catalog/`, question-specific artifacts under `outputs/<asset>/query_runs/<query>/`, and analysis runs under `outputs/<asset>/analytics/`.

## Where things live

- **Architecture & design:** [`docs/architecture.md`](docs/architecture.md)
- **Navigator architecture:** [`docs/navigator_architecture.md`](docs/navigator_architecture.md)
- **Diligence extractor learning logs:** [`docs/learning_logs/`](docs/learning_logs/)
- **Gas thermal diligence playbook:** [`docs/playbooks/gas_thermal_diligence.md`](docs/playbooks/gas_thermal_diligence.md)
- **Strategic discussions:** [`docs/discussions/`](docs/discussions/)
- **Model-facing navigator roadmap:** [`docs/plans/model_facing_diligence_navigator.md`](docs/plans/model_facing_diligence_navigator.md)
- **Lockport question register:** [`docs/plans/lockport_question_register.md`](docs/plans/lockport_question_register.md)
- **Failure-mode catalog:** [`docs/nuances.md`](docs/nuances.md)
- **Active improvements roadmap:** [`docs/plans/improvements.md`](docs/plans/improvements.md)
- **Lockport experiment findings:** [`docs/findings/lockport/`](docs/findings/lockport/)

## Status

- Pipeline prototype: working
- Navigator inventory: working for Lockport and Deal 2 seller indexes
- Focused LTSA search surface: implemented for Lockport Phase 2
- Targeted OCR unblock: implemented for Lockport Phase 3 selected LTSA/O&M candidates
- OCR quality audit: implemented for Phase 3 outputs; labels orientation, watermark/stamp, barcode/visual-artifact, table-layout, and numeric-integrity review risks
- Contract-stack assessment: implemented for Lockport Phase 4A; separates OEM LTSA/OEM CSA, NAES O&M, GE/HGP major-maintenance, GMCH/Delphi ESA, and CCI/CCES commercial context
- Clause review: implemented for Lockport Phase 4B candidate clauses; writes review-required clause facts and draft model exports without mutating `gt_models`
- Source validation: implemented for Lockport Phase 4C; validates workbook rows and native PDF text refs while keeping OCR-heavy contract facts page-review gated
- Page citation packet: implemented for Lockport Phase 4D; preserves seller/original/local paths and renders exact or clearly-estimated PDF page images for source review
- Currently handles: native-text PDFs (markitdown for prose, docling for tables), targeted local OCR via docling/RapidOCR on CPU
- Doesn't yet handle (planned, see improvements.md): broad scanned-PDF OCR, human-accepted model updates, multi-page triage sampling, structured table → DuckDB layer

## Provenance

Originally built inside the user's Obsidian Learning vault as an experiment. Promoted to its own repo on 2026-05-08 to separate active project work (code + data) from general knowledge (tool guides, principles).
