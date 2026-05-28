# Diligence Extractor Mental Model

Start here for the roadmap: [Diligence Extractor Learning Docs Plan](../plans/00_learning_plan.md).

Read this next for the question-design layer: [Questionnaires, Playbooks, And Acceptance Cases](./01_questionnaires_playbooks_and_acceptance_cases.md).

> Status Note
> This guide is a methodology guide, not an implementation spec. The concrete navigator implementation is documented in [Navigator Architecture](../../navigator_architecture.md), and Lockport-specific evidence lives in the findings and generated outputs.

## First-Time Reader Map

If this topic is new, do not start with OCR, RAG, vector databases, agents, or prompts. Start with the diligence problem.

```text
Someone has a messy data room.
They need to make a decision.
The decision depends on facts hidden across PDFs, spreadsheets, filenames, and missing documents.
The extractor's job is to find, qualify, and cite those facts.
```

The basic workflow is:

```text
raw data room
      |
      v
inventory: what is here?
      |
      v
question register: what are we trying to answer?
      |
      v
source targeting: which files could answer it?
      |
      v
extraction surface: which content is searchable / blocked / low quality?
      |
      v
evidence records: what is supported, unclear, blocked, or not found?
      |
      v
model-facing or decision-facing draft
      |
      v
human review before final use
```

That is the core mental model: **diligence extraction is evidence routing plus evidence qualification**, not just text extraction.

## Why This Matters

Most document-heavy AI products look similar in a demo:

```text
upload documents -> ask question -> receive answer
```

That demo shape is not enough for diligence. In diligence, the important questions are not only "what does this document say?" They are:

- Did we find the right document?
- Did we search the right part of the data room?
- Is the document native text, scanned, watermarked, or table-heavy?
- Is this a fact, a candidate fact, a non-finding, or a blocker?
- Does the answer map to a model field, investment risk, covenant, or diligence checklist item?
- Can a human open the source and verify the claim?

A system that cannot answer those questions can still sound fluent. It just will not be reliable.

## The Product Is Not The Tool

The repo uses tools: PDF converters, OCR, spreadsheet readers, deterministic search, and eventually structured extraction. Those are not the product.

The product is a repeatable evidence workflow:

| Tool layer | What it can do | What it cannot prove alone |
|---|---|---|
| PDF conversion | Make native text readable. | That the right document was selected. |
| OCR | Make scanned pages searchable. | That signatures, stamps, tables, or numbers are reliable. |
| Keyword search | Find likely snippets. | That a document is absent if no snippet appears. |
| RAG | Retrieve and synthesize context. | That source coverage is complete or model values are validated. |
| Structured outputs | Enforce response shape. | That the source text is correct or sufficient. |
| Agent tools | Orchestrate multi-step work. | That the result should be trusted without evidence review. |

The extractor should treat every tool output as an intermediate artifact until provenance and quality are attached.

## The Middle Ground: Use-Case-First, Platform-Second

The project should avoid two weak extremes.

| Extreme | Typical failure |
|---|---|
| Top-down generic document AI | Builds broad infrastructure before knowing what a correct diligence answer looks like. Often collapses into a RAG wrapper. |
| Bottom-up one-off extraction | Solves one asset but duplicates source inventory, OCR routing, schemas, reports, and provenance every time. |

The better pattern is:

```text
bottom-up acceptance question
        |
        v
domain playbook
        |
        v
reusable evidence backbone
        |
        v
reviewable output
        |
        v
refactor only what repeats
```

This is use-case-first, platform-second. The first use case teaches what correctness means. The platform emerges from repeated patterns.

## The Three Layers

Every concept should be placed in one of three layers.

```text
Reusable evidence backbone
  what every diligence extractor needs:
  inventory, path matching, extraction routing, snippets,
  provenance, quality labels, evidence records, query reports

Domain playbook
  what one asset class or diligence domain needs:
  canonical questions, aliases, source classes, false-positive rules,
  validation rules, model-field mappings

Acceptance case
  one real data room that proves the workflow:
  Lockport LTSA/O&M, Deal 2, future solar asset, future storage asset
```

