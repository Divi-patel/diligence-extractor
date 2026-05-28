# Gas Thermal Diligence Playbook

> **Status:** Phase 0 seed.
>
> **Scope:** gas-fired thermal plants, especially CCGT/cogen assets. Lockport is the first acceptance case, but this document should remain asset-class-specific rather than Lockport-specific.

This playbook defines the domain layer that sits above the reusable navigator backbone. It tells the navigator what gas thermal diligence questions matter, which document classes are likely sources, and how to interpret metadata before deeper extraction.

For generic diligence-extractor methodology, use [`../learning_logs/`](../learning_logs/). This playbook should stay gas-thermal-specific; questionnaire design, evidence-backbone concepts, RAG/tooling boundaries, and OCR failure-mode lessons belong in the learning logs.

## Canonical Questions

| Question | Why it matters | Likely source classes |
|---|---|---|
| Does the plant have an LTSA or similar long-term OEM/service agreement? | Drives fixed fees, major maintenance reserves, outage coverage, heat-rate guarantees, and model cost streams. | Commercial agreements, O&M agreements, invoices, trial balances, major-maintenance reports |
| What O&M agreement governs day-to-day operations? | Separates operator base fee and incentive fee from OEM service coverage. | O&M agreement, amendments, incentive fee calculations |
| What heat rate should the model use by operating mode? | Dispatch economics depend on observed mode-specific heat rate, not generic fleet defaults. | MOR Excel/PDF, CEMS, GADS |
| What DHTS or steam-host obligation exists? | Cogen steam obligations can create must-run behavior. | MOR, steam/ESA agreements, host invoices |
| What ICAP/DMNC/UCAP capacity should be modeled? | Capacity revenue and accredited capacity can materially change economics. | DMNC tests, UCAP files, NYISO forms |
| Which data-room documents support capability-envelope duties? | Capability claims such as cogen, must-run, frequency regulation, capacity-firm, or LTSA-constrained operation need source-backed status. | Commercial agreements, regulatory filings, market/ISO documents, MOR, invoices |
| What forced-outage or EFORd assumption is supported? | Reliability drives capacity accreditation, maintenance reserves, and risk flags. | GADS rollups, GADS event data, outage reports |
| What environmental constraints affect dispatch? | Air permits, water permits, oil limits, and emissions caps can constrain operations. | Title V, DMR, CEMS, NOVs, GHG reports |
| What major maintenance history is visible? | HGP/CI/MI timing affects near-term CapEx and reserve assumptions. | Inspection reports, outage reports, invoices, run-time files |

## Source Classes

| Source class | Examples | Notes |
|---|---|---|
| `commercial_agreement` | EMA, CSA, ISDA, LGIA, guarantees, O&M agreement | Contract terms need page/clause evidence in later phases. |
| `financial_statement` | Audited FS, monthly invoices, trial balances | Useful for actual fee streams and OpEx, not just accounting summaries. |
| `operating_report` | Monthly operating reports, daily logs, run-time files | Often holds observed heat rate, DHTS, starts, and generation. |
| `maintenance_report` | HGP, major inspection, outage reports, transformer reports | Helps infer major-maintenance cadence and recent condition. |
| `environmental` | DMR, CEMS, Title V, GHG, NOV, wastewater | Often scanned; may need targeted OCR. |
| `market_or_regulatory` | GADS, DMNC, UCAP, NERC, FERC, NYISO, gas history | Bridges physical plant to market/model inputs. |
| `real_estate` | Deeds, leases, title, easements, mortgages | Usually lower priority for model fields but important for diligence risk. |

## LTSA Metadata Rules

Phase 1 metadata search should rank candidates using these tag families:

