# Case Study: Lockport LTSA Contract Stack

Start here for the generic mental model: [Diligence Extractor Mental Model](../basics/00_diligence_extractor_mental_model.md).

Read this with the gas thermal playbook open: [Gas Thermal Diligence Playbook](../../playbooks/gas_thermal_diligence.md).

> Case-Study Note
> Lockport is an acceptance case, not the universal design. The reusable lesson is the contract-stack assessment pattern. The gas-turbine-specific details belong in the gas thermal playbook.

## First-Time Reader Map

The first Lockport question sounded simple:

```text
Does Lockport have an LTSA?
```

That is how a user naturally asks the question. But it is not yet the right extraction question.

The correct extraction question became:

```text
What service, operating, major-maintenance, commercial, and steam-host contract layers exist?
Which layers affect ltsa_terms.yaml?
Which layers affect capability_envelope.yaml?
Which layers are false positives for OEM LTSA?
Which values are still blocked or review-needed?
```

The case study matters because it shows how a shallow keyword search turns into a structured diligence assessment.

## The Starting Misread

A beginner might search for:

```text
LTSA
long-term service agreement
CSA
service agreement
maintenance agreement
```

and then collapse every hit into one bucket.

That is dangerous. In Lockport, several documents looked adjacent to the LTSA question but meant different things:

| Hit type | Why it looked relevant | Why it needed separation |
|---|---|---|
| NAES O&M agreements | O&M / maintenance / operator language. | O&M operator runs the plant; not automatically OEM turbine coverage. |
| CCI/CCES CSA | `CSA` appears in filenames and snippets. | In commercial context it can mean credit support annex, not contractual service agreement. |
| GE/HGP reports | GE and hot-gas-path terms appear. | Inspection evidence supports maintenance history, not LTSA existence by itself. |
| Delphi/GMCH ESA | Commercial agreement and steam/host language. | Feeds cogen/steam-host capability, not LTSA cost streams. |
| Trial balances / invoices | Fee and NAES payment evidence. | Useful for magnitude targeting but not contract structure alone. |

The first reusable lesson: **a hit is not a finding.**

## Domain Correction From `gt_models`

The downstream model context supplied the key correction:

```text
OEM LTSA protects the turbine.
O&M operator runs the plant.
Both can exist at the same asset.
```

That changed the output shape.

Bad output shape:

```text
LTSA: yes/no
```

Better output shape:

```text
contract_layer:
  oem_ltsa_or_oem_csa
  third_party_om_operator
  major_maintenance_or_inspection
  steam_host_or_esa
  energy_management_or_credit_support
  other_service_contract
```

The better output can represent coexistence, false positives, and partial evidence.

## Lockport Workflow

The actual workflow became:

```text
Phase 0 question register
  "What model-facing LTSA/O&M question are we answering?"
        |
        v
Phase 1 metadata inventory
  seller index, local file matching, candidate ranking
        |
        v
Phase 2 focused search surface
  native PDF conversion, workbook profiling, snippets
        |
        v
Phase 3 targeted OCR unblock
  only high-value blocked LTSA/O&M targets
        |
        v
Phase 3 OCR quality audit
  labels for orientation, watermark, stamps, tables, numbers
        |
        v
Phase 4A contract-stack assessment
  findings, source coverage, draft model exports
        |
        v
Phase 4B clause review
  review-required clause facts and model review drafts
        |
        v
Phase 4C source validation
  workbook row checks, native PDF text checks, OCR page-review queue
        |
        v
Phase 4D page citations
  original source paths, exact/native pages, estimated OCR page windows, rendered page images
```

Each phase reduced one kind of uncertainty:

