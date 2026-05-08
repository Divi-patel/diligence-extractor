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
│   ├── tabular/              # Excel/CSV pipeline (planned)
│   └── profile/              # asset_profile.md assembler (planned)
├── docs/
│   ├── architecture.md       # PDF pipeline design
│   ├── asset_profile_schema.md  # design target — what good output looks like
│   ├── nuances.md            # 19 documented PDF failure modes
│   ├── findings/             # per-asset experiment results
│   └── plans/                # active + completed plans
├── data/                     # ◾ GITIGNORED — confidential source data rooms
└── outputs/                  # ◾ GITIGNORED — generated, per asset
    └── <asset>/
        ├── navigation.md     # catalog of the data room
        ├── extraction/
        │   ├── pdfs/         # markdown from PDF pipeline
        │   └── tabular/      # parquet from tabular pipeline (planned)
        └── asset_profile.md  # the deliverable
```

## Quick start

```bash
# install deps (markitdown, docling, pdfplumber)
pip install -r requirements.txt

# convert a single PDF or a folder
python scripts/pdf/pipeline.py /path/to/pdfs --out outputs/<asset>/extraction/pdfs
```

Outputs land in `outputs/<run_name>/` with a `manifest.json` summarizing each doc's triage / routing / convert / validate result.

## Where things live

- **Architecture & design:** [`docs/architecture.md`](docs/architecture.md)
- **Failure-mode catalog:** [`docs/nuances.md`](docs/nuances.md)
- **Active improvements roadmap:** [`docs/plans/improvements.md`](docs/plans/improvements.md)
- **Lockport experiment findings:** [`docs/findings/lockport/`](docs/findings/lockport/)

## Status

- Pipeline prototype: working
- Currently handles: native-text PDFs (markitdown for prose, docling for tables)
- Doesn't yet handle (planned, see improvements.md): scanned PDFs (OCR), data-integrity validation, multi-page triage sampling, structured table → DuckDB layer

## Provenance

Originally built inside the user's Obsidian Learning vault as an experiment. Promoted to its own repo on 2026-05-08 to separate active project work (code + data) from general knowledge (tool guides, principles).