| Tag | Metadata terms |
|---|---|
| `ltsa_direct` | `LTSA`, `long-term service`, `contractual service`, `OEM service`, `turbine service` |
| `service_om` | `O&M`, `OMA`, `operations and maintenance`, `maintenance agreement`, `NAES` |
| `financial_evidence` | `trial balance`, `invoice`, `monthly TB`, `fixed fee`, `EOH`, `equivalent operating hours` |
| `major_maintenance` | `HGP`, `hot gas path`, `major inspection`, `combustion inspection`, `outage report` |
| `commercial_context` | `CSA`, `EMA`, `ISDA`, `energy management`, `guarantee` |

Interpretation discipline:

- No direct metadata hit is not evidence of absence.
- O&M agreements are not automatically OEM LTSAs.
- Commercial CSAs/EMAs can be false positives for service-agreement searches.
- Trial balances and invoices can reveal service-fee streams even when a contract is absent or renamed.
- A useful LTSA answer must distinguish `yes`, `no`, `unclear`, `not_found`, `not_extracted`, and `blocked_by_ocr`.

## Model Field Mapping

The first target model export is `gt_models/data/assets/lockport/ltsa_terms.yaml`. The gas thermal playbook should eventually support these fact families:

- `fixed_fee`
- `eoh_reserve`
- `inspection_ci`
- `inspection_mi`
- `start_overage`
- `availability_penalty`
- `hr_penalty`
- `forced_outage_coverage`
- `contract_metadata`

The second target model surface is `gt_models/data/assets/lockport/capability_envelope.yaml`, specifically the D2 gaps that require data-room evidence rather than public open-data checks. For gas thermal assets, the recurring D2 capability fact families are:

- steam-host status and active steam-offtake obligations;
- PURPA/QF or other regulatory documents present in the room;
- ICAP/UCAP/DMNC or capacity commitment documents present in the room;
- LTSA/O&M/service agreement constraints on starts, EOH, outages, inspection cadence, or maintenance coverage;
- evidence that a capability question belongs to D1 open-data verification rather than D2 data-room extraction.

Phase 1 only identifies candidate documents for these fields. Phase 2 makes the highest-value targets searchable. Phase 3/4 should produce facts, unresolved statuses, and draft model mappings.

## Phase 2 Search Families

Phase 2 expands the metadata tags into content-search families. These are intentionally broad; the output is a review surface, not final evidence.

| Family | Search terms |
|---|---|
| `ltsa_direct` | `LTSA`, `long-term service`, `contractual service`, `OEM service`, `turbine service` |
| `service_om` | `NAES`, `O&M`, `OMA`, `operations and maintenance`, `maintenance agreement` |
| `commercial_context` | `CSA`, `EMA`, `ISDA`, `energy management`, `guarantee` |
| `financial_evidence` | `trial balance`, `invoice`, `monthly TB`, `fixed fee`, `EOH`, `equivalent operating hours` |
| `major_maintenance` | `HGP`, `hot gas path`, `major inspection`, `combustion inspection`, `outage report` |
| `performance_guarantee` | `heat rate guarantee`, `availability guarantee`, `availability penalty`, `liquidated damages` |

Search-family hits should be interpreted as candidate evidence. They become facts only after source review, page/sheet citation, and conflict checks.

## Phase 3 OCR Priority

Targeted OCR should follow model-facing priority rather than data-room order:

1. NAES/O&M base agreement and amendments.
2. Steam-host, ESA, GM, GMCH, or DHTS-related agreements.
3. CCI/CCES commercial context such as EMA, CSA, and ISDA documents.
4. Trial-balance and invoice evidence for recurring service fees, fixed fees, EOH, inspections, and maintenance.
5. HGP, major inspection, outage, and run-time evidence.
6. ICAP, UCAP, DMNC, or capacity-commitment evidence.

Large low-priority files can be skipped by page budget if the unblock report records the skip. The useful statuses before Phase 4 are `ocr_converted`, `ocr_converted_review`, `ocr_failed`, `skipped_page_limit`, `skipped_total_page_budget`, `not_found`, `blocked`, and `belongs_to_D1`.

