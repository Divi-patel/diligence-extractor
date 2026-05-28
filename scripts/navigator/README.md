# scripts/navigator

Data-room navigation and targeted extraction support. This module inventories an asset's seller index and local files, builds focused query search surfaces, unblocks selected OCR candidates, and produces reviewed draft assessment artifacts under `outputs/<asset>/`.

It deliberately does **not** do RAG, broad full-room extraction, or direct writes to downstream model repos. It answers the staged questions a reviewer needs before deeper extraction: what is in this room, which files are likely candidates for a diligence question, which selected files are searchable, which blocked files need targeted OCR, and what the current evidence says about the contract stack.

## Usage

```bash
.venv/bin/python scripts/navigator/inventory.py lockport --data-root data --out outputs/lockport
.venv/bin/python scripts/navigator/inventory.py deal_2 --data-root data --out outputs/deal_2
.venv/bin/python scripts/navigator/search_surface.py lockport --query ltsa --scope focused --data-root data --out outputs/lockport
.venv/bin/python scripts/navigator/ocr_unblock.py lockport --query ltsa --scope targeted --out outputs/lockport
.venv/bin/python scripts/navigator/ocr_quality_audit.py lockport --query ltsa --out outputs/lockport
.venv/bin/python scripts/navigator/service_structure_assessment.py lockport --query ltsa --out outputs/lockport --gt-models-root /Users/divy/code/work/infrasure_git_codes/gt_models/data/assets/lockport
.venv/bin/python scripts/navigator/clause_review.py lockport --query ltsa --out outputs/lockport --gt-models-root /Users/divy/code/work/infrasure_git_codes/gt_models/data/assets/lockport
.venv/bin/python scripts/navigator/source_validation.py lockport --query ltsa --out outputs/lockport --gt-models-root /Users/divy/code/work/infrasure_git_codes/gt_models/data/assets/lockport
.venv/bin/python scripts/navigator/page_citations.py lockport --query ltsa --out outputs/lockport
```

## Outputs

Phase 1 inventory:

```text
outputs/<asset>/catalog/files.jsonl
outputs/<asset>/catalog/summary.json
outputs/<asset>/catalog/navigation.md
outputs/<asset>/query_runs/ltsa/01_candidates/candidates.md
outputs/<asset>/query_runs/ltsa/01_candidates/candidates.jsonl
```

Phase 2 focused search surface:

```text
outputs/<asset>/query_runs/ltsa/01_candidates/selected_targets.jsonl
outputs/<asset>/query_runs/ltsa/search_index/snippets.jsonl
outputs/<asset>/query_runs/ltsa/search_index/snippet_summary.md
outputs/<asset>/query_runs/ltsa/02_search_surface/search_surface.md
outputs/<asset>/query_runs/ltsa/02_search_surface/extraction/pdf_native/manifest.json
outputs/<asset>/query_runs/ltsa/02_search_surface/extraction/workbooks.jsonl
```

Phase 3 targeted OCR unblock:

```text
outputs/<asset>/query_runs/ltsa/03_ocr_unblock/extraction/pdf_ocr/manifest.json
outputs/<asset>/query_runs/ltsa/03_ocr_unblock/ocr_unblock.md
outputs/<asset>/query_runs/ltsa/03_ocr_unblock/ocr_targets.jsonl
outputs/<asset>/query_runs/ltsa/search_index/ocr_snippets.jsonl
outputs/<asset>/query_runs/ltsa/search_index/snippets.jsonl
```

Phase 3 OCR quality audit:

```text
outputs/<asset>/query_runs/ltsa/03_quality/ocr_quality_manifest.jsonl
outputs/<asset>/query_runs/ltsa/03_quality/ocr_quality_summary.md
outputs/<asset>/query_runs/ltsa/03_quality/ocr_quality_audit.md
```

Phase 4A contract-stack assessment:

```text
outputs/<asset>/query_runs/ltsa/04a_contract_stack/contract_stack_assessment.md
outputs/<asset>/query_runs/ltsa/04a_contract_stack/service_findings.jsonl
outputs/<asset>/query_runs/ltsa/04a_contract_stack/source_coverage.json
outputs/<asset>/query_runs/ltsa/04a_contract_stack/model_exports/ltsa_terms.yaml.draft
outputs/<asset>/query_runs/ltsa/04a_contract_stack/model_exports/capability_envelope_d2_findings.md
```

Phase 4B clause review:

```text
outputs/<asset>/query_runs/ltsa/04b_clause_review/clause_review.md
outputs/<asset>/query_runs/ltsa/04b_clause_review/clause_facts.jsonl
outputs/<asset>/query_runs/ltsa/04b_clause_review/model_exports/ltsa_terms.yaml.review_draft
outputs/<asset>/query_runs/ltsa/04b_clause_review/model_exports/capability_envelope_d2.review_draft.md
```

Phase 4C source validation:

```text
outputs/<asset>/query_runs/ltsa/04c_source_validation/source_review_queue.md
outputs/<asset>/query_runs/ltsa/04c_source_validation/validated_facts.jsonl
outputs/<asset>/query_runs/ltsa/04c_source_validation/validation_coverage.json
outputs/<asset>/query_runs/ltsa/04c_source_validation/model_exports/ltsa_terms.yaml.validated_draft
outputs/<asset>/query_runs/ltsa/04c_source_validation/model_exports/capability_envelope_d2.validated_draft.md
```

Phase 4D page citation packet:

```text
outputs/<asset>/query_runs/ltsa/04d_page_citations/page_review_packet.md
outputs/<asset>/query_runs/ltsa/04d_page_citations/page_citations.jsonl
outputs/<asset>/query_runs/ltsa/04d_page_citations/page_citation_coverage.json
outputs/<asset>/query_runs/ltsa/04d_page_citations/rendered_pages/
```

`data/` and `outputs/` are gitignored. Commit the script and docs, not generated client artifacts. Initial flat Lockport artifacts were migrated under `outputs/lockport/_legacy_flat_20260527/`; new scripts write the query-run layout.
