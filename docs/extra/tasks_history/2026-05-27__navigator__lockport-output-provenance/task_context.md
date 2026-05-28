# Task Context: Lockport Navigator Output And Provenance

**Date:** 2026-05-27
**Area:** navigator
**Slug:** lockport-output-provenance

## Objective

Build and document the Lockport model-facing diligence navigator through the LTSA/O&M source-review stage, then make the generated output structure understandable from checked-in docs.

The practical objective was to answer: where are the likely Lockport LTSA, O&M, service, invoice, trial-balance, HGP, and ESA sources, and how can a reviewer trace every candidate value back to the original data-room file and page?

## Background

The project started from a PDF conversion prototype. The user wanted a reusable diligence extractor and navigator, with Lockport LTSA/O&M as the first hard acceptance case because its outputs feed `gt_models`.

The key downstream constraint is that `gt_models` values need traceability:

```text
value + status + source + confidence
```

That means OCR/search snippets are not enough. The extractor has to carry original source locations, quality labels, and review status.

## Problems Encountered

1. The original output layout was too flat for multiple diligence questions.
2. Metadata could identify likely documents but could not prove agreement terms.
3. OCR outputs were useful for search but risky for numeric or clause extraction because of stamps, watermarks, barcode artifacts, image-heavy pages, and missing page boundaries.
4. NAES O&M evidence and OEM LTSA evidence are different contract layers and must not be collapsed into one either/or answer.
5. Generated `outputs/` artifacts are gitignored, so the current categorization was not visible when only checked-in docs were open.

## What We Fixed

1. Added the model-facing navigator plan and docs.
2. Implemented Phase 1 inventory/catalog generation for Lockport and Deal 2.
3. Implemented Phase 2 focused LTSA searchable surface for Lockport.
4. Implemented Phase 3 targeted OCR unblock and OCR quality audit.
5. Implemented Phase 4A contract-stack assessment.
6. Implemented Phase 4B clause-review package.
7. Implemented Phase 4C source validation for workbook rows and native PDF text hits.
8. Implemented Phase 4D page-citation packets for review-gated PDF evidence.
9. Reorganized generated outputs into a v2 query-run structure under `outputs/<asset>/query_runs/<query>/`.
10. Added learning logs for the generic diligence-extractor methodology.
11. Added a checked-in Lockport output map and categorization snapshot.
12. Created this task-history folder for end-of-session continuity.

## Files Touched

### Created

- `docs/discussions/`
- `docs/learning_logs/`
- `docs/navigator_architecture.md`
- `docs/plans/lockport_question_register.md`
- `docs/plans/model_facing_diligence_navigator.md`
- `docs/playbooks/gas_thermal_diligence.md`
- `docs/findings/lockport/04_ltsa_ocr_quality_audit.md`
- `docs/findings/lockport/05_ltsa_contract_stack_assessment.md`
- `docs/findings/lockport/06_ltsa_clause_review.md`
- `docs/findings/lockport/07_ltsa_source_validation.md`
- `docs/findings/lockport/08_ltsa_page_citation_packet.md`
- `docs/findings/lockport/09_lockport_output_map_and_categorization.md`
- `docs/extra/tasks_history/README.md`
- `docs/extra/tasks_history/2026-05-27__navigator__lockport-output-provenance/`
- `scripts/navigator/`
- `tests/`

### Modified

- `README.md`
- `CLAUDE.md`
- `docs/architecture.md`
- `docs/findings/README.md`
- `docs/plans/framework_north_star.md`
- `docs/plans/improvements.md`
- `scripts/profile/README.md`

Some files shown in `git status` were touched by earlier same-session work and should not be reverted.

### Generated But Not Tracked

- `outputs/lockport/catalog/`
- `outputs/lockport/query_runs/ltsa/`
- `outputs/lockport/analytics/`
- `outputs/deal_2/catalog/`

`data/` and `outputs/` remain gitignored.

## Current Status

- [x] Lockport catalog has 1,092 files, 45 seller folders, and 100% local matching.
- [x] Deal 2 catalog was generated with 100% local matching.
- [x] Lockport LTSA/O&M query-run exists through Phase 4D.
- [x] Page-citation packet preserves original seller paths, local paths, snippet anchors, candidate values, quality labels, and page-selection confidence.
- [x] Docs now explain the output layout and current Lockport categorization.
- [x] Unit tests and compile checks passed.
- [x] `git diff --check` passed.
- [x] `git ls-files data outputs` returned no tracked files.

## Next Steps

1. Human-review the Phase 4D page packets for NAES O&M and GMCH/Delphi ESA.
2. Record accepted/rejected source-page values in a new review artifact.
3. Decide how accepted O&M operator cost evidence maps to `gt_models` without forcing it into OEM LTSA fields.
4. Start Phase 5 tabular model inputs only after the source-page review loop is explicit.
