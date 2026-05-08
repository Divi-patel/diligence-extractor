# Plan: Document-AI Pipeline for Diligence PDFs (ARCHIVED)

**Status**: completed (Phase 5 OCR integration deferred, noted for future)
**Created**: 2026-04-22
**Last updated**: 2026-04-22
**Phases**: 4 (all done); Phase 5 (OCR) parked as separate future work

> **Note on paths in this archived plan.** When this plan executed, the work lived inside the user's Learning vault. References to `Learning/coding/extra/document_ai_pipeline.md`, `Learning/coding/extra/markitdown_pdf_experiments/`, `Learning/coding/extra/markitdown_pdf_nuances.md`, etc. are intentional historical paths. After migration to this dedicated repo (2026-05-08), the equivalent locations are:
>
> - `Learning/coding/extra/document_ai_pipeline.md` → `docs/architecture.md`
> - `Learning/coding/extra/markitdown_pdf_nuances.md` → `docs/nuances.md`
> - `Learning/coding/extra/markitdown_pdf_experiments/pipeline/` → `scripts/`
> - `Learning/coding/extra/markitdown_pdf_experiments/lockport/` → `docs/findings/lockport/`
> - `Learning/coding/extra/markitdown_pdf_experiments/lockport/pipeline-run/` → `outputs/lockport/pipeline-run/` (gitignored)

## Context

The markitdown-only approach failed on two of three real diligence docs (Audited FS tables shattered, DMR produced watermark-only silent failure). The root cause isn't the tool — it's treating a multi-class document problem with a single-class tool. A four-stage pipeline (triage → route → convert → validate → store) using specialist tools at each stage is the 2026 state-of-the-art architecture for this workload. This plan builds that pipeline incrementally against the Lockport dataset, documents as it goes, and leaves a reference design + working prototype in the vault.

**Expected deliverables:**

1. `Learning/coding/extra/document_ai_pipeline.md` — reference architecture document
2. `Learning/coding/extra/markitdown_pdf_experiments/pipeline/` — minimal working prototype
3. `Learning/coding/extra/markitdown_pdf_experiments/lockport/pipeline-run/` — manifest + outputs from running the prototype on Lockport
4. Updates to `markitdown_pdf_nuances.md` and the experiment `README.md` folding in learnings

**Non-goals (explicitly out of scope):**

- Production-ready API endpoints
- UI or review queue
- Cloud deployment
- Processing the full 319-doc Lockport set (we pick a representative ~6)
- Paid-tier tools (Reducto, Azure DI, LlamaParse) — documented but not integrated in this pass

---

## Phase 1: Architecture document (reference design, no code yet)

**Goal**: Produce the reference design doc that other phases implement against. Pure writing. Low risk.

- [ ] Write `Learning/coding/extra/document_ai_pipeline.md` covering:
  - [ ] Why the single-tool approach fails (link to nuances doc as evidence)
  - [ ] The four-stage pipeline: triage / route / convert / validate / store — each with purpose, inputs, outputs
  - [ ] Tool matrix (free/OSS, API, production) mapped to pipeline stages
  - [ ] Failure-mode → stage-that-catches-it mapping (e.g. "watermark-only scan" → caught by stage 3 validation)
  - [ ] Minimum-viable implementation sketch (function signatures, data shapes)
  - [ ] Decision rules for routing (which doc class → which converter)
  - [ ] Data shapes: manifest.json schema, output directory layout
  - [ ] "When to escalate" — signals that say "this pipeline isn't enough, reach for paid tier"
  - [ ] Cross-links to `markitdown_guide.md`, `markitdown_pdf_nuances.md`, experiment folder
- [ ] Add pointer from `markitdown_pdf_nuances.md` and experiment `README.md` to the new pipeline doc

**Exit criteria**: doc exists, is scannable, answers "what does this pipeline do and how is it structured" for a future self or colleague reading cold.

---

## Phase 2: Minimal prototype (real code — installs docling)

**Goal**: Smallest runnable pipeline that exercises the architecture. Not production. Not pretty. Prove the design works end-to-end.

**Prereqs requiring user OK before starting:**
- Install `docling` — ~200 MB disk, pulls in torch/transformers. Confirm before install.
- Commit to Python-only, CLI-only (no notebook, no UI)

