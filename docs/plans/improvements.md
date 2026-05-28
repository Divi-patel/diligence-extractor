# Plan: Document-AI Pipeline — Improvements & Extensions

**Status**: draft
**Created**: 2026-04-22
**Last updated**: 2026-05-26
**Phases**: 10 (priority-tiered, pick-and-execute independently)

## Context

The initial document-AI pipeline ([plans/completed/initial-pipeline.md](./completed/initial-pipeline.md), status: completed, archived 2026-04-22) delivered a four-stage triage → route → convert → validate → store pipeline. Validated end-to-end on six Lockport diligence docs: docling resolved balance-sheet column shatter; triage caught three scanned-doc silent failures.

Re-examination of the markitdown outputs and visual inspection of the DMR surfaced **additional nuances beyond the initial 14 documented failure modes**. Most consequential:

- **Watermark is a symptom, not a cause.** The DMR's 2 KB watermark-only output happens because the pages are scanned (no text layer), not because the watermark is problematic. Same watermark on the MOR and Audited FS extracts fine. This matters for how we prioritize fixes.
- **Scanned diligence PDFs are also often landscape with rotated column headers.** The DMR pages are 792×612 (landscape) with 30-analyte wide tables where column labels are rotated 90°. OCR alone isn't enough; spatial/layout reasoning is required. Vision LLMs handle this natively; tesseract does not.
- **Silent numeric corruption** inside "successful" markitdown outputs. Watermark letters embed between digits of real numbers (`2,875` → `2,t8i75`), and in one case an `e` between adjacent cells parses as scientific notation → wrong number by 60+ orders of magnitude. Any automation consuming those numbers silently ingests wrong data.
- **Column count drift within a single table** when watermarks disrupt rows. Downstream CSV parsers silently pad or drop columns.
- **Multi-line PDF headers with units rows** fragment unrecoverably in markitdown output.
- **Triage's page-1 heuristic is too narrow.** The Lockport Amendment contract had a scanned cover page (41 chars) but the rest may be native. Sampling only page 1 can mis-route.

Ten improvement items now. They're **independent**, organized by priority tier, and each includes a detailed architecture (not just goal/files). Execute any one in a sitting.

**2026-05-26 note:** the model-facing navigator now has a narrower Phase 3 OCR quality audit for LTSA/O&M targets (`scripts/navigator/ocr_quality_audit.py`). It does not replace the broader pipeline improvements below, but it does capture the same risk classes for current Lockport OCR outputs: orientation, watermark/stamp bleed, barcode/visual-artifact review, table-layout risk, numeric-integrity review, and watermark-only risk.

**Related docs (within this repo):**
- Architecture: [../architecture.md](../architecture.md)
- Nuances catalog: [../nuances.md](../nuances.md) (§3.11–3.19)
- Findings folder: [../findings/](../findings/)
- Pipeline prototype: [`scripts/pdf/`](../../scripts/pdf/)
- Findings from initial run: [../findings/lockport/pipeline-run-findings.md](../findings/lockport/pipeline-run-findings.md)

---

## Tier summary (pick any, in any order)

| Phase | Tier | What | Why it matters | Effort | Depends on |
|---|---|---|---|---|---|
| 1 | P0 | OCR for scanned docs (vision-LLM path) | Unblocks ~30-50% of diligence PDFs; required to read any scanned content at all | medium-high | nothing |
| 2 | P0 | Data-integrity validator (letter-in-number detector) | Catches silent numeric corruption that currently enters outputs undetected | low | nothing |
| 3 | P0 | Triage robustness — multi-page sampling | Stops mis-routing docs with scanned covers but native bodies | low | nothing |
| 4 | P1 | Docling image-export mode | Shrinks `.md` outputs 10-30×, makes them diffable | low | nothing |
| 5 | P1 | Watermark pre-stripping at PDF text layer | Eliminates letter-in-number corruption at the source | medium | nothing |
| 6 | P1 | Page rotation / orientation normalization | Required for OCR to work on landscape + rotated-header tables | medium | P1 if doing both |
| 7 | P2 | Structured tables + DuckDB SQL layer | Enables cross-doc financial queries | high | stable pipeline |
| 8 | P2 | LLM-based triage classifier | More robust doc-class detection for edge cases | medium | API key |
| 9 | P3 | Expand to other Lockport sections | Tests pipeline on new doc classes; catches new failures | medium | P0-P1 done |
| 10 | P3 | Regression test fixture on Lockport 6 | Catches regressions on any change | medium | any change to lock in |

