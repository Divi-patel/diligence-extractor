# Plan: Framework & Workflow — querying complex diligence datasets

**Status**: research / vision (long horizon, 6–12 months)
**Created**: 2026-05-08
**Last updated**: 2026-05-08
**Audience**: future-self, deal team, anyone joining this work cold

## Three principles to internalize

Read these before the rest of the document. They're decisions made deliberately, and most "build the platform" projects in this space fail by ignoring them.

1. **The framework falls out of doing 2-3 deals end-to-end, not before.** Building the abstraction first leads to the wrong abstraction. Build Lockport's `asset_profile.md`, then Deal #2's, then refactor what's common. Anything else produces a platform with no users.

2. **The three real sub-problems aren't novel — but no off-the-shelf tool solves them well for energy-finance.** Domain-aware extraction, entity resolution under heterogeneity, and evidence-traceable querying are well-studied problems. Generic LLM/RAG stacks get 80% of the way. The last 20% — encoding GADS event codes, linking `LEA1↔LECC1↔Plant 54041`, surfacing per-claim provenance — is what makes this useful for diligence specifically. That's the defensible niche.

3. **Resist the Q&A chatbot urge until at least Phase γ.** Every demo wants chat. But static `asset_profile.md` per asset is the deliverable the deal team can use today, and most LLM projects die between "demo works" and "team actually uses it." Don't build the chat layer until you have 2 deals' worth of evidence about what users actually ask.

The rest of this document elaborates on each.

---

## The vision in one paragraph

A repeatable framework that takes any complex diligence dataset — mixed PDFs and Excel with deal-specific taxonomies, technical jargon, regulatory tags, and a lot of irrelevant noise — and produces an investigatable, queryable representation that lets a deal team answer real diligence questions ("Is this asset's heat-rate claim consistent with operating data?", "What contractual obligations are most at risk?", "What does the seller not want us to see?") with evidence-traceable answers. The Lockport data room is the first experiment; the goal is a workflow that scales to Deal #2, Deal #3, …, where each new deal adds days of work, not months.

## Why this is hard

Three sub-problems that aren't solved by generic LLM/RAG tools off the shelf:

### 1. Domain-aware extraction at scale

Diligence data is full of codes whose meaning a generic LLM doesn't know:

- **GADS event codes** — `RS` = Reserve Shutdown, `FO` = Forced Outage, `MO` = Maintenance Outage, `SE` = Service Hours
- **Account codes** — Lockport's GL accounts use a `XXXXX-NNN-NNN-NNNNN` pattern, where the prefixes encode account class
- **Plant identifiers** — `PTID` (NYISO), `ORISPL` (EPA), `EIA Plant ID`, `LECC1` (GADS unit code), `LEA1` (EIA combined-cycle code)
- **Permit / regulatory codes** — `LCF` (Lockport Cogeneration Facility, in DMR), `Title V`, `Class 9`
- **Deal-room taxonomy** — `3.4.20.5.1` is the seller's hierarchical filing system, not a date or a number

A naïve extractor pulls the *string* but misses the *meaning*. A good one knows the code system and can expand, link, and query by it.

### 2. Entity resolution under heterogeneity

Same real-world entity appears with different surface forms across docs. For Lockport alone:

| Surface form | Where it appears |
|---|---|
| Lockport Energy Associates LP | Audited FS, contracts |
| LEA | NAES O&M agreements (abbreviation) |
| LEA1 | EIA Combined-cycle Unit Code |
| LECC1 | GADS Unit Abbreviation (`mgUnit` sheet) |
| Plant 54041 | EIA Plant ID |
| ORISPL 54041 | EPA system |
| PTID 23791 / 323769 / 323770 / 323771 | NYISO LMP nodes (CTs vs ST) |
| LCF | NYS DEC permit code |
| Lockport Cogeneration Facility | DMR, environmental docs |

Generic fuzzy-matching fails on these (the strings are too different). Solution path: a curated alias graph + an LLM-powered resolution step with explicit confidence + a human-in-the-loop for low-confidence resolutions.

### 3. Evidence-traceable querying

Real diligence questions are not "What is X?" — they're synthetic:

- "Is the seller's claimed heat rate consistent with the operating data?" → requires comparing claimed (in PPA / model / brochure) vs computed (from MOR Excel)
- "What contractual obligations terminate or change at deal close?" → requires reading every commercial agreement for change-of-control clauses
- "Is this asset's reliability consistent with comparable assets?" → requires comparing internal GADS rollup against industry benchmarks (which are public-data — the renewablesinfo platform — explicitly out of scope here)
- "What is NOT in the data room that should be?" → requires a model of what a complete diligence package looks like for this asset class, then diff'ing

Modern RAG returns chunks; agentic systems can synthesize but often hallucinate. **Evidence-traceable** means every claim in an answer cites a specific source location (file, page, sheet, cell), and the user can click through to verify. This is rare in current LLM-app patterns; achievable but requires deliberate architecture.

---

## Framework architecture (target state)

