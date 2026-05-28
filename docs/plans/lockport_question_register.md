# Lockport Question Register

> **Status:** Phase 0 seed.
>
> **Asset:** Lockport Energy Associates LP.
>
> **Purpose:** map model-facing diligence questions to likely data-room sources and downstream `gt_models` fields.

This register is the acceptance map for the first navigator implementation. It should grow only when a question points to a real downstream decision, model field, risk flag, or extraction workflow.

## Priority Questions

| Priority | Question | Downstream use | Likely source classes | Phase 1 status |
|---:|---|---|---|---|
| 1 | What contract stack governs service, operations, risk, commercial management, and steam-host obligations? | Decide whether `ltsa_terms.yaml` needs OEM LTSA-shaped values, O&M operator values, separate major-maintenance evidence, or placeholders. | Commercial agreements, NAES O&M agreements, CCI/CCES CSA/EMA, Delphi/GMCH ESA, invoices, trial balances, inspection reports | Phase 4A contract-stack assessment |
| 2 | Does Lockport have a direct OEM LTSA/OEM CSA/turbine-service layer in addition to O&M? | Replace or preserve OEM LTSA-shaped placeholders for EOH, CI/MI, start overage, availability, heat-rate, and outage coverage. | OEM service agreements, LTSA/CSA files, GE/General Electric service documents, invoices, inspection reports | Phase 4A scoped non-finding; not final absence |
| 3 | What O&M agreement governs plant operations, and how is it different from an OEM/LTSA agreement? | Separate operator O&M cost from major-maintenance/OEM coverage. | NAES O&M agreement and amendments, incentive fee calculation, monthly O&M reports | Phase 4A supported |
| 4 | Which trial-balance or invoice lines support service fees, fixed fees, EOH, inspections, or maintenance reserves? | Validate `fixed_fee`, `eoh_reserve`, CI/MI cost streams, and OpEx. | Trial balances, monthly CCI invoices, tax/water/NAES invoices | Phase 4A needs review |
| 5 | What observed heat-rate values should be used by mode? | Dispatch model operating profile. | MOR Excel, MOR PDFs, CEMS, notebook outputs | Already partially answered by MOR notebook |
| 6 | What DHTS / steam-host obligation affects dispatch? | Must-run/cogen constraint and `capability_envelope.yaml` D2 steam-host/steam-offtake gaps. | MOR Excel, ESA/GMCH agreements, steam invoices | Phase 4A supported for ESA layer; clause review next |
| 7 | What DMNC/UCAP/ICAP capacity should be modeled? | Capacity revenue, accredited capacity, and `capability_envelope.yaml` D2 ICAP document gap. | Historical UCAP, DMNC tests, NYISO forms, ICAP commitment letters | Phase 4A unclear |
| 8 | What GADS/EFORd/outage assumption is supported? | Reliability, risk flags, capacity modeling. | GADS rollup, GADS event TXT, outage reports | Later extraction |
| 9 | Which environmental constraints affect dispatch or CapEx? | Oil limits, permit limits, emissions constraints, risk flags. | Title V, DMR, CEMS, NOVs, GHG reports | Later extraction/OCR |
| 10 | Does the data room contain PURPA/QF support, or is that purely a D1 public-data check? | `capability_envelope.yaml` D2 PURPA/QF documentation gap and must-run eligibility evidence. | Regulatory filings, FERC/PSC documents, commercial agreement exhibits | Phase 4A unclear; D1 check still likely |
| 11 | Do LTSA/O&M/service documents impose capability constraints? | `capability_envelope.yaml` D2 LTSA-related capability constraints plus `ltsa_terms.yaml` EOH/start/outage fields. | NAES O&M agreements, OEM/CSA documents, outage reports, run-time files, invoices | Phase 4A unclear |

## LTSA Acceptance Details

The first hard query is:

```text
What service contract stack does Lockport have?
If there is an OEM LTSA/OEM CSA, where is it and what turbine-service coverage does it provide?
If there is an O&M operator agreement, where is it and what operator/fee/term clauses feed the model?
What other contract layers affect capability, commercial risk, steam-host obligations, or service costs?
```

Phase 1 can only answer with candidate metadata:

- direct LTSA filename/path hits, if any;
- NAES O&M agreement and amendment candidates;
- CCI/CCES commercial agreement candidates that may be false positives;
- trial balance and invoice candidates that may reveal service-fee streams;
- major-maintenance and HGP candidates that may support inspection history.

Phase 1 must not conclude that an LTSA is absent. Phase 2 must also avoid absence conclusions because many NAES O&M and commercial documents are scanned or conversion-blocked. Phase 4A can say "direct OEM LTSA/OEM CSA is not supported by the current search surface" only as a scoped non-finding. Final absence requires clause-level review, financial-line review, blocker review, and evidence-of-absence reporting.