**Recommended sequencing:**
- **Session 1 (3-4 hours):** P0 triple — OCR + data-integrity validator + triage robustness. These three together give you a pipeline that can actually *read* the DMR, and *notices* when things are wrong in the output.
- **Session 2 (2-3 hours):** P1 triple — image-export + watermark strip + rotation normalization. Quality polish once the core is working.
- **Session 3+:** P2/P3 as needed.

---

## Phase 1 (P0) — OCR for scanned docs, vision-LLM path

**Goal.** Convert PDFs flagged `needs_ocr` into usable Markdown with **correct spatial reconstruction of rotated column headers and wide scientific tables** — not just raw text dumps.

**Why it matters.** Without this, the DMRs, signed contracts, and scanned deeds (~30-50% of Lockport) remain unreadable. Specifically for the DMR page 23 case: each analyte (`Benzo(a)`, `Fluorene`, `Phenanthrene`, ...) has its own result column. OCR must produce a table where row-label ↔ column-value bindings are preserved. Text-only OCR (tesseract baseline) returns a jumble of strings; vision LLMs produce structured markdown tables directly.

### Architecture

```
                ┌─────────────────────┐
  scanned PDF → │  _run_ocr()         │ ← triage.scanned=true branch
                │                     │
                │  1. rasterize pages │ → pypdfium2 render @ 200 DPI
                │  2. batch-submit    │ → 1-5 pages per API call
                │  3. vision-LLM OCR  │ → Mistral OCR (recommended)
                │  4. concat pages    │
                │  5. validate        │ → unique-token > 100
                │                     │
                └──────────┬──────────┘
                           ↓
                 <stem>.md (markdown)
```

### Backend choice — detailed trade-off

| Backend | Rotated-header handling | Cost / 1k pages | Setup | Best for |
|---|---|---|---|---|
| **Mistral OCR API** (`mistral-ocr-latest`) | Excellent (native vision model) | ~$1 | `pip install mistralai`, env var `MISTRAL_API_KEY` | **Recommended default** |
| **Claude vision** (Sonnet 4.6 via Anthropic SDK) | Excellent | ~$30-50 depending on page complexity | Already have `ANTHROPIC_API_KEY` probably | Best accuracy but expensive |
| **Gemini 2.5 Pro** (via `google-generativeai`) | Excellent; 2M context good for multi-page batch | ~$1-5 | Needs Google Cloud key | Good middle ground |
| **MinerU 3.1.2 local VLM** | Good; free; requires GPU for speed | $0 ongoing | `pip install -U mineru` | Privacy-sensitive work |
| **Tesseract + osd** | Poor (rotation detected but not bound to columns) | $0 ongoing | `brew install tesseract` | Not recommended for wide tables |
| **Docling OCR (EasyOCR)** | Medium | $0 | `pip install docling[ocr]` | Fallback when other APIs unavailable |

**Recommended default: Mistral OCR API.** Cheapest credible vision-LLM path; returns structured markdown directly; has an explicit OCR API (vs generic chat) which is faster and more predictable.

### Data flow

```python
# convert.py additions

def _run_ocr(pdf_path: Path, out_md: Path) -> tuple[int, str]:
    """Rasterize each page, send to Mistral OCR, concatenate, write markdown."""
    import pypdfium2 as pdfium
    from mistralai import Mistral

    client = Mistral(api_key=os.environ["MISTRAL_API_KEY"])
    pdf = pdfium.PdfDocument(pdf_path)

    pages_md: list[str] = []
    for i, page in enumerate(pdf):
        img_bytes = _render_to_png_bytes(page, dpi=200)
        response = client.ocr.process(
            model="mistral-ocr-latest",
            document={"type": "image_base64", "image_base64": base64.b64encode(img_bytes).decode()},
        )
        pages_md.append(f"\n\n<!-- page {i+1} -->\n\n" + response.pages[0].markdown)

    out_md.write_text("\n".join(pages_md))
    return 0, ""

# Routing change in _pick_tool:
def _pick_tool(triage: TriageResult) -> str:
    if triage.scanned:
        return "ocr"  # was: "needs_ocr"
    ...

# And in convert():
if tool == "ocr":
    code, stderr = _run_ocr(pdf_path, out_md)
```

