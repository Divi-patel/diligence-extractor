# Plan: Model-Facing Diligence Navigator

**Status:** active planning
**Created:** 2026-05-26
**Audience:** future-self, Codex, analysts using the data room, and the `gt_models` workflow

## Implementation Status

- **Phase 0 seed complete:** Lockport question register at [`lockport_question_register.md`](./lockport_question_register.md), gas thermal playbook at [`../playbooks/gas_thermal_diligence.md`](../playbooks/gas_thermal_diligence.md), navigator architecture boundary at [`../navigator_architecture.md`](../navigator_architecture.md).
- **Phase 1 inventory complete:** `scripts/navigator/inventory.py` builds seller-index catalogs, navigation reports, and metadata-only LTSA candidate reports.
- **Phase 2 focused search surface implemented:** `scripts/navigator/search_surface.py` selects focused LTSA targets, converts native PDFs, records scanned/encrypted blocks, profiles candidate workbooks, and writes searchable snippets.
- **Phase 3 targeted OCR unblock implemented:** `scripts/navigator/ocr_unblock.py` selects model-facing blocked/failed LTSA candidates, runs local docling/RapidOCR OCR on CPU, writes OCR snippets, and reports remaining OCR/page-budget blockers.
- **Phase 3 OCR quality audit implemented:** `scripts/navigator/ocr_quality_audit.py` labels OCR outputs for orientation, watermark/stamp bleed, barcode/visual-artifact review, table-layout risk, numeric-integrity review, and watermark-only failures before Phase 4 fact extraction.
- **Phase 4A contract-stack assessment implemented:** `scripts/navigator/service_structure_assessment.py` separates OEM LTSA/OEM CSA, NAES O&M, GE/HGP major-maintenance, Delphi/GM/GMCH ESA, CCI/CCES commercial context, and other service evidence; writes draft findings and model-export review artifacts.
- **Phase 4B clause review implemented:** `scripts/navigator/clause_review.py` groups NAES O&M term/fee clauses, OEM LTSA scoped non-findings, HGP evidence, GMCH ESA terms, CCI/CCES false-positive context, and fee magnitude sources; writes review-required clause facts and model review drafts.
- **Phase 4C source validation implemented:** `scripts/navigator/source_validation.py` validates workbook rows and native PDF source-text refs while keeping OCR-heavy NAES O&M and GMCH/Delphi ESA evidence page-review gated; writes validated facts and source-validation model drafts.
- **Phase 4D page citation packet implemented:** `scripts/navigator/page_citations.py` renders exact native-PDF page hits and clearly labeled OCR page-review windows while preserving seller/original/local paths, snippet anchors, quality labels, and candidate values.
- **Acceptance runs complete:** Lockport and Deal 2 both matched seller-index file rows to local numbered files at 100%. Generated artifacts live under gitignored `outputs/<asset>/`.
- **Still not done:** human-accepted source-page values, full spreadsheet ingestion, final evidence store facts, and direct model updates. Those remain post-Phase-4D / Phase 5 work.

## Position

Yes, this is the right direction, with one adjustment: build the navigator as an evidence system first, not as a chat interface first.

The current repo has a good PDF extraction prototype and one strong analytical win from the Lockport MOR notebook. The next layer should make the data room navigable and model-facing:

1. Know what is in the room.
2. Find candidate source documents for a question.
3. Extract only the relevant documents deeply.
4. Produce cited facts.
5. Assemble `asset_profile.md`.
6. Export draft model inputs, without silently overwriting modeling repos.

The Lockport `gt_models` asset folder is the first hard acceptance harness, not the whole product. The framework must remain generic enough for future data rooms, but it should be forced to prove value on real Lockport model gaps.

Important Phase 4A correction: the LTSA question is a contract-stack question, not an either/or question. A plant may have an OEM LTSA/OEM CSA for turbine service risk and a NAES-style O&M agreement for day-to-day plant operation. The navigator must find both when both exist, and it must keep GE/HGP major-maintenance reports, CCI/CCES commercial documents, and Delphi/GMCH ESA steam-host documents in their own layers.

## Architecture Boundary: Backbone, Playbook, Acceptance Case

This plan follows the discussion in `docs/discussions/01_industry_vs_use_case_first_extraction.md`: build use-case-first, but do not build one-off extractors.

Every artifact should be classified into one of three layers:

```text
Reusable evidence backbone
  asset-agnostic machinery:
  inventory, catalog schema, OCR routing, extraction cache, snippet index,
  evidence schema, provenance, query report templates, model-export mechanics

Domain playbook
  asset-class-specific judgment:
  target questions, document taxonomy, aliases, source-class hints,
  extraction schemas, validation rules, evidence-of-absence criteria,
  model-field mappings

Acceptance case
  one deal used to prove the system:
  Lockport folder structure, Lockport entity aliases, Lockport candidate files,
  Lockport `gt_models` placeholders, Lockport query reports
```

