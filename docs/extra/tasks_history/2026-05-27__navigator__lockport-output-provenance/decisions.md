# Decisions: Lockport Navigator Output And Provenance

## 1. Use Query-Run Output Structure

### Decision

Store generated outputs as:

```text
outputs/<asset>/
  catalog/
  query_runs/<query>/
  analytics/
  evidence_store/
```

Archive the original flat Lockport outputs under `_legacy_flat_20260527/` for local comparison only.

### Rationale

The flat structure mixed catalog artifacts, search results, model exports, evidence, and reports. That would break once more diligence questions are added. A query-run structure keeps each question self-contained while preserving one asset-wide catalog.

## 2. Keep Generated Artifacts Out Of Git

### Decision

Keep `data/` and `outputs/` gitignored. Add checked-in summary docs when generated output state needs to be visible.

### Rationale

The generated outputs can include confidential paths, large rendered images, and regenerable artifacts. They are useful locally but should not become repo history. Checked-in summaries like `docs/findings/lockport/09_lockport_output_map_and_categorization.md` provide visibility without committing generated data.

## 3. Treat LTSA/O&M As A Contract Stack

### Decision

Classify evidence into independent layers:

- `oem_ltsa_or_oem_csa`
- `third_party_om_operator`
- `major_maintenance_or_inspection`
- `steam_host_or_esa`
- `energy_management_or_credit_support`
- `other_service_contract`

### Rationale

An OEM LTSA protects turbine-service risk. A NAES O&M agreement runs the plant. Both can exist at the same time. Mixing them would produce the wrong model structure, not just wrong parameter values.

## 4. Preserve Non-Findings As Scoped Coverage

### Decision

Direct OEM LTSA/OEM CSA is recorded as not found in the current search surface, not absent from the data room.

### Rationale

Metadata, search snippets, and OCR outputs cannot prove final absence unless the coverage criteria are explicit and complete. The current system has a scoped non-finding, not an evidence-of-absence package.

## 5. Propagate OCR Quality Labels

### Decision

OCR-derived evidence carries labels such as `watermark_bleed_risk`, `stamp_or_barcode_review`, `table_layout_review`, `visual_artifact_review`, and `numeric_integrity_review`.

### Rationale

Downstream model status depends on extraction quality. An OCR-derived value with table or watermark risk should not arrive in `gt_models` as `real_reported`.

## 6. Add Page-Citation Packets Before Model Updates

### Decision

Phase 4D renders page-image citation packets for review-gated PDF evidence before any model mutation.

### Rationale

Contract AI requires source traceability. A reviewer needs seller path, local path, snippet anchor, quality labels, and page images. Native PDF text hits can use exact pages. OCR-derived evidence must be labeled as full short-document, estimated page window, or low-confidence fallback.

## 7. Use Learning Logs For Durable Methodology

### Decision

Create `docs/learning_logs/` for generic diligence-extractor lessons, separate from plans, findings, discussions, and gas-thermal playbooks.

### Rationale

The repo is building a repeatable process, not just a Lockport script. Learning logs capture reusable ideas: use-case-first/platform-second, question registers, evidence backbone, OCR failure modes, RAG/tooling boundaries, and Lockport as a case study.

## 8. Do Not Mutate `gt_models` Directly

### Decision

Navigator scripts write draft model exports under `outputs/lockport/query_runs/ltsa/.../model_exports/`, but do not write into `/Users/divy/code/work/infrasure_git_codes/gt_models`.

### Rationale

`gt_models` should receive reviewed inputs, not unaccepted OCR/search artifacts. Draft exports are a handoff surface, not an automatic source of truth.
