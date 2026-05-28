# Evidence Backbone And Provenance

Start here for the question layer: [Questionnaires, Playbooks, And Acceptance Cases](./01_questionnaires_playbooks_and_acceptance_cases.md).

Read this next for tooling boundaries: [Tooling, RAG, Agents, And Structured Outputs](./03_tooling_rag_agents_and_structured_outputs.md).

> Backbone Note
> The evidence backbone is reusable infrastructure. It should not know gas-turbine-specific rules like EOH, HGP, or OEM LTSA coverage. It should know how to inventory files, route extraction, store snippets, attach quality labels, and cite findings.

## First-Time Reader Map

The evidence backbone answers a simple chain of questions:

```text
What files are in the room?
Which files might answer this question?
Can we search them?
What did we find?
How reliable is the extraction?
What conclusion can we support?
What still needs review?
```

The data flow:

```text
raw files
  |
  v
catalog records
  |
  v
query candidates
  |
  v
search / OCR snippets
  |
  v
quality labels
  |
  v
findings
  |
  v
draft model exports / review reports
```

This is the part of the system that should scale across asset classes.

## Why This Matters

Diligence answers need provenance because users act on them. A sentence like:

```text
The agreement expires in 2024.
```

is not decision-grade until it becomes:

```text
The NAES O&M amendment appears to extend the term through December 31, 2024.
Source: D-64, OCR snippet from the executed Amendment 10.
Quality: image-heavy PDF, watermark bleed, table layout review, stamp/barcode review.
Status: supported but source-page review required before model update.
```

The second version is longer, but it lets a reviewer decide what to trust.

## The Core Backbone Artifacts

| Stage | Artifact | Main question answered | What it does not prove |
|---|---|---|---|
| Inventory | `catalog/files.jsonl`, `catalog/navigation.md` | What is in the room? | Whether a document contains the needed clause. |
| Candidate ranking | `query_runs/<query>/01_candidates/candidates.jsonl` | Which files are likely relevant from metadata? | That the highest ranked file is the answer. |
| Focused search surface | `query_runs/<query>/search_index/snippets.jsonl` | Which selected documents contain relevant terms? | That snippets are complete or fact-ready. |
| OCR unblock | `query_runs/<query>/03_ocr_unblock/extraction/pdf_ocr/manifest.json` | Which scanned/failed documents became searchable? | That OCR text captured every visual or numeric detail. |
| Quality audit | `query_runs/<query>/03_quality/ocr_quality_manifest.jsonl` | What review risks attach to OCR output? | That the fact is correct. |
| Findings | `query_runs/<query>/04*/.../*.jsonl` | What conclusion is supported, unclear, blocked, or not found? | That a human has accepted it for final model use. |
| Source validation | `query_runs/<query>/04c_source_validation/validated_facts.jsonl` | Which workbook rows or native PDF text refs can be checked directly? | That OCR-heavy clauses or final model values have been accepted. |
| Page citations | `query_runs/<query>/04d_page_citations/page_citations.jsonl` | Which original PDF pages should a reviewer open? | That OCR-derived page windows are exact or that values are model-ready. |
| Draft export | `query_runs/<query>/04*/model_exports/*.draft` | How could the finding map downstream? | That downstream repo should be mutated automatically. |

Each stage narrows uncertainty but does not remove all uncertainty.

## Provenance In Plain Language

Provenance means:

```text
where did this claim come from,
how was it extracted,
what quality risks apply,
and what review status does it deserve?
```

For a diligence extractor, provenance should include:

| Field type | Example |
|---|---|
| Source identity | seller ID, original path, local path, converted path |
| Location | page, snippet, sheet, row, cell, or section |
| Extraction method | native conversion, OCR, workbook profile, manual review |
| Evidence text | snippet or sampled row |
| Quality labels | `numeric_integrity_review`, `watermark_bleed_risk`, `signature_or_stamp_image_review` |
| Finding status | `supported`, `unclear`, `blocked`, `not_found_in_current_search_surface` |
| Confidence | high / medium / low with reason |
| Model target | downstream field or gap affected |

