# Lockport LTSA Clause Review Findings

**Date:** 2026-05-27
**Scope:** Phase 4B clause-review package over the existing Lockport LTSA/O&M search snippets, targeted OCR snippets, OCR quality manifest, and Phase 4A contract-stack logic.
**Primary artifact:** `outputs/lockport/query_runs/ltsa/04b_clause_review/clause_review.md`

## Short Answer

Phase 4B produced a useful source-review queue, not final model-ready values.

The run generated 8 clause facts:

| Status | Facts |
|---|---:|
| `candidate_supported` | 6 |
| `not_found_in_current_surface` | 1 |
| `needs_source_page_review` | 1 |

The most important result is that NAES O&M term and fee clauses are now visible enough to review directly, while direct OEM LTSA/OEM CSA coverage remains a scoped non-finding in the current surface. That is not an absence conclusion.

## What The Review Queue Found

| Family | Current read | Model implication |
|---|---|---|
| `naes_om_term` | Candidate term / extension / termination language found, including Amendment 10 Section 8.1. | Review exact effective date, expiration, extension option, and termination mechanics before updating contract metadata. |
| `naes_om_fee` | Candidate management fee, reimbursable cost, billing, and fee language found, including base O&M agreement Section 7.3. | Supports an O&M operator cost layer, not automatically an OEM LTSA fixed-fee stream. |
| `oem_ltsa_direct_coverage` | No direct OEM LTSA/OEM CSA/turbine-service clause supported in current snippets. | Preserve OEM LTSA-shaped placeholders until direct turbine-service evidence is found or provided. |
| `major_maintenance_history` | HGP, hot-gas-path, inspection, and outage evidence found. | Useful for inspection history and timing; does not prove LTSA existence. |
| `steam_host_esa_terms` | GMCH/Delphi ESA snippets found. | Review source pages for steam-host counterparty, active steam-offtake terms, term, and obligations. |
| `commercial_false_positive_context` | CCI/CCES EMA, ISDA, CSA, guarantee context found. | Keep as commercial context and false-positive guardrail for OEM LTSA search. |
| `fee_magnitude_sources` | Invoice, trial-balance, and fee snippets found. | Useful source targets, but amounts require page-image or workbook validation. |
| `ocr_quality_guardrail` | OCR risk labels are present on key NAES O&M and ESA sources. | Downstream `gt_models` status should stay placeholder/review-needed until validated. |

## Why This Matters

This phase turns the earlier structural finding into a practical review queue. The reviewer no longer has to inspect the whole data room to answer the next model-facing questions. The first pages to review are:

- NAES Amendment 10 Section 8.1 for term, extension, expiration, and termination;
- NAES base O&M agreement Section 7.3 for fees and management-fee mechanics;
- GMCH/Delphi ESA pages for steam-host and active steam-offtake D2 gaps;
- HGP/outage reports for inspection history and maintenance scope;
- invoice and trial-balance snippets for fee magnitude cross-checks.

## Guardrails

- Do not treat NAES O&M fee evidence as OEM LTSA fee evidence without a direct turbine-service agreement.
- Do not treat GE/HGP inspection reports as proof that an OEM LTSA exists.
- Do not treat CCI/CCES `CSA` as OEM contractual service agreement evidence unless turbine-service coverage is explicit.
- Do not promote OCR-derived numbers to `real_reported` without source-page or workbook validation.

## Next Step

Phase 4C should be a small source-page validation pass over the highest-value candidates, starting with NAES Section 8.1 and Section 7.3. That pass should create validated evidence facts only for clauses that have been checked against the page image or workbook cell.