Phase 4A current structural read:

- NAES O&M operator layer: supported, but OCR quality labels require source-page review before model values.
- Direct OEM LTSA/OEM CSA/turbine-service layer: not supported by the current search surface; no final absence conclusion.
- GE/HGP and inspection layer: supported as major-maintenance evidence, not as LTSA existence proof.
- Delphi/GM/GMCH ESA layer: supported for steam-host / active steam-offtake D2 gaps.
- CCI/CCES EMA, ISDA, and CSA layer: commercial and credit-support context unless turbine-service coverage is explicit.

## `gt_models` Field Targets

| Model field family | Current status | Expected evidence |
|---|---|---|
| `ltsa_terms.extraction_status` | Placeholder | Query report conclusion and extraction status |
| `fixed_fee` | Placeholder | Contract fee clause or recurring invoice/trial-balance line |
| `eoh_reserve` | Placeholder | Contract EOH clause or maintenance reserve line item |
| `inspection_ci` | Placeholder | CI scope/cost clause, invoice, or inspection history |
| `inspection_mi` | Placeholder | MI scope/cost clause, invoice, or inspection history |
| `start_overage` | Placeholder | Contract start-count allowance and overage charges |
| `availability_penalty` | Placeholder | Contract availability guarantee and LD clause |
| `hr_penalty` | Placeholder | Contract heat-rate guarantee and penalty clause |
| `forced_outage_coverage` | Placeholder | Contract coverage scope, exclusions, and claims history |
| `contract_metadata` | Placeholder | Parties, term, effective date, amendments, termination rights |

## `gt_models` Capability Envelope D2 Targets

`gt_models/data/assets/lockport/capability_envelope.yaml` now has D2 diligence-extractor gaps that should be answered or explicitly blocked by later navigator phases. These are not separate broad-extraction goals; they are model-facing questions that overlap the LTSA/O&M, commercial, and tabular work already planned.

| Capability-envelope D2 gap | Expected data-room evidence | Navigator treatment |
|---|---|---|
| `steam-host status post-2024` | ESA/GM/GMCH/host agreements, MOR/DHTS records, steam invoices or correspondence | Extract or cite as `supported`, `not_found`, or `blocked` |
| `PURPA QF documentation` | FERC/PSC/QF filings in the room, regulatory exhibits, commercial agreement references | Search data room; if absent, mark `belongs_to_D1` for public FERC check |
| `active steam-offtake contract terms` | Host steam contract, amendments, quantities, hours, force majeure, renewal/termination language | Extract key terms if present; otherwise report coverage searched |
| `ICAP commitment letters` | ICAP/UCAP/DMNC documents, NYISO forms, commitment notices | Extract if in room; otherwise mark for D1/public NYISO audit |
| `LTSA-related capability constraints` | EOH allowances, start limits, outage obligations, maintenance coverage exclusions, cycle-count limits | Map to both capability-envelope evidence and `ltsa_terms.yaml` fields where relevant |

Phase 3/4 acceptance should not require every gap to be closed with a value. It should require an honest status and cited search coverage for every gap.

## Phase 1 Outputs

The first implementation should generate:

```text
outputs/lockport/catalog/files.jsonl
outputs/lockport/catalog/summary.json
outputs/lockport/catalog/navigation.md
outputs/lockport/query_runs/ltsa/01_candidates/candidates.md
outputs/lockport/query_runs/ltsa/01_candidates/candidates.jsonl
```

Those files are generated and gitignored. Durable changes belong in this register, the gas thermal playbook, and navigator architecture docs.

## Phase 4A Outputs

The contract-stack assessment generates:

```text
outputs/lockport/query_runs/ltsa/04a_contract_stack/contract_stack_assessment.md
outputs/lockport/query_runs/ltsa/04a_contract_stack/service_findings.jsonl
outputs/lockport/query_runs/ltsa/04a_contract_stack/source_coverage.json
outputs/lockport/query_runs/ltsa/04a_contract_stack/model_exports/ltsa_terms.yaml.draft
outputs/lockport/query_runs/ltsa/04a_contract_stack/model_exports/capability_envelope_d2_findings.md
```

## Phase 4C Outputs

The source-validation package generates:

```text
outputs/lockport/query_runs/ltsa/04c_source_validation/source_review_queue.md
outputs/lockport/query_runs/ltsa/04c_source_validation/validated_facts.jsonl
outputs/lockport/query_runs/ltsa/04c_source_validation/validation_coverage.json
outputs/lockport/query_runs/ltsa/04c_source_validation/model_exports/ltsa_terms.yaml.validated_draft
outputs/lockport/query_runs/ltsa/04c_source_validation/model_exports/capability_envelope_d2.validated_draft.md
```