### Integration with existing pipeline

- Triage stays identical
- `convert.py` gets the `_run_ocr()` function and routes `scanned=true` to it
- `validate.py` needs one addition: if `triage.scanned and validate.passed`, assert `checks["unique_tokens"] > 100 * page_count` (rough sanity — real OCR on an 87-page doc should yield ≥8,700 unique tokens, not 2)
- Manifest entries record `tool: "mistral_ocr"` or similar; `duration_sec` and cost (pages × rate) appended

### Files to touch

- `scripts/pdf/convert.py` — add `_run_ocr()`, update `_pick_tool()`, dispatch in `convert()`
- `requirements.txt` — add `mistralai` (or chosen SDK)
- `scripts/pdf/README.md` — env var docs, cost notes
- `docs/architecture.md` — Part 3 tool matrix: remove "needs_ocr (skip)" and add OCR-integrated
- (optional) `.env.example` — `MISTRAL_API_KEY=your_key_here`

### Acceptance criteria

- Running pipeline on the 87-page DMR (`3.3.10.1 Lockport_2024 DMR.pdf`) produces an `.md` with unique-token count > 1000 AND at least one proper Markdown table with analyte names (`Benzo(a)`, `Fluorene`, `Phenanthrene`) as rows
- Spot-check three pages: open alongside source PDF, confirm ≥90% word accuracy and correct header-to-cell binding
- Pipeline still completes for a 6-doc mixed batch in < 5 min
- Cost logged in manifest; a full Lockport run (~200 scanned pages estimated) stays under $10

### Open questions at execution time

- Cost ceiling — set a `MAX_OCR_COST_USD` env var and abort early if exceeded?
- Caching — same file hash should not re-OCR. SQLite keyed by SHA256?
- Batch vs per-page requests — Mistral accepts multi-page PDFs directly, avoiding per-page API overhead
- Retry / backoff on API errors

### Checklist

- [ ] Pick OCR backend (start Mistral)
- [ ] Wire `_run_ocr()` in `convert.py`
- [ ] Update routing precedence
- [ ] Add cost-per-run to manifest
- [ ] Test end-to-end on DMR 2024
- [ ] Spot-check rotated-header page (page 23)
- [ ] Confirm validation catches a hypothetical bad OCR (deliberately feed empty image)
- [ ] Update pipeline README + architecture doc

---

## Phase 2 (P0) — Data-integrity validator (letter-in-number detector)

**Goal.** Add a validation check that detects alphabetic characters embedded in numeric cells (markdown table cells that *should* contain numbers but have stray letters from watermark bleed-through). Flag them loudly — no silent passes.

**Why it matters.** Today the pipeline PASSES the MOR conversion (`confidence=1.0`) even though line 34 reads `63.48e3,063` — which would parse as `63.48 × 10^3063` in any numeric parser, an error 60 orders of magnitude larger than the real value. That's a business-catastrophic silent failure. Every pipeline that touches money or science needs this check.

### Architecture

```
                ┌──────────────────────────┐
    .md file →  │ validate_data_integrity()│
                │                          │
                │ 1. find all | cells |    │
                │ 2. for each cell:        │
                │    a. strip whitespace   │
                │    b. if matches         │
                │       "numeric-with-     │
                │        letters" pattern, │
                │       flag              │
                │ 3. classify severity:    │
                │    - catastrophic        │
                │      (e.g. `e` between   │
                │      digits → sci not)   │
                │    - corrupted (letter   │
                │      between digits)     │
                │ 4. return findings       │
                └────────────┬─────────────┘
                             ↓
                  validate.warnings / failed_checks
```

