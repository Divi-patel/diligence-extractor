# 01. Industry-First vs Use-Case-First AI Extraction Strategy

> **Status:** Open
>
> **Created:** 2026-05-26
>
> **Prompt:** Before building more of the diligence extractor, step back and think through two product / architecture strategies: broad industry-first document-AI tooling vs narrow use-case-first extraction for asset diligence and model inputs.

## Discussion Framing

This note is intentionally written as a discussion record, not as a final decision. The starting point is your view; the response is my critique and suggested architecture.

**Your starting view:** there are two visible paths for emerging AI extraction products. One path starts with a document-heavy industry, such as legal, healthcare, financing, or project finance, and builds broad extraction tooling using OCR, RAG, agents, and related techniques. The other path starts with a specific use case and asks what information is actually needed, such as whether a gas plant has an LTSA, which documents prove it, and how those extracted facts flow into a model. Your bias is toward the second path because the required facts differ by domain and asset type.

**My response:** I agree with the use-case-first instinct, but I would not make the product one bespoke extractor per asset type. The stronger architecture is use-case-first discovery on top of a reusable evidence backbone. Gas plants, solar projects, storage projects, and other asset classes need different playbooks, but they should share the same core machinery for inventory, parsing, OCR routing, evidence storage, provenance, validation, query reports, and model export drafts.

**Shared working conclusion:** build the common backbone once, then create specialized playbooks for specific diligence domains. For this repo, the first playbook should be gas thermal plant diligence, and the first hard acceptance query should be Lockport LTSA evidence.

## Position

My current view: the right path is **use-case-first, platform-second**.

Do not build a generic "AI extractor for document-heavy industries." That market is real, but the generic version tends to collapse into a RAG wrapper, a document parser demo, or a workflow automation product that looks impressive until the user asks for a decision-grade answer. For diligence, the value is not "summarize this PDF." The value is:

- find the right source,
- know whether the right source is missing,
- extract the term or number with context,
- validate it against other sources,
- map it to a downstream decision or model field,
- preserve evidence so a human can trust it.

That is use-case-specific by nature. But it should not become a pile of bespoke one-off scripts. The reusable product is the **evidence substrate**: inventory, extraction routing, provenance, fact schema, query reports, and model-export adapters. The domain-specific layer is a set of **asset-class playbooks**: gas thermal, solar, wind, storage, project finance, real estate, environmental compliance.

For this repo, the first playbook should be **gas thermal plant diligence**, with Lockport as the hard acceptance case.

## The Two Approaches

### Approach 1: Industry-First Document AI

This approach starts by choosing a document-heavy industry:

- legal,
- healthcare,
- insurance,
- banking,
- real estate,
- project finance,
- energy diligence.

Then it builds a platform that ingests documents, runs OCR / parsing / RAG / agents, and answers questions or fills forms.

**Why this is attractive:**

- Big markets have obvious pain.
- Buyers already know document workflows are expensive.
- Generic infrastructure can be reused across clients.
- AI demos look good because every industry has repetitive paperwork.

**Where it breaks:**

- "Document-heavy" is not the same as "same extraction problem."
- Generic RAG can retrieve relevant text but often cannot determine whether a required document is missing.
- Industry categories are still too broad. "Legal" contains contracts, discovery, court filings, regulatory memos, board minutes, and diligence requests. Each has different truth conditions.
- Answers sound useful before they are verifiable.
- The output often stops at a chat answer, not a downstream model field, covenant tracker, risk memo, or investment committee artifact.

My critique: industry-first is a good sales segmentation, but a weak architecture boundary. The real architecture boundary is the **decision the extracted fact supports**.

### Approach 2: Use-Case-First Extraction

This approach starts with a concrete question and downstream consumer:

- Does this gas plant have an LTSA?
- What terms affect `ltsa_terms.yaml`?
- What heat rate should the dispatch model use by operating mode?
- What are the DMNC / ICAP values?
- Are there environmental constraints that alter dispatch or CapEx?
- Which contracts terminate on change of control?

Then the extraction system is designed around the evidence needed to answer those questions.

**Why this is powerful:**