The near-term domain playbook is **gas thermal plant diligence**. Lockport is the first acceptance case inside that playbook. The implementation should avoid baking Lockport names into the backbone, but it should absolutely use Lockport to force concrete outputs.

Promotion rule:

- if a concept appears across assets, move it toward the backbone;
- if a concept is specific to gas plants, keep it in the gas thermal playbook;
- if a concept is specific to Lockport, keep it in the Lockport run artifacts.

## Downstream Priority: Lockport `gt_models`

Primary downstream path inspected:

```text
/Users/divy/code/work/infrasure_git_codes/gt_models/data/assets/lockport
```

Current useful signals:

- `operating_profile.yaml` already uses diligence-extractor output from `notebooks/daily_heat_rate_analysis.ipynb`.
- `ltsa_terms.yaml` is explicitly placeholder-only and waits on data room extraction.
- `capability_envelope.yaml` now has D2 diligence-extractor gaps for steam-host status, PURPA/QF documentation, active steam-offtake terms, ICAP commitment evidence, and LTSA-related capability constraints.
- `caveats.md` says LTSA contract structure is pending and model LTSA cost streams are sweepable until real terms land.
- `provenance.md` marks `ltsa_terms.yaml` as sourced from Athens prototype assumptions, not Lockport-specific documents.

This means the first model-facing gap is not "extract everything." It is: replace placeholder LTSA and service-cost assumptions with evidence-backed Lockport facts, and close or honestly block the D2 capability-envelope gaps that only the data room can answer.

Phase 3 and Phase 4 outputs must therefore map evidence to two downstream surfaces:

1. `gt_models/data/assets/lockport/ltsa_terms.yaml` for cost-stream and contract-term placeholders.
2. `gt_models/data/assets/lockport/capability_envelope.yaml.phase_2_data_gaps.d2_diligence_extractor` for steam-host, steam-offtake, ICAP document, PURPA/QF document, and LTSA-related operating-constraint evidence.

This bridge keeps the work use-case-first without making it a one-off Lockport extraction. The reusable backbone still produces catalog, OCR, snippets, facts, and model-export drafts; the gas thermal playbook decides which facts matter for LTSA and capability-envelope model fields.

## The LTSA Query Must Work

The navigator must be able to answer:

```text
Does Lockport have an LTSA or similar long-term service / maintenance agreement?
If yes, where is it, what does the document look like, what parties are involved,
and which terms feed the model?
```

Target answer shape:

```markdown
## Query: Lockport LTSA / long-term service agreement

Conclusion: <yes | no | unclear>
Confidence: <high | medium | low>

Candidate documents:
| Rank | Source | Why it matched | Extraction status | Next action |
|---|---|---|---|---|

Extracted terms:
| Term | Value | Source | Confidence | Model field |
|---|---:|---|---|---|

Model impact:
- Fields affected in `gt_models/data/assets/lockport/ltsa_terms.yaml`
- D2 data gaps affected in `gt_models/data/assets/lockport/capability_envelope.yaml`
- Placeholder values that can be replaced
- Placeholder values or D2 gaps that remain unresolved

Open items:
- Documents missing from the room
- Scanned files that need OCR
- Ambiguous O&M vs OEM LTSA terminology
- Capability-envelope questions that require public D1 checks rather than data-room D2 extraction
```

Phase 2 found many commercial and O&M candidates, including `3.1.2 NAES O&M Agreements`, `3.1.1.4 CCES CSA`, NAES invoices, trial-balance workbooks, and HGP/major-maintenance reports. It did not prove an OEM LTSA exists. Absence cannot be concluded until we OCR blocked agreements, extract the candidate contracts, and search financial line items.

## Non-Goals

- Do not merge this project into `renewablesinfo`.
- Do not treat public-data enrichment as part of the proprietary asset profile.
- Do not auto-write into `gt_models` until a human reviews the model export.
- Do not start with a general chatbot. Deterministic navigation and cited query reports come first.
- Do not harden spreadsheet scripts before the relevant notebook has stabilized, unless the task is pure inventory metadata.

## Operating Loop For Every Phase

Each phase is a standalone task and follows this loop:

1. **Research:** inspect the actual files, schemas, and downstream consumers.
2. **Reason:** decide the smallest useful artifact and document assumptions.
3. **Plan:** define files to touch, acceptance criteria, and failure cases.
4. **Execute:** implement or write the artifact end to end.
5. **Feedback loop:** run it on Lockport, inspect output, record misses.
6. **Subsequent plan:** update the next phase based on what broke.
7. **Repeat:** do not broaden until the current artifact is usable.

