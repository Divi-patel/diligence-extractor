# Tooling, RAG, Agents, And Structured Outputs

Start here for the evidence layer: [Evidence Backbone And Provenance](./02_evidence_backbone_and_provenance.md).

Read this next for OCR-specific failure modes: [OCR, Layout, And Real-World Failure Modes](./04_ocr_layout_and_real_world_failure_modes.md).

> Tooling Note
> Tools are replaceable. The important design question is not "which tool is coolest?" but "what failure mode does this tool reduce, and what new review obligation does it introduce?"

## First-Time Reader Map

The tool stack should be understood as a sequence of helpers:

```text
parsers / OCR
  make documents readable

search / RAG
  find relevant context

structured outputs
  constrain extraction shape

agents / MCP-style tools
  orchestrate multi-step workflows

evidence store
  remains the source of truth
```

The last line matters. Tool output is not truth until it is attached to sources, statuses, and quality labels.

## Why This Matters

AI tooling makes it easy to jump directly from document to answer:

```text
PDFs -> model -> answer
```

That path is too thin for diligence. A safer path is:

```text
PDFs
  -> OCR / parsing
  -> snippets / tables
  -> source references
  -> quality labels
  -> structured extraction
  -> validation
  -> findings
  -> draft exports
```

Each tool has a role. No single tool owns the whole workflow.

## OCR And Layout Parsing

OCR and layout parsing are the first gate. If the system cannot read a scanned contract, rotated regulatory form, or wide table, all downstream model reasoning is fragile.

Document shape should drive tool choice:

| Source shape | Typical risk | Better tool class |
|---|---|---|
| Native prose contract | Long clauses and definitions. | Text/Markdown conversion plus clause search. |
| Native financial statement | Tables and multi-column layouts. | Layout/table-aware parsing. |
| Scanned contract | No text layer, signatures/stamps as images. | OCR plus source-page review. |
| Rotated/landscape regulatory form | Reading order and column headers. | Layout-aware OCR or visual model review. |
| Invoice or trial balance PDF | Numeric/table corruption. | Workbook source if available; otherwise table-specific extraction and review. |

Docling matters here because it is a local-first document conversion stack with PDF understanding, table handling, OCR support, and structured exports. Mistral OCR is useful as an external reference point for hosted OCR that returns page markdown, table/image metadata, page dimensions, and optional confidence signals.

Neither tool removes review. They change what review becomes possible.

## Local / Open-Source Tools vs Hosted Services

For confidential diligence, tool choice is also a data-governance decision.

| Choice | Use when | Watch for |
|---|---|---|
| Local/open-source | Confidential data should stay local; repeatability, cost, and auditability matter. | Dependency drift, weaker hard-scan accuracy, local compute limits, less confidence metadata. |
| Hosted OCR/model API | A small set of hard blockers justifies better OCR/layout/vision reasoning. | Data handling policy, cost, latency, model version changes, vendor lock-in. |
| Hybrid | Most docs are local, high-value blockers escalate. | Requires explicit routing, manifests, and per-source extraction method records. |

Practical default:

```text
local-first
  -> targeted hosted escalation only for high-value blockers
  -> always record method and quality labels
```

## RAG

RAG is useful. It is not the product.

Good RAG use:

- retrieve likely clauses from a large room;
- help decompose a question into sub-questions;
- assemble context for a structured extractor;
- support analyst navigation;
- compare snippets across related documents.

Bad RAG use:

- generated answer becomes source of truth;
- no source coverage report;
- no distinction between missing, blocked, and not searched;
- no OCR quality propagation;
- no structured model-target mapping;
- no evidence-of-absence discipline.

In this repo, RAG should come after deterministic inventory and search surfaces. It should retrieve from known artifacts, not directly from an ungoverned pile of files.

## Structured Outputs

Structured outputs are useful when the system already knows what schema it wants.

Good use:

```text
selected source page / snippet
  -> schema-constrained extraction
  -> fact candidate with source refs and status
```

Bad use:

```text
all documents
  -> model invents JSON-looking answer
  -> downstream model treats it as fact
```

The schema should include review information, not just values.

Minimum useful structure:

| Field family | Why it matters |
|---|---|
| Value / conclusion | The extracted content or assessment. |
| Status | Whether it is supported, unclear, blocked, needs review, etc. |
| Source refs | Where the evidence came from. |
| Quality labels | OCR/table/layout risks. |
| Confidence | Strength of current support. |
| Model target | Downstream field or decision affected. |

## Agents And MCP-Style Tools

Agent workflows can help when the task requires tool orchestration:

```text
search catalog
  -> select candidates
  -> inspect snippets
  -> OCR blockers
  -> extract facts
  -> validate
  -> render report
```

The risk is unconstrained autonomy. A diligence agent should not be free to "do whatever seems helpful" over confidential files. It should operate inside named workflows:

| Workflow property | Requirement |
|---|---|
| Inputs | Explicit asset, query, and source set. |
| Tools | Known scripts or services with logged outputs. |
| Writes | Generated artifacts under `outputs/`; no automatic model repo mutation. |
| Failures | Machine-readable statuses. |
| Review gates | Required before model-ready facts. |

MCP-style protocols matter because they standardize tool/resource access. In diligence, that is useful only if the workflow also enforces permissions, logging, and review boundaries.

## Knowledge Base Layering

The phrase "knowledge base" can mean several different things. Keep them separate.

| Knowledge type | Example | Current home |
|---|---|---|
| Generic methodology | Evidence store is source of truth. | `docs/learning_logs/` |
| Domain knowledge | OEM LTSA protects turbine; O&M runs plant. | `docs/playbooks/` and `gt_models/docs/learning_logs/` |
| Acceptance-case context | Lockport has NAES O&M agreement candidates. | `docs/plans/lockport_question_register.md`, findings, outputs |
| Run evidence | D-64 OCR snippet supports a term candidate. | `outputs/<asset>/query_runs/<query>/` |
| Tool reference | Docling / Mistral / OpenAI / MCP docs. | `docs/learning_logs/references/` |

Domain knowledge can guide extraction. It is not evidence that a document exists.

## Tool Selection Checklist

Before adding or switching a tool, answer:

- What failure mode does it address?
- What source types does it improve?
- What new failure modes does it introduce?
- Does it preserve page, table, image, and confidence metadata?
- Can its output be reproduced?
- Can it run locally if confidentiality requires it?
- How will its output be represented in provenance?
- What human review remains necessary?

## Source Basis And Certainty

| Claim | Basis | Certainty |
|---|---|---|
| RAG should be a retrieval component, not source of truth. | Current strategy discussion and evidence-backbone design. | High. |
| Structured output is useful only after source selection. | Phase 4A evidence contract and model-export needs. | High. |
| Local-first with targeted escalation is the right current default. | Confidential data-room context and current local pipeline. | Medium-high. |
| MCP-style tooling is useful later but should stay constrained. | Framework north-star and current workflow needs. | Medium. |

## Open Questions Before Generalizing

- When should Markdown playbook knowledge become machine-readable config?
- Should external OCR confidence scores become first-class quality labels?
- What should the first RAG index store: chunks, pages, snippets, facts, or all of them?
- How should tool-call logs be stored for auditability?
- What is the first agent workflow worth implementing after deterministic CLIs?
