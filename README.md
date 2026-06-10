# diligence-extractor

Evidence-backed diligence data-room tooling for energy assets.

This repo turns proprietary seller data rooms into inspectable catalogs, targeted extraction packages, analytical notebooks, and eventually a source-backed `asset_profile.md`. The current acceptance case is Lockport, a gas thermal plant data room with PDFs, Excel workbooks, operating reports, contracts, and model-facing questions around LTSA/O&M, heat rate, service costs, and source provenance.

The project is intentionally not a generic chatbot. It is an evidence system first: every useful output should say where it came from, how reliable the extraction is, and what still needs human review.

## Public Repo Scope

This repository should contain:

- source code under `scripts/`,
- tests under `tests/`,
- methodology, plans, and checked-in findings under `docs/`,
- notebooks with outputs stripped under `notebooks/`.

This repository should not contain:

- proprietary source data rooms under `data/`,
- generated extraction outputs under `outputs/`,
- secrets, API keys, local environment files, or client deliverables.

`data/` and `outputs/` are gitignored on purpose. When generated output state matters, add a checked-in summary under `docs/findings/` instead of committing the output files.

## Start Here

| Need | Read |
|---|---|
| Understand the project map | [`docs/README.md`](docs/README.md) |
| Run the navigator | [`scripts/navigator/README.md`](scripts/navigator/README.md) |
| Run the PDF pipeline | [`scripts/pdf/README.md`](scripts/pdf/README.md) |
| Understand the navigator architecture | [`docs/navigator_architecture.md`](docs/navigator_architecture.md) |
| See the current Lockport output snapshot | [`docs/findings/lockport/09_lockport_output_map_and_categorization.md`](docs/findings/lockport/09_lockport_output_map_and_categorization.md) |
| Understand the notebook workflow | [`docs/notebook_methodology.md`](docs/notebook_methodology.md) and [`notebooks/README.md`](notebooks/README.md) |
| Resume the latest documented work session | [`docs/extra/tasks_history/`](docs/extra/tasks_history/) |

## What It Does

For a diligence data room, the repo supports four working layers today:

1. **PDF pipeline**: triage PDFs, route to the right converter, validate output, and write conversion manifests.
2. **Navigator**: inventory an asset data room, classify files, build focused query surfaces, run targeted OCR, label OCR quality, and produce source-review packages.
3. **Analytical notebooks**: answer model-input questions from structured seller files before hardening anything into scripts.
4. **Checked-in findings**: summarize important generated output states without committing confidential `outputs/` artifacts.

The intended end state is:

```text
data/<asset>/                         # gitignored seller data room
  PDFs, Excel, CSV, indexes
        |
        v
outputs/<asset>/                      # gitignored generated artifacts
  catalog/                            # asset-wide inventory and navigation
  query_runs/<query>/                 # one package per diligence question
  analytics/<analysis_slug>/          # notebook/model-input analyses
  evidence_store/                     # future accepted facts
  asset_profile.md                    # future final deliverable
```

## Current Status

| Area | Status | Entry points |
|---|---|---|
| PDF pipeline | Working prototype validated on Lockport PDFs | [`scripts/pdf/`](scripts/pdf/), [`docs/architecture.md`](docs/architecture.md) |
| Navigator inventory | Working for Lockport and Deal 2 seller indexes | [`scripts/navigator/inventory.py`](scripts/navigator/inventory.py) |
| Lockport LTSA/O&M query | Implemented through source-review page citations, Phase 4D | [`docs/plans/model_facing_diligence_navigator.md`](docs/plans/model_facing_diligence_navigator.md) |
| OCR quality and page review | Implemented for targeted Lockport LTSA/O&M candidates | [`docs/findings/lockport/08_ltsa_page_citation_packet.md`](docs/findings/lockport/08_ltsa_page_citation_packet.md) |
| Daily heat-rate analysis | Stage 1 + Stage 2 notebook complete | [`notebooks/daily_heat_rate_analysis.ipynb`](notebooks/daily_heat_rate_analysis.ipynb), [`docs/plans/daily_heat_rate_analysis.md`](docs/plans/daily_heat_rate_analysis.md) |
| Tabular pipeline | Planned, not implemented | [`scripts/tabular/README.md`](scripts/tabular/README.md), [`docs/tabular_data_inventory.md`](docs/tabular_data_inventory.md) |
| Profile assembler | Planned, not implemented | [`scripts/profile/README.md`](scripts/profile/README.md), [`docs/asset_profile_schema.md`](docs/asset_profile_schema.md) |