The phase result should always be an inspectable artifact under `outputs/<asset>/` or a checked-in doc under `docs/`.

## Architecture Target

```text
data/<asset>/
  seller index + PDFs + Excel + text
        |
        v
Layer 1: inventory and navigation
  outputs/<asset>/catalog/navigation.md
  outputs/<asset>/catalog/files.jsonl
        |
        v
Layer 2: searchable extraction surface
  outputs/<asset>/query_runs/<query>/02_search_surface/
  outputs/<asset>/query_runs/<query>/search_index/snippets.jsonl
        |
        v
Layer 3: targeted deep extraction
  outputs/<asset>/query_runs/<query>/03_ocr_unblock/
  outputs/<asset>/query_runs/<query>/03_quality/
        |
        v
Layer 4: evidence store
  outputs/<asset>/query_runs/<query>/04a_contract_stack/
  outputs/<asset>/query_runs/<query>/04b_clause_review/
  outputs/<asset>/query_runs/<query>/04c_source_validation/
  outputs/<asset>/query_runs/<query>/04d_page_citations/
        |
        v
Layer 5: analyst deliverables
  outputs/<asset>/asset_profile.md
  outputs/<asset>/query_runs/<query>/<phase_report>.md
        |
        v
Layer 6: model-facing drafts
  outputs/<asset>/query_runs/<query>/<phase>/model_exports/*.yaml
```

The v2 output contract is query-run centered. Asset-wide artifacts live under `catalog/`; question-specific artifacts live under `query_runs/<query>/`; analytical/model-input outputs that are not a diligence question live under `analytics/`. The initial Lockport flat outputs were migrated to `outputs/lockport/_legacy_flat_20260527/` for local comparison.

## Phase 0: Acceptance Map And Question Register

**Goal:** convert downstream needs into concrete questions and target fields.

**Research**

- Read `gt_models/data/assets/lockport/*.yaml` and `*.md`.
- Identify fields that are placeholder, assumed, or model-critical.
- Collect recurring diligence questions: LTSA, O&M, heat rate, DHTS, ICAP/DMNC, outage/EFORd, OpEx, environmental constraints.

**Reason**

- A generic navigator needs specific acceptance questions.
- Lockport supplies the first realistic question set.
- The question register prevents broad extraction for its own sake.

**Plan**

- Add a model-facing question register doc or JSON artifact.
- Map each question to likely source classes, expected output, and model field.
- Label each item as backbone, gas thermal playbook, or Lockport-specific acceptance detail.

**Execute**

- Create `docs/plans/lockport_question_register.md` or `outputs/lockport/question_register.md`.
- Include LTSA as the first priority query.
- Start the gas thermal playbook as a documented section before formalizing it into config.

**Feedback Loop**

- Review whether the questions would let an analyst decide what to extract next.
- Add missing questions after each extraction run.

**Acceptance**

- Every phase below points back to at least one registered question.
- `ltsa_terms.yaml` placeholders are mapped to source expectations.

## Phase 1: Data Room Inventory And Navigation

**Goal:** create the first real navigator artifact: "what is in this room?"

**Research**

- Use the seller index file if present: `data/lockport/index-2026-04-19T01:03:48.171Z.xlsx`.
- Fall back to filesystem traversal if no index exists.
- Profile file types, sizes, paths, seller IDs, and folder taxonomy.

**Reason**

- A user should not need to know the folder structure to find likely LTSA, O&M, DMR, GADS, or MOR sources.
- This phase should avoid expensive OCR or full conversion.

**Plan**

- Build an inventory script, likely under `scripts/profile/` or a new `scripts/navigator/`.
- Output both human-readable navigation and machine-readable catalog.
- Keep the catalog schema generic; keep gas-thermal source-class hints separate enough that they can become playbook config later.

**Execute**

- Produce:
  - `outputs/lockport/catalog/navigation.md`
  - `outputs/lockport/catalog/files.jsonl`
  - `outputs/lockport/catalog/summary.json`
  - `outputs/lockport/query_runs/ltsa/01_candidates/candidates.jsonl`
  - `outputs/lockport/query_runs/ltsa/01_candidates/candidates.md`
- Each file record should include: asset, seller index, original path, filename, extension, size, folder section, inferred topic, inferred source class, and confidence.

**Feedback Loop**

- Ask: can we find all commercial agreements without opening Finder?
- Ask: can we list all candidate LTSA/O&M/service documents from filenames alone?
- Record misses in the question register.

**Acceptance**

- `navigation.md` can answer "where are Lockport commercial agreements?"
- LTSA query returns a candidate list from metadata alone, even if conclusion remains `unclear`.
- Catalog works for Lockport and at least one other folder shape without code changes.

## Phase 2: Searchable Extraction Surface