Without these, the system is only producing assertions.

## Evidence Statuses

The status vocabulary is part of the product.

| Status | Meaning | Example |
|---|---|---|
| `supported` | Current evidence supports the finding within stated scope. | NAES O&M agreement layer is supported. |
| `not_found_in_current_search_surface` | Search coverage did not support the evidence, but this is not final absence. | Direct OEM LTSA/OEM CSA not supported by Phase 4A surface. |
| `blocked` | The source likely matters but cannot be read or processed yet. | Encrypted or OCR-failed PDF. |
| `unclear` | Some evidence exists but not enough for a conclusion. | NYISO ICAP documents appear adjacent but not conclusive. |
| `needs_review` | Candidate evidence exists but cannot be model-ready yet. | OCRed invoice numbers require page/workbook validation. |
| `belongs_to_D1` | The answer should come from public/open-data work, not data-room extraction. | Some FERC/NYISO checks. |

These statuses prevent false certainty.

## Non-Findings Are Evidence Too

One of the hardest parts of diligence extraction is saying "we did not find it" correctly.

Bad answer:

```text
No OEM LTSA exists.
```

Better answer:

```text
No direct OEM LTSA/OEM CSA/turbine-service agreement is supported by the current
Lockport LTSA search surface. This is not final absence. Remaining work includes
source-page review, blocker review, and financial-line review.
```

The difference is scope. The better answer says exactly what was searched and what was not proved.

## How Quality Labels Change Downstream Status

Quality labels should not sit in a separate report and disappear. They should travel with findings.

Example:

```text
OCR snippet says: monthly fee = $X
Quality labels: numeric_integrity_review, table_layout_review, watermark_bleed_risk
Recommended downstream status: placeholder_until_source_review
```

The value may be useful for targeting. It is not model-ready.

## Conflicts And Reconciliation

The evidence backbone should expect conflicts:

- a contract says one fee;
- an invoice shows a different billed amount;
- a trial balance rolls up the fee differently;
- an amendment changes term or pricing;
- OCR and workbook values disagree.

The first system response should not force reconciliation. It should represent the conflict:

```text
finding A: contract clause candidate
finding B: invoice magnitude candidate
relationship: conflict_or_needs_reconciliation
next action: source-page and workbook review
```

Reconciliation is a later review step.

## What The Framework Includes

The current backbone has:

- seller-index parsing;
- local path matching;
- metadata classification;
- query candidate ranking;
- focused PDF/workbook search surfaces;
- targeted OCR unblock;
- OCR quality audit;
- structured Phase 4A findings;
- source coverage summaries;
- source-validation and page-citation packets;
- draft model export files.

## What The Framework Leaves Out For Now

Still open:

- canonical `facts.jsonl` schema across all queries;
- final page-citation normalization across OCR vendors and PDF text layers;
- full workbook ingestion;
- human source-page review tracking;
- conflict-resolution records;
- full entity graph.

## Source Basis And Certainty

| Claim | Basis | Certainty |
|---|---|---|
| Provenance must include extraction method and quality. | Lockport OCR quality audit and Phase 4A findings. | High. |
| Non-findings need scoped coverage language. | Lockport direct OEM LTSA non-finding. | High. |
| Draft exports should not mutate downstream model repos automatically. | `gt_models` handoff workflow and current repo conventions. | High. |
| Conflict representation can wait until facts schema exists. | Current phase has structural findings more than conflicting numeric facts. | Medium. |

## Open Questions Before Generalizing

- What should become the canonical `facts.jsonl` schema after Phase 4A?
- How should page numbers and sheet/cell references be normalized across PDF, OCR, and workbook sources?
- Should quality labels be shared across all query types or namespaced by extraction method?
- How should conflicting facts be represented before a human resolves them?
- What is the minimum viable human-review record?
