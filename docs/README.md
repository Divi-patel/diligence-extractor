# Documentation Map

This folder holds the checked-in knowledge for `diligence-extractor`: architecture notes, plans, findings, playbooks, methodology, and task handoffs.

Use this page as the table of contents when opening the repo cold.

## First Reads

| Document | Use it for |
|---|---|
| [`../README.md`](../README.md) | Public-facing project overview, setup, commands, and repo boundaries. |
| [`navigator_architecture.md`](navigator_architecture.md) | Current navigator boundaries, phase definitions, and output contract. |
| [`architecture.md`](architecture.md) | PDF pipeline design: triage, conversion routing, validation, and manifests. |
| [`asset_profile_schema.md`](asset_profile_schema.md) | Target shape for the future `outputs/<asset>/asset_profile.md`. |
| [`findings/lockport/09_lockport_output_map_and_categorization.md`](findings/lockport/09_lockport_output_map_and_categorization.md) | Checked-in snapshot of current gitignored Lockport navigator outputs. |

## Current Workstreams

| Area | Where to look |
|---|---|
| Model-facing diligence navigator | [`plans/model_facing_diligence_navigator.md`](plans/model_facing_diligence_navigator.md), [`navigator_architecture.md`](navigator_architecture.md), [`../scripts/navigator/README.md`](../scripts/navigator/README.md) |
| Lockport LTSA/O&M acceptance case | [`plans/lockport_question_register.md`](plans/lockport_question_register.md), [`findings/lockport/04_ltsa_ocr_quality_audit.md`](findings/lockport/04_ltsa_ocr_quality_audit.md), [`findings/lockport/08_ltsa_page_citation_packet.md`](findings/lockport/08_ltsa_page_citation_packet.md) |
| Daily heat-rate notebook | [`plans/daily_heat_rate_analysis.md`](plans/daily_heat_rate_analysis.md), [`notebook_methodology.md`](notebook_methodology.md), [`../notebooks/README.md`](../notebooks/README.md) |
| Future tabular ingestion | [`tabular_data_inventory.md`](tabular_data_inventory.md), [`../scripts/tabular/README.md`](../scripts/tabular/README.md) |
| Future profile assembly | [`asset_profile_schema.md`](asset_profile_schema.md), [`../scripts/profile/README.md`](../scripts/profile/README.md) |

## Folder Guide

```text
docs/
├── architecture.md              # PDF pipeline design
├── navigator_architecture.md    # navigator phases and output contract
├── asset_profile_schema.md      # future deliverable schema
├── notebook_methodology.md      # notebook-first analytical workflow
├── tabular_data_inventory.md    # Lockport Excel/CSV source map
├── nuances.md                   # PDF extraction failure-mode catalog
├── discussions/                 # strategy and design discussions
├── findings/                    # checked-in experimental findings
├── learning_logs/               # durable methodology lessons
├── plans/                       # active and completed execution plans
├── playbooks/                   # domain-specific diligence playbooks
└── extra/tasks_history/         # work-session handoffs
```

## Findings

`docs/findings/` is the durable evidence layer for experiments and generated-output snapshots.

Start with:

- [`findings/README.md`](findings/README.md) for methodology and status.
- [`findings/lockport/09_lockport_output_map_and_categorization.md`](findings/lockport/09_lockport_output_map_and_categorization.md) for the current Lockport output map.
- [`findings/lockport/08_ltsa_page_citation_packet.md`](findings/lockport/08_ltsa_page_citation_packet.md) for the latest source-review packet summary.

Generated output files themselves stay under gitignored `outputs/`.

## Plans

`docs/plans/` describes intended or in-progress work.

Important current plans:

- [`plans/model_facing_diligence_navigator.md`](plans/model_facing_diligence_navigator.md): current main implementation roadmap.
- [`plans/daily_heat_rate_analysis.md`](plans/daily_heat_rate_analysis.md): completed Stage 1 and Stage 2 notebook plan.
- [`plans/improvements.md`](plans/improvements.md): broader PDF-pipeline improvement backlog.
- [`plans/framework_north_star.md`](plans/framework_north_star.md): longer-term framework direction.

Completed historical plans live under [`plans/completed/`](plans/completed/).

## Learning Logs And Playbooks

Use [`learning_logs/`](learning_logs/) for reusable methodology and [`playbooks/`](playbooks/) for domain-specific diligence judgment.

The current domain playbook is:

- [`playbooks/gas_thermal_diligence.md`](playbooks/gas_thermal_diligence.md)

The learning logs explain the broader process behind the navigator: use-case-first extraction, evidence backbones, provenance, OCR failure modes, and Lockport as an acceptance case.

## Task History

Use [`extra/tasks_history/`](extra/tasks_history/) when resuming a prior work session. It records what happened, why decisions were made, and what the next session should read first.

The current task-history entry to read first is:

- [`extra/tasks_history/2026-05-27__navigator__lockport-output-provenance/handoff.md`](extra/tasks_history/2026-05-27__navigator__lockport-output-provenance/handoff.md)

Task history is not a replacement for plans or findings. Promote durable facts into `plans/`, `findings/`, `learning_logs/`, or `playbooks/` as appropriate.