**Goal:** make native text and spreadsheet metadata searchable before deep extraction.

**Research**

- Run PDF triage on candidate-heavy folders.
- Convert native-text commercial, financial, and operating PDFs where safe.
- Inventory spreadsheet workbook names, sheet names, dimensions, visible headers, and candidate account labels.

**Reason**

- LTSA may be named as O&M, CSA, service agreement, maintenance reserve, fixed fee, equivalent operating hours, or OEM coverage.
- File names alone are not enough; full extraction of all 1,096 files is also premature.

**Plan**

- Reuse `scripts/pdf/` for native PDFs.
- Add a spreadsheet metadata inventory path, not a full ingestor yet.
- Build a simple lexical snippet index over extracted text and workbook metadata.

**Execute**

- Produce:
  - `outputs/lockport/query_runs/ltsa/search_index/snippets.jsonl`
  - `outputs/lockport/query_runs/ltsa/search_index/snippet_summary.md`
  - `outputs/lockport/query_runs/ltsa/02_search_surface/extraction/workbooks.jsonl`
  - `outputs/lockport/query_runs/ltsa/02_search_surface/extraction/pdf_native/manifest.json`
  - `outputs/lockport/query_runs/ltsa/02_search_surface/search_surface.md`
- Include page markers for PDFs and sheet markers for Excel where possible.

**Feedback Loop**

- Run keyword families:
  - LTSA, long-term service, contractual service, turbine service
  - GE, OEM, CSA, fixed fee, EOH, equivalent operating hours
  - combustion inspection, major inspection, heat rate guarantee, availability guarantee
  - O&M, NAES, maintenance agreement
- Inspect false positives and missing obvious candidates.

**Acceptance**

- The LTSA query produces ranked source candidates with reason codes.
- Scanned candidates are flagged as blocked-on-OCR, not ignored.
- Search results cite file paths and page or sheet references where available.

## Phase 3: Targeted OCR And Candidate Unblock

**Goal:** OCR only high-value scanned candidates before broad scanned-doc processing.

**Research**

- From Phase 2, identify scanned files needed for LTSA, commercial terms, DMRs, and real estate.
- Prioritize blocked documents that affect either `ltsa_terms.yaml` or the D2 capability-envelope gaps.
- Determine whether each blocked candidate needs full-document OCR or only selected pages.

**Reason**

- OCR is valuable but should be driven by questions.
- If a candidate LTSA or O&M amendment is scanned, the LTSA query cannot complete without OCR.

**Plan**

- Implement the OCR phase from `docs/plans/improvements.md`, but start with targeted candidate files.
- Cache by file hash to avoid re-OCR.
- Record OCR method, page count, cost, and confidence in the manifest.
- Use this target order for Lockport unless Phase 2 output changes materially:
  1. NAES O&M base agreement and amendments.
  2. Steam-host / Delphi / GM / ESA-related commercial documents.
  3. CCES / CCI EMA, CSA, and ISDA context.
  4. Trial-balance and invoice evidence for NAES, fixed fees, EOH, inspection, and maintenance.
  5. HGP / major inspection reports.
  6. ICAP / DMNC documents if present in the data room.

**Execute**

- Add OCR support to `scripts/pdf/convert.py` or a narrow companion module.
- Produce OCR markdown for selected blocked files.
- Update search snippets after OCR.
- Current implementation uses the narrow companion module:

```bash
.venv/bin/python scripts/navigator/ocr_unblock.py lockport --query ltsa --scope targeted --out outputs/lockport
.venv/bin/python scripts/navigator/ocr_quality_audit.py lockport --query ltsa --out outputs/lockport
```

Generated outputs:

```text
outputs/lockport/query_runs/ltsa/03_ocr_unblock/extraction/pdf_ocr/manifest.json
outputs/lockport/query_runs/ltsa/03_ocr_unblock/ocr_unblock.md
outputs/lockport/query_runs/ltsa/03_ocr_unblock/ocr_targets.jsonl
outputs/lockport/query_runs/ltsa/search_index/ocr_snippets.jsonl
outputs/lockport/query_runs/ltsa/search_index/snippets.jsonl
outputs/lockport/query_runs/ltsa/03_quality/ocr_quality_manifest.jsonl
outputs/lockport/query_runs/ltsa/03_quality/ocr_quality_summary.md
outputs/lockport/query_runs/ltsa/03_quality/ocr_quality_audit.md
```

**Feedback Loop**

- Spot-check OCR output against source pages.
- Mark pages with poor layout or low confidence for manual review.
- Audit OCR quality before Phase 4 so search hits are not confused with fact-ready evidence.
- Carry forward quality labels such as `orientation_review`, `watermark_bleed_risk`, `watermark_only_risk`, `stamp_or_barcode_review`, `table_layout_review`, and `numeric_integrity_review`.

