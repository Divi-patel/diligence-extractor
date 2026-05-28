# OCR, Layout, And Real-World Failure Modes

Start here for tooling context: [Tooling, RAG, Agents, And Structured Outputs](./03_tooling_rag_agents_and_structured_outputs.md).

Read the raw failure catalog when you need examples: [PDF Nuances](../../nuances.md).

> Practical Rule
> OCR is a search unlock, not a truth guarantee. It helps you find where to look. It does not by itself make a clause, signature, table, or number model-ready.

## First-Time Reader Map

Real diligence documents are visual artifacts before they are text artifacts.

```text
source page
  includes text, layout, tables, stamps, signatures, barcodes, handwriting, watermarks
        |
        v
OCR / parser output
  captures some of that information and drops or distorts some of it
        |
        v
searchable text
  useful for finding candidate pages
        |
        v
quality labels
  tell the reviewer what may be unsafe
        |
        v
source-page / workbook validation
  needed before model-ready facts
```

The extractor should never forget that OCR output is a lossy representation of the page.

## Why This Matters

The most dangerous extraction failures are not empty outputs. They are plausible outputs that quietly lost or corrupted something important.

Examples from this repo:

- a scanned DMR produced non-empty watermark-only text;
- financial tables can shatter labels away from values;
- watermark letters can enter table cells;
- wide tables can lose column relationships;
- signatures, stamps, seals, and barcodes may be image-only;
- landscape or rotated pages can produce bad reading order.

These are not edge cases. They are normal diligence-document conditions.

## The Page Has More Than Text

Before trusting OCR, remember what may exist on a page:

| Page element | Why it matters | Why text extraction may miss it |
|---|---|---|
| Signature | Execution status, party approval, amendment validity. | Often image-only. |
| Red stamp / seal | Confidentiality, filing status, approval, notary, regulatory status. | May not OCR cleanly or may appear as noise. |
| Barcode / scan label | Page identity, filing packet, document management artifact. | OCR may capture digits without meaning. |
| Watermark | Confidential/draft status; can contaminate OCR text. | May be extracted as normal text or bleed into tables. |
| Rotated header | Column meaning in regulatory forms. | OCR may read it separately from the column values. |
| Table grid | Relationship between label and value. | Markdown conversion can flatten or fuse cells. |
| Handwritten mark | Initials, redlines, dates, corrections. | Often invisible to text extraction. |

This is why source-page review remains part of the workflow.

## Failure Modes That Look Like Success

| Failure mode | What it looks like | Why it matters | Handling |
|---|---|---|---|
| Watermark-only output | File converts with repeated `Confidential Infrasure`. | Non-empty output contains no real document content. | Label `watermark_only_risk`; treat as blocked. |
| Watermark bleed | Confidential stamp appears inside clauses or cells. | Can corrupt terms or numbers. | Label `watermark_bleed_risk`; page review. |
| Table column shatter | All row labels appear, then all values separately. | Values can attach to the wrong labels. | Table-specific extraction or workbook source. |
| Table cell fusion | `0 4037` or two dates/amounts appear in one cell. | Numeric facts silently change. | `numeric_integrity_review`; validate cell/page. |
| Landscape/rotation drift | Headers and values read in wrong order. | Regulatory forms and wide tables become unreliable. | `orientation_review`; layout-aware extraction. |
| Signature/stamp loss | OCR text omits execution marks. | Contract status can be wrong. | `signature_or_stamp_image_review`; inspect page image. |
| Barcode artifact | OCR captures label characters but not context. | Reviewer may misread packet/page status. | `stamp_or_barcode_review`; inspect image. |
| Header/footer leakage | Page numbers or repeated headers dominate snippets. | Search quality drops and snippets mislead. | Cleanup/noise filtering; not a fact source. |

## Quality Labels In This Repo

The Phase 3 OCR quality audit uses labels that should propagate into later findings.

