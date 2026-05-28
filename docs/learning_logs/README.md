# Diligence Extractor Learning Logs

## Purpose

This learning area captures the reusable methodology behind the diligence extractor. It is for lessons that should survive beyond one Lockport run, one plan, or one implementation detail.

The target reader is a future engineer, analyst, or agent who needs to understand how to build a diligence extractor from first principles:

- how to combine bottom-up use cases with a top-down reusable backbone;
- how to turn diligence questions into source-seeking workflows;
- how to preserve evidence, provenance, uncertainty, and review status;
- how to use OCR, RAG, structured outputs, and agents without confusing tool output with truth;
- how real data-room failure modes should shape architecture.

## Folder Map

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

## How This Differs From Other Docs

| Folder | Role |
|---|---|
| `docs/discussions/` | Raw thinking, debates, and unresolved strategy. |
| `docs/plans/` | Work to execute, with phases, acceptance criteria, and implementation steps. |
| `docs/findings/` | Evidence from real experiments and data-room runs. |
| `docs/playbooks/` | Domain-specific diligence guidance, such as gas thermal plant diligence. |
| `docs/learning_logs/` | Durable methodology lessons that generalize across projects and asset classes. |
| future `docs/adr/` | Final architecture decisions after alternatives have been considered. |

Discussions can graduate into learning logs when the idea becomes durable. Findings can feed learning logs when a real failure mode or workflow pattern proves reusable. Plans should link to learning logs, not copy them.

## Writing Standard

Use the same spirit as the `gt_models` learning logs:

- Start with the plain-English concept.
- Add a first-time-reader layer before architecture details.
- Explain why the concept matters in diligence.
- Separate generic framework lessons from domain-specific assumptions.
- Use small diagrams and tables when they clarify structure.
- Link to source docs instead of duplicating them.
- Mark uncertainty and open questions honestly.
- Keep tools replaceable. Explain what problem a tool solves and what it cannot prove.
- Include source basis and certainty for claims that could guide implementation.

Good guide shape:

```text
# Topic Name

## First-Time Reader Map
## Why This Matters
## Plain-English Concept
## The Reusable Pattern
## How It Shows Up In This Repo
## Failure Modes
## What To Do Next
## Source Basis And Certainty
## Open Questions
```

## Current Learning Path

Read in this order:

1. [Diligence Extractor Mental Model](./basics/00_diligence_extractor_mental_model.md)
2. [Questionnaires, Playbooks, And Acceptance Cases](./basics/01_questionnaires_playbooks_and_acceptance_cases.md)
3. [Evidence Backbone And Provenance](./basics/02_evidence_backbone_and_provenance.md)
4. [Tooling, RAG, Agents, And Structured Outputs](./basics/03_tooling_rag_agents_and_structured_outputs.md)
5. [OCR, Layout, And Real-World Failure Modes](./basics/04_ocr_layout_and_real_world_failure_modes.md)
6. [Lockport LTSA Contract Stack Case Study](./case_studies/01_lockport_ltsa_contract_stack.md)

## Promotion Standard

Do not add shallow summary pages here. A learning log should be useful to someone who has not been in the conversation. Before adding a new page, make sure it has:

- the beginner map;
- the operational reason the idea matters;
- a concrete example from this repo or a clearly marked future example;
- reusable vs domain-specific boundaries;
- failure modes or anti-patterns;
- source basis and certainty;
- open questions.