**Acceptance**

- Scanned LTSA/O&M/commercial candidates become searchable.
- OCR unblocks at least the high-priority documents needed for `ltsa_terms.yaml` and `capability_envelope.yaml` D2 evidence, or records why they remain blocked.
- Every OCR target has a machine-readable quality row and a human-readable quality summary.
- Trial-balance, invoice, outage, and inspection tables are explicitly labeled search-only until page/image verification.
- The 2024 DMR remains a known OCR acceptance test, but LTSA candidates can be handled first if they are higher priority.

## Phase 4A: LTSA Contract-Stack Assessment

**Goal:** answer the first structural question for Lockport: what service, operating, risk, commercial, and steam-host contract layers are visible, and how do they map to `gt_models`?

**Research**

- Read extracted candidate contracts, OCR snippets, OCR quality labels, and spreadsheet metadata.
- Search trial balances and invoices for service-fee, fixed-fee, EOH, inspection, OEM, GE, LTSA, and maintenance line items.
- Distinguish OEM LTSA/OEM CSA from NAES O&M, GE/HGP major-maintenance evidence, Delphi/GM/GMCH ESA, CCI/CCES commercial CSA/ISDA/EMA, and ordinary maintenance invoices.
- Check whether the same evidence closes D2 capability-envelope gaps: steam-host status post-2024, active steam-offtake terms, PURPA/QF documents in the room, ICAP commitment documents, and LTSA-related operating constraints.

**Reason**

- `gt_models` needs contract-stack shape before it needs exact cost-stream values.
- `capability_envelope.yaml` now needs data-room-backed capability evidence, not only public D1 checks.
- The truthful answer may be "NAES O&M is supported, major-maintenance evidence is supported, but direct OEM LTSA/OEM CSA is not supported by the current search surface." That is not an absence conclusion.

**Plan**

- Produce a query report first, then source-backed structured findings.
- Do not update `gt_models` directly.

**Execute**

- Produce:
  - `outputs/lockport/query_runs/ltsa/04a_contract_stack/contract_stack_assessment.md`
  - `outputs/lockport/query_runs/ltsa/04a_contract_stack/service_findings.jsonl`
  - `outputs/lockport/query_runs/ltsa/04a_contract_stack/source_coverage.json`
  - `outputs/lockport/query_runs/ltsa/04a_contract_stack/model_exports/ltsa_terms.yaml.draft`
  - `outputs/lockport/query_runs/ltsa/04a_contract_stack/model_exports/capability_envelope_d2_findings.md`
- Use this command:
  ```bash
  .venv/bin/python scripts/navigator/service_structure_assessment.py lockport --query ltsa --out outputs/lockport --gt-models-root /Users/divy/code/work/infrasure_git_codes/gt_models/data/assets/lockport
  ```
- Map facts to `gt_models/data/assets/lockport/ltsa_terms.yaml` fields:
  - `fixed_fee`
  - `eoh_reserve`
  - `inspection_ci`
  - `inspection_mi`
  - `start_overage`
  - `availability_penalty`
  - `hr_penalty`
  - `forced_outage_coverage`
  - `contract_metadata`
- Also map facts or unresolved statuses to `gt_models/data/assets/lockport/capability_envelope.yaml.phase_2_data_gaps.d2_diligence_extractor`:
  - steam-host status post-2024
  - PURPA QF documentation found in the data room, if any
  - active steam-offtake contract terms
  - ICAP commitment letters or equivalent data-room evidence
  - LTSA-related capability constraints such as cycle-count limits, EOH allowances, outage obligations, or maintenance coverage exclusions

**Feedback Loop**

- Review each supported finding against the source page or sheet.
- Keep OCR/table-derived numbers as needs-review until source-page or workbook validation.
- Decide which downstream placeholders are supported, challenged, blocked, or structurally mismatched.

**Acceptance**

- The report allows OEM LTSA/OEM CSA and O&M to coexist.
- The query has a cited structural conclusion by contract layer.
- OCR quality labels propagate into `ltsa_service_findings.jsonl`.
- Every D2 capability-envelope gap is mapped to `supported`, `unclear`, `not_found_in_current_search_surface`, `blocked`, or `belongs_to_D1`.
- If direct OEM LTSA/OEM CSA is not found, the report explains the search surface and false-positive rules without claiming final absence.

## Phase 4B: Clause-Level Term Extraction

**Goal:** turn Phase 4A findings into a source-page review queue for model terms.

**Implementation status:** first pass implemented as `scripts/navigator/clause_review.py`. The output is a review package, not final model-ready values.

Start with the highest-value Lockport documents:

