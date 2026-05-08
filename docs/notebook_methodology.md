# Notebook Methodology — how we do analytical work in this repo

A guide to the **notebook-first analytical methodology** used across this project. Applies to every analytical investigation — heat rate, EFORd, capacity factor, steam delivery, OpEx breakdown, and anything else that comes from looking at a new data source.

> **Status:** living document. v0 — extracted from the heat-rate analysis plan. Will gain more concrete examples as we run more analyses.
>
> **Companion:** the methodology principle is also persisted in Claude memory at `~/.claude/projects/.../memory/feedback_analysis_methodology.md` so it survives across sessions.

## The core principle

**Notebook first, script far later.** Always.

For any new data source or analytical question:

1. **First**: open a notebook in [`notebooks/`](../notebooks/). Investigate.
2. **Discover** what the data actually looks like — units, outliers, edge cases, conventions.
3. **Document** the conventions you chose and why (decision log inside the notebook).
4. **Stabilize** — the notebook produces consistent output across re-runs.
5. **Only then** consider extracting hardened logic into [`scripts/`](../scripts/).

Skipping the notebook means your script will be rewritten every time a new data reality surfaces. That's not analysis — that's whack-a-mole.

## The analytical-questions pattern

Every analytical notebook is organized around a table of questions to answer **before any code gets hardened**. The table format is **question · why it matters · method**:

```markdown
| # | Question | Why it matters | Method |
|---|---|---|---|
| 1 | <thing to figure out> | <consequence of getting it wrong> | <how the notebook investigates it> |
```

The pattern is reusable across analyses. Some questions ("Units?", "Outliers?") apply universally; others are domain-specific.

## Generic dimensions that almost every analytical notebook investigates

Use this as a checklist when designing a new analysis. Add domain-specific questions on top.

### A. Source-data shape

| # | Question | Why it matters | Method |
|---|---|---|---|
| A1 | What's the data **grain** — daily, monthly, hourly, transactional? | Aggregating at the wrong grain produces wrong numbers | Inspect time/index columns; count unique periods |
| A2 | What's the **schema** — which columns exist, in what order, with what names? | Schemas drift across years/sheets; naïve loops break silently | List columns per file/sheet; diff |
| A3 | Where's the **header row**? | Excel files often have multi-row headers; off-by-one breaks everything | Locate a known column-name string; infer header offset |
| A4 | Are there **hidden / merged / formula cells** that affect what's read? | Pandas often reads merged cells as NaN; formulas as cached values | Spot-check; use `openpyxl` raw if needed |

### B. Units & magnitude

| # | Question | Why it matters | Method |
|---|---|---|---|
| B1 | What are the **units** of every column? | Mixing Btu/kWh with MMBtu/MWh produces silently wrong numbers | Read units row; confirm against domain expectation |
| B2 | Are units **consistent across the dataset**, or do they vary by sheet/year/source? | Real-world data sometimes flips units mid-stream | Spot-check magnitudes per group; compare to known anchor |
| B3 | Does the **magnitude** make sense vs domain expectation? | A heat rate of 50,000 Btu/kWh = something's wrong | Reference public benchmarks; sanity check |

### C. Outliers & edge cases

| # | Question | Why it matters | Method |
|---|---|---|---|
| C1 | Are there **zero / null / missing days**? How are they coded? | Including or excluding them changes averages dramatically | Count zero/null per period; flag |
| C2 | Are there **outliers** beyond plausible range? | Often data-entry errors or sentinel values (`-99`, `999.99`) | Distribution + box plot; threshold flags |
| C3 | How are **non-operating periods** (mothball, maintenance) coded? | Treat as zero, NaN, or excluded entirely | Cross-reference with known events |
| C4 | What about **leap years, partial months, DST**? | Calendar effects break naïve aggregation | Validate every expected date present |

### D. Conventions & ambiguity

| # | Question | Why it matters | Method |
|---|---|---|---|
| D1 | Are there **multiple valid conventions** for a metric (e.g. CHP heat rate)? | "Heat rate" can mean different things; pick one explicitly | Compute all variants; document choice in decision log |
| D2 | What gets **attributed to what** when sources blend? | Apportionment across sub-units changes downstream numbers | Try several attribution rules; flag for review |
| D3 | What **assumptions** is the source making implicitly? | Hidden assumptions break when joined with other sources | Read source documentation; compare with another source |

### E. Cross-source consistency

| # | Question | Why it matters | Method |
|---|---|---|---|
| E1 | When **joined** to other sources, do values agree? | Discrepancies often = real problems (or schema issues) | Pick known anchor values; cross-check |
| E2 | Are **identifiers consistent** (asset IDs, period codes, account codes)? | Join keys may differ in format (leading zeros, abbreviations) | Normalize before joining |
| E3 | Does this source **contradict** another source we trust? | Diligence value often hinges on these | Flag discrepancies explicitly; surface for analyst |

