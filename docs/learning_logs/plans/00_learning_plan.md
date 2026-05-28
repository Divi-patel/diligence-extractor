# Diligence Extractor Learning Docs Plan

## Purpose

This learning area is for building durable understanding of how to design diligence extractors. It sits above individual scripts and below product strategy. The docs should explain the reusable process slowly enough for a first-time reader, while grounding every lesson in the real Lockport work already done in this repo.

No code changes are part of this learning-doc track. The goal is to preserve methodology, not to implement another extraction phase.

## Core Thesis

The right architecture is not:

```text
generic document AI platform
```

and not:

```text
one-off extractor for one data room
```

The useful middle ground is:

```text
bottom-up diligence question
        |
        v
domain playbook
        |
        v
reusable evidence backbone
        |
        v
model-facing or decision-facing output
```

The learning logs should make this middle path concrete enough that future asset classes can reuse it.

## Folder Structure

```text
docs/learning_logs/
  README.md
  plans/
    00_learning_plan.md
  basics/
    00_diligence_extractor_mental_model.md
    01_questionnaires_playbooks_and_acceptance_cases.md
    02_evidence_backbone_and_provenance.md
    03_tooling_rag_agents_and_structured_outputs.md
    04_ocr_layout_and_real_world_failure_modes.md
  case_studies/
    01_lockport_ltsa_contract_stack.md
  references/
    00_curated_reference_map.md
```

## First Writing Phase

The first pass should consolidate what this repo already learned:

- use-case-first, platform-second extraction strategy;
- questionnaire and playbook design;
- acceptance cases as the check against generic abstraction;
- inventory, search, OCR, evidence, and model-export boundaries;
- OCR and PDF failure modes that look like success;
- RAG and agents as components, not the source of truth;
- Lockport LTSA/O&M contract-stack assessment as the first model-facing example.

## Writing Standards

These docs should read like learning guides, not terse project notes.

Use this style:

- Start with a first-time reader map before technical detail.
- Explain the diligence problem before the software object.
- Use small ASCII diagrams for workflows and state transitions.
- Use tables for terms, layers, statuses, and source/certainty notes.
- Separate reusable methodology from domain-specific and asset-specific facts.
- Include "what the framework includes" and "what it leaves out" when a boundary matters.
- Include "source basis and certainty" so future readers know whether a claim is proven, inferred, or only a current preference.
- Prefer concrete Lockport examples, but label them as examples.
- Do not copy full findings or plans; summarize and link.

Good guide shape:

```text
# Topic Name

Start here / read next links
> Scope or status note

## First-Time Reader Map
## Why This Matters
## Plain-English Concept
## Reusable Pattern
## Concrete Example
## What The Framework Includes
## What The Framework Leaves Out
## Source Basis And Certainty
## Open Questions Before Generalizing
```

## Basics Guide Roadmap

| Order | File | Main question answered | Must include |
|---:|---|---|---|
| 0 | `basics/00_diligence_extractor_mental_model.md` | What are we building, and why is it not just RAG or PDF conversion? | Use-case-first/platform-second, three layers, lifecycle of a diligence answer, source basis. |
| 1 | `basics/01_questionnaires_playbooks_and_acceptance_cases.md` | How do questions pull the extractor toward useful evidence? | Question anatomy, playbook design, acceptance-case discipline, reusable template. |
| 2 | `basics/02_evidence_backbone_and_provenance.md` | What reusable evidence machinery does every extractor need? | Artifacts, statuses, provenance fields, non-findings, quality propagation. |
| 3 | `basics/03_tooling_rag_agents_and_structured_outputs.md` | Where do modern AI tools fit without becoming the source of truth? | OCR/layout, local-vs-hosted tooling, RAG boundaries, structured output schema shape, agent guardrails. |
| 4 | `basics/04_ocr_layout_and_real_world_failure_modes.md` | Why does OCR/search output need quality labels and page review? | Visual page elements, failure modes that look like success, quality labels, source-page review loop. |
| 5 | `case_studies/01_lockport_ltsa_contract_stack.md` | How did Lockport change the generic methodology? | Starting misread, domain correction, workflow, contract layers, model impact, generic/domain/asset-specific split. |

## Beginner Grounding Review Backlog

Run this review before adding more advanced methodology:

| Priority | File | Review goal |
|---:|---|---|
| 1 | `basics/00_diligence_extractor_mental_model.md` | Make sure a new reader can explain the difference between tool output and evidence. |
| 1 | `basics/01_questionnaires_playbooks_and_acceptance_cases.md` | Ensure the question-template pattern is reusable for a second asset. |
| 1 | `basics/02_evidence_backbone_and_provenance.md` | Confirm evidence statuses and provenance fields line up with current scripts. |
| 2 | `basics/03_tooling_rag_agents_and_structured_outputs.md` | Add examples once structured extraction or RAG is actually implemented. |
| 2 | `basics/04_ocr_layout_and_real_world_failure_modes.md` | Add screenshots/page-thumbnail guidance from the Phase 4D page-citation packet. |
| 2 | `case_studies/01_lockport_ltsa_contract_stack.md` | Revisit after human review of the Phase 4D source-page packet. |

## Beginner Grounding Checklist

Each guide should answer:

- What problem does this solve in a diligence workflow?
- Which part is reusable across asset classes?
- Which part is domain-specific?
- Which part is only a Lockport example?
- What failure mode does this prevent?
- What artifact in this repo shows the idea in practice?

If a guide does not answer those questions, it is probably a note, not a learning log.

## Graduation Rules

Use these rules to decide where future material belongs:

| If the material is... | Put it in... |
|---|---|
| An unresolved strategic debate | `docs/discussions/` |
| A durable methodology lesson | `docs/learning_logs/` |
| A gas thermal diligence rule | `docs/playbooks/gas_thermal_diligence.md` |
| A planned implementation step | `docs/plans/` |
| A real run result or failure mode | `docs/findings/` |
| A final architecture choice | future `docs/adr/` |

## Open Questions To Track

| Question | Why it matters | Current default |
|---|---|---|
| Where does reusable domain knowledge live? | Affects playbook reuse and model prompting. | Markdown learning logs first; structured config only after repeated use. |
| When do we introduce an entity graph? | Alias resolution is central to diligence but can become heavy too early. | Start with documented aliases and evidence records; promote to `entities.json` when needed. |
| How should confidence propagate? | OCR/search quality must affect downstream model status. | Carry quality labels and recommended status with every finding. |
| What is enough for evidence of absence? | "Not found" is often overclaimed in document AI. | Require source coverage, blocker review, and explicit non-finding status. |
| When should RAG enter the stack? | It can help retrieval but can obscure source completeness. | Use after deterministic inventory/search exists. |

## Source Base For This Pass

- [Industry-first vs use-case-first discussion](../../discussions/01_industry_vs_use_case_first_extraction.md)
- [Framework north star](../../plans/framework_north_star.md)
- [Navigator architecture](../../navigator_architecture.md)
- [PDF nuances](../../nuances.md)
- [Lockport OCR quality audit](../../findings/lockport/04_ltsa_ocr_quality_audit.md)
- [Lockport LTSA contract-stack assessment](../../findings/lockport/05_ltsa_contract_stack_assessment.md)
