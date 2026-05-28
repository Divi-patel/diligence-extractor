# Lockport LTSA Contract-Stack Assessment Findings

**Date:** 2026-05-27
**Scope:** Phase 4A assessment over the existing Lockport LTSA/O&M search surface, targeted OCR snippets, and OCR quality manifest.
**Generated artifacts:** `outputs/lockport/query_runs/ltsa/04a_contract_stack/contract_stack_assessment.md`, `outputs/lockport/query_runs/ltsa/04a_contract_stack/service_findings.jsonl`, `outputs/lockport/query_runs/ltsa/04a_contract_stack/source_coverage.json`, `outputs/lockport/query_runs/ltsa/04a_contract_stack/model_exports/ltsa_terms.yaml.draft`, and `outputs/lockport/query_runs/ltsa/04a_contract_stack/model_exports/capability_envelope_d2_findings.md`.

## Why This Was Added

The downstream `gt_models` consumer made the important correction that the question is not "OEM LTSA or O&M?" A gas plant can have both. The contract stack needs separate layers because the model impact is different:

- an OEM LTSA/OEM CSA protects turbine economics and may drive EOH, CI/MI, start overage, availability, heat-rate, and outage-coverage streams;
- a NAES-style O&M agreement governs plant operation, management fee, reimbursable cost, incentives, operator duties, and term;
- HGP/inspection reports support major-maintenance history but do not prove an OEM LTSA exists;
- CCI/CCES CSA, ISDA, and EMA documents are commercial or credit-support context unless they explicitly provide turbine-service coverage;
- Delphi/GM/GMCH ESA evidence maps to steam-host and active steam-offtake capability-envelope gaps.

## Current Structural Read

| Layer | Phase 4A read | Model implication |
|---|---|---|
| NAES O&M operator | Supported | Treat as an O&M operator layer; do not collapse into OEM LTSA fields without clause review. |
| Direct OEM LTSA/OEM CSA | Not supported by current search surface | Do not replace OEM LTSA-shaped placeholders yet; this is a scoped non-finding, not final absence. |
| GE/HGP major-maintenance | Supported | Supports inspection/outage history and timing, not LTSA existence by itself. |
| Delphi/GM/GMCH ESA | Supported | Feeds steam-host and active steam-offtake D2 capability-envelope review. |
| CCI/CCES commercial context | Supported | Treat CSA/ISDA/EMA as commercial/credit support unless turbine-service coverage is explicit. |
| Fee magnitudes | Needs review | Trial-balance, invoice, and OCRed fee snippets are source targets, not model-ready values. |

## Guardrails

- OCR quality labels propagate into `ltsa_service_findings.jsonl`.
- Any finding with `image_heavy_pdf`, `watermark_bleed_risk`, `signature_or_stamp_image_review`, `stamp_or_barcode_review`, `table_layout_review`, `visual_artifact_review`, `small_ocr_output_review`, or `numeric_integrity_review` should remain placeholder or needs-review until source-page/workbook validation.
- The generated `ltsa_terms.yaml.draft` is a review artifact only. It does not mutate `gt_models`.

## Next Extraction Priority

1. Review NAES O&M base agreement and amendments for management fee, reimbursable cost, incentive, term, extension, and termination clauses.
2. Search/request direct OEM LTSA/OEM CSA/turbine-service agreement evidence before replacing OEM-shaped placeholder streams.
3. Validate HGP/outage timing and inspection scope from source pages.
4. Validate invoice and trial-balance magnitudes from source pages or workbooks.
5. Review Delphi/GMCH ESA pages for steam-host counterparty, active steam-offtake terms, quantities, hours, and force majeure.