- Evaluation becomes concrete. Either the LTSA answer is cited and useful, or it is not.
- The schema is pulled by the downstream task instead of invented abstractly.
- Extraction can be routed intelligently. A trial balance, scanned contract, MOR Excel workbook, and DMR PDF need different treatment.
- You can distinguish "not found" from "not yet extracted" from "blocked by OCR."
- The final output can feed actual modeling artifacts.

**Where it can go wrong:**

- It can overfit to Lockport.
- It can become consultingware: a custom notebook per asset, no framework.
- The team may miss adjacent use cases because the first target is too narrow.
- Specialized terminology can hide generic patterns that should be reusable.
- If the architecture is not modular, every new asset class becomes a rewrite.

My critique: use-case-first is the right discovery method, but it needs discipline to avoid becoming a local optimum.

## What I Think You Are Right About

You are right that the **information required differs by use case**.

A gas plant diligence pack asks about LTSA, equivalent operating hours, heat rate, outage history, CEMS, Title V, fuel optionality, steam host, ICAP, DMNC, O&M, spare parts, and turbine inspections.

A solar project finance pack asks about PPA pricing, interconnection, degradation, inverter warranties, tax equity, curtailment, resource studies, land leases, module supply, and basis risk.

A healthcare document pack asks about billing, clinical notes, prior authorization, coding, privacy, and medical necessity.

Those are not the same extraction task. They may use similar tools, but they do not share the same definition of "correct."

You are also right that having a **known downstream use** changes everything. In this repo, we are not merely answering "what does the document say?" We are filling or challenging model assumptions in `gt_models`, especially placeholder fields like `ltsa_terms.yaml`. That gives us a stronger evaluation loop than most generic document-AI projects have.

## Where I Think You Might Be Wrong

The risk is drawing the specialization boundary too low.

If we create one extractor for gas plants, another for solar plants, another for storage, another for renewable project finance, and another for oil and gas, we may accidentally duplicate the same infrastructure five times:

- file inventory,
- seller index parsing,
- OCR routing,
- table extraction,
- snippet search,
- fact schema,
- provenance representation,
- confidence / validation,
- query report generation,
- model export drafts.

Those pieces are not asset-specific. They are the common backbone.

So the split should be:

```text
Reusable backbone:
  inventory, extraction routing, OCR, validation, provenance, evidence store,
  search, query reports, model-export mechanics

Domain playbook:
  target questions, document taxonomy, aliases, extraction schemas,
  validation rules, model-field mappings, missing-document checklist
```

The playbook is use-case-specific. The backbone is generic.

## My Recommended Shape

Build a **vertical evidence framework**, not a generic extractor and not a single-asset script.

```text
                            shared evidence backbone
                                      |
        -----------------------------------------------------------
        |                         |                               |
 gas thermal playbook      solar project finance          storage playbook
        |                         |                               |
 Lockport acceptance       future solar asset             future storage asset
```

The gas thermal playbook should encode:

- canonical questions: LTSA, O&M, heat rate, EFORd, DMNC, ICAP, DHTS, CEMS, environmental constraints,
- document classes: MOR, GADS, DMR, audited FS, O&M agreement, CSA, EMA, ISDA, LGIA, Title V, trial balance,
- aliases: LEA, Lockport Energy Associates, LECC1, Plant 54041, LCF, PTIDs,
- fact schemas: `ltsa_terms`, `operating_profile`, `capacity`, `financial_profile`, `environmental_risk`,
- validation checks: numeric sanity, cross-source consistency, "evidence of absence" criteria,
- model mappings: which extracted facts affect `gt_models` YAML fields.

The general framework should know nothing special about gas turbines. It should know how to store and cite evidence.

## How Current AI Techniques Fit

### OCR And Layout Parsing

This is the first gate for diligence. If the system cannot read scanned contracts and regulatory forms, nothing else matters.

Tools like Docling and Mistral OCR show why this is no longer just `pdftotext`. Docling is built around layout analysis and table structure recognition, which matches the failure modes we saw in Lockport financial statements. Mistral's OCR API returns page-level markdown, tables, image metadata, usage info, and optional confidence scores. For data-room work, those confidence scores matter because they let us route low-quality OCR to review instead of treating it as truth.

### RAG

RAG is useful, but it is not the product.