The next practical Lockport step is human source-page review of OCR-heavy NAES O&M and GMCH/Delphi ESA evidence before any downstream model values are accepted.

## Repo Layout

```text
diligence-extractor/
├── README.md
├── CLAUDE.md
├── requirements.txt
├── scripts/
│   ├── pdf/                 # PDF triage, conversion, validation, manifesting
│   ├── navigator/           # data-room inventory and query-run evidence packages
│   ├── tabular/             # planned Excel/CSV ingestion layer
│   └── profile/             # planned asset_profile.md assembler
├── notebooks/
│   └── daily_heat_rate_analysis.ipynb
├── docs/
│   ├── README.md            # documentation map
│   ├── architecture.md      # PDF pipeline design
│   ├── navigator_architecture.md
│   ├── asset_profile_schema.md
│   ├── findings/            # checked-in experiment findings and output summaries
│   ├── learning_logs/       # durable methodology notes
│   ├── plans/               # active and completed plans
│   ├── playbooks/           # domain-specific diligence playbooks
│   └── extra/tasks_history/ # session handoffs
├── tests/
├── data/                    # gitignored, confidential source files
└── outputs/                 # gitignored, generated artifacts
```

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Optional, but recommended before committing notebooks or opening notebooks locally:

```bash
pip install jupyter nbstripout
nbstripout --install
```

## Expected Local Data Layout

The scripts expect confidential source files to live locally under `data/<asset>/`, usually with a seller index workbook and the numbered data-room folders.

Example:

```text
data/
  lockport/
    index-....xlsx
    1 ...
    2 ...
    3 ...
```

Generated artifacts should go under `outputs/<asset>/`.

## Common Workflows

Run a PDF smoke test:

```bash
python scripts/pdf/pipeline.py /path/to/pdfs --out outputs/<asset>/analytics/pdf_smoke_test/pdf_extraction
```

Regenerate the Lockport LTSA/O&M navigator package:

```bash
.venv/bin/python scripts/navigator/inventory.py lockport --data-root data --out outputs/lockport
.venv/bin/python scripts/navigator/search_surface.py lockport --query ltsa --scope focused --data-root data --out outputs/lockport
.venv/bin/python scripts/navigator/ocr_unblock.py lockport --query ltsa --scope targeted --out outputs/lockport
.venv/bin/python scripts/navigator/ocr_quality_audit.py lockport --query ltsa --out outputs/lockport
.venv/bin/python scripts/navigator/service_structure_assessment.py lockport --query ltsa --out outputs/lockport --gt-models-root /path/to/gt_models/data/assets/lockport
.venv/bin/python scripts/navigator/clause_review.py lockport --query ltsa --out outputs/lockport --gt-models-root /path/to/gt_models/data/assets/lockport
.venv/bin/python scripts/navigator/source_validation.py lockport --query ltsa --out outputs/lockport --gt-models-root /path/to/gt_models/data/assets/lockport
.venv/bin/python scripts/navigator/page_citations.py lockport --query ltsa --out outputs/lockport
```

Open the daily heat-rate notebook:

```bash
jupyter notebook notebooks/daily_heat_rate_analysis.ipynb
```

Render a notebook to a shareable HTML file under gitignored `outputs/`:

```bash
python3 -m jupyter nbconvert \
  --to html --execute \
  --output-dir outputs/<asset>/reports/ \
  --output daily_heat_rate_analysis.html \
  notebooks/daily_heat_rate_analysis.ipynb
```

## Verification

Use these before pushing:

```bash
.venv/bin/python -m unittest discover -s tests
.venv/bin/python -m compileall scripts/navigator
git diff --check
git ls-files data outputs
```

`git ls-files data outputs` should print nothing. If it prints files, remove those files from the index before pushing.

## Important Boundaries

- Do not commit `data/` or `outputs/`.
- Do not promote OCR-derived values into model inputs without page/source review.
- Do not treat a current search non-finding as final evidence of absence unless coverage criteria are explicit.
- Do not write directly into downstream model repos from navigator scripts.
- Keep Lockport-specific findings in Lockport docs or generated outputs; promote only reusable concepts into the navigator backbone.

## Provenance

Originally built inside the user's Obsidian learning vault as a PDF-conversion experiment. Promoted to this repo on 2026-05-08 so active project work, code, tests, and checked-in findings could live separately from general notes.