The promotion rule:

| If a concept... | Put it... |
|---|---|
| appears across asset classes | in the reusable backbone |
| is specific to gas thermal diligence | in the gas thermal playbook |
| is specific to Lockport | in Lockport findings, outputs, or question register |
| is still being debated | in discussions |
| is a final architecture decision | in a future ADR |

This keeps the framework generic without becoming vague.

## A Tiny Example

Weak workflow:

```text
User: Does Lockport have an LTSA?
System: I found NAES O&M Agreement. Yes.
```

Why this is wrong:

- NAES O&M is not automatically an OEM LTSA.
- The system has not distinguished operator contract from turbine-service contract.
- It has not explained which files were searched.
- It has not carried OCR quality.
- It may overwrite model assumptions incorrectly.

Better workflow:

```text
Question:
  What service contract stack governs Lockport?

Evidence layers:
  NAES O&M operator: supported
  OEM LTSA/OEM CSA: not supported by current search surface, not final absence
  GE/HGP inspection evidence: supported as major-maintenance history
  CCI/CCES CSA/ISDA/EMA: commercial context, not turbine service
  Delphi/GMCH ESA: steam-host / steam-offtake evidence

Model impact:
  do not replace OEM LTSA-shaped placeholders yet
  review NAES fee clauses separately
  propagate OCR quality labels before model use
```

The second workflow is more useful because it preserves structure, uncertainty, and model impact.

## Lifecycle Of A Diligence Answer

A mature answer passes through several states.

| State | Meaning | Example |
|---|---|---|
| Candidate | The metadata or filename suggests relevance. | `NAES O&M Agreements/LEA O&M Agreement...pdf` |
| Searchable | The content can be searched or sampled. | OCR converted the scanned agreement. |
| Snippet-supported | A snippet supports a possible conclusion. | Text says "Operation and Maintenance Agreement." |
| Finding-supported | A structured finding maps evidence to a question. | `third_party_om_operator` is supported. |
| Review-needed | Evidence is useful but not model-ready. | OCR labels include `table_layout_review`. |
| Model-ready | A human has validated source page / sheet / cell. | A fee clause is reviewed and cited. |

Skipping states is where diligence extractors become dangerous.

## What The Framework Includes

The current framework includes or is moving toward:

- data-room inventory;
- seller index parsing;
- local path matching;
- candidate ranking;
- focused search surfaces;
- targeted OCR unblock;
- OCR quality labeling;
- structured contract-stack findings;
- draft model exports;
- methodology learning logs.

## What The Framework Leaves Out For Now

The framework intentionally does not start with:

- open-ended chat over the whole data room;
- broad full-room OCR for every scanned PDF;
- automatic writes to `gt_models`;
- model-ready numeric extraction from OCR tables;
- a heavy knowledge graph before repeated entity-resolution needs appear.

Those may become useful later, but they should be pulled by demonstrated need.

## Source Basis And Certainty

| Claim | Basis | Certainty |
|---|---|---|
| Use-case-first/platform-second is the right strategy here. | [Industry-first vs use-case-first discussion](../../discussions/01_industry_vs_use_case_first_extraction.md), Lockport implementation experience. | High for this repo. |
| Evidence store should be source of truth, not RAG output. | [Framework north star](../../plans/framework_north_star.md), OCR/findings experience. | High. |
| Quality labels must propagate to downstream model status. | [Lockport OCR quality audit](../../findings/lockport/04_ltsa_ocr_quality_audit.md), [Phase 4A findings](../../findings/lockport/05_ltsa_contract_stack_assessment.md). | High. |
| Markdown learning logs are the right long-term knowledge home. | Current documentation preference and `gt_models` precedent. | Medium; may evolve into structured config. |

## Open Questions Before Generalizing

- When should Markdown playbook knowledge become machine-readable config?
- What evidence schema should become canonical across query types?
- How much entity resolution is needed before processing the second or third deal?
- What is the minimum evidence coverage needed before claiming a document or term is absent?
- Which status labels are generic, and which should remain query-specific?
