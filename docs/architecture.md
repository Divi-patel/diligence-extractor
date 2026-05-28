# Document-AI Pipeline — A Reference Architecture for Diligence PDFs

> **Scope note (added 2026-05-08):** this document describes the **PDF dimension** only — extracting structured information from unstructured documents. The repo also has a sibling **tabular dimension** for born-structured data (Excel / CSV from the seller's data room), and a **profile dimension** that assembles outputs from both into [`asset_profile.md`](./asset_profile_schema.md) per asset. See top-level [`CLAUDE.md`](../CLAUDE.md) for the full project framing. This file remains the architecture reference for the PDF pipeline only.

A reference design for converting heterogeneous PDFs (contracts, financial statements, operational reports, scanned regulatory forms) into clean Markdown + queryable tables + a manifest. Built because single-tool approaches fail silently on real workloads; see the [findings folder](./findings/) for the evidence.

> **Status:** architecture validated end-to-end on 6 Lockport diligence PDFs (2026-04-22). Prototype at [`scripts/`](../scripts/). Findings at [findings/lockport/pipeline-run-findings.md](./findings/lockport/pipeline-run-findings.md). Key result: docling resolved the balance-sheet column-shatter failure mode; triage caught 3 scanned-doc silent failures before conversion.
>
> **Planned extensions:** see [plans/improvements.md](./plans/improvements.md) for 10 prioritized improvement phases — most consequentially, OCR integration with vision-LLM (to unlock scanned docs like the DMR with landscape + rotated-header tables), data-integrity validation (to catch silent numeric corruption from watermark bleed-through), and a new preprocessing stage (watermark stripping + orientation detection) before convert.

> **Related:** [nuances.md](./nuances.md) · [findings/README.md](./findings/README.md)
>
> **Navigator note (added 2026-05-26):** this remains the PDF-pipeline architecture. The data-room inventory and model-facing navigator layer now has its own architecture note at [`navigator_architecture.md`](./navigator_architecture.md), with the first implementation in [`scripts/navigator/`](../scripts/navigator/).
>
> **OCR quality note (added 2026-05-26):** the navigator now has a Phase 3 OCR quality audit at [`scripts/navigator/ocr_quality_audit.py`](../scripts/navigator/ocr_quality_audit.py). It carries forward the real-world lessons from this document by labeling orientation, watermark/stamp bleed, barcode/visual-artifact review, table-layout risk, numeric-integrity review, and watermark-only risk before OCR text can be used for Phase 4 facts.
>
> **Contract-stack note (added 2026-05-27):** the navigator now has a Phase 4A assessment at [`scripts/navigator/service_structure_assessment.py`](../scripts/navigator/service_structure_assessment.py). It uses OCR/search outputs as a review surface, propagates quality labels into findings, and keeps OEM LTSA/OEM CSA, O&M operator, major-maintenance, steam-host/ESA, and commercial-credit layers separate.

---

## Part 1: Why a pipeline, not a tool

The Lockport experiment converted three real diligence PDFs with markitdown and caught three different failure modes:

| Doc | What failed | Why |
|---|---|---|
| Monthly Operating Report | Table column fusion, watermark-bled numbers, column drift row-to-row | No column-detection model; no data-integrity check on numeric cells |
| Audited Financial Statements | Column-to-row shatter — numbers divorced from labels | No table-aware layout model |
| Discharge Monitoring Report | 87-page scanned doc → 2 KB of watermark-only text | **Pages are scanned (no text layer) + landscape with rotated column headers.** The watermark wasn't the cause — the MOR and Audited FS have the same watermark and extract fine. Cause was lack of OCR + layout-aware reading on scanned landscape pages. |

No single tool can fix all three. Docling is excellent for tables but overkill for prose. Vision-LLMs are accurate but expensive at volume. Markitdown is free and fast for prose but dangerous on tables. The right answer is a **pipeline** that uses each tool where it's strong.

And critically — **silent failures must be caught by a separate validation layer**. The DMR's 2 KB watermark-only output had exit code 0. No tool will detect its own failure. Only an independent check can.

---

## Part 2: The four-stage architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                     INPUT: a PDF or a folder                        │
└──────────────────────────────┬──────────────────────────────────────┘
                               ▼
 ┌─────────────────────────────────────────────────────────────────┐
 │ STAGE 1 — TRIAGE                                                │
 │ Deterministic. 1-2 seconds per doc.                             │
 │                                                                 │
 │ Inputs:  PDF path                                               │
 │ Checks:  • page count                                           │
 │          • scanned vs native-text (page-1 text length heuristic)│
 │          • encrypted / password-protected                       │
 │          • doc_class (regex on filename + page-1 content)       │
 │          • dominant-watermark detection                         │
 │ Output:  { scanned, doc_class, page_count, encrypted,           │
 │            has_watermark, routing_decision }                    │
 └──────────────────────────────┬──────────────────────────────────┘
                                ▼
 ┌─────────────────────────────────────────────────────────────────┐
 │ STAGE 2 — ROUTE & CONVERT                                       │
 │ Tool selected per-class, called via subprocess.                 │
 │                                                                 │
 │ Routing rules:                                                  │
 │  scanned           → flag for OCR pipeline (stage skipped)      │
 │  financial_stmt    → docling (table-aware)                      │
 │  operational_data  → docling (table-aware)                      │
 │  contract          → markitdown (prose)                         │
 │  narrative / memo  → markitdown (prose)                         │
 │  unknown           → markitdown (fallback)                      │
 │                                                                 │
 │ Output: { tool, output_path, duration_sec, exit_code, stderr }  │
 └──────────────────────────────┬──────────────────────────────────┘
                                ▼
 ┌─────────────────────────────────────────────────────────────────┐
 │ STAGE 3 — VALIDATE  (the layer single-tool workflows skip)      │
 │ Content-level checks on the converted output.                   │
 │                                                                 │
 │  • File size vs. page count (size/pages ratio > 1 KB/page)      │
 │  • Unique token count > 100  (catches watermark-only failure)   │
 │  • No 500+ char lines        (catches multi-col flatten)        │
 │  • Heading count plausible   (catches total structure loss)     │
 │  • Repeat-line top-5 scan    (catches scan-watermark, running   │
 │                                headers/footers)                 │
 │  • Sampled table cell match  (stretch goal; requires source     │
 │                                PDF text extraction for diff)    │
 │                                                                 │
 │ Output: { passed: bool, confidence: 0-1, failed_checks: [...] } │
 └──────────────────────────────┬──────────────────────────────────┘
                                ▼
 ┌─────────────────────────────────────────────────────────────────┐
 │ STAGE 4 — STORE  (typed outputs, not one big .md blob)          │
 │                                                                 │
 │  output_dir/                                                    │
 │  ├── <doc>.md          ← Markdown for prose (Obsidian-ready)    │
 │  ├── <doc>.tables.json ← Structured tables (docling extracts)   │
 │  ├── <doc>.flagged.json← If validation failed: why + manifest   │
 │  └── manifest.json     ← Per-doc: triage + routing + validation │
 │                                                                 │
 │  Downstream:                                                    │
 │   → flagged docs enter a manual-review queue                    │
 │   → passed tables flow into DuckDB for SQL queries              │
 │   → manifest.json is the source of truth for pipeline runs      │
 └─────────────────────────────────────────────────────────────────┘
```

---

## Part 3: Tool matrix

| Stage | Free / local (what we build with) | API option | Production-grade |
|---|---|---|---|
| Triage | `pdfplumber` + Python regex | classifier LLM | LLM with fine-tuned classifier head |
| Prose convert | `markitdown` | pandoc | — |
| Table convert (native) | `docling` | LlamaParse Premium | Reducto Deep Extract, Azure DI |
| Scanned → text | `MinerU` (vlm backend), `olmOCR` | Mistral OCR, docling-OCR | Azure Doc Intelligence |
| Validation | Python scripts (regex + set ops) | — | LLM-based content check |
| Store | Markdown files + `duckdb` + JSON | — | Postgres + pgvector |

The entire "free / local" column runs on your Mac without any API keys. The prototype built alongside this doc uses only that column (markitdown + docling). Upgrade individual stages when their failure mode becomes the bottleneck.

---

## Part 4: Failure-mode → catch-stage map

Every known failure from the experiments, and which stage catches it:

| Failure | Stage that catches it | How |
|---|---|---|
| Scanned PDF (watermark-only output) | Stage 1 (triage) | Page-1 text length < 50 chars → route to OCR, don't waste convert cycle |
| Missed scan detection | Stage 3 (validate) | Unique-token count < 100 → fail + flag |
| Financial table column-shatter | Stage 2 (route) | Doc class = financial_statement → docling, not markitdown |
| Multi-col sidebar flatten | Stage 3 (validate) | Line length > 500 → warn + surface for human review |
| Running header/footer leaks | Stage 3 (validate) | Repeat-line top-5 scan → noise flagged (cleanup is still manual for now) |
| Silent data corruption in tables | Stage 3 stretch | Sample 3 cells vs. raw PDF text → diff on token presence |
| Encrypted PDF | Stage 1 (triage) | `pdfplumber.open` raises → mark in manifest, human runs `qpdf --decrypt` |
| Zero-output conversion | Stage 3 (validate) | File size < 10 KB and page count > 2 → fail |

---

## Part 5: Minimum-viable implementation — function signatures

The prototype (built in Phase 2 of the plan) implements these. Each function is ~20-50 lines; the whole pipeline fits in one screen.

```python
# pipeline/triage.py
def classify(pdf_path: Path) -> TriageResult:
    """Deterministic, no network calls, ~2s per doc.
    Returns routing decision + doc metadata."""
    ...

# pipeline/convert.py
def convert(pdf_path: Path, triage: TriageResult, out_dir: Path) -> ConvertResult:
    """Dispatches to markitdown or docling based on triage.
    Returns tool used, output path, duration, exit code."""
    ...

# pipeline/validate.py
def validate(md_path: Path, triage: TriageResult) -> ValidateResult:
    """Content-level checks. Returns pass/fail + confidence + failed-checks list."""
    ...

# pipeline/pipeline.py
def process(pdf_path: Path, out_dir: Path) -> ManifestEntry:
    """triage → convert → validate → store. Appends to manifest.json.
    Returns the entry written."""
    triage = classify(pdf_path)
    convert_res = convert(pdf_path, triage, out_dir) if not triage.scanned else None
    validate_res = validate(convert_res.output_path, triage) if convert_res else None
    return write_manifest_entry(out_dir, pdf_path, triage, convert_res, validate_res)
```

---

## Part 6: Data shapes

### `manifest.json`

A JSON array of one entry per document processed. Append-only per run.

```json
[
  {
    "source_pdf": "3.4.20.5.1 1.2025 4 page data.pdf",
    "run_timestamp": "2026-04-22T15:30:00Z",
    "triage": {
      "scanned": false,
      "doc_class": "operational_report",
      "page_count": 4,
      "encrypted": false,
      "has_watermark": true
    },
    "routing": { "tool": "docling" },
    "convert": {
      "output_path": "01_mor_2025_jan.md",
      "duration_sec": 8.3,
      "exit_code": 0
    },
    "validate": {
      "passed": true,
      "confidence": 0.87,
      "checks": {
        "size_ok": true,
        "unique_tokens": 1203,
        "max_line_length": 187,
        "heading_count": 3,
        "repeated_lines_suspect": false
      },
      "failed_checks": []
    }
  }
]
```

### Output directory layout

```
<out_dir>/
├── manifest.json                         # all runs appended here
├── 01_mor_2025_jan.md                    # converted prose/markdown
├── 02_audited_fs_2021.md
├── 02_audited_fs_2021.tables.json        # docling table extractions
├── 03_dmr_2024.flagged.json              # validation failed — reason inside
└── logs/
    ├── 01_mor_2025_jan.stderr.log
    └── 03_dmr_2024.triage.log
```

---

## Part 7: Routing rules — how to pick the tool

**Doc class detection (triage, deterministic):**

```
doc_class detection via filename + page-1 text:

  filename contains "Financial Statements" / "Audit"
    → financial_statement
  filename contains "Monthly Operating" / "MOR"
    OR page-1 has /MONTHLY OPERATING DATA/
    → operational_report
  filename contains "Amendment" / "Agreement" / "ISDA" / "EMA"
    OR page-1 has /THIS AGREEMENT/ case-insensitive
    → contract
  filename contains "DMR" / "NOV" / "Discharge"
    → regulatory_form
  otherwise → unknown
```

**Tool per class (triage.scanned check ALWAYS runs first):**

```
Step 1 (precedence): if triage.scanned → needs_ocr  (regardless of doc_class)
                     if triage.encrypted → needs_decrypt
Step 2 (routing, only if native-text):
  doc_class = financial_statement → docling
  doc_class = operational_report  → docling
  doc_class = regulatory_form     → docling
  doc_class = contract            → markitdown (prose-heavy)
  doc_class = unknown             → markitdown (fallback, cheapest)
```

**Important:** scanned-vs-native is the first gate, not doc_class. Lockport run surfaced a signed contract flagged as `contract` but also `scanned=true` (page-1 text = 41 chars) — triage precedence correctly routed it to `needs_ocr` rather than markitdown. Many diligence contracts are signed-and-rescanned; always respect the scanned flag.

Why docling for operational reports (MOR) even though they're prose + table mix: the tables ARE the valuable content; losing them is worse than paying the docling cost for the extra prose. Markitdown is only preferred when the doc is prose-dominant (contracts, memos).

---

## Part 8: When this pipeline isn't enough

Signals that say "reach for a better tier":

| Signal | Upgrade to |
|---|---|
| Validation fails on > 30% of a doc batch | Try docling on everything (not just table docs) |
| Docling tables still miss column boundaries | Add Marker with `--use_llm` (uses Gemini for column repair) |
| Scanned docs need OCR at volume | MinerU locally OR Mistral OCR API ($0.001/page) |
| Financial tables need cell-level accuracy | Reducto Deep Extract or Azure Document Intelligence |
| Need to query numbers across many docs | Add structured-extraction step (docling has this in beta; Reducto is production-ready) |
| Doc classes we don't handle (medical, legal briefs) | Extend triage with LLM classification; route to class-specific tools |

Each upgrade swaps in a better tool at one stage without changing the pipeline shape.

---

## Part 9: Validation checks — the detection logic

These are the checks the prototype implements. Each maps back to a failure mode documented in [nuances.md](./nuances.md).

Checks are split into **hard failures** (conversion unusable, `passed=False`) and **soft warnings** (usable, human review recommended, `passed=True`). This split was forced by the Lockport run — docling legitimately produces long-paragraph lines (it re-merges PDF-wrapped lines back into paragraphs) which would false-positive the line-length check if treated as a hard failure.

```python
def validate(md_path, triage):
    text = md_path.read_text()
    tokens = set(text.split())
    lines = text.splitlines()
    content_lines = [l for l in lines if "data:image" not in l]  # skip base64 image lines

    checks = {
        "size_ok": md_path.stat().st_size > 10_000 or triage.page_count <= 2,
        "unique_tokens": len(tokens),
        "size_per_page": md_path.stat().st_size / max(triage.page_count, 1),
        "max_line_length": max((len(l) for l in content_lines), default=0),
        "heading_count": sum(1 for l in lines if l.startswith("#")),
        "top_repeated_line_pct": _top_repeat_ratio(content_lines),
    }

    failed, warnings = [], []
    if not checks["size_ok"]: failed.append("output too small")
    if checks["unique_tokens"] < 100: failed.append("watermark-only / scan failure")
    if checks["max_line_length"] > 5_000: failed.append("multi-col flatten almost certain")
    elif checks["max_line_length"] > 500: warnings.append("long line — could be long paragraph or flatten")
    if checks["top_repeated_line_pct"] > 0.3: failed.append("running header/footer leak")

    confidence = max(0.0, 1.0 - 0.25 * len(failed) - 0.1 * len(warnings))
    return {"passed": not failed, "confidence": confidence,
            "checks": checks, "failed_checks": failed, "warnings": warnings}
```

Thresholds (100, 500, 5000, 0.3) are calibrated from the Lockport experiments. The 500-vs-5000 split on line length is the critical one: docling packs paragraphs into lines up to ~1200 chars legitimately; true multi-col flatten on markitdown output is usually 500-10,000+ chars but markitdown outputs rarely have legit long lines. Tune as you see more docs.

---

## Part 10: Extending this

When new classes of document appear (legal briefs, medical records, technical drawings with CAD exports), extend one piece at a time:

1. **New doc class** → add a regex/rule in `triage.classify()` + a routing rule in `convert.convert()`
2. **New failure mode** → add a check to `validate.validate()` + document it in [nuances.md](./nuances.md)
3. **New tool** → add a subprocess-wrapper in `convert.py`; don't refactor — just dispatch
4. **New output format** (e.g. DOCX export alongside MD) → add to Stage 4 store

The architecture is stable; specialization lives at the edges.

---

## Part 11: What the prototype does vs. doesn't

**Does** (Phase 2 of the plan, validated on Lockport):
- Triage every input PDF deterministically
- Route to markitdown or docling based on doc class
- Run validation checks (hard fails + soft warnings) and emit a confidence score
- Produce a manifest.json + typed outputs + failure flags
- Skip scanned docs with a "needs OCR" flag — validated: caught 3 of 6 Lockport docs correctly

**Doesn't** (deferred, noted for later phases):
- OCR scanned PDFs (requires MinerU or Mistral OCR — Phase 5)
- LLM-based table extraction for cell-level accuracy (requires Marker `--use_llm` or Reducto)
- Cross-doc structured queries (requires DuckDB ingestion step)
- Human-in-the-loop review UI
- Cloud deployment
- **Watermark stripping** — docling reduced but didn't eliminate watermark leakage into table cells. A pre-processing step (mask known watermark text before conversion) or post-processing pass (regex-strip watermark from cells) would be the fix.
- **Docling image-export mode** — default embeds base64 images inline, bloating `.md` 10-30×. Can switch to `--image-export-mode placeholder` (or similar) to keep images as file references. Not critical for functionality, but would make outputs more readable in Obsidian. One-line pipeline config change.

Good architecture lets you add these later without rewriting the core.

---

## Part 12: References

- **Original build plan** (archived, completed): [plans/completed/initial-pipeline.md](./plans/completed/initial-pipeline.md)
- **Active improvements plan**: [plans/improvements.md](./plans/improvements.md)
- **Prototype location**: [`scripts/`](../scripts/)
- **Evidence from single-tool failures**: [findings/README.md](./findings/README.md), [findings/lockport/notes.md](./findings/lockport/notes.md), [findings/lockport/pipeline-run-findings.md](./findings/lockport/pipeline-run-findings.md)
- **Nuances catalog**: [nuances.md](./nuances.md) — 19 documented PDF failure modes this pipeline catches or routes around
- **Tool survey (April 2026)**: docling, marker, MinerU, olmOCR, LlamaParse, Reducto, Mistral OCR, Azure Document Intelligence. See `markitdown_guide.md` in the user's Learning vault (`~/Desktop/Learning/coding/extra/markitdown_guide.md`) for the original tool reference.