## Phase 3 OCR Quality Labels

OCR is a search unlock, not a fact guarantee. Before Phase 4 assessment, OCR outputs should carry quality labels that tell the analyst what kind of source-page review is required.

| Label | Meaning | Phase 4 handling |
|---|---|---|
| `orientation_review` | Landscape, mixed-orientation, or rotated pages may affect reading order. | Use OCR for search only; route tables or rotated pages to layout-aware extraction before facts. |
| `watermark_bleed_risk` | Confidential stamp/watermark text appears in the OCR layer or table cells. | Review clauses and tables against the page image. |
| `watermark_only_risk` | Output appears to contain little beyond watermark/stamp text. | Treat as blocked evidence until rerun with a better OCR path or manual review. |
| `stamp_or_barcode_review` | Signatures, seals, red confidential stamps, barcode labels, or handwritten marks may be image-only. | Inspect page images for non-text evidence; do not assume OCR captured status marks. |
| `table_layout_review` | Wide tables, long lines, or column-count drift make row structure unreliable. | Do not ingest as structured data without a table-specific extractor. |
| `numeric_integrity_review` | Numeric/table values may be affected by OCR, layout, or watermark contamination. | Verify every model-facing number against the source page or workbook. |
| `small_ocr_output_review` | Short scanned contracts may fail generic size checks despite being searchable. | Side-by-side review required before clause extraction. |

For Lockport Phase 3, these labels are generated by:

```bash
.venv/bin/python scripts/navigator/ocr_quality_audit.py lockport --query ltsa --out outputs/lockport
```

## Phase 4A Contract Stack Rules

The gas thermal service assessment must not treat LTSA and O&M as mutually exclusive. The domain rule from the `gt_models` learning logs is:

```text
OEM LTSA protects the turbine; O&M operator runs the plant.
```

Use the `gt_models` learning logs as domain context, not source evidence:

- `gt_models/docs/learning_logs/basics/13_operating_model_oem_ltsa_vs_om.md`
- `gt_models/docs/learning_logs/basics/08_ltsa_and_service_contracts.md`
- `gt_models/docs/learning_logs/basics/03_eoh_and_starts.md`
- `gt_models/docs/learning_logs/basics/06_outages_availability_and_ltsa.md`

Contract-stack layers:

| Layer | What counts | What does not count by itself |
|---|---|---|
| `oem_ltsa_or_oem_csa` | Direct turbine-service coverage: LTSA, long-term service agreement, contractual service agreement, OEM service, EOH, CI/MI, start limits, performance guarantees, covered parts. | Commercial `CSA`/ISDA/EMA without turbine-service coverage. |
| `third_party_om_operator` | NAES or other operator O&M agreement, amendments, management fee, reimbursable cost, incentive, term, operator duties. | OEM major-maintenance coverage unless stated in the O&M agreement. |
| `major_maintenance_or_inspection` | GE/General Electric HGP, hot-gas-path, borescope, combustion inspection, outage reports, run-time since outage evidence. | Proof that an OEM LTSA exists. |
| `steam_host_or_esa` | Delphi/GM/GMCH ESA, steam delivery, active steam-offtake terms, stand-by boiler agreements, host obligations. | General O&M or market agreements. |
| `energy_management_or_credit_support` | CCI/CCES EMA, ISDA, guarantee, credit support annex, commodity/energy management terms. | OEM contractual service agreement unless turbine coverage is explicit. |
| `other_service_contract` | Invoices, trial balances, tax/water/service documents, and miscellaneous maintenance support. | Model-ready numeric evidence without source-page or workbook review. |

Phase 4A produces an assessment, not final extracted facts:

```bash
.venv/bin/python scripts/navigator/service_structure_assessment.py lockport --query ltsa --out outputs/lockport --gt-models-root /Users/divy/code/work/infrasure_git_codes/gt_models/data/assets/lockport
```