| Label | First-time meaning | Downstream handling |
|---|---|---|
| `orientation_review` | Reading order may be affected by rotated or landscape pages. | Do not trust table/row order without visual review. |
| `watermark_bleed_risk` | Watermark/stamp text may contaminate real content. | Review clauses and numbers against page image. |
| `watermark_only_risk` | OCR output may contain little beyond watermark text. | Treat as blocked evidence. |
| `stamp_or_barcode_review` | Non-text marks may matter. | Inspect page image before relying on status marks. |
| `signature_or_stamp_image_review` | Signatures, seals, or stamps may be image-only. | Confirm execution/approval visually. |
| `visual_artifact_review` | Page contains image artifacts that OCR may omit. | Use OCR for search only. |
| `table_layout_review` | Table structure may not survive conversion. | Avoid structured ingestion until table-specific review. |
| `numeric_integrity_review` | Numbers may be corrupted by OCR/layout/watermark. | Verify every model-facing number. |
| `small_ocr_output_review` | OCR output is short but may still contain key text. | Side-by-side review before extracting clauses. |

## How One OCR Snippet Should Be Used

Suppose OCR returns:

```text
Section 8.1 Term ... expire on December 31, 2024 ...
```

Bad use:

```text
Set contract term end date to 2024-12-31 in the model.
```

Better use:

```text
Create a supported candidate finding:
  term clause likely appears in D-64
  source page review required
  quality labels include watermark/table/stamp risks
  downstream status remains placeholder_until_source_review
```

Then a reviewer validates the source page before final model use.

## Contract Documents vs Numeric Documents

OCR risk differs by document type.

| Document type | OCR can often support | OCR should not finalize |
|---|---|---|
| Contract / amendment | Finding clause candidates, parties, definitions, term language. | Execution status, handwritten edits, exact dates/fees without page review. |
| Invoice | Finding vendor, invoice number, possible amount candidates. | Amounts, totals, tax, allocations without source validation. |
| Trial balance PDF | Finding account names or likely fee lines. | Model-ready amounts or row relationships. |
| Inspection report | Finding HGP/CI/MI mentions and narrative. | Exact component condition tables or quantified outage impacts without review. |
| Regulatory form | Finding document type and rough content. | Table values, rotated headers, signed filing status without visual/layout review. |

## Source-Page Review Loop

The safe loop is:

```text
OCR/search hit
  |
  v
open source page or workbook
  |
  v
confirm text, layout, marks, and numbers
  |
  v
record reviewed source reference
  |
  v
promote status from needs_review to model-ready candidate
```

Until that loop is done, extracted content should remain search evidence or candidate evidence.

## How It Shows Up In This Repo

| Repo artifact | Lesson |
|---|---|
| [PDF Nuances](../../nuances.md) | PDF conversion has predictable failure modes; validation is necessary. |
| [DMR watermark-only output](../../findings/lockport/03_markitdown_dmr_2024.md) | Non-empty output can still be useless. |
| [Lockport OCR quality audit](../../findings/lockport/04_ltsa_ocr_quality_audit.md) | Quality labels should be produced before Phase 4 extraction. |
| [Lockport contract-stack findings](../../findings/lockport/05_ltsa_contract_stack_assessment.md) | OCR quality labels should propagate into structured findings. |
| [Lockport page citation packet](../../findings/lockport/08_ltsa_page_citation_packet.md) | OCR-derived page windows need explicit confidence labels and original source paths. |

## What The Framework Includes

- targeted OCR for model-facing blockers;
- quality labels over OCR outputs;
- distinction between searchable and model-ready;
- explicit `requires_source_page_review`;
- page-image citation packets for review-gated PDF evidence;
- draft exports rather than direct model mutation.

## What The Framework Leaves Out For Now

- automatic side-by-side review UI;
- table-structure confidence scoring;
- automatic signature/stamp classification;
- human review status tracking after source-page review.

## Source Basis And Certainty

| Claim | Basis | Certainty |
|---|---|---|
| OCR text should be treated as search evidence first. | Lockport OCR quality audit and prior PDF experiments. | High. |
| Numeric/table values need source validation. | MOR/audited FS/DMR findings and trial-balance OCR labels. | High. |
| Visual marks need separate review. | OCR quality labels and contract/OCR findings. | High. |
| Page-image citation packets are useful review artifacts. | Lockport Phase 4D citation packet. | High for PDF-backed contract evidence. |

## Open Questions Before Generalizing

- Should rendered page images become part of the durable evidence record or remain regenerated review aids?
- Should table extraction have a separate confidence model from OCR text?
- Which quality labels are generic enough to become backbone constants?
- How should human source-page review be recorded as a later status?
- Should OCR reruns preserve tool version, page image hash, and prompt/config metadata?