```
                ┌──────────────────────────────────────────────────┐
                │ INPUT: a deal data room (PDFs + Excel + jargon)  │
                └────────────────────┬─────────────────────────────┘
                                     ▼
        ┌────────────────────────────────────────────────────┐
        │ Layer 1 — INVENTORY                                │
        │   • parse seller's index file (if present)         │
        │   • build navigation.md from filesystem otherwise  │
        │   • classify each file by type + source dimension  │
        └────────────────────┬───────────────────────────────┘
                             ▼
        ┌────────────────────────────────────────────────────┐
        │ Layer 2 — DOMAIN-AWARE EXTRACTION                  │
        │   • PDFs → docling/markitdown/OCR (built)          │
        │   • Excel → tabular module (planned)               │
        │   • CODE RECOGNITION pass — identify GADS/EIA/...  │
        │   • code expansion via embedded glossary           │
        └────────────────────┬───────────────────────────────┘
                             ▼
        ┌────────────────────────────────────────────────────┐
        │ Layer 3 — ENTITY RESOLUTION                        │
        │   • alias graph (curated + LLM-augmented)          │
        │   • each fact bound to a canonical asset/entity ID │
        │   • confidence + human-in-the-loop for ambiguous   │
        └────────────────────┬───────────────────────────────┘
                             ▼
        ┌────────────────────────────────────────────────────┐
        │ Layer 4 — KNOWLEDGE REPRESENTATION                 │
        │   • Hybrid: structured tables (DuckDB) + KG        │
        │     (entity graph) + vector index (semantic        │
        │     search over prose)                             │
        │   • each fact retains: value, source, confidence,  │
        │     extraction-method, timestamp                   │
        └────────────────────┬───────────────────────────────┘
                             ▼
        ┌────────────────────────────────────────────────────┐
        │ Layer 5 — INVESTIGATION WORKFLOW                   │
        │   • Static deliverable: asset_profile.md (built    │
        │     by scripts/profile/)                           │
        │   • Interactive: Q&A interface that decomposes     │
        │     synthetic questions into sub-queries against   │
        │     Layers 4, evidence-cites every claim           │
        │   • Diff: what's missing relative to a complete-   │
        │     diligence template for this asset class        │
        └────────────────────────────────────────────────────┘
```

Layers 1, 2, 3 produce the inputs Layer 4 indexes; Layer 4 serves Layer 5. Each layer is independently buildable and testable.

---

## The workflow — how a user/team interacts with it

For a NEW deal:

1. **Drop the data room** at `data/<deal-name>/`
2. **Run inventory** — produces `outputs/<deal>/catalog/navigation.md` automatically
3. **Run extraction/search** — `scripts/navigator/` writes question-specific work to `outputs/<deal>/query_runs/<query>/`; `scripts/tabular/` writes reusable model-input analyses to `outputs/<deal>/analytics/<analysis_slug>/`
4. **Run entity resolution** — produces a `entities.json` with the alias graph and canonical IDs
5. **Run profile assembly** — produces `outputs/<deal>/asset_profile.md` per the schema
6. **Investigate interactively** — query the layered knowledge base via a Q&A interface; each answer cites sources

For an EXISTING deal where new docs arrive: re-run the same workflow; the framework detects diffs and updates only what changed.

For analyst-led investigation (no Q&A interface yet): use `asset_profile.md` as the starting point, then dive into specific extraction outputs as needed.

---

## Phased roadmap (long-horizon)

The framework crystallizes from doing 2-3 deals end-to-end. Resist the urge to build the abstraction before there's evidence what shape it should take.

### Phase α — finish Lockport end-to-end (ETA: weeks)

Goal: produce a complete `outputs/lockport/asset_profile.md` that covers all 12 sections of the schema, with provenance for every claim.

- Build out `scripts/tabular/` per the [tabular_data_inventory.md](../tabular_data_inventory.md) priorities
- Build `scripts/profile/` to assemble the profile
- OCR the scanned regulatory + contract docs (Phase 1 of `improvements.md`)
- Acceptance: a deal-team analyst can read the profile and find every important fact in 15 minutes, with every claim traceable

This phase is **already mostly planned** in `improvements.md`. No new architectural research needed.

### Phase β — second deal end-to-end (ETA: weeks after α)

Goal: take the existing Allen-Diligence (1) deal data room, run the same workflow, see what breaks.

This is the real test of the framework. Predictions:
- Inventory + extraction will largely work (file-format-level work)
- Entity resolution will need new alias rules (different asset, different operator names)
- The asset_profile schema will need adjustments (this asset may not have CHP, may have different counterparty types)
- New code systems will appear (different ISO/RTO, different regulators)

Outcomes feed into Phase γ.

### Phase γ — extract the abstraction (ETA: after β)

Now that we have two deals' worth of evidence, refactor:
- What in `scripts/profile/` is deal-specific vs generalizable?
- Is the schema robust to varied asset types (gas thermal, solar, wind, storage)?
- What's the right shape for the asset taxonomy / classification?
- Where does the alias graph live; how is it maintained?
- What's the right knowledge representation (DB, KG, vector — or some hybrid)?