### Detection patterns

```python
# validate.py additions

# Extract table cells from a markdown file
CELL_RE = re.compile(r"(?<=\|)([^|\n]+)(?=\|)")

# Patterns that indicate a "should be numeric" cell contaminated by letters:
NUMERIC_WITH_LETTERS = re.compile(
    r"^\s*[-+]?\d[\d,.]*[a-zA-Z][\d,.a-zA-Z]*\s*$"     # letter inside a number
)

CATASTROPHIC = re.compile(
    r"\d[eE]\d"                                           # e.g. "63.48e3063" = sci notation trap
)

def _inspect_cells(md_text: str) -> dict:
    findings = {"corrupted": [], "catastrophic": []}
    for m in CELL_RE.finditer(md_text):
        cell = m.group(1).strip()
        if not cell:
            continue
        if CATASTROPHIC.search(cell):
            findings["catastrophic"].append(cell)
        elif NUMERIC_WITH_LETTERS.match(cell):
            findings["corrupted"].append(cell)
    return findings
```

### Integration

- Called from within `validate()` after the existing checks
- `findings["catastrophic"]` → hard failure (`failed_checks`)
- `findings["corrupted"]` → warning (`warnings`)
- Confidence hit proportional to count of affected cells

### Files to touch

- `scripts/pdf/validate.py` — add `_inspect_cells()`, integrate into `validate()`
- `docs/architecture.md` — Part 9 validation logic: add this check
- `docs/nuances.md` — cross-reference §3.15

### Acceptance criteria

- Re-running the pipeline on the MOR produces a FAIL with `catastrophic_cells: ['63.48e3,063']` (or at minimum, warnings on multiple corrupted cells)
- Clean synthetic `.md` with all-numeric tables passes cleanly
- Output flagged docs enter a manual-review queue (just writes `<stem>.flagged.json` for now)
- Confidence score drops appreciably when corruption is detected

### Open questions at execution time

- How to distinguish legitimate "alpha-numeric" cells (like `EPA 625.1` or `N/A`) from corruption? Maybe only check cells where ≥50% of neighbors in the same column are pure numeric.
- Should the regex be per-table (infer column type from other cells) or per-cell (pattern match alone)? Per-table is more accurate; per-cell is simpler. Start per-cell.

### Checklist

- [ ] Write the regex patterns
- [ ] Add `_inspect_cells()` to validate.py
- [ ] Integrate into validate() with severity mapping
- [ ] Test against MOR (should now FAIL)
- [ ] Test against a synthetic clean table (should PASS)
- [ ] Decide whether to lower per-column checks later

---

## Phase 3 (P0) — Triage robustness: multi-page sampling

**Goal.** Stop mis-classifying PDFs based on a single page-1 glimpse. Sample pages 1, middle, and last; use the **max** text length as the scanned/native signal; detect mixed-orientation docs.

**Why it matters.** The Lockport Amendment contract got flagged `scanned` because page 1 had 41 chars — but page 1 is often a title page or signed cover, and the body may be perfectly native text. Mis-routing it to OCR when markitdown would have worked wastes API cost; mis-routing a scanned body to markitdown produces silent failure. Neither fails loudly.

### Architecture

```
  PDF → classify(pdf_path)
          │
          ├── sample pages: [0, n//2, n-1]  (or all if n <= 5)
          │
          ├── for each:
          │      text_len = extract_text_length
          │      rotation = page.get_rotation()
          │      dimensions = page.get_size()
          │
          ├── decision:
          │      if max(text_lens) < 50:       → scanned = true
          │      elif min(text_lens) < 50 and max > 500:  → mixed = true  (NEW class)
          │      else:                          → scanned = false
          │
          ├── orientation signal:
          │      if any dimensions are landscape → has_landscape_pages = true
          │
          └── returns TriageResult with new fields:
                  mixed_orientation: bool
                  has_landscape_pages: bool
                  pages_sampled: list[int]
                  text_lengths: list[int]
```

### Signature changes