### F. Reproducibility & lineage

| # | Question | Why it matters | Method |
|---|---|---|---|
| F1 | Does the notebook produce the **same output** on three consecutive runs? | Non-determinism = hidden bug or random sampling | Run 3×, diff |
| F2 | Is every output **traceable** back to a source row/cell? | Diligence requires evidence-traceable answers | Carry through file:row:col references |
| F3 | What **decisions** did the analyst make? | Future reader (including future-you) needs to know why | Decision log section in the notebook |

Use these as a starter set. Domain-specific questions go on top.

## Notebook structure & hygiene

### File and folder conventions

```
diligence-extractor/
├── notebooks/
│   ├── README.md                       # what this folder is, conventions
│   ├── .gitignore                      # ignore checkpoints + cached data
│   ├── daily_heat_rate_analysis.ipynb  # one analysis per notebook (grain in the name)
│   ├── eford_analysis.ipynb            # next analysis (planned)
│   └── ...
```

- **One analysis = one notebook.** Don't mix heat rate and EFOR in the same file.
- **Naming:** `<analysis-topic>_analysis.ipynb`. Lowercase, underscores, descriptive.
- **Stay in `notebooks/`.** Don't pollute `scripts/` until the analysis is mature.

### Notebook structure (recommended)

Cells in this order:

1. **Title + context** (markdown) — what this notebook investigates and why
2. **Setup** — imports, paths, helper functions
3. **Load** — read the source data
4. **Schema audit** — answer the §A (schema) and §B (units) questions
5. **Exploration** — visualizations, outlier detection (§C)
6. **Computation** — derive the metric, with multiple-convention variants if relevant (§D)
7. **Cross-checks** — comparisons with other sources or known values (§E)
8. **Summary table** — the actual numbers, with caveats
9. **Decision log** — which conventions were chosen, why
10. **Open items** — what couldn't be resolved without analyst input

### Git hygiene

- **`nbstripout` pre-commit hook** — strips notebook outputs before commit. Keeps proprietary numbers out of git history; keeps diffs readable.
- **Notebook outputs are NOT versioned.** Code is. If a number matters, write it into the markdown summary cell (which IS versioned).
- **Cached data / temp files in `notebooks/`** are gitignored.

### Setup for nbstripout (one-time)

```bash
pip install nbstripout
cd ~/code/personal/diligence-extractor
nbstripout --install
# Verify: notebooks now have outputs stripped on commit
```

## Decision criteria — when does an analysis "graduate" to a script?

A notebook is ready to be re-implemented as a script ONLY when:

- ✅ Source data parses end-to-end without manual intervention
- ✅ All §A–§F dimensions answered and documented
- ✅ Outputs are stable across 3 consecutive re-runs
- ✅ Decision log is complete (no `TBD` conventions)
- ✅ Cross-source values reconcile (or discrepancies are explicit)

If any of these are false, **stay in the notebook**. Pushing to a script before the analysis is settled = constant rework.

## Anti-patterns

These come up enough to warrant calling out:

| Anti-pattern | Why it's wrong | Better |
|---|---|---|
| Writing `scripts/<thing>_extractor.py` before any notebook exists | You don't know what the script needs to handle yet | Write the notebook first |
| Auto-fixing outliers without flagging | Silent fixes hide problems for future analyses | Flag, document, decide explicitly |
| Generalizing too early ("let's make this work for any Excel") | Premature abstraction = wrong abstraction | Get one analysis working concretely first |
| Skipping the decision log | Future reader can't reproduce reasoning | Always log convention choices |
| Notebook outputs in git history | Bloats diffs, leaks proprietary data | nbstripout |

## How this connects to plans

Every analytical plan in [`docs/plans/`](./plans/) follows this methodology. Examples:

- [`daily_heat_rate_analysis.md`](./plans/daily_heat_rate_analysis.md) — first notebook (template for the rest); naming convention puts data grain (`daily_`) in the filename
- *(future)* `eford_analysis.md` — second notebook, will reuse §A–§F + EFORd-specific Q's
- *(future)* `capacity_analysis.md`, `steam_delivery_analysis.md`, `opex_breakdown_analysis.md`, etc.

When designing a new analytical plan, start by walking through §A–§F, drop in the generic questions that apply, then add domain-specific questions on top.

## Why we do it this way

Three reasons, in plain language:

1. **Diligence data is heterogeneous.** Sellers use different conventions; same metric is reported differently across years; codes mean different things in different systems. You discover these in a notebook, not in a script.
2. **Wrong numbers are worse than no numbers.** A script that silently produces wrong values is worse than a notebook that flags everything for review. The notebook is the place to find what's wrong before it ships.
3. **Notebooks compress over time.** First heat-rate notebook is hours of work because everything's new. Second analysis with the same template structure is faster. By analysis 5, you're filling in cells, not inventing them.
