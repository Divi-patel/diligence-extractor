# Lockport Output Map And Categorization

**Date:** 2026-05-27
**Scope:** checked-in snapshot of the generated Lockport navigator outputs.
**Generated source artifacts:** `outputs/lockport/catalog/`, `outputs/lockport/query_runs/ltsa/`, and `outputs/lockport/analytics/`.

## Why This Exists

`outputs/` is intentionally gitignored because it contains generated run artifacts and can point into confidential data-room files. That is correct, but it makes it easy to lose sight of what the current Lockport run contains when only checked-in docs are open.

This note is the checked-in map. It does not replace the generated files; it summarizes where to look and what the current categorization says.

## Current Output Structure

```text
outputs/lockport/
  catalog/
    files.jsonl
    navigation.md
    summary.json

  query_runs/
    ltsa/
      01_candidates/
      02_search_surface/
      03_ocr_unblock/
      03_quality/
      04a_contract_stack/
      04b_clause_review/
      04c_source_validation/
      04d_page_citations/
      search_index/

  analytics/
    daily_heat_rate/

  _legacy_flat_20260527/
```

The `_legacy_flat_20260527/` folder is a local archive of the first flat output layout. New scripts write the v2 query-run structure.

## Asset-Wide Catalog

Primary files:

| Artifact | Purpose |
|---|---|
| `outputs/lockport/catalog/files.jsonl` | One row per local/seller-index file, including seller path, local path, source class, topic tags, section, extension, size, and match status. |
| `outputs/lockport/catalog/summary.json` | Machine-readable catalog counts. |
| `outputs/lockport/catalog/navigation.md` | Human-readable data-room navigation report and LTSA/service candidate snapshot. |

Current catalog summary:

| Metric | Count |
|---|---:|
| Files cataloged | 1,092 |
| Seller folders | 45 |
| Matched local files | 1,092 |
| Match rate | 100.0% |
| Total size | 712.0 MB |

## Top Sections

| Section | Files |
|---|---:|
| Other | 817 |
| O&M Reports | 108 |
| Environmental | 51 |
| Real Estate (other than GM ESA) | 51 |
| Commercial Agreements | 47 |
| Financial Statements | 18 |

## Source Classes

| Source class | Files |
|---|---:|
| `operating_report` | 838 |
| `commercial_agreement` | 51 |
| `market_or_regulatory` | 49 |
| `real_estate` | 49 |
| `environmental` | 47 |
| `financial_statement` | 22 |
| `maintenance_report` | 11 |
| `unknown` | 25 |

## Topic Tags

| Topic tag | Files |
|---|---:|
| `gads` | 742 |
| `mor` | 70 |
| `environmental` | 30 |
| `service_om` | 27 |
| `major_maintenance` | 12 |
| `financial_evidence` | 12 |
| `commercial_context` | 11 |
| `dmnc_ucap` | 5 |

## Extensions

| Extension | Files |
|---|---:|
| `.xls` | 737 |
| `.pdf` | 319 |
| `.xlsx` | 21 |
| `.txt` | 7 |
| `.jpg` | 4 |
| `.csv` | 2 |
| `.msg` | 1 |
| `.doc` | 1 |

## LTSA/O&M Query Run

The Lockport LTSA/O&M investigation is stored as one query-run package:

```text
outputs/lockport/query_runs/ltsa/
```

| Folder | Phase | Purpose |
|---|---|---|
| `01_candidates/` | Phase 1 | Metadata-ranked LTSA/service candidates and focused target selection. |
| `02_search_surface/` | Phase 2 | Native PDF conversion, workbook profiling, and focused searchable surface report. |
| `03_ocr_unblock/` | Phase 3 | Targeted OCR for model-facing blocked/failed candidates. |
| `03_quality/` | Phase 3 quality | OCR quality labels for orientation, watermark/stamp, barcode/visual artifact, table, and numeric risks. |
| `04a_contract_stack/` | Phase 4A | Contract-stack assessment separating OEM LTSA/OEM CSA, NAES O&M, HGP/inspection, ESA, and commercial context layers. |
| `04b_clause_review/` | Phase 4B | Clause-review candidates and model review drafts. |
| `04c_source_validation/` | Phase 4C | Workbook row validation, native PDF text verification, and OCR/page-review queue. |
| `04d_page_citations/` | Phase 4D | Rendered page-image citation packet for review-gated PDF evidence. |
| `search_index/` | Phase 2/3 | Search snippets from native PDF, workbook, and OCR surfaces. |

