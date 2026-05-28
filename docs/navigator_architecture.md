# Navigator Architecture

> **Status:** Phases 0-4C implemented for the Lockport LTSA/O&M acceptance path.
>
> **Purpose:** define the boundary between reusable navigation infrastructure, domain playbooks, and per-deal acceptance artifacts.

The navigator is the layer between raw diligence data rooms and model-facing outputs. Its first job is not chat. Its first job is to make the room inspectable, searchable, and evidence-backed enough that deeper extraction is targeted.

For the generic methodology behind this architecture, see [`learning_logs/`](./learning_logs/). This file defines the current navigator implementation boundary; the learning logs explain the broader process and why the boundary exists.

## Architecture Boundary

Every navigator artifact should belong to one of three layers.

```text
Reusable evidence backbone
  asset-agnostic machinery:
  inventory, catalog schema, file/path matching, OCR routing, snippet index,
  evidence schema, provenance, query report templates, model-export mechanics

Domain playbook
  asset-class-specific judgment:
  target questions, document taxonomy, aliases, source-class hints,
  extraction schemas, validation rules, evidence-of-absence criteria,
  model-field and model-gap mappings

Acceptance case
  one deal used to prove the system:
  Lockport folder structure, Lockport entity aliases, Lockport candidate files,
  Lockport gt_models placeholders and capability gaps, Lockport query reports
```

## Model-Facing Bridge

The navigator does not write directly into modeling repos. It creates reviewed evidence and draft exports that can be applied later.

For Lockport, the current downstream bridge has two surfaces:

- `ltsa_terms.yaml`: contract and service-cost fields that need clause, invoice, trial-balance, or inspection evidence.
- `capability_envelope.yaml`: D2 diligence gaps that need data-room evidence or an explicit `belongs_to_D1` status when the answer should come from public ISO/FERC sources.

This pattern should generalize: every extraction phase should identify both the target model field and the unresolved model gap it is meant to close. A useful output can be a value, a cited non-finding, a blocked-by-OCR status, or a handoff to public-data work. It should not be an uncited assertion.

## Phase 1 Boundary

Phase 1 implements only the inventory and metadata-navigation part of the backbone:

- parse the seller index when available,
- match seller paths to local files,
- classify files by source class and topic tags,
- write machine-readable catalogs,
- write human-readable navigation reports,
- produce a metadata-only LTSA/service candidate report.

Phase 1 does not open document contents except the seller index workbook. It cannot prove whether an LTSA exists. It can only identify where the next extraction pass should look.

## Phase 2 Boundary

Phase 2 turns a focused candidate set into a searchable surface:

- select high-value candidates from Phase 1 query output,
- triage and convert native-text PDFs,
- record scanned/encrypted PDFs as blocked rather than ignored,
- profile candidate workbooks at the sheet/sample-row level,
- write keyword snippets for review.

Phase 2 still does not do OCR, RAG, clause-level extraction, evidence facts, or model exports. It can show where LTSA/O&M/service evidence may live; it cannot decide the contract structure.

## Phase 3 Boundary

Phase 3 runs targeted OCR only for blocked or failed candidates that matter to a model-facing question:

- select OCR targets from the Phase 2 PDF manifest,
- prioritize candidates tied to `ltsa_terms.yaml` and `capability_envelope.yaml` D2 gaps,
- use local docling + RapidOCR on CPU for selected scanned PDFs,
- cache OCR markdown under the query-specific extraction folder,
- merge OCR snippets into the search index,
- write an unblock report that separates converted, review-needed, failed, and skipped files.
- run a quality audit over OCR outputs before Phase 4 fact extraction, labeling orientation, watermark/stamp bleed, barcode/visual-artifact review, table-layout risk, numeric-integrity review, and watermark-only failures.

Phase 3 still does not produce final facts, clause-level term extraction, evidence-of-absence conclusions, or model exports. It makes enough blocked documents searchable for Phase 4 assessment.