```python
@dataclass
class TriageResult:
    # existing fields...
    scanned: bool
    doc_class: str
    # new fields:
    mixed: bool                 # some pages scanned, some native
    has_landscape_pages: bool   # at least one 792×612 page
    pages_sampled: list[int]
    text_lengths: list[int]
```

### Routing for the `mixed` case

```
triage.mixed = true → route to OCR for scanned pages only (hybrid)
                      extract text normally for native pages
                      stitch results with page markers
```

This is a follow-on implementation; v1 can treat `mixed=true` as `scanned=true` (overestimate). v2 adds page-level routing.

### Files to touch

- `scripts/pdf/triage.py` — expand `classify()` to multi-page sampling; add new fields to `TriageResult`
- `scripts/pdf/convert.py` — optionally handle `mixed` (v1: treat as scanned)
- `docs/architecture.md` — Part 7 routing rules: update with mixed case
- `scripts/pdf/README.md` — document new fields

### Acceptance criteria

- Re-running triage on the Lockport Amendment contract correctly detects `mixed=true` if its body is native (verify against the actual PDF first — open it and spot-check)
- Existing DMR tests still classify as `scanned=true` (every sampled page has < 50 chars)
- MOR and Audited FS still classify correctly
- `has_landscape_pages=true` correctly set for the DMR
- No false positives on clean native-text books/reports

### Open questions at execution time

- Sample size: 3 pages always, or scale with doc length? Start with 3; could move to min(5, log2(n)) if the contract surprise keeps happening.
- Should `mixed` default to "route to OCR" (safe, expensive) or "route to markitdown" (cheap, risks silent fail)? Start with OCR — safer.

### Checklist

- [ ] Refactor `classify()` to sample multiple pages
- [ ] Add new fields to `TriageResult`
- [ ] Update `_pick_tool()` for the mixed case
- [ ] Re-run on 6 Lockport docs; confirm no regressions
- [ ] Open the contract PDF and verify the `mixed` detection matches reality
- [ ] Document new fields in README

---

## Phase 4 (P1) — Docling image-export mode

*(unchanged from prior draft — see earlier sections)*

**Goal.** Stop docling embedding base64 images inline; save to `<stem>_artifacts/` folder.

**Why.** Current MOR docling output is 600 KB, mostly inline base64 images. A 1-line CLI flag change (`--image-export-mode referenced`) shrinks output 10-30× and makes it diffable.

**Files to touch:** `convert.py` (add flag to docling subprocess call).

**Acceptance:** MOR `.md` shrinks from ~600 KB to < 50 KB; images at `<out>/<stem>_artifacts/*.png`; Obsidian renders.

**Checklist**
- [ ] Update `_run_docling()` with `--image-export-mode referenced`
- [ ] Re-run; confirm size drop
- [ ] Update docs

---

## Phase 5 (P1) — Watermark pre-stripping at the PDF layer

**Goal.** Before conversion, redact the "Confidential Infrasure" (and similar) text overlay at the PDF text-layer level so no letters leak into extracted cells.

**Why.** Even after all the validation and OCR improvements, docling still shows watermark fragments in cells like `| Derivative financial instrument (Note 6) Confidential Infrasure | 235,686 | - |`. Stripping at source is cleaner than repair after extraction. Also directly relates to §3.15 (letter-in-number corruption) — removing the watermark prevents the corruption.

### Architecture

```
  PDF in  →  prep_strip_watermark()  →  PDF out (sanitized)  →  existing pipeline
```

Integrates as a **preprocessing stage** (new Stage 0 before triage? or before convert?). Best placement: right before convert, after triage has already classified the doc (we know it's native-text; we're about to hand to markitdown or docling).

### Implementation approach

**Option A — PyMuPDF redaction (cleanest):**
```python
import fitz
doc = fitz.open(src)
for page in doc:
    for rect in page.search_for("Confidential Infrasure"):
        page.add_redact_annot(rect, fill=(1,1,1))
    page.apply_redactions()
doc.save(dst)
```
Pros: clean API, handles both text and stroke-rendered watermarks.
Cons: PyMuPDF is AGPL — check license acceptability for your workflow.

