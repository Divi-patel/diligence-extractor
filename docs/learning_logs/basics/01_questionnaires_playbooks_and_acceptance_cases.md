# Questionnaires, Playbooks, And Acceptance Cases

Start here for the mental model: [Diligence Extractor Mental Model](./00_diligence_extractor_mental_model.md).

Read this next for the evidence layer: [Evidence Backbone And Provenance](./02_evidence_backbone_and_provenance.md).

> Methodology Note
> A questionnaire is not a survey form. In this repo, it means a model-facing or diligence-facing question register that tells the extractor what evidence to seek and how to judge the answer.

## First-Time Reader Map

A diligence extractor should not begin by extracting every possible field. It should begin by asking:

```text
What decision are we trying to support?
What source would prove or disprove it?
What would count as blocked, unclear, or not found?
```

The basic structure is:

```text
question register
      |
      v
domain playbook
      |
      v
candidate source classes
      |
      v
acceptance case
      |
      v
evidence-backed answer
```

A good question register keeps the extractor focused. A good playbook keeps it reusable. A good acceptance case keeps it honest.

## Why This Matters

Data rooms create a temptation to "extract everything." That usually fails in two ways:

1. It spends effort on low-value files before answering high-value questions.
2. It produces many extracted strings without saying whether they matter.

Diligence work is pulled by decisions. For example:

| Decision | Better extraction target |
|---|---|
| Can the model replace placeholder LTSA cost streams? | Service contract stack, fee clauses, EOH/start/inspection terms, OCR quality. |
| Is the plant capability claim supported? | Source-backed capability evidence and unresolved D2 gaps. |
| Are seller-reported operating numbers credible? | Cross-source comparison between MOR, CEMS, GADS, trial balances, and reports. |
| Is a document missing? | Coverage report and evidence-of-absence workflow, not just no keyword hit. |

The questionnaire is the bridge between a business/model decision and an extraction workflow.

## The Three Objects

| Object | First-time explanation | In this repo |
|---|---|---|
| Question register | The acceptance-case checklist of questions that matter for one asset or deal. | [Lockport Question Register](../../plans/lockport_question_register.md) |
| Domain playbook | Reusable guidance for an asset class or diligence domain. | [Gas Thermal Diligence Playbook](../../playbooks/gas_thermal_diligence.md) |
| Acceptance case | A real data room used to test whether the system actually works. | Lockport LTSA/O&M |

They should be linked but not merged.

```text
question register = what this deal needs
domain playbook   = what this asset class usually needs
acceptance case   = whether the approach survives reality
```

## Anatomy Of A Good Question

A good question has six parts.

| Part | What to write | Lockport example |
|---|---|---|
| Decision | Why the answer matters. | Replace or preserve `ltsa_terms.yaml` placeholders. |
| Scope | What is in and out. | Service/O&M/major-maintenance/commercial/steam-host stack. |
| Likely sources | Where evidence probably lives. | NAES O&M agreements, CCI/CCES agreements, HGP reports, invoices, trial balances. |
| False positives | What looks relevant but may not be. | Commercial `CSA` does not necessarily mean contractual service agreement. |
| Output shape | What the answer should look like. | Contract layer, status, confidence, source refs, quality labels, model targets. |
| Failure states | What blocked or unclear means. | OCR blocked, not found in current surface, belongs to D1, needs source-page review. |

Weak question:

```text
Find the LTSA.
```

Why it is weak:

- It assumes the answer is one document.
- It hides O&M vs OEM LTSA distinctions.
- It does not define false positives.
- It does not say what model fields need the answer.
- It does not define what "not found" means.

Better question:

```text
What service contract stack governs turbine-service risk, day-to-day O&M,
major-maintenance history, commercial management, and steam-host obligations?
Which layers map to ltsa_terms.yaml, which layers map to capability_envelope.yaml,
and which layers remain separate?
```

## Playbook Design

A domain playbook is reusable domain judgment. It should answer:

- What questions usually matter?
- What documents usually contain those answers?
- What aliases and abbreviations hide the same entity or concept?
- What keyword families are useful?
- What false positives are common?
- What validation checks are required before model use?
- Which downstream model fields or risk sections are affected?

For gas thermal diligence, the playbook can know concepts like:

| Concept | Why it belongs in the playbook |
|---|---|
| LTSA / CSA / OEM service | Gas turbine maintenance economics. |
| O&M operator | Day-to-day plant operation. |
| HGP / CI / MI | Major-maintenance history and inspection timing. |
| EOH / starts | Contract and maintenance-life counters. |
| GADS / DMNC / ICAP | Reliability and capacity modeling. |
| DMR / CEMS / Title V | Environmental and emissions constraints. |

It should not assume Lockport's exact counterparties or folder names. Those belong to the acceptance case.

## Acceptance Case Discipline

An acceptance case is not a demo. It is a stress test.

Lockport forced several corrections:

- Metadata was useful but not enough.
- Search snippets were useful but not evidence by themselves.
- OCR unlocked scanned agreements but introduced quality risk.
- "CSA" had multiple meanings.
- NAES O&M was not an OEM LTSA.
- GE/HGP reports supported major-maintenance history, not contract existence.
- The model needed a structural answer before numeric extraction.

That is why the first useful Phase 4A output was a contract-stack assessment, not a final `ltsa_terms.yaml`.

## Template For A Future Question Register Entry

Use this shape when adding new questions:

```text
Question:
  <What do we need to know?>

Decision supported:
  <Which model field, investment decision, risk flag, or diligence item changes?>

Likely source classes:
  <Document types, folders, workbooks, public-vs-data-room boundary>

False positives / ambiguity:
  <Terms that can mean different things, or documents that look relevant but are not>

Expected output:
  <Fact, structural finding, non-finding, coverage report, draft export>

Failure states:
  <blocked, unclear, belongs_to_D1, not_found_in_current_search_surface, needs_review>

Acceptance:
  <What artifact would convince a reviewer this question is handled?>
```

## How This Becomes Generic

The questionnaire pattern is generic. The content of the questionnaire is not.

For another asset class:

| Generic slot | Gas thermal example | Solar example |
|---|---|---|
| Primary contract stack | LTSA, O&M, ESA, EMA | PPA, O&M, module warranty, inverter warranty, EPC, interconnection |
| Operating data | MOR, CEMS, GADS | SCADA, resource studies, curtailment, availability reports |
| Financial evidence | Trial balances, invoices | Revenue statements, PPA invoices, O&M invoices |
| Regulatory/environmental | DMR, Title V, CEMS | permits, interconnection studies, land/environmental approvals |
| Model export | `gt_models` YAML | future solar model config |

The same framework can work if each asset class gets its own playbook.

## Source Basis And Certainty

| Claim | Basis | Certainty |
|---|---|---|
| Question registers prevent extract-everything sprawl. | Lockport Phase 0-4A workflow. | High. |
| Playbooks should be domain-specific but not deal-specific. | [Industry-first vs use-case-first discussion](../../discussions/01_industry_vs_use_case_first_extraction.md). | High. |
| Acceptance cases should drive abstraction. | [Framework north star](../../plans/framework_north_star.md). | High. |
| Markdown is enough for the first version of question registers. | Current repo practice. | Medium; may become YAML/config later. |

## Open Questions Before Generalizing

- Should future question registers become YAML after the Markdown pattern stabilizes?
- What is the minimum canonical question set for a non-gas asset class?
- How should question registers reference downstream models outside `gt_models`?
- How should missing-document expectations be represented without overclaiming absence?
- What acceptance case should be used after Lockport to test generality?