The quality audit is intentionally separate from OCR conversion. A document can be searchable and still not be safe for model values. For example, a scanned O&M amendment may be usable for finding a fee clause but still need side-by-side page review because signatures, red stamps, barcode labels, handwritten notes, or watermark fragments may not survive as reliable text. Trial balances, invoices, outage reports, and inspection tables should be treated as search surfaces until table and numeric values are verified against page images.

## Phase 4A Boundary

Phase 4A is a contract-stack assessment over the existing search/OCR surface. It does not run new OCR, do clause-level extraction, ingest full workbooks, or write to `gt_models`.

For the Lockport LTSA/O&M query, the assessment classifies evidence into independent layers:

- `oem_ltsa_or_oem_csa`
- `third_party_om_operator`
- `major_maintenance_or_inspection`
- `steam_host_or_esa`
- `energy_management_or_credit_support`
- `other_service_contract`

The key modeling rule is that an OEM LTSA/OEM CSA and a third-party O&M operator agreement can both exist. The navigator should identify each layer separately, propagate OCR quality labels into findings, and generate draft model-facing artifacts that downstream `gt_models` can review without being mutated.

## Phase 4B Boundary

Phase 4B turns the Phase 4A contract-stack read into a clause-review package. It is still not a direct model update.

For Lockport, Phase 4B:

- groups NAES O&M term, extension, termination, management-fee, reimbursable-cost, and incentive clause candidates;
- keeps direct OEM LTSA/OEM CSA coverage as a scoped non-finding when no direct turbine-service clause is present in the current surface;
- groups HGP/inspection evidence as major-maintenance history, not proof of LTSA existence;
- maps Delphi/GMCH ESA snippets to steam-host and active steam-offtake D2 review targets;
- preserves CCI/CCES CSA/EMA/ISDA snippets as commercial-context false positives for OEM LTSA search;
- marks source-backed clause facts as source-page or workbook review-required before model values can change.

Phase 4B does not run new OCR, visually validate pages, ingest full workbooks, claim evidence of absence, or mutate `gt_models`.

## Phase 4C Boundary

Phase 4C validates the Phase 4B clause-review package against source files where deterministic validation is possible.

For Lockport, Phase 4C:

- re-opens workbook rows with `openpyxl` so trial-balance and incentive-fee evidence can be tied to sheet, row, and cells;
- checks native PDF text layers with `pdfplumber` to verify HGP, inspection, CCI/CCES, and invoice source references;
- keeps OCR-derived, image-heavy, watermark/stamp-risk contract evidence queued for source-page review;
- produces draft model-export artifacts, but still does not mutate `gt_models`.

Phase 4C is still not final model ingestion. It separates "source verified enough for review" from "accepted as a downstream model value."

## Phase 4D Boundary

Phase 4D adds page-image citation packets for PDF evidence that still needs human source review.

For Lockport, Phase 4D:

- reads Phase 4C `validated_facts.jsonl`;
- preserves seller ID, seller original path, local path, converted OCR/native path, quality labels, candidate values, and snippet anchors;
- renders exact page images for native PDF text hits when page hits are known;
- renders full short OCR documents or estimated OCR page windows when OCR markdown lacks reliable page boundaries;
- labels page selection confidence so OCR-derived page windows are never mistaken for exact citations.

Phase 4D still does not accept model values. It makes source review faster and more auditable by connecting every review-gated PDF claim to the original data-room file and candidate page images.

## Output Contract

The backbone now uses a v2 output contract. Asset-level inventory stays at the asset root, while every diligence question gets its own query-run package under `query_runs/<query>/`.