**Option B — pikepdf content-stream edit:**
More fiddly but MIT-licensed. Iterate each page's content stream, find `Tj` operations showing watermark glyph sequences, remove them.

**Option C — simple post-conversion regex:**
```bash
sed -i '' 's/Confidential Infrasure//g' output.md
```
Fastest to implement. Won't fix the letter-inside-number corruption (that damage is already done). Use as a fallback alongside A or B.

**Recommended:** A (PyMuPDF) if AGPL is fine; B if it isn't.

### Files to touch

- Create `scripts/pdf/prep.py` — new module
- Update `pipeline.py` → `process_one()` to call `prep.strip_watermark()` before `convert()` if `triage.has_watermark`
- Add `pymupdf` or `pikepdf` to `requirements.txt`
- Update architecture doc with new Stage 0 (preprocessing) box

### Data shape

```python
@dataclass
class PrepResult:
    action_taken: str          # "watermark_stripped" | "no_op"
    sanitized_pdf_path: Path | None
    watermark_hits: int
    duration_sec: float
```

Manifest entry gets a new `prep:` sibling to `triage` / `convert` / `validate`.

### Acceptance criteria

- Running pipeline on the Audited FS produces a sanitized PDF with 0 occurrences of "Confidential Infrasure" in the text layer
- Re-converted Audited FS has no watermark text in any cell
- MOR re-conversion: cells like `2,t8i75` now show `2,875` correctly (the diagonal watermark is gone from the PDF before pdfplumber sees it)
- DMR (all-watermark PDF) still triage→OCR correctly (watermark stripping is irrelevant since page is scanned)

### Open questions at execution time

- License: AGPL PyMuPDF vs MIT pikepdf
- Watermark variants: just "Confidential Infrasure", or also "Draft", client names? Make configurable.
- Preserve original PDFs? Always — write sanitized copy to `/tmp/` or `<out>/sanitized/`.

### Checklist

- [ ] Pick backend (PyMuPDF if license OK, else pikepdf)
- [ ] Write `prep.strip_watermark()`
- [ ] Integrate into `process_one()` as Stage 0
- [ ] Re-run MOR + Audited FS; compare cell contents
- [ ] Add `prep` section to manifest schema

---

## Phase 6 (P1) — Page rotation / orientation normalization

**Goal.** Detect pages where text orientation doesn't match page dimensions, and normalize before conversion/OCR.

**Why.** The DMR is 792×612 landscape natively. Within those landscape pages, some have 90°-rotated column headers. OCR backends need to know this to produce correct reading order. Also: some PDFs have pages with actual rotation metadata (`page.get_rotation() != 0`) that pdfminer.six doesn't always honor. Normalizing at the source prevents downstream tools from guessing.

### Architecture

```
  PDF in  →  prep_normalize_orientation()  →  PDF out (portrait + rotation-normalized)
```

Again, this fits into the preprocessing Stage 0 alongside watermark stripping (shared module `prep.py`).

### Detection logic

```python
def detect_orientation_issues(pdf_path: Path) -> dict:
    """
    Returns:
      - dimensions: [(w, h), ...] per page
      - landscape_pages: indices where w > h
      - rotated_pages: indices where page.get_rotation() != 0
      - text_vs_layout: if page has text with dominant rotation != 0,
                        flag for OCR-required handling
    """
```

### Normalization approaches

**Option A — Rotate landscape to portrait for OCR:**
When a page is 792×612 with rotated column headers, rotating it 90° to portrait doesn't help — it just transposes the problem (now rows are vertical). The real solution is to pass the landscape page as-is to a vision-LLM OCR that handles orientation natively.

**Option B — Flag for routing only:**
Don't actually rotate. Instead, set `triage.has_landscape_pages` and `triage.has_rotated_text` so the router can choose a layout-aware OCR backend.

**Option C — Per-backend page prep:**
For tesseract: auto-rotate based on `pdftoppm` output + `tesseract --psm 0` orientation detection.
For vision LLMs: pass raw. They handle it.

**Recommended:** Option B (flag only) for v1; let OCR backend handle the rotation. Add Option C later if a specific OCR backend needs it.