## Current LTSA/O&M Review Status

| Area | Current status | Important caveat |
|---|---|---|
| NAES O&M operator layer | Supported by current search/OCR surface and review queue. | Key agreement clauses remain source-page review gated. |
| Direct OEM LTSA/OEM CSA | Not found in current surface. | This is not final evidence of absence. |
| GE/HGP major-maintenance history | Supported by native PDF text hits and page citations. | HGP reports are not proof of OEM LTSA coverage by themselves. |
| GMCH/Delphi ESA | Supported as a steam-host/steam-offtake target. | OCR/page review required before downstream model use. |
| CCI/CCES CSA/EMA/ISDA | Preserved as commercial context and false-positive guardrail. | `CSA` alone is not OEM service coverage. |
| Fee magnitude sources | Workbook rows and OCR snippets identified. | Numeric values require workbook/source-page review before promotion. |

## Phase 4D Page Citation Snapshot

Latest generated page-citation packet:

```text
outputs/lockport/query_runs/ltsa/04d_page_citations/page_review_packet.md
outputs/lockport/query_runs/ltsa/04d_page_citations/page_citations.jsonl
outputs/lockport/query_runs/ltsa/04d_page_citations/page_citation_coverage.json
outputs/lockport/query_runs/ltsa/04d_page_citations/rendered_pages/
```

Current counts:

| Metric | Count |
|---|---:|
| Page-citation rows | 71 |
| Unique PDF source files | 24 |
| Rendered page images | 120 |
| Exact native PDF page hits | 30 |
| Full short-document OCR packets | 20 |
| Estimated OCR page windows | 18 |
| Low-confidence fallbacks | 3 |

Every citation preserves seller ID, original seller path, local path, converted path, quality labels, snippet anchor, candidate values, page-selection method/confidence, and rendered page image paths.

## How To Regenerate

Run these in order from the repo root:

```bash
.venv/bin/python scripts/navigator/inventory.py lockport --data-root data --out outputs/lockport
.venv/bin/python scripts/navigator/search_surface.py lockport --query ltsa --scope focused --data-root data --out outputs/lockport
.venv/bin/python scripts/navigator/ocr_unblock.py lockport --query ltsa --scope targeted --out outputs/lockport
.venv/bin/python scripts/navigator/ocr_quality_audit.py lockport --query ltsa --out outputs/lockport
.venv/bin/python scripts/navigator/service_structure_assessment.py lockport --query ltsa --out outputs/lockport --gt-models-root /Users/divy/code/work/infrasure_git_codes/gt_models/data/assets/lockport
.venv/bin/python scripts/navigator/clause_review.py lockport --query ltsa --out outputs/lockport --gt-models-root /Users/divy/code/work/infrasure_git_codes/gt_models/data/assets/lockport
.venv/bin/python scripts/navigator/source_validation.py lockport --query ltsa --out outputs/lockport --gt-models-root /Users/divy/code/work/infrasure_git_codes/gt_models/data/assets/lockport
.venv/bin/python scripts/navigator/page_citations.py lockport --query ltsa --out outputs/lockport
```

Verification:

```bash
.venv/bin/python -m unittest discover -s tests
.venv/bin/python -m compileall scripts/navigator
git diff --check
git ls-files data outputs
```

`git ls-files data outputs` should return no tracked files.

## Next Practical Step

The system can pause here. The next work is not another broad automation phase. It is source-page review:

1. Review NAES O&M term and fee page packets.
2. Review GMCH/Delphi ESA page packets for steam-host/offtake terms.
3. Decide how accepted O&M operator cost facts should map to `gt_models`, without forcing them into OEM LTSA fields.
4. Create a human acceptance record before mutating any downstream model file.