Output: a v1 framework spec, refactored prototype, documentation that another team could pick up.

### Phase δ — investigation workflow / Q&A interface (ETA: optional, demand-driven)

If the deal team starts asking "can I just chat with this?", build the Q&A interface on top of Layer 4. Without that demand signal, **don't build it** — the static `asset_profile.md` is the deliverable.

If we do build it:
- Decompose synthetic questions into sub-queries
- Each sub-query hits the right layer (KG for entity facts, DB for time series, vector for prose nuance)
- Synthesize the answer with evidence citations
- Confidence scoring per claim

This is where 2026-state-of-the-art LLMs actually start to do non-trivial work.

---

## Research questions to resolve along the way

These are open and worth dedicated investigation as Phase α/β progress:

| # | Question | Why it matters | When to research |
|---|---|---|---|
| Q1 | Where does the **glossary / domain knowledge** live — embedded in code, in a YAML, in an LLM prompt, or in a knowledge graph? | Drives extensibility and how new code systems get added | Phase α — start of tabular module |
| Q2 | **Entity resolution** — curated alias graph vs LLM-augmented vs hybrid? | Drives accuracy and scaling cost | Phase α — when first cross-source link is needed |
| Q3 | **Knowledge representation** — DuckDB, KG, vector index, or hybrid? | Drives query latency and complexity | Phase β — once we know what queries are common |
| Q4 | **Confidence scoring** — how do we propagate "this fact is from a scanned form, OCR'd, in a low-confidence context"? | Diligence requires this, but most LLM stacks don't track | Phase α — design now, instrument as we go |
| Q5 | How do we handle **conflicting facts** — e.g., audited FS revenue ≠ trial-balance sum? | Diligence often hinges on these mismatches | Phase β |
| Q6 | What's the right **completeness check** — "what's missing from this data room that should be there"? | The "what's not in the room" question is high-leverage | Phase γ |
| Q7 | How does **versioning** work when the seller updates a document mid-diligence? | Real workflows have this all the time | Phase β |
| Q8 | What are the **failure modes that look like success** — extraction returned a value but it's wrong? (we already saw watermark-letter contamination of MOR numbers) | Already a known issue; need ongoing detection | Continuous |

---

## Architectural decisions to make (with rationale to write up)

These are decisions where the choice locks in significant architecture. Each deserves a short ADR (architectural decision record) when we make it:

- ADR-001: PDF extraction stack — markitdown + docling + vision-LLM OCR (decided, see `architecture.md`)
- ADR-002: Tabular extraction stack — pandas + openpyxl + parquet (planned)
- ADR-003: Knowledge representation — TBD (Q3 above)
- ADR-004: Entity resolution mechanism — TBD (Q2 above)
- ADR-005: Asset profile schema versioning — append-only with version markers (planned)
- ADR-006: Glossary / domain-knowledge home — TBD (Q1 above)
- ADR-007: Q&A interface vs static profile — defer (Phase δ trigger)

When we make one, we add an `docs/adr/` folder and write the decision down — including alternatives considered.

---

## How this connects to current work

This north-star plan does NOT replace `improvements.md`. They're complementary:

| Plan | Horizon | Purpose |
|---|---|---|
| `improvements.md` | weeks | concrete next-actions on the existing pipeline |
| `framework_north_star.md` (this) | 6-12 months | the bigger picture this work serves |

When making decisions in `improvements.md`, keep the north-star in mind — but don't let it slow concrete progress. The framework crystallizes from shipping artifacts, not from architecture documents.

---

## What success looks like

A success metric I'd commit to:

> By Phase γ end (3 deals processed), a new analyst can take a previously-unseen deal data room, run the workflow, and produce a complete asset_profile.md within **one day** instead of two weeks.

That's the test: does the framework actually compress diligence time? If yes, it's working. If no, the framework is in our heads, not in the artifact.

---

## Anti-patterns to avoid

Documented as a Ulysses-pact against future-self:

- **Don't build a Q&A chatbot before there are 2 deals' worth of evidence about what users actually ask.** Most LLM-app projects fail here.
- **Don't refactor for generality before the second deal.** Premature abstraction = wrong abstraction.
- **Don't merge with renewablesinfo.** This is proprietary diligence data, not public ETL. (See CLAUDE.md.)
- **Don't optimize for scale before there's load.** First deal is one MOR ingestor away from done; spending weeks on a parquet pipeline that scales to 50 deals is wrong.
- **Don't treat extraction accuracy as "good enough" without evidence.** The watermark-letter-contamination issue (`2,875 → 2,t8i75`) is a reminder that silent failures are real and we need ongoing detection.

---

## Status

Initial vision and research-question framing. To be revisited at the end of Phase α (when we have a complete Lockport asset_profile) and again at the end of Phase β (when we have a second deal's worth of evidence).

## Log

- **2026-05-08**: drafted as long-horizon vision. Lockport experiment (Phase α) underway via `improvements.md`. Research questions logged but not yet investigated.