- NAES O&M base agreement and amendments for management fee, reimbursable cost, incentive, term, extension, and termination clauses.
- Any direct OEM LTSA/OEM CSA/turbine-service document if later found or supplied.
- HGP/outage and run-time files for inspection timing and major-maintenance context.
- Trial-balance and invoice sources for fee magnitudes, validated from workbooks or page images.
- Delphi/GMCH ESA and exhibits for steam-host / active steam-offtake D2 gaps.

Phase 4B keeps the Phase 4A discipline: source-backed candidates are useful, but OCR/search-derived values are not model-ready until page or workbook validation.

**Execute**

- Produce:
  - `outputs/lockport/query_runs/ltsa/04b_clause_review/clause_review.md`
  - `outputs/lockport/query_runs/ltsa/04b_clause_review/clause_facts.jsonl`
  - `outputs/lockport/query_runs/ltsa/04b_clause_review/model_exports/ltsa_terms.yaml.review_draft`
  - `outputs/lockport/query_runs/ltsa/04b_clause_review/model_exports/capability_envelope_d2.review_draft.md`
- Use this command:
  ```bash
  .venv/bin/python scripts/navigator/clause_review.py lockport --query ltsa --out outputs/lockport --gt-models-root /Users/divy/code/work/infrasure_git_codes/gt_models/data/assets/lockport
  ```
- Clause families:
  - `naes_om_term`
  - `naes_om_fee`
  - `oem_ltsa_direct_coverage`
  - `major_maintenance_history`
  - `steam_host_esa_terms`
  - `commercial_false_positive_context`
  - `fee_magnitude_sources`
  - `ocr_quality_guardrail`

**Current Lockport run**

- Produced 8 clause facts:
  - 6 `candidate_supported`
  - 1 `not_found_in_current_surface`
  - 1 `needs_source_page_review`
- Supports review queues for NAES O&M term/fee clauses, HGP/major-maintenance evidence, GMCH ESA steam-host terms, CCI/CCES commercial false positives, and invoice/trial-balance fee magnitude sources.
- Keeps direct OEM LTSA/OEM CSA coverage as a scoped non-finding in the current surface, not an absence conclusion.

**Feedback Loop**

- Open the cited NAES O&M pages for Section 8.1 term/extension and Section 7.3 fee language.
- Validate fee amounts against page images or workbook cells before populating any downstream value.
- Preserve OEM LTSA-shaped placeholders until direct turbine-service clauses are found or provided.
- Review GMCH ESA pages before closing steam-host/current-offtake D2 gaps.

**Acceptance**

- Clause facts preserve the contract-stack taxonomy.
- `CSA` false positives remain commercial context unless turbine-service coverage is explicit.
- OCR quality labels propagate into clause facts.
- Draft model exports are written under `outputs/` and do not mutate `gt_models`.
- The report makes clear that all source-backed clause candidates remain review-required.

## Phase 4C: Source-Page And Workbook Validation

**Goal:** separate source-verified evidence from search/OCR-supported candidates before any `gt_models` value is updated.

**Implementation status:** first pass implemented as `scripts/navigator/source_validation.py`. The output is a validation/review package, not a direct model update.

**Research**

- Read Phase 4B `clause_facts.jsonl`, the search index, selected targets, and OCR quality manifest.
- Re-open workbook rows directly when snippets came from Excel.
- Re-check native PDF text layers when the source is not OCR-heavy.
- Preserve OCR-heavy/page-image evidence as source-page review-required.

**Reason**

- Phase 4B can find candidate clauses, but it cannot make them model-ready.
- Workbook rows are the safest next validation layer because they can be tied to sheet, row, and cells.
- Native PDF text matches can verify source presence, but still do not replace page-image review for signatures, stamps, or final numeric use.
- OCR-heavy NAES O&M and GMCH/Delphi ESA evidence must remain review-gated.

**Plan**

- Produce a source review queue and structured validated facts.
- Do not mutate `gt_models`.
- Keep direct OEM LTSA/OEM CSA as a scoped non-finding unless a direct turbine-service agreement appears.

**Execute**

- Produce:
  - `outputs/lockport/query_runs/ltsa/04c_source_validation/source_review_queue.md`
  - `outputs/lockport/query_runs/ltsa/04c_source_validation/validated_facts.jsonl`
  - `outputs/lockport/query_runs/ltsa/04c_source_validation/validation_coverage.json`
  - `outputs/lockport/query_runs/ltsa/04c_source_validation/model_exports/ltsa_terms.yaml.validated_draft`
  - `outputs/lockport/query_runs/ltsa/04c_source_validation/model_exports/capability_envelope_d2.validated_draft.md`
- Use this command:
  ```bash
  .venv/bin/python scripts/navigator/source_validation.py lockport --query ltsa --out outputs/lockport --gt-models-root /Users/divy/code/work/infrasure_git_codes/gt_models/data/assets/lockport
  ```