**Prototype location**: `Learning/coding/extra/markitdown_pdf_experiments/pipeline/`

- [ ] Install docling: `pip3 install docling`
- [ ] Create `pipeline/triage.py`:
  - [ ] `classify(pdf_path) -> dict` — returns `{scanned: bool, doc_class: str, page_count: int, encrypted: bool, has_watermark: bool}`
  - [ ] `scanned` detection: page-1 text length < 50 chars (already validated heuristic)
  - [ ] `doc_class` detection: regex/keyword match on filename + page-1 text (not LLM — keep it deterministic for now)
  - [ ] Returns as JSON-serializable dict
- [ ] Create `pipeline/convert.py`:
  - [ ] `convert(pdf_path, doc_class, scanned) -> dict` — returns `{tool: str, output_path: str, duration_sec: float, exit_code: int}`
  - [ ] Routing rules:
    - scanned → flag for OCR (don't convert — mark as "requires OCR pipeline")
    - financial_statement → docling
    - operational_report with tables → docling
    - prose-heavy (contract, memo, narrative) → markitdown
    - default → markitdown
  - [ ] Calls subprocess to the chosen tool; captures stdout/stderr to log
- [ ] Create `pipeline/validate.py`:
  - [ ] `validate(md_path, triage_info) -> dict` — returns `{passed: bool, checks: {...}, confidence: float}`
  - [ ] Checks implemented (all from nuances doc Part 7):
    - file size > 10 KB (unless doc was < 2 pages)
    - unique token count > 100
    - no 500+ char lines
    - heading count matches expected (if doc_class = book-like)
    - top-20 repeated lines don't suggest watermark-only output
  - [ ] Returns a confidence score and a fail reason
- [ ] Create `pipeline/pipeline.py`:
  - [ ] CLI entry: `python pipeline.py <pdf_path_or_dir> --out <dir>`
  - [ ] For each PDF: triage → route → convert → validate → write output + manifest entry
  - [ ] Produces `<out>/manifest.json` listing every doc, its triage, routing, conversion stats, validation result
  - [ ] Produces `<out>/<doc_name>.md` for converted docs and `<out>/<doc_name>.flagged.json` for rejected ones
- [ ] Create `pipeline/requirements.txt` pinning versions
- [ ] Create `pipeline/README.md` — how to run it, what the outputs mean
- [ ] Smoke test: run it on one MOR to make sure it doesn't crash

**Exit criteria**: `python pipeline.py <one_pdf> --out /tmp/test_run` succeeds end-to-end, produces a manifest.json with a recognizable structure, and converts the doc with the right tool per routing rules.

---

## Phase 3: Real test on Lockport dataset

**Goal**: Run the prototype on a representative sample of Lockport docs. Compare against what we got from raw markitdown. Document surprises.

**Sample set (6 docs — the original 3 + 3 new):**
- [ ] `3.4.20.5.1 1.2025 4 page data.pdf` (MOR, already tested with raw markitdown) — compare pipeline output
- [ ] `3.2.1.4 ISSUED FS 2021.pdf` (Audited FS, table-shatter doc) — routing should send to docling; does docling fix the shatter?
- [ ] `3.3.10.1 Lockport_2024 DMR.pdf` (scanned DMR) — triage should catch as scanned; validation should flag if not
- [ ] `3.1.2.1 Lockport Amendment No 9.pdf` (contract, new doc type) — tests contract routing
- [ ] `3.4.20.5.10 9.2025 4 page data.pdf` (another MOR) — consistency check across MORs
- [ ] `3.3.10.2 Lockport_2025 DMR.pdf` (another scanned DMR) — confirms scan detection works on a second instance

- [ ] Run pipeline on all 6
- [ ] Record in manifest + a findings note: which routing decisions were right, which were wrong, which validation checks fired, which failures were still silent
- [ ] Compare Audited FS output from docling vs the earlier markitdown output — does docling preserve the balance-sheet column structure? This is the key question.
- [ ] Compare MOR output from docling vs markitdown — does docling fix the column-fusion bug?
- [ ] Document surprises in `lockport/pipeline-run/findings.md`

**Exit criteria**: all 6 docs processed, manifest.json populated, findings.md written, we know whether docling-as-the-primary-table-tool justifies its ~200MB cost for this workload.

---

## Phase 4: Integrate learnings back into the reference docs

**Goal**: Fold what we learned into the permanent documentation so next time you hit this problem the guides are accurate.

- [ ] Update `document_ai_pipeline.md` with:
  - [ ] Any routing rule changes Phase 3 revealed
  - [ ] Measured accuracy (docling vs markitdown) on the three failure modes
  - [ ] Any new failure modes the pipeline didn't catch
- [ ] Update `markitdown_pdf_nuances.md` if new cross-cutting nuances surfaced
- [ ] Update `markitdown_pdf_experiments/README.md` to cross-link the pipeline-run findings
- [ ] Move this plan to `plans/completed/` or mark status: completed
- [ ] Add a one-line memory entry if a durable preference emerged (e.g. "user prefers docling for financial tables")

**Exit criteria**: anyone reading the vault cold (including future-you in 6 months) can answer: what pipeline architecture did we land on, and why?

---

## Open questions

Unresolved decisions that need input during execution:

1. **Docling install approval** — ~200 MB. Is this OK, or should we skip Phase 2 and only write the architecture doc?
2. **Additional doc picks for Phase 3** — my picks (contract, second MOR, second DMR) add 3 to the existing 3. Any specific docs you'd rather test instead?
3. **Doc-class detection in triage** — start with filename heuristics only, or add a small LLM classification step for accuracy? Starting deterministic is faster; LLM is more robust but adds an API dependency.
4. **OCR backend for scanned docs** — Phase 2 flags scanned docs but doesn't convert them. Should Phase 3 also integrate MinerU or Mistral OCR API for the DMRs, or save OCR for a Phase 5?

---

## Log

- **2026-04-22**: Plan drafted. Ready for Phase 1 execution pending user confirmation on open questions (especially Q1 — docling install).
- **2026-04-22**: Q1 → install docling approved. Q4 → defer OCR to later phase. Phases 1-4 executed same session.
- **2026-04-22 Phase 1**: Architecture doc written at `coding/extra/document_ai_pipeline.md`; cross-links added to nuances and experiment README.
- **2026-04-22 Phase 2**: docling 2.90.0 installed. Prototype written at `coding/extra/markitdown_pdf_experiments/pipeline/` (4 modules + README + requirements.txt). Smoke test on MOR passed after fixing a validator bug (docling embeds base64 images inline — was triggering false-positive on line-length check).
- **2026-04-22 Phase 3**: Ran on 6 Lockport docs. Results: 3 PASS (both MORs + Audited FS at conf=0.9 with warning), 3 correctly flagged as needs_ocr (contract surprised as scanned, 2 DMRs as expected). **Key result: docling resolved the balance-sheet column-shatter failure — the #1 hypothesis test.** Findings written at `lockport/pipeline-run/findings.md`.
- **2026-04-22 Phase 3.5**: Refined validator to split hard failures from soft warnings after docling's legitimate long-paragraph output false-triggered the multi-col flatten check. Re-ran batch; all classifications now correct.
- **2026-04-22 Phase 4**: Architecture doc updated with triage-precedence rule clarification, validator split, contract-scanned learning, and docling image-embed note. Pipeline README updated for warnings split. Experiment README updated with pipeline-run summary. Plan moved to completed.

## Deferred — Phase 5 and beyond

- **Phase 5 — OCR for scanned docs**: integrate MinerU (local) or Mistral OCR API ($0.001/page) to handle the `needs_ocr` routing. Would enable conversion of DMRs, signed contracts, and other scanned diligence docs.
- **Phase 6 — Watermark removal**: pre-processing step to strip "Confidential" stamps from PDF text layer before conversion. Would eliminate cell-contamination in docling output.
- **Phase 7 — Structured table output**: use docling's `extract_tables()` API to emit `.tables.json` alongside `.md`, feeding a DuckDB queryable layer.
- **Phase 8 — LLM classification in triage**: replace regex-based doc_class detection with a cheap classifier LLM call for robustness on edge-case filenames / contents.

Each is a bounded extension of the existing architecture; none require rewriting the core pipeline.
