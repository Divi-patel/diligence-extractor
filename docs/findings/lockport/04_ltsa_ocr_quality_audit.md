# Lockport LTSA OCR Quality Audit Findings

**Date:** 2026-05-26
**Scope:** Phase 3 targeted OCR outputs for the Lockport LTSA/O&M search surface.
**Generated artifacts:** `outputs/lockport/query_runs/ltsa/03_quality/ocr_quality_manifest.jsonl`, `outputs/lockport/query_runs/ltsa/03_quality/ocr_quality_summary.md`, and `outputs/lockport/query_runs/ltsa/03_quality/ocr_quality_audit.md`.

## Why This Was Added

Earlier Lockport PDF experiments showed that OCR and PDF extraction failures are often not simple "empty output" failures. They can look successful while losing important non-text evidence or corrupting table values. The most important prior lessons were:

- page orientation and landscape tables affect OCR reading order;
- "Confidential" stamps and watermarks can appear as text overlays or image artifacts;
- scanned PDFs can produce watermark-only text, which is non-empty but useless;
- watermark letters can enter table cells and numeric values;
- signatures, red stamps, barcode labels, seals, and handwritten marks may be invisible to text extraction.

The new audit makes those lessons explicit for every targeted OCR document before Phase 4 LTSA assessment.

## Current Lockport Audit Result

The first run audited 44 OCR-manifest rows:

| Finding | Count | Interpretation |
|---|---:|---|
| `stamp_or_barcode_review` | 44 | Every targeted OCR document needs page-image review for non-text marks before relying on status/signature evidence. |
| `visual_artifact_review` | 44 | OCR text may omit signatures, stamps, seals, barcode labels, or handwritten marks. |
| `watermark_bleed_risk` | 25 | Confidential stamp/watermark text enters OCR output or tables. |
| `table_layout_review` | 20 | Wide tables, long lines, or column drift make table structure unsafe. |
| `small_ocr_output_review` | 14 | Mostly short scanned contracts/amendments that are searchable but need side-by-side review. |
| `numeric_integrity_review` | 8 | Trial-balance, outage, and inspection tables are search-only until verified against page images. |
| `orientation_review` | 5 | Landscape or mixed-orientation files require layout-aware review. |
| `watermark_only_risk` | 4 | OCR output should not be treated as evidence without rerun/manual review. |

High-priority review items include:

- `D-1479`, `D-1480`, `D-1471`: trial-balance PDFs. Useful for finding NAES/fee lines, not safe for numeric ingestion from OCR markdown.
- `D-218`: Unit 2 HGP outage report. Useful for major-maintenance search, but has orientation/table-layout risk.
- `D-185`, `D-186`, `D-183`, `D-184`: GMCH exhibit files with watermark-only or near-watermark-only OCR output.
- `D-571`, `D-565`: high-page historical HGP/major files still skipped by OCR page budget.

## Phase 4 Rule

Use OCR text as a search surface, not as model-ready evidence. For Lockport LTSA/service assessment:

- contracts and amendments can be searched for O&M, term, fee, and amendment clauses;
- signatures, stamps, barcodes, seals, and handwritten marks require page-image review;
- trial-balance, invoice, outage, and inspection numbers require source-page or workbook verification;
- `watermark_only_risk` remains blocked evidence even if the OCR command completed;
- no LTSA absence conclusion should be made from OCR/search alone.

The reusable command is:

```bash
.venv/bin/python scripts/navigator/ocr_quality_audit.py lockport --query ltsa --out outputs/lockport
```
