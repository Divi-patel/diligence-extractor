# Handoff: Lockport Navigator Output And Provenance

## 10-Bullet Summary

1. The navigator is implemented through Phase 4D for the Lockport LTSA/O&M query.
2. Generated outputs now use `outputs/<asset>/catalog/` and `outputs/<asset>/query_runs/<query>/`.
3. The old flat Lockport outputs were archived locally under `outputs/lockport/_legacy_flat_20260527/`.
4. Lockport inventory currently has 1,092 files, 45 seller folders, and 100% local file matching.
5. The LTSA/O&M query-run separates metadata candidates, search surface, OCR unblock, OCR quality, contract stack, clause review, source validation, and page citations.
6. The key modeling lesson is that OEM LTSA/OEM CSA and NAES O&M are independent contract layers and can both exist.
7. Direct OEM LTSA/OEM CSA remains not found in the current surface, but this is not final absence.
8. NAES O&M and GMCH/Delphi ESA values remain source-page review gated because OCR quality labels apply.
9. Phase 4D created 71 PDF page-citation rows and 120 rendered page images for reviewer use.
10. The next real work is human source-page review, not another broad automation pass.

## Files To Read First

1. `docs/plans/model_facing_diligence_navigator.md`
2. `docs/findings/lockport/09_lockport_output_map_and_categorization.md`
3. `docs/findings/lockport/08_ltsa_page_citation_packet.md`
4. `docs/findings/lockport/07_ltsa_source_validation.md`
5. `docs/playbooks/gas_thermal_diligence.md`
6. `docs/navigator_architecture.md`
7. `docs/learning_logs/case_studies/01_lockport_ltsa_contract_stack.md`
8. `scripts/navigator/README.md`

## Generated Outputs To Open Locally

```text
outputs/lockport/catalog/navigation.md
outputs/lockport/query_runs/ltsa/04d_page_citations/page_review_packet.md
outputs/lockport/query_runs/ltsa/04c_source_validation/source_review_queue.md
outputs/lockport/query_runs/ltsa/04b_clause_review/clause_review.md
outputs/lockport/query_runs/ltsa/04a_contract_stack/contract_stack_assessment.md
```

## Repro Commands

```bash
.venv/bin/python scripts/navigator/inventory.py lockport --data-root data --out outputs/lockport
.venv/bin/python scripts/navigator/search_surface.py lockport --query ltsa --scope focused --data-root data --out outputs/lockport
.venv/bin/python scripts/navigator/ocr_unblock.py lockport --query ltsa --scope targeted --out outputs/lockport
.venv/bin/python scripts/navigator/ocr_quality_audit.py lockport --query ltsa --out outputs/lockport
.venv/bin/python scripts/navigator/service_structure_assessment.py lockport --query ltsa --out outputs/lockport --gt-models-root /Users/divy/code/work/infrasure_git_codes/gt_models/data/assets/lockport
.venv/bin/python scripts/navigator/clause_review.py lockport --query ltsa --out outputs/lockport --gt-models-root /Users/divy/code/work/infrasure_git_codes/gt_models/data/assets/lockport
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

## Next Action: Human Source-Page Review

### Phase A: Review Highest-Value Page Packets

Open:

```text
outputs/lockport/query_runs/ltsa/04d_page_citations/page_review_packet.md
```

Review in this order:

1. `naes_om_term`
2. `naes_om_fee`
3. `steam_host_esa_terms`
4. `major_maintenance_history`
5. `commercial_false_positive_context`

For each item, compare the snippet anchor to the rendered page images and original PDF.

### Phase B: Create Human Acceptance Artifact

Create a new Phase 4E or Phase 5 review artifact before model mutation. Suggested output:

```text
outputs/lockport/query_runs/ltsa/04e_human_source_review/
  accepted_facts.jsonl
  rejected_or_unclear_facts.jsonl
  source_review.md
```

Minimum fields:

```text
fact_family
accepted_value
unit
source_path
original_path
page_number
page_image
reviewer_status
reviewer_notes
recommended_gt_models_status
```

### Phase C: Map Accepted Values To `gt_models`

Only after Phase B:

1. Map NAES O&M fields to O&M/operator cost concepts.
2. Keep OEM LTSA placeholders open unless direct turbine-service coverage appears.
3. Map GMCH/Delphi ESA facts to `capability_envelope.yaml` D2 steam-host/offtake gaps.
4. Keep page-review risk labels with every model-facing value.

## Gotchas

- Do not treat `CSA` as OEM contractual service agreement unless turbine-service coverage is explicit.
- Do not treat HGP/inspection reports as proof that an OEM LTSA exists.
- Do not promote OCR-derived fee/term values without source-page review.
- Do not commit `outputs/` or `data/`.
- Do not mutate `gt_models` directly from navigator scripts.
