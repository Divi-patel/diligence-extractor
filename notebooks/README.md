# notebooks/

Analytical investigations live here. **Notebook first, script far later** — see [`../docs/notebook_methodology.md`](../docs/notebook_methodology.md) for the full methodology.

## Conventions

- **One analysis = one notebook.** Don't mix heat rate and EFOR in the same file.
- **Naming:** `<analysis-topic>_analysis.ipynb`. Lowercase, underscores, descriptive.
- **Structure:** title/context → setup → load → schema audit → exploration → computation → cross-checks → summary → decision log → open items.
- **Outputs are NOT versioned.** `nbstripout` is the pre-commit hook that strips them. If a number matters, write it into a markdown summary cell (which IS versioned).
- **Cached data / temp files** are gitignored (`.cache.parquet`, `*.tmp.csv`).

## Current notebooks

| File | Status | What it investigates | Plan |
|---|---|---|---|
| `daily_heat_rate_analysis.ipynb` | **Stage 1 + Stage 2 done.** First numerical deliverable for asset_profile.md §8 generated. | Daily-grain heat-rate-by-operating-mode from MOR Excel 2021-2025 | [`../docs/plans/daily_heat_rate_analysis.md`](../docs/plans/daily_heat_rate_analysis.md) |

## Setup (one-time, per machine)

```bash
pip install jupyter matplotlib nbstripout
nbstripout --install   # strips outputs from notebooks at git commit
```

## Running

```bash
cd ~/code/personal/diligence-extractor
jupyter notebook notebooks/daily_heat_rate_analysis.ipynb
```

Or in VS Code / Positron: open the notebook directly.

## Sharing — render to a self-contained HTML

The canonical command for producing a shareable, single-file HTML version of any notebook (with all plots embedded). Runs all cells fresh during render so outputs reflect the current state of the data.

```bash
cd ~/code/personal/diligence-extractor
python3 -m jupyter nbconvert \
  --to html --execute \
  --output-dir outputs/<asset>/reports/ \
  --output <notebook>.html \
  notebooks/<notebook>.ipynb
```

Output is self-contained (no external CSS/JS); recipient needs only a browser. `outputs/` is gitignored — share the HTML directly via email/Slack/upload.

**Don't use Quarto for this workflow.** Quarto is great for `.qmd` source files; for sharing existing Jupyter notebooks, `nbconvert` is simpler and more predictable.

## When does a notebook graduate to a script?

A notebook is ready to be re-implemented as a script ONLY when:

- ✅ Source data parses end-to-end without manual intervention
- ✅ All §A–§F dimensions answered and documented (see notebook methodology doc)
- ✅ Outputs are stable across 3 consecutive re-runs
- ✅ Decision log is complete (no `TBD` conventions)
- ✅ Cross-source values reconcile (or discrepancies are explicit)

If any of these are false, **stay in the notebook**. Pushing to a script before the analysis is settled = constant rework.
