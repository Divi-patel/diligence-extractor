# Pipeline — Prototype Implementation

Minimal working implementation of the [document-AI pipeline architecture](../docs/architecture.md). Four stages (triage → route → convert → validate → store) in four small Python modules.

## What it does

For each PDF you feed it:

1. **Triage** — detects native-vs-scanned, classifies doc type, page count, watermark presence
2. **Route & convert** — picks markitdown (prose) or docling (tables) based on doc class; skips scanned PDFs with a `needs_ocr` flag
3. **Validate** — checks the output for silent failures (watermark-only, multi-col flatten, empty output)
4. **Store** — writes markdown output + appends entry to `manifest.json` with full metadata

## Quick start

```bash
# Convert one PDF
python3 pipeline.py /path/to/doc.pdf --out ./run_2026_04

# Convert a whole folder
python3 pipeline.py "/Users/divy/Downloads/Allen-Diligence/3.0 Lockport" --out ./run_2026_04
```

Output:

```
./run_2026_04/
├── manifest.json                             # per-doc: triage + convert + validate
├── 01_<safe_stem>.md                         # converted markdown
├── 02_<safe_stem>.md
└── ...
```

## Dependencies

```bash
pip3 install -r requirements.txt
```

Installs `markitdown[all]`, `docling`, and `pdfplumber`. ~300 MB total. First docling run downloads ~770 model weights from HuggingFace (cached after).

## Files

| File | Purpose | Lines |
|---|---|---|
| `triage.py` | Classify PDF (scanned/native, doc class, watermark, page count) | ~90 |
| `convert.py` | Dispatcher — calls markitdown or docling per routing rule | ~80 |
| `validate.py` | Content-level quality checks, catches silent failures | ~90 |
| `pipeline.py` | Orchestrator — CLI entry, loops over PDFs, writes manifest | ~80 |

Each module is runnable standalone for debugging:

```bash
python3 triage.py /path/to/doc.pdf     # prints triage JSON
python3 convert.py /path/to/doc.pdf ./out   # triage + convert
python3 validate.py /path/to/doc.pdf /path/to/output.md   # validation only
```

## Routing rules (in `convert.py`)

```
triage.scanned == True          → needs_ocr (skip, flag in manifest)
triage.encrypted == True        → needs_decrypt (skip, flag in manifest)
doc_class = financial_statement → docling
doc_class = operational_report  → docling
doc_class = regulatory_form     → docling
doc_class = contract            → markitdown
doc_class = unknown             → markitdown (fallback)
```

Edit `TOOL_BY_CLASS` in `convert.py` to change these rules.

## Validation checks (in `validate.py`)

Each check fires a failed_check with a specific reason. Thresholds are calibrated from the Lockport experiment.

| Check | Threshold | Catches |
|---|---|---|
| `size_bytes` | > 10,000 for docs > 2 pages | Near-empty output (scan failure) |
| `unique_tokens` | > 100 | Watermark-only output (the DMR signature) |
| `max_line_length` (content lines only) | < 500 chars | Multi-column sidebar flatten |
| `top_repeat_ratio` | < 30% | Running header/footer/watermark flooding the output |

Docling's base64-encoded image lines are excluded from the line-length check (they're legitimately long).

Confidence score: `max(0, 1 - 0.25 * num_failed - 0.1 * num_warnings)`. Warnings are review-worthy anomalies (e.g. a 500-5000 char line that could be a long paragraph or a multi-col flatten); hard failures (unrecoverable) are reserved for things like output-too-small or watermark-only output.

## Manifest schema

```json
{
  "source_pdf": "<full path>",
  "stem": "01_<sanitized_name>",
  "run_timestamp": "2026-04-22T19:30:56+00:00",
  "triage": {
    "source_pdf": "<basename>",
    "page_count": 4,
    "scanned": false,
    "doc_class": "operational_report",
    "encrypted": false,
    "has_watermark": true,
    "page1_text_length": 2281
  },
  "convert": {
    "tool": "docling",
    "output_path": "<run_dir>/01_<stem>.md",
    "duration_sec": 29.48,
    "exit_code": 0,
    "stderr_excerpt": "...",
    "skipped_reason": null
  },
  "validate": {
    "passed": true,
    "confidence": 1.0,
    "checks": { ... },
    "failed_checks": []
  }
}
```

## Known limitations (defer to later phases)

- **Scanned docs are skipped, not converted.** Phase 5 will integrate MinerU or Mistral OCR API.
- **Table extraction is docling's default** — no `--use_llm` repair pass yet (would need Marker).
- **Doc-class detection is pure regex.** An LLM classifier would be more robust but adds an API dependency.
- **No structured table output** — docling can emit table-level JSON; we're not using that path yet.
- **No cross-doc DuckDB/SQL step** — manifest is flat JSON for now.

## Extending

New doc class: add a pattern tuple to `DOC_CLASS_PATTERNS` in `triage.py` + a row in `TOOL_BY_CLASS` in `convert.py`.

New validation check: add a check to `validate.py`'s `checks` dict and a corresponding `failed.append(...)` branch.

New tool: add a `_run_<tool>()` function in `convert.py` mirroring `_run_docling()` and dispatch from `convert()`.

## Plan / history

This prototype was Phase 2 of the original build plan (now archived at [docs/plans/completed/initial-pipeline.md](../docs/plans/completed/initial-pipeline.md)). Active follow-on work lives in [docs/plans/improvements.md](../docs/plans/improvements.md).