**Current Lockport run**

- Produced 8 validated fact-family rows.
- Fact status rollup:
  - 3 `queued_for_source_page_review`
  - 2 `partially_validated_source_review_remaining`
  - 2 `source_validated`
  - 1 `not_found_in_current_surface`
- Source validation rollup:
  - 60 workbook row validations, representing 30 unique workbook rows.
  - 30 native PDF source-text validations.
  - 41 source refs still requiring page review.
- NAES O&M term and GMCH/Delphi ESA terms remain OCR/page-review gated.
- NAES O&M fee and fee magnitude facts are partially validated because workbook rows are directly re-opened, but OCR-heavy contract clauses still need source-page review.
- Major-maintenance/HGP and CCI/CCES commercial-context evidence are source-text verified from native PDFs.

**Feedback Loop**

- Human-review the NAES O&M base agreement and amendments at the cited pages.
- Human-review GMCH/Delphi ESA pages for current counterparty, active steam-offtake terms, billing, term, and termination.
- Decide whether validated trial-balance rows should become O&M operator cost fields, not OEM LTSA fixed-fee fields.
- Preserve direct OEM LTSA/OEM CSA placeholders until direct turbine-service evidence appears or a formal evidence-of-absence package is built.

**Acceptance**

- Workbook evidence is tied to workbook, sheet, row, and cells.
- Native PDF evidence has source-text page hits where available.
- OCR/image-heavy evidence remains source-page review-required.
- Draft model exports are review artifacts only and do not mutate `gt_models`.
- No generated `data/` or `outputs/` artifacts are committed.

## Phase 4D: Page Citation Packet

**Goal:** make source review practical by connecting every PDF-backed review item to the original data-room file and candidate page images.

**Implementation status:** first pass implemented as `scripts/navigator/page_citations.py`. The output is a review aid, not model acceptance.

**Research**

- Read Phase 4C `validated_facts.jsonl`.
- Identify PDF source validations that are either `source_text_verified` or `source_page_review_required`.
- Use exact native PDF text page hits when available.
- For OCR-derived evidence, preserve the uncertainty created by missing page boundaries.

**Reason**

- Contract AI lives or dies on source traceability.
- A path and a snippet are not enough when OCR has watermark, stamp, barcode, rotation, or table-layout risk.
- Native PDFs can provide exact text-hit pages; OCR markdown often cannot.
- Estimated OCR page windows are useful only if they are labeled as estimated.

**Plan**

- Produce a page-review packet and structured citation rows.
- Render page PNGs with `pdftoppm` when available.
- Keep original seller paths and local paths in every citation.
- Do not mutate `gt_models` or promote any OCR value by itself.

**Execute**

- Produce:
  - `outputs/lockport/query_runs/ltsa/04d_page_citations/page_review_packet.md`
  - `outputs/lockport/query_runs/ltsa/04d_page_citations/page_citations.jsonl`
  - `outputs/lockport/query_runs/ltsa/04d_page_citations/page_citation_coverage.json`
  - `outputs/lockport/query_runs/ltsa/04d_page_citations/rendered_pages/`
- Use this command:
  ```bash
  .venv/bin/python scripts/navigator/page_citations.py lockport --query ltsa --out outputs/lockport
  ```

**Current Lockport run**

- Produced 71 page-citation rows across 24 unique PDF source files.
- Rendered 120 page images.
- Page selection rollup:
  - 30 `exact_native_text_page_hits`
  - 20 `full_short_document`
  - 18 `estimated_from_ocr_markdown_position`
  - 3 low-confidence first-page fallbacks
- Confidence rollup:
  - 50 `HIGH`
  - 18 `MEDIUM`
  - 3 `LOW`

**Feedback Loop**

- Review high-priority NAES O&M and GMCH/Delphi ESA citation packets first.
- Treat exact native-text page hits as source targets, not final model acceptance.
- Treat OCR estimated page windows as review aids only.
- After human review, record accepted/rejected values separately instead of editing OCR outputs.

**Acceptance**

- Every PDF citation preserves seller ID, original seller path, local path, converted path, quality labels, snippet anchor, candidate values, and page-selection method.
- Native PDF source-text hits use exact page hits.
- OCR-derived citations are clearly labeled as full short-document packets, estimated windows, or low-confidence fallbacks.
- No generated `data/` or `outputs/` artifacts are committed.

## Phase 5: Tabular Model Inputs

**Goal:** turn the highest-value spreadsheets into reusable structured outputs.

**Research**

- Reuse existing notebook methodology.
- Start with sources already inventoried:
  - MOR Excel for heat rate, DHTS, operating modes
  - GADS Rollup for EFORd, event hours, capacity factor
  - DMNC / UCAP files for seasonal capacity
  - Trial balances for OpEx and possible LTSA invoice evidence