| Phase | Uncertainty reduced | Still not solved |
|---|---|---|
| 0 | What question matters? | Which files answer it. |
| 1 | Which files likely matter? | What the files actually say. |
| 2 | Which selected files are searchable? | Scanned blockers and OCR quality. |
| 3 OCR | What blocked files say at search level? | Whether OCR text is model-ready. |
| 3 quality | What review risks exist? | Final clause and numeric validation. |
| 4A | What contract layers are supported? | Which clauses to review first. |
| 4B | Which clause candidates should be source-reviewed? | Source-page validated model values. |
| 4C | Which source refs can be deterministically validated? | Human-accepted model values and final evidence-of-absence. |
| 4D | Which original PDF pages should the reviewer open? | Human acceptance, exact OCR page certainty, and final model updates. |

## Contract Stack Layers

| Layer | Phase 4A read | Why it matters to `gt_models` | Review status |
|---|---|---|---|
| `third_party_om_operator` | NAES O&M agreement stack supported. | May support O&M operator fee, reimbursable cost, incentive, term, operator duties. | Source-page review required because OCR labels carry visual/table/watermark risks. |
| `oem_ltsa_or_oem_csa` | Direct OEM LTSA/OEM CSA not supported by current search surface. | OEM-shaped placeholders like EOH reserve, start overage, HR/availability penalties should not be replaced yet. | Scoped non-finding, not final absence. |
| `major_maintenance_or_inspection` | GE/HGP/inspection evidence supported. | Supports inspection history and possible CI/MI timing context. | Useful evidence, but not proof of LTSA coverage. |
| `steam_host_or_esa` | Delphi/GM/GMCH ESA supported. | Feeds steam-host and active steam-offtake D2 capability-envelope gaps. | Source-page review required. |
| `energy_management_or_credit_support` | CCI/CCES EMA, ISDA, CSA context supported. | Commercial context; protects against false OEM CSA interpretation. | Not an LTSA source unless turbine-service coverage is explicit. |
| `other_service_contract` | Invoices/trial balances/other service evidence need review. | May support fee magnitudes after validation. | Numeric/table review required. |

## Model Impact In Plain Language

The first useful answer was structural, not numeric.

Before Phase 4A, the model could have made this mistake:

```text
NAES O&M fee evidence -> fill OEM LTSA fixed_fee
```

Phase 4A corrected that:

```text
NAES O&M fee evidence
  -> supports O&M operator cost layer
  -> may challenge the assumed OEM LTSA cost shape
  -> does not automatically fill OEM LTSA fixed fee
```

The specific model implications:

| Model family | Phase 4A interpretation |
|---|---|
| `fixed_fee` | Structurally mismatched until we know whether fee is O&M management fee or OEM LTSA fixed fee. |
| `eoh_reserve` | Not supported by direct OEM LTSA evidence in current surface. |
| `inspection_ci` / `inspection_mi` | Partially supported by major-maintenance history; cost and coverage remain unverified. |
| `start_overage` | Not supported by current direct OEM service evidence. |
| `availability_penalty` / `hr_penalty` | Not supported by current direct OEM service evidence. |
| `forced_outage_coverage` | Not supported by current direct OEM service evidence. |
| `contract_metadata` | Can be filled separately for NAES O&M and GMCH ESA, not as one LTSA record. |
| `capability_envelope.yaml` D2 gaps | Steam-host and active steam-offtake gaps are supported by ESA evidence; PURPA/ICAP/regulation remain unclear or D1-adjacent. |

Phase 4B made the next step concrete: NAES Amendment 10 Section 8.1 is the term/extension review target, the base O&M agreement Section 7.3 is the fee review target, GMCH/Delphi ESA snippets are the steam-host review target, and direct OEM LTSA/OEM CSA remains a scoped non-finding in the current surface.

Phase 4C then separated source states: trial-balance/incentive-fee workbook rows can be reopened and tied to sheet/row/cells, native HGP and CCI/CCES PDFs can be source-text verified, and scanned NAES O&M plus GMCH/Delphi ESA sources must stay page-review gated.

Phase 4D turned that queue into a practical page-citation packet. It preserved the seller original path and local path for every PDF-backed review item, rendered exact native-text page hits where available, and labeled OCR-derived pages as full short-document packets, estimated windows, or low-confidence fallbacks. That is the correct standard for source traceability: never ask the model consumer to trust an OCR snippet without a route back to the original page image.