The original RAG framing combines a model's parametric memory with a retrieved external corpus. That is good for grounding language generation in a document set. It is not enough for diligence by itself because diligence needs source completeness, exact values, cross-source conflicts, and structured model outputs.

In this repo, RAG should be a **retrieval component** inside the navigator:

- find candidate documents,
- pull relevant pages or snippets,
- support question decomposition,
- provide context to an extractor.

It should not be the source of truth. The source of truth is the evidence store.

### Structured Outputs

For extraction, schema-constrained structured output is a major improvement over "please answer in JSON." OpenAI's structured-output guidance frames this as schema-conforming extraction from unstructured text. That is exactly the pattern we need for things like LTSA terms, contract metadata, and risk flags.

But structured output does not solve source selection, OCR quality, or validation. It only constrains the shape of a model response.

### Agents And MCP-Style Tools

Agent workflows and tool protocols are useful when a query requires multiple steps:

1. search the catalog,
2. inspect candidates,
3. OCR blocked pages,
4. extract fields,
5. validate,
6. write a cited report.

The Model Context Protocol is relevant because it standardizes how models discover and invoke tools. But for this repo, agentic behavior should be constrained by named workflows first. An unconstrained agent over confidential diligence data is too easy to make impressive and too hard to audit.

The right near-term interface is not "ask anything." It is:

```bash
query lockport ltsa
query lockport source-map --field ltsa_terms.fixed_fee.monthly_usd
query lockport missing-docs --section commercial
```

### Knowledge Graphs And Entity Resolution

Energy diligence has alias problems that RAG alone handles poorly:

- Lockport Energy Associates LP,
- LEA,
- LECC1,
- LCF,
- Plant 54041,
- ORISPL 54041,
- PTID 23791 / 323769 / 323770 / 323771.

These are not fuzzy string variants. They are different identifiers in different systems. The evidence layer should eventually include a small entity graph. It does not need to be a heavy graph database at first; `entities.json` is enough until the shape proves itself.

### Prompt / Pipeline Optimization

Frameworks like DSPy point to a useful lesson: once extraction tasks are repeated, hand-written prompts become a liability. Pipelines should be measured against examples and optimized against a metric.

For this repo, that means we should eventually create small evaluation sets:

- 10 known contract clauses,
- 10 known MOR values,
- 10 known financial statement values,
- 10 "missing document" cases,
- 10 entity alias resolutions.

Then improve prompts / extractors against those examples rather than relying on vibes.

## A Better Mental Model

I would frame this project as:

```text
An evidence-traceable diligence navigator for asset-specific decision support.
```

Not:

```text
An AI document extraction tool.
```

The second framing centers the tool. The first centers the decision and evidence.

## Strategic Implications For This Repo

### 1. Lockport Is The First Acceptance Harness

Lockport is useful because it already has downstream pressure:

- `operating_profile.yaml` has real diligence-derived values.
- `ltsa_terms.yaml` is placeholder and needs evidence.
- `caveats.md` explicitly identifies unresolved model assumptions.

This is exactly what a good extraction system needs: a real consumer with specific missing facts.

### 2. The First Query Should Be LTSA

The LTSA query is strong because it tests multiple layers:

- inventory: can we find candidate agreement folders?
- search: can we identify service / OEM / maintenance language?
- extraction: can we read scanned amendments?
- tabular: can trial balances or invoices reveal service-fee streams?
- reasoning: can we distinguish O&M, commercial CSA, and OEM LTSA?
- model mapping: can we produce a draft `ltsa_terms.yaml` with evidence?

If the system can do this honestly, it is valuable.

### 3. Build Evidence Of Absence

Many generic document-AI tools fail here. In diligence, "not found" is not enough. We need:

- where we searched,
- which candidate folders were inspected,
- which files were blocked by OCR,
- which keywords and aliases were used,
- whether the seller index suggests missing expected documents.

For LTSA, a useful answer might be:

> No explicit OEM LTSA found in the data room. We inspected commercial agreements, NAES O&M agreements, CCI/CCES agreements, trial balances, and invoice folders. The room contains O&M and historical inspection records but no cited OEM service contract. Remaining uncertainty: scanned amendments X and Y require OCR.

