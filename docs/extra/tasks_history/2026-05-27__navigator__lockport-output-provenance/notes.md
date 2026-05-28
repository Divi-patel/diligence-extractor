# Notes: Lockport Navigator Output And Provenance

## High-Level Timeline

1. Started with a need to recap and formalize the model-facing diligence navigator.
2. Created discussion docs for use-case-first vs industry-first extraction.
3. Created a Phase 0/1 plan and implemented asset cataloging.
4. Built focused LTSA/O&M search surface for Lockport.
5. Added targeted OCR unblock and OCR quality audit after reviewing real-world OCR risks.
6. Reframed LTSA/O&M as a contract-stack assessment after `gt_models` feedback.
7. Added learning logs for the generic diligence-extractor methodology.
8. Reorganized generated output layout into a v2 query-run structure.
9. Added source validation and page-citation layers to make provenance reviewable.
10. Added checked-in output map and task-history docs.

## Important Metrics

### Lockport Catalog

- Files cataloged: 1,092
- Seller folders: 45
- Matched local files: 1,092
- Match rate: 100.0%
- Total size: 712.0 MB

Top sections:

- Other: 817
- O&M Reports: 108
- Environmental: 51
- Real Estate: 51
- Commercial Agreements: 47
- Financial Statements: 18

Source classes:

- `operating_report`: 838
- `commercial_agreement`: 51
- `market_or_regulatory`: 49
- `real_estate`: 49
- `environmental`: 47
- `financial_statement`: 22
- `maintenance_report`: 11
- `unknown`: 25

### Phase 4C Source Validation

- Validated fact-family rows: 8
- Workbook row validations: 60 validations, 30 unique rows
- Native PDF source-text validations: 30
- Source-page review-required refs: 41

Fact statuses:

- `queued_for_source_page_review`: 3
- `partially_validated_source_review_remaining`: 2
- `source_validated`: 2
- `not_found_in_current_surface`: 1

### Phase 4D Page Citations

- Page-citation rows: 71
- Unique PDF source files: 24
- Rendered page images: 120
- `exact_native_text_page_hits`: 30
- `full_short_document`: 20
- `estimated_from_ocr_markdown_position`: 18
- low-confidence first-page fallbacks: 3

## Commands Used

Inventory:

```bash
.venv/bin/python scripts/navigator/inventory.py lockport --data-root data --out outputs/lockport
.venv/bin/python scripts/navigator/inventory.py deal_2 --data-root data --out outputs/deal_2
```

Focused search:

```bash
.venv/bin/python scripts/navigator/search_surface.py lockport --query ltsa --scope focused --data-root data --out outputs/lockport
```

OCR and quality:

```bash
.venv/bin/python scripts/navigator/ocr_unblock.py lockport --query ltsa --scope targeted --out outputs/lockport
.venv/bin/python scripts/navigator/ocr_quality_audit.py lockport --query ltsa --out outputs/lockport
```

Contract stack and clause review:

```bash
.venv/bin/python scripts/navigator/service_structure_assessment.py lockport --query ltsa --out outputs/lockport --gt-models-root /Users/divy/code/work/infrasure_git_codes/gt_models/data/assets/lockport
.venv/bin/python scripts/navigator/clause_review.py lockport --query ltsa --out outputs/lockport --gt-models-root /Users/divy/code/work/infrasure_git_codes/gt_models/data/assets/lockport
```

Source validation and page citations:

```bash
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

The final verification passed, and `git ls-files data outputs` returned no tracked generated artifacts.

## Key Implementation Details

- `scripts/navigator/output_layout.py` centralizes the v2 output structure.
- `scripts/navigator/inventory.py` parses seller indexes, normalizes seller/local paths, and classifies files.
- `scripts/navigator/search_surface.py` builds the focused LTSA searchable surface.
- `scripts/navigator/ocr_unblock.py` runs targeted OCR only on selected model-facing blockers.
- `scripts/navigator/ocr_quality_audit.py` labels OCR risk before fact extraction.
- `scripts/navigator/service_structure_assessment.py` produces contract-stack findings.
- `scripts/navigator/clause_review.py` groups clause candidates and model review drafts.
- `scripts/navigator/source_validation.py` reopens workbook rows and verifies native PDF text hits.
- `scripts/navigator/page_citations.py` renders page-image packets for PDF source review.

## Key Insights

1. A diligence extractor should be an evidence system before it is a chat system.
2. The middle path is use-case-first with a reusable backbone: Lockport is the acceptance case, not the architecture.
3. OEM LTSA and third-party O&M are separate layers and can coexist.
4. Searchable OCR is not model-ready evidence.
5. Page citations need confidence labels because OCR markdown often lacks reliable page boundaries.
6. Checked-in docs are needed to make gitignored generated outputs understandable later.

## Known Remaining Issues

- No human source-page acceptance artifact exists yet.
- No final `facts.jsonl` evidence-store schema exists yet.
- No direct `gt_models` mutation should happen until source review is recorded.
- Direct OEM LTSA/OEM CSA remains a scoped non-finding, not final absence.
- Broad full-room OCR and full workbook ingestion are still future work.