## Phase 4B Clause Review Rules

Phase 4B groups clause candidates for review. It still does not make OCR-derived numbers model-ready.

First gas-thermal clause families:

| Family | Layer | Review purpose |
|---|---|---|
| `naes_om_term` | `third_party_om_operator` | Term, extension, expiration, effective date, and termination language. |
| `naes_om_fee` | `third_party_om_operator` | Management fee, reimbursable cost, incentive, compensation, billing, and schedule references. |
| `oem_ltsa_direct_coverage` | `oem_ltsa_or_oem_csa` | Direct turbine-service coverage, EOH, CI/MI, start limits, performance guarantees, covered parts. |
| `major_maintenance_history` | `major_maintenance_or_inspection` | HGP, hot-gas-path, borescope, inspection, outage history, replacement scope, and unit/date review. |
| `steam_host_esa_terms` | `steam_host_or_esa` | GM/Delphi/GMCH ESA, steam delivery, active steam-offtake terms, and host/cogen obligations. |
| `commercial_false_positive_context` | `energy_management_or_credit_support` | CCI/CCES EMA, ISDA, CSA, guarantee, and credit-support context that should not be counted as OEM service proof. |
| `fee_magnitude_sources` | `other_service_contract` | Invoices, trial balances, and fee snippets that require workbook or page-image validation. |

The command is:

```bash
.venv/bin/python scripts/navigator/clause_review.py lockport --query ltsa --out outputs/lockport --gt-models-root /Users/divy/code/work/infrasure_git_codes/gt_models/data/assets/lockport
```

All source-backed Phase 4B facts should carry `requires_source_page_review=true` until the cited page or workbook cell has been checked. Numeric values with `numeric_integrity_review`, `table_layout_review`, watermark/stamp labels, or OCR review labels should remain placeholders in downstream model files.

## Phase 4C Source Validation Rules

Phase 4C validates source references where deterministic checks are possible. It still does not make a downstream model update by itself.

Use three evidence states:

| Evidence state | Meaning | Downstream treatment |
|---|---|---|
| Workbook row validated | The workbook was reopened and the cited sheet/row/cells matched the search snippet. | Candidate can move to analyst review for model mapping. |
| Native PDF text verified | The local PDF text layer contains the matched terms and page hits. | Good source target, but page review may still be needed for final numeric/stamp/signature use. |
| Source-page review required | The evidence came from OCR, image-heavy pages, watermark/stamp risk, or page-image-only documents. | Keep `placeholder_until_source_review`. |

For gas thermal LTSA/O&M work, this means trial-balance and incentive-fee workbook rows can validate O&M cost candidates, while scanned NAES O&M clauses and GMCH/Delphi ESA clauses stay review-gated until the page images are checked.

## Phase 4D Page Citation Rules

Phase 4D turns the source-review queue into a page-citation packet. It is mainly a reviewer workflow layer.

Use these rules for gas thermal contract work:

| Citation state | Meaning | Downstream treatment |
|---|---|---|
| Exact native PDF page hit | `pdfplumber` found the matched terms on the cited source page. | Strong source target; still visually review before final numeric/signature/stamp use. |
| Full short OCR document | The OCR source is short enough to render every page. | Review all pages; do not infer exact page precision from OCR text. |
| Estimated OCR page window | OCR markdown snippet location was mapped back to an approximate page window. | Useful review aid only; keep `placeholder_until_source_review`. |
| Low-confidence fallback | The snippet could not be located in OCR markdown or page count/conversion was incomplete. | Open the original PDF manually before relying on the value. |

Every page citation should preserve the seller ID, original seller path, local file path, converted OCR/native path, quality labels, snippet anchor, candidate values, and page-selection confidence. This is especially important for NAES O&M amendments, GMCH/Delphi ESA evidence, and any fee or term language affected by stamps, watermarks, barcode labels, or table layout.