That is a real diligence answer.

### 4. Keep Model Exports Draft-Only

The extractor should produce:

```text
outputs/lockport/query_runs/ltsa/04a_contract_stack/model_exports/ltsa_terms.yaml.draft
```

It should not directly overwrite:

```text
/Users/divy/code/work/infrasure_git_codes/gt_models/data/assets/lockport/ltsa_terms.yaml
```

The human review step is part of the product. It prevents plausible but wrong values from becoming model truth.

## The Main Product Risk

The main risk is believing that "more AI" is the advantage.

The advantage is not the model. OCR models, RAG frameworks, structured outputs, and agent tools are becoming commoditized. The advantage is the domain-specific evidence workflow:

- the question register,
- the document taxonomy,
- the model-field mapping,
- the validation rules,
- the missing-document checklist,
- the confidence discipline,
- the habit of evidence-backed outputs.

That is where the product should become smarter over time.

## What Would Change My Mind

I would become more favorable to a broader industry-first approach if:

- we process two or three asset classes and the shared layer dominates the work,
- the query templates converge across asset classes,
- model-field mappings become a thin adapter rather than the central design object,
- users primarily want broad document discovery rather than decision-specific extraction.

I would become more skeptical of the use-case-first approach if:

- every new asset needs bespoke code,
- the question register keeps expanding without reusable structure,
- extracted facts cannot be represented in a common evidence schema,
- the system cannot produce useful navigation before deep extraction.

## Working Thesis

The winning architecture is:

```text
Use-case-first discovery + reusable evidence backbone + domain playbooks.
```

For now:

```text
Gas thermal diligence playbook + Lockport LTSA acceptance query.
```

Once that works, add the second deal. Only after two deals should we generalize aggressively.

## References And Techniques

- Patrick Lewis et al., ["Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks"](https://arxiv.org/abs/2005.11401). The original RAG paper; useful for understanding retrieval as grounding, not as a full diligence system.
- IBM Research, ["Docling Technical Report"](https://research.ibm.com/publications/docling-technical-report). Relevant because Docling uses layout analysis and table-structure recognition, matching the table failures already observed in Lockport.
- Mistral Docs, ["Document AI - OCR Processor"](https://docs.mistral.ai/studio-api/document-processing/basic_ocr). Relevant for scanned diligence PDFs because it returns page markdown, tables, metadata, usage info, and optional confidence scores.
- OpenAI Docs, ["Structured model outputs"](https://developers.openai.com/api/docs/guides/structured-outputs). Relevant for schema-constrained extraction into typed fact records.
- Model Context Protocol, ["Tools specification"](https://modelcontextprotocol.io/specification/2025-06-18/server/tools). Relevant for model-controlled tool invocation, but should be constrained by named workflows in this project.
- LlamaIndex Docs, ["Agents and RAG pipelines"](https://developers.llamaindex.ai/python/framework/). Useful reference for the common modern architecture where RAG is one tool among several in an agent workflow.
- DSPy paper, ["Compiling Declarative Language Model Calls into Self-Improving Pipelines"](https://arxiv.org/abs/2310.03714). Useful long-term reference for replacing hand-tuned extraction prompts with measured, optimized language-model pipelines.

## Open Questions

1. What is the smallest evidence schema that supports both `asset_profile.md` and `gt_models` draft exports?
2. Should domain playbooks live as YAML specs, Python modules, or discussion/methodology docs first?
3. How much of LTSA extraction can be solved by file inventory + lexical search before OCR?
4. What is the threshold for "evidence of absence" in a data room?
5. When do we introduce a vector index, if lexical search plus structured metadata is enough for Phase 1?
6. How do we represent confidence separately for source retrieval, OCR quality, extraction quality, and model-field suitability?
7. What is the first second-deal query that best tests generalization?

## What Committed Would Look Like

This discussion graduates when we make two concrete decisions:

1. An ADR or methodology doc states that this repo uses a **use-case-first, evidence-backbone architecture**.
2. The Lockport LTSA query is implemented as the first named navigator workflow.

At that point, the discussion remains as the exploration record, while the committed approach moves into `docs/plans/`, `docs/methodology/`, or `docs/adr/`.
