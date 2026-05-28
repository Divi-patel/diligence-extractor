# Lockport LTSA Source Validation Findings

**Date:** 2026-05-27
**Scope:** Phase 4C validation over the Lockport LTSA/O&M clause-review package.
**Generated artifacts:** `outputs/lockport/query_runs/ltsa/04c_source_validation/source_review_queue.md`, `outputs/lockport/query_runs/ltsa/04c_source_validation/validated_facts.jsonl`, `outputs/lockport/query_runs/ltsa/04c_source_validation/validation_coverage.json`, `outputs/lockport/query_runs/ltsa/04c_source_validation/model_exports/ltsa_terms.yaml.validated_draft`, and `outputs/lockport/query_runs/ltsa/04c_source_validation/model_exports/capability_envelope_d2.validated_draft.md`.

## Why This Was Added

Phase 4B created a useful clause-review queue, but it still mixed three different evidence states:

- workbook rows that can be re-opened and validated directly;
- native PDF text references that can be source-text checked;
- OCR-heavy contract snippets that must stay source-page review-required.

Phase 4C separates those states before anything is allowed to influence downstream `gt_models` status.

## Current Lockport Run

The first run inspected 8 clause fact families:

| Validation status | Facts | Meaning |
|---|---:|---|
| `queued_for_source_page_review` | 3 | OCR-heavy or quality-labeled evidence; not model-ready. |
| `partially_validated_source_review_remaining` | 2 | Some workbook/native evidence validated, but OCR-heavy sources still block promotion. |
| `source_validated` | 2 | Native PDF text layer supports the source references; still review before model use. |
| `not_found_in_current_surface` | 1 | Direct OEM LTSA/OEM CSA remains a scoped non-finding. |

Source-validation rollup:

| Source validation | Count |
|---|---:|
| Workbook row validations | 60 validations, 30 unique rows |
| Native PDF source-text validations | 30 validations, 11 unique source/page sets |
| Source-page review-required refs | 41 |

## Key Findings

- NAES O&M term clauses remain page-review gated because the key sources are OCR/image-heavy amendments.
- NAES O&M fee evidence is partially validated: the contract fee clauses remain page-review gated, but trial-balance/incentive-fee workbook rows can now be tied to sheet, row, and cells.
- Direct OEM LTSA/OEM CSA remains not found in the current search surface. This is still not final absence.
- HGP and major-maintenance evidence is source-text verified from native PDFs.
- CCI/CCES commercial context is source-text verified and remains a false-positive guardrail, not OEM service evidence.
- GMCH/Delphi ESA evidence remains page-review gated because the key source is OCR/image-heavy.

## Model-Use Rule

No OCR-derived value should become `real_reported` in `gt_models` from this run alone.

The correct downstream treatment is:

- workbook-validated rows can support reviewed O&M/operator cost candidates;
- native PDF source-text hits can support reviewed non-numeric evidence and source targeting;
- OCR-heavy NAES O&M and ESA clauses remain `placeholder_until_source_review`;
- direct OEM LTSA/OEM CSA placeholders remain preserved until direct turbine-service evidence appears or a formal evidence-of-absence package is built.

## Next Review Priority

1. Open NAES O&M base agreement and amendments at the cited pages for Section 7.3 fee language and Section 8.1 term/extension language.
2. Review GMCH/Delphi ESA pages for current counterparty, steam-offtake terms, billing, term, and termination.
3. Decide how validated trial-balance rows map to O&M operator cost fields without collapsing them into OEM LTSA fixed-fee streams.
4. Keep the direct OEM LTSA/OEM CSA question open unless direct turbine-service documents are found or requested.