```text
outputs/<asset>/catalog/files.jsonl
outputs/<asset>/catalog/summary.json
outputs/<asset>/catalog/navigation.md

outputs/<asset>/query_runs/<query>/01_candidates/candidates.jsonl
outputs/<asset>/query_runs/<query>/01_candidates/candidates.md
outputs/<asset>/query_runs/<query>/01_candidates/selected_targets.jsonl

outputs/<asset>/query_runs/<query>/search_index/snippets.jsonl
outputs/<asset>/query_runs/<query>/search_index/ocr_snippets.jsonl
outputs/<asset>/query_runs/<query>/search_index/snippet_summary.md

outputs/<asset>/query_runs/<query>/02_search_surface/search_surface.md
outputs/<asset>/query_runs/<query>/02_search_surface/extraction/pdf_native/manifest.json
outputs/<asset>/query_runs/<query>/02_search_surface/extraction/workbooks.jsonl

outputs/<asset>/query_runs/<query>/03_ocr_unblock/ocr_unblock.md
outputs/<asset>/query_runs/<query>/03_ocr_unblock/ocr_targets.jsonl
outputs/<asset>/query_runs/<query>/03_ocr_unblock/extraction/pdf_ocr/manifest.json

outputs/<asset>/query_runs/<query>/03_quality/ocr_quality_manifest.jsonl
outputs/<asset>/query_runs/<query>/03_quality/ocr_quality_summary.md
outputs/<asset>/query_runs/<query>/03_quality/ocr_quality_audit.md

outputs/<asset>/query_runs/<query>/04a_contract_stack/contract_stack_assessment.md
outputs/<asset>/query_runs/<query>/04a_contract_stack/service_findings.jsonl
outputs/<asset>/query_runs/<query>/04a_contract_stack/source_coverage.json
outputs/<asset>/query_runs/<query>/04a_contract_stack/model_exports/ltsa_terms.yaml.draft
outputs/<asset>/query_runs/<query>/04a_contract_stack/model_exports/capability_envelope_d2_findings.md

outputs/<asset>/query_runs/<query>/04b_clause_review/clause_review.md
outputs/<asset>/query_runs/<query>/04b_clause_review/clause_facts.jsonl
outputs/<asset>/query_runs/<query>/04b_clause_review/model_exports/ltsa_terms.yaml.review_draft
outputs/<asset>/query_runs/<query>/04b_clause_review/model_exports/capability_envelope_d2.review_draft.md

outputs/<asset>/query_runs/<query>/04c_source_validation/source_review_queue.md
outputs/<asset>/query_runs/<query>/04c_source_validation/validated_facts.jsonl
outputs/<asset>/query_runs/<query>/04c_source_validation/validation_coverage.json
outputs/<asset>/query_runs/<query>/04c_source_validation/model_exports/ltsa_terms.yaml.validated_draft
outputs/<asset>/query_runs/<query>/04c_source_validation/model_exports/capability_envelope_d2.validated_draft.md

outputs/<asset>/query_runs/<query>/04d_page_citations/page_review_packet.md
outputs/<asset>/query_runs/<query>/04d_page_citations/page_citations.jsonl
outputs/<asset>/query_runs/<query>/04d_page_citations/page_citation_coverage.json
outputs/<asset>/query_runs/<query>/04d_page_citations/rendered_pages/
```

Legacy flat artifacts from the initial Lockport run were moved to `outputs/lockport/_legacy_flat_20260527/` for local comparison only. New navigator scripts write the v2 structure and keep legacy read fallbacks during the transition.

The durable planning knowledge lives under `docs/`:

- `docs/playbooks/` for domain playbooks,
- `docs/plans/` for execution plans and question registers,
- `docs/discussions/` for pre-decision strategy and open thinking.

## Promotion Rule

- If a concept appears across assets, move it toward the reusable backbone.
- If a concept is specific to gas plants, keep it in the gas thermal playbook.
- If a concept is specific to Lockport, keep it in Lockport run artifacts or the Lockport question register.

This prevents two failure modes: a generic extractor with no decision-grade diligence value, and a one-off Lockport script that cannot scale to the second deal.
