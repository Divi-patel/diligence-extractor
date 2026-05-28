# Lockport LTSA Page Citation Packet Findings

**Date:** 2026-05-27
**Scope:** Phase 4D page-image citation layer over the Lockport LTSA/O&M source-validation package.
**Generated artifacts:** `outputs/lockport/query_runs/ltsa/04d_page_citations/page_review_packet.md`, `outputs/lockport/query_runs/ltsa/04d_page_citations/page_citations.jsonl`, `outputs/lockport/query_runs/ltsa/04d_page_citations/page_citation_coverage.json`, and `outputs/lockport/query_runs/ltsa/04d_page_citations/rendered_pages/`.

## Why This Was Added

Phase 4C told us which evidence was workbook-validated, source-text verified, or still source-page gated. The remaining gap was practical provenance: a reviewer needs to jump from a finding to the original data-room file and the candidate source pages without trusting OCR text alone.

Phase 4D adds that review packet. It is deliberately conservative:

- native PDF text hits use exact page hits;
- short OCR documents render every page;
- longer OCR documents use estimated page windows when the OCR snippet can be located;
- low-confidence fallbacks are labeled as fallbacks, not exact citations.

## Current Lockport Run

The first run produced:

| Metric | Count |
|---|---:|
| Page-citation rows | 71 |
| Unique PDF source files | 24 |
| Rendered page images | 120 |

Page-selection methods:

| Method | Count | Meaning |
|---|---:|---|
| `exact_native_text_page_hits` | 30 | Native PDF text layer provided exact page hits. |
| `full_short_document` | 20 | OCR source was short enough to render all pages. |
| `estimated_from_ocr_markdown_position` | 18 | OCR markdown snippet position was mapped to an estimated page window. |
| low-confidence first-page fallback | 3 | Snippet/page mapping was not reliable enough for a targeted window. |

Confidence labels:

| Confidence | Count |
|---|---:|
| `HIGH` | 50 |
| `MEDIUM` | 18 |
| `LOW` | 3 |

## What Each Citation Preserves

Each citation row includes:

- seller ID;
- seller original path;
- local file path;
- converted OCR/native markdown path, where available;
- source status from Phase 4C;
- page-selection method and confidence;
- rendered page image paths;
- candidate values;
- OCR quality labels;
- snippet anchor that caused the citation.

This is the minimum provenance needed before any OCR-derived clause or number can be promoted into `gt_models`.

## Model-Use Rule

The page packet improves reviewability; it does not make values model-ready by itself.

Use it this way:

- OCR-derived NAES O&M and GMCH/Delphi ESA values remain `placeholder_until_source_review`.
- Native PDF page hits are strong source targets, but final numeric or signature/stamp-sensitive values still need visual review.
- Estimated OCR page windows must be treated as review aids only.
- Low-confidence fallbacks require opening the original PDF manually.

## Next Review Priority

1. Review NAES O&M agreement and amendment page packets for term, extension, termination, management fee, reimbursable cost, and incentive language.
2. Review GMCH/Delphi ESA page packets for steam-host counterparty, active steam-offtake terms, billing, term, and termination.
3. Use exact HGP/inspection native-PDF page hits as source targets for major-maintenance history.
4. Record human-accepted values separately instead of editing OCR markdown or generated citation artifacts.