**Reason**

- These inputs directly feed dispatch, margin, reliability, and cost modeling.
- This is where generic spreadsheet extraction should emerge from real analyses, not precede them.

**Plan**

- Notebook first for each analytical question.
- Script only after shape, units, outliers, and conventions are stable.

**Execute**

- Produce parquets under `outputs/lockport/analytics/<analysis_slug>/tabular/` or the relevant `query_runs/<query>/05_tabular_inputs/`.
- Produce facts under `outputs/lockport/evidence_store/facts.jsonl` once the cross-query evidence store exists.
- Update `asset_profile.md` sections 3, 4, 8, 9, and 10.

**Feedback Loop**

- Cross-check outputs against known anchors like the MOR heat-rate validation.
- Keep convention decisions in notebooks and `asset_profile.md`.

**Acceptance**

- MOR heat-rate outputs are reproducible outside the notebook.
- GADS and DMNC have at least first-pass structured records.
- Trial balance ingestion can support both OpEx breakdown and LTSA/invoice searches.

## Phase 6: Evidence Store And Asset Profile Assembly

**Goal:** make extracted values queryable and profile-ready.

**Research**

- Review facts created by LTSA, MOR, GADS, DMNC, trial balance, and PDF extractions.
- Identify repeated entities and aliases.

**Reason**

- A pile of markdown and parquet files is not enough. The navigator needs a single evidence layer with provenance and confidence.

**Plan**

- Start with JSONL, not a database.
- Add DuckDB later if query volume or joins require it.

**Execute**

- Produce:
  - `outputs/lockport/evidence_store/facts.jsonl`
  - `outputs/lockport/evidence_store/entities.json`
  - `outputs/lockport/asset_profile.md`
- Each fact should include: subject, predicate, value, unit, source_ref, extraction_method, confidence, status, and notes.

**Feedback Loop**

- Open random claims in `asset_profile.md` and verify source traceability.
- Track conflicts rather than resolving them silently.

**Acceptance**

- Every nontrivial claim in `asset_profile.md` has provenance.
- LTSA findings appear in commercial agreements, modeling inputs, risk flags, and source map as appropriate.

## Phase 7: Navigator Query Interface

**Goal:** make the user workflow ergonomic without jumping straight to open-ended chat.

**Research**

- Review which query reports were repeatedly useful.
- Identify common templates: agreement search, model-field source lookup, missing-doc check, term extraction, conflict check.

**Reason**

- A thin CLI or notebook query helper is enough before a full UI.
- Template queries are easier to validate than unconstrained natural language.

**Plan**

- Build a small query runner over catalog, snippets, and facts.
- Start with named queries before free-form queries.

**Execute**

- Example command shape:

```bash
python scripts/navigator/query.py lockport ltsa
python scripts/navigator/query.py lockport source-map --field ltsa_terms.fixed_fee.monthly_usd
python scripts/navigator/query.py lockport missing-docs --section commercial
```

**Feedback Loop**

- Compare query output to manual investigation.
- Add query templates only after they recur.

**Acceptance**

- The LTSA question can be re-run and produces the same cited answer.
- A user can navigate from answer -> source document -> extracted fact -> model export.

## Phase 8: Second Deal Generalization

**Goal:** test what is Lockport-specific and what is truly reusable.

**Research**

- Run Phase 1 and Phase 2 on `data/deal_2`.
- Identify where taxonomy, file naming, and entity names break.

**Reason**

- Generic framework quality only appears after at least two deals.

**Plan**

- Keep Lockport-specific queries as examples.
- Extract shared catalog, search, evidence, and query concepts into reusable modules.

**Execute**

- Produce `outputs/deal_2/catalog/navigation.md`.
- Produce at least one query report analogous to LTSA or commercial-agreement discovery.

**Feedback Loop**

- Update schemas and docs only where the second deal proves the need.

**Acceptance**

- Inventory and search work on a second deal without Lockport-specific hardcoding.
- The next abstraction is based on observed differences, not speculation.

## Suggested Immediate Next Task

Start Phase 0 and Phase 1 together:

1. Create the Lockport question register.
2. Build the inventory/navigation generator from the seller index.
3. Make LTSA the first acceptance query.

This is the smallest step that serves both goals: a generic diligence navigator and the immediate `gt_models` need to replace placeholder LTSA assumptions.

## Decision Checkpoint After Phase 1

After Phase 1, decide whether LTSA discovery is blocked by scanned documents:

- If no: continue to Phase 2 and Phase 4 with native text and spreadsheet metadata.
- If yes: pull Phase 3 OCR forward for only the blocked candidate docs.
- If the room appears not to contain an LTSA: produce an evidence-of-absence query report before changing model assumptions.