## Evidence Quality Lesson

The OCR quality audit mattered because several important agreement snippets came from scanned or image-heavy files.

Example handling:

```text
Finding:
  NAES O&M agreement layer supported

Evidence:
  OCR snippets from NAES O&M agreements and amendments

Quality:
  image_heavy_pdf
  watermark_bleed_risk
  signature_or_stamp_image_review
  stamp_or_barcode_review
  table_layout_review
  visual_artifact_review

Downstream status:
  placeholder_until_source_review
```

This is the correct behavior. Search can support a structural finding while still blocking direct model values.

## What Became Generic

Lockport created reusable methodology:

- turn binary document questions into stack/taxonomy questions when the domain requires it;
- separate candidate hits from findings;
- treat false positives as explicit playbook rules;
- propagate OCR quality labels into findings;
- distinguish structural findings from numeric facts;
- keep model exports as drafts;
- represent non-findings with scoped search coverage;
- map one query to multiple downstream surfaces.

## What Stayed Gas-Thermal-Specific

The generic backbone should not hard-code:

- OEM LTSA vs O&M operator mechanics;
- EOH, CI, HGP, MI, starts, availability guarantees, heat-rate guarantees;
- GE/General Electric inspection context;
- NAES as a common operator;
- CCI/CCES commercial context;
- steam-host / cogeneration capability mapping.

Those belong in the gas thermal playbook and downstream `gt_models` knowledge base.

## What Stayed Lockport-Specific

These should not become generic assumptions:

- Lockport has NAES O&M agreement candidates.
- Lockport has Delphi/GMCH ESA evidence.
- Lockport has CCI/CCES commercial documents.
- Current Lockport search did not support direct OEM LTSA/OEM CSA evidence.
- The exact seller IDs and file paths.

They are evidence from this acceptance case only.

## How To Reuse This Case For Another Asset

For a new asset, do not copy the Lockport conclusion. Copy the method:

```text
1. Define the model-facing question.
2. Create a contract-stack taxonomy for the asset class.
3. Build metadata candidates.
4. Search and OCR only the high-value candidates first.
5. Label OCR and table quality.
6. Classify evidence into independent layers.
7. Produce structural findings before numeric facts.
8. Draft model exports without mutating downstream repos.
```

For solar, the taxonomy might involve PPA, O&M, inverter warranty, module warranty, EPC, interconnection, land leases, and tax equity. The method is reusable; the layers change.

## Source Basis And Certainty

| Claim | Basis | Certainty |
|---|---|---|
| NAES O&M operator layer is supported. | Phase 4A findings, Phase 4B clause candidates, Phase 4C workbook support for fee-related rows, Phase 4D page citation packet. | High for current surface, source-page review still needed for OCR-heavy contract values. |
| Direct OEM LTSA/OEM CSA is not supported by current surface. | Phase 4A/4B scoped non-finding preserved through Phase 4C. | Medium; not final absence. |
| GE/HGP evidence supports major-maintenance history, not LTSA existence by itself. | Search snippets, native PDF source-text verification, and gas thermal domain knowledge. | High. |
| Delphi/GMCH ESA maps to steam-host/steam-offtake gaps. | Phase 4A findings, downstream `capability_envelope.yaml` D2 needs, and Phase 4D page citation packet. | High as a target, source-page review still needed. |
| Contract-stack method is reusable. | Inference from Lockport workflow and generic evidence-backbone design. | Medium-high; should be tested on Deal 2 / another asset class. |

## Open Questions Before The Next Asset

- What does a similar contract-stack taxonomy look like for solar, storage, or project finance?
- Which Phase 4A-4C evidence fields should become the generic `facts.jsonl` schema?
- How should source-page human review be captured after OCR/search review?
- What is enough coverage before saying direct OEM LTSA evidence is absent?
- How should a future query report show both domain-layer conclusions and source coverage compactly?