### Files to touch

- `scripts/pdf/prep.py` — add `detect_orientation_issues()` (Phase 6 doesn't strictly require rotation, but detection informs Phase 1)
- `scripts/pdf/triage.py` — wire detection into classification
- `docs/architecture.md` — Part 2 stage diagram: add orientation detection as a substep of triage

### Acceptance criteria

- Running triage on the DMR sets `has_landscape_pages=true`, `has_rotated_text=true` (if implemented)
- Running triage on the MOR (portrait pages) sets both to false
- Phase 1 OCR uses these flags to skip tesseract and route to vision-LLM for rotated-header docs

### Checklist

- [ ] Add `detect_orientation_issues()` in `prep.py` or `triage.py`
- [ ] Add new TriageResult fields
- [ ] Test on DMR and MOR; confirm correct flags
- [ ] Use the flags in Phase 1 OCR backend choice (if doing both phases)

---

## Phase 7 (P2) — Structured tables + DuckDB

*(unchanged substantively from prior draft)*

**Goal.** Emit `<stem>.tables.json` with row/col/cell structure alongside `.md`; load into DuckDB for SQL queries across diligence financials.

**Why.** "What were Lockport's 2021 vs 2020 operating expenses?" should be a SQL query, not a manual Obsidian read.

**Files:** switch docling to Python API in `convert.py`; new `store_duckdb.py`, `schema.sql`.

**Checklist:** emit table JSON → DuckDB loader → verify BS query returns 2021/2020 correctly.

---

## Phase 8 (P2) — LLM-based triage classifier

**Goal.** Fall back to a cheap Claude Haiku / Gemini Flash call when regex-based classification returns `unknown`.

**Why.** Non-Lockport filename conventions will break regex classification. LLM handles them robustly.

**Files:** `triage.py` — add `classify_llm()` escalation; `requirements.txt` — `anthropic`.

**Acceptance:** Lockport 6 still classify via regex (fast path); synthetic edge-case filenames classify correctly via LLM.

---

## Phase 9 (P3) — Expand pipeline to other Lockport sections

**Goal.** Run pipeline (with P0+P1 complete) on 3.1 Commercial Agreements, 3.5 Real Estate, 3.6 Other; document new failure modes per section.

**Methodology:** pick representative subsets of ~5-10 docs per section; run; read manifest; triage → new nuances or routing rules → update docs.

---

## Phase 10 (P3) — Regression test fixture

**Goal.** Pytest fixture on the Lockport 6 that diffs new manifest against an `expected_manifest.json` snapshot.

**Why.** Any threshold tuning in `validate.py` could silently break known-good classifications. Lock in the baseline now; detect regressions on every future change.

**Files:** `pipeline/tests/` folder; `expected_manifest.json`; `test_regression.py`.

---

## Cross-cutting concerns

- **Preprocessing stage.** Phases 5 and 6 both add a preprocessing step before convert. Plan once: a new `prep.py` module called from `pipeline.py` after triage, outputting a sanitized PDF. This keeps the pipeline shape readable: triage → prep → convert → validate → store.
- **API key management.** Phases 1, 8 need keys. Introduce `.env.example` and use `python-dotenv` or just `os.environ`. Check `renewablesinfo_org` repo for precedent.
- **Cost observability.** Phases 1, 8 add API costs. Manifest should include `cost_usd` per doc; pipeline-run summary should print total.
- **Fixture volume.** Lockport 6 PDFs total ~16 MB. OK for git if pipeline-tests; consider git-lfs if adding larger sets.

---

## Log

- **2026-04-22**: Plan drafted as priority-tiered list. 7 phases initially, 10 after deeper analysis of markitdown outputs and visual DMR inspection surfaced three new P0 items (OCR with rotation-awareness, data-integrity validation, triage robustness) and a new P1 item (orientation handling). Preprocessing stage added as a cross-cutting concern.
- **2026-04-22**: DMR root cause corrected — watermark is a symptom, not a cause. Pages are scanned + landscape + rotated-headers, which Phase 1 OCR must handle via a vision-LLM backend.
