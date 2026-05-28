# Findings — Real Diligence Doc Experiments

Per-asset lab notebook. Each subfolder is one asset (e.g. `lockport/`) containing per-document raw conversions and a `notes.md` evidence log.

> **How this connects to the rest:** the failure-mode catalog is in [../nuances.md](../nuances.md); the multi-tool pipeline architecture is in [../architecture.md](../architecture.md); the active improvements roadmap is in [../plans/improvements.md](../plans/improvements.md). *This folder* is the raw-data / real-world-evidence layer feeding all three.

---

## What's here

```
docs/findings/
├── README.md                                ← this file
└── lockport/
    ├── 01_markitdown_mor_2025_jan.md        ← markitdown output, MOR
    ├── 02_markitdown_audited_fs_2021.md     ← markitdown output, Audited FS
    ├── 03_markitdown_dmr_2024.md            ← markitdown output, DMR (2 KB watermark-only — silent failure evidence)
    ├── 04_ltsa_ocr_quality_audit.md         ← Phase 3 OCR quality labels for Lockport LTSA/O&M targets
    ├── 05_ltsa_contract_stack_assessment.md  ← Phase 4A contract-stack assessment findings
    ├── 06_ltsa_clause_review.md             ← Phase 4B clause-review findings and source-review queue
    ├── 07_ltsa_source_validation.md         ← Phase 4C source-row/page validation findings
    ├── 08_ltsa_page_citation_packet.md      ← Phase 4D source-review page citation packet
    ├── 09_lockport_output_map_and_categorization.md ← checked-in map of gitignored Lockport outputs
    ├── notes.md                              ← evidence log with real before/after snippets (markitdown only)
    └── pipeline-run-findings.md              ← summary of the docling+pipeline batch run
```

Pipeline-run outputs (docling-converted `.md` and `manifest.json`) live in `outputs/lockport/pipeline-run/` (gitignored — regenerable).

The `.md` conversion outputs are **kept raw** — no post-processing applied. They exist as evidence of markitdown's unmodified behavior. The `notes.md` is where observations and verdicts live.

---

## The three-doc calibration methodology

Pick three contrasting documents from a real dataset:

1. **Easy case** — short, native-text, moderately structured (sets the ceiling for what markitdown can do)
2. **Hard case** — heavy tables, multi-column layout, native text (exposes structural limits)
3. **Impossible case** — scanned PDF (reveals the silent-failure signature)

For each: convert, characterize, diff against the original PDF by eye, document the failure modes as verbatim before/after snippets.

Why three: any single document only teaches you about *that document's* failure class. Three contrasting docs expose a full spectrum of behaviors in one sitting. The methodology is cheap to repeat for new asset types (add a new subfolder beside `lockport/`).

---

## Cross-cutting nuances surfaced by the Lockport experiment

Everything below generalizes beyond Lockport — expect these on any diligence PDF.

### 1. Watermarks extract as content

"Confidential" stamps, client names, draft watermarks, and reviewer overlays that appear diagonally or across pages are real PDF text objects, not image overlays. markitdown extracts them as ordinary text. Consequences:

- On native-text PDFs: watermarks appear interleaved with real content, often mid-paragraph or mid-table.
- On scanned PDFs: the watermark can be the **only** content extracted, producing a non-empty but meaningless output. See [lockport/03_dmr_2024.md](./lockport/03_dmr_2024.md) — 87 pages of scanned regulatory forms became 87 repetitions of a single watermark string, totaling 2 KB. Exit code 0. File size check passes. Content is zero.

**Implication:** file-size validation is insufficient. Always content-check.

### 2. Multi-column layouts flatten to a single line

Sidebar blocks, vertical letterheads, and footer multi-columns serialize as one long physical line. Line 70 of the Audited FS output is 551 chars containing the auditor's entire firm letterhead (address + ~15 partners with CPA credentials). Next-longest line in that document: 148 chars. The outlier is the signature.

**Detection:** `awk '{print length, NR}' file.md | sort -rn | head` — a line > 500 chars when the typical line is ~100 is almost always a layout-flatten artifact.

### 3. Financial table columns shatter

The most damaging failure for diligence workflows. A balance sheet with three columns (label / 2021 value / 2020 value) extracts as three adjacent paragraphs: all labels stacked, then all 2021 values stacked, then all 2020 values stacked — with no structural relationship to rows. See [lockport/notes.md](./lockport/notes.md) §2.3 for the verbatim example.

**No regex fix.** This is a `pdfplumber` table-detection miss where the columns fall *outside* its whitespace threshold, so extraction falls back to reading-order serialization.

**Implication:** for any document whose value lives in financial tables (balance sheets, income statements, trial balances, P&Ls), markitdown is the wrong tool. Escalate to docling or Azure Document Intelligence from the start.

### 4. Table attempts can silently corrupt data

When `pdfplumber` *does* detect a table, the output includes genuine Markdown `| --- |` syntax. Looks like structured data. Often isn't.

Examples from the MOR ([lockport/notes.md](./lockport/notes.md) §1.1–1.2):

- **Column fusion:** adjacent columns with narrow gaps merge into a single cell. Day number + ambient temperature fused as `1 20`, `2 30`.
- **Value fusion:** `0 4037` is two values (0 and 4037) in one cell.
- **Watermark-per-letter rows:** a diagonal watermark renders each letter as its own row — literal bare lines `a`, `n`, `e`, `u` between data rows. Worse: watermark letters leak *into* data cells — real number `2,875` became `2,t8i75`.

**Implication:** markdown tables extracted from PDFs cannot be trusted as CSV sources. For numeric extraction, read back against the source PDF cell-by-cell — or re-extract with column-hinted tooling.

### 5. Page labels / numbers leak

- "Page 1/4", "Page 2/4" — rendered page labels come through as plain lines.
- Bare page numbers (`3`, `7`) leak as standalone numeric lines.

Both are regex-strippable (`^Page \d+/\d+$` and `^\d+$`) — but you have to remember to strip them. The earlier book test showed zero leakage; the Lockport docs show both kinds. **Book was atypical; leakage is the norm.**

### 6. Scanned-doc silent-failure signature

Watermark-only output is the diagnostic:

```bash
# Count unique tokens — real documents have thousands, watermark-only has < 5
python3 -c "
import sys
tokens = set(open(sys.argv[1]).read().split())
print(f'Unique tokens: {len(tokens)}')
"  converted.md
# → Unique tokens: 2  means scanned failure
```

If this check fires, re-route to an OCR-capable tool. markitdown will never recover the content.

---

## Diligence-PDF pre-flight checklist

Before you convert a new diligence document, in 60 seconds:

- [ ] **Scanned or native?** Open in Preview. Try selecting text on page 1. If nothing selects → scanned → OCR required, markitdown will fail.
- [ ] **Watermarks present?** Visually scan page 1. If "Confidential", "Draft", or a reviewer stamp is present, expect noise — may be critical if the doc is scanned (watermark-only output risk).
- [ ] **Multi-column layout?** Sidebar letterheads, two-column body text, or vertical firm blocks → expect flatten-to-single-line for those blocks.
- [ ] **Is the value in tables or prose?** If tables (financials, schedules, rate sheets) → consider docling from the start. If prose (contracts, memos, reports) → markitdown is fine.
- [ ] **How many pages?** Above ~50, split first with `qpdf --split-pages` to make the conversion manageable and easier to diff.

After the conversion:

- [ ] File size > 10 KB (catches total failures)
- [ ] Unique-token count > 100 (catches watermark-only scanned failures)
- [ ] No 500+ char lines (catches multi-column flatten — or flag the ones you find)
- [ ] Spot-check 3 sections against the source PDF: cover/title, a middle page, any table or financial section
- [ ] Run `sort file.md | uniq -c | sort -rn | head -20` to spot repeated headers/footers

---

## Decision tree for diligence PDFs

```
You have a diligence PDF. You want Markdown.
│
├─ Is it scanned (can't select text)?
│  └─ Yes → Skip markitdown. Use:
│           · markitdown-ocr plugin (easy, vision-LLM based)
│           · docling (best for structured scanned forms)
│           · tesseract + pdf2image (free, local, typed forms only)
│           · Azure Document Intelligence (paid, best accuracy)
│
├─ Is the document's value in financial / data tables?
│  ├─ Yes → Skip markitdown. Start with docling.
│  │       (markitdown will shatter columns into unrecoverable streams)
│  └─ No → Continue.
│
├─ Is the document primarily prose (contracts, memos, narrative reports)?
│  └─ Yes → markitdown is fine. Run post-flight checklist, apply cleanup
│           recipes from nuances.md Part 5.
│
└─ Mixed (prose + some tables, like the Audited FS)?
   └─ Use markitdown for prose sections, docling for table sections.
      Manually stitch, or pipe through both and cherry-pick.
```

---

## Extending this experiment

When you hit a new diligence doc type not covered here, follow the pattern:

1. Create a new subfolder: `findings/<asset_or_category>/`
2. Pick 1–3 contrasting documents from that class
3. Convert with `markitdown path.pdf -o output.md`
4. Write a `notes.md` with source profile + stats + verbatim before/after snippets
5. If new failure modes surface, update this README's cross-cutting section, then fold the durable lesson into [../nuances.md](../nuances.md)

Suggested candidates for the Lockport dataset, if you want to extend:

- `3.1 Commercial Agreements` — a signed contract (e.g. 3.1.1.2 Lockport-CCI EMA). Tests: legal-clause extraction, signature page handling, exhibit/schedule appendices.
- `3.5 Real Estate` — a deed or survey. Tests: scanned-legal-doc handling, map/diagram dropping, notary-stamp extraction.
- `3.6.8 Legal` — litigation docs. Tests: complex numbered-section hierarchies, footnote handling.

Each would surface 2–3 new nuances without duplicating what Lockport already taught us.

---

## Status

- **2026-04-22**: Lockport baseline complete (MOR, Audited FS, DMR). Six cross-cutting nuances catalogued.
- **2026-04-22**: Pipeline prototype built and validated end-to-end. Ran on 6 Lockport PDFs (3 original + contract + 2nd MOR + 2nd DMR). Docling resolved balance-sheet column shatter; triage caught 3 scanned-doc silent failures. See [lockport/pipeline-run/findings.md](./lockport/pipeline-run/findings.md).
- **2026-05-26**: Lockport LTSA/O&M OCR quality audit added. It labels orientation, watermark/stamp bleed, barcode/visual-artifact review, table-layout risk, numeric-integrity review, and watermark-only risk before Phase 4 fact extraction. See [lockport/04_ltsa_ocr_quality_audit.md](./lockport/04_ltsa_ocr_quality_audit.md).
- **2026-05-27**: Lockport LTSA contract-stack assessment added. It separates NAES O&M, direct OEM LTSA/OEM CSA, GE/HGP major-maintenance, Delphi/GMCH ESA, CCI/CCES commercial context, and fee-magnitude evidence. See [lockport/05_ltsa_contract_stack_assessment.md](./lockport/05_ltsa_contract_stack_assessment.md).
- **2026-05-27**: Lockport Phase 4B LTSA/O&M clause review added. It turns the contract-stack assessment into a source-review queue for NAES term/fee clauses, OEM LTSA scoped non-findings, HGP history, GMCH ESA terms, CCI/CCES commercial false positives, and fee magnitude sources. See [lockport/06_ltsa_clause_review.md](./lockport/06_ltsa_clause_review.md).
- **2026-05-27**: Lockport Phase 4C LTSA/O&M source validation added. It validates workbook rows and native PDF text references while keeping OCR-heavy NAES O&M and GMCH/Delphi ESA sources page-review gated. See [lockport/07_ltsa_source_validation.md](./lockport/07_ltsa_source_validation.md).
- **2026-05-27**: Lockport Phase 4D LTSA/O&M page citation packet added. It renders exact native-PDF page hits and clearly labeled OCR page-review windows while preserving seller/original/local paths. See [lockport/08_ltsa_page_citation_packet.md](./lockport/08_ltsa_page_citation_packet.md).
- **2026-05-27**: Lockport output map and categorization snapshot added. It summarizes the gitignored `outputs/lockport/` structure, catalog classes, topic tags, and current LTSA/O&M query-run package. See [lockport/09_lockport_output_map_and_categorization.md](./lockport/09_lockport_output_map_and_categorization.md).
- Next: human source-page review for OCR-heavy contract values before model handoff.

## Sub-components

- [`pipeline/`](./pipeline/) — working prototype (triage + route + convert + validate + manifest)
- [`lockport/`](./lockport/) — raw conversions from single-tool tests (original evidence)
- [`lockport/pipeline-run/`](./lockport/pipeline-run/) — pipeline run outputs + findings.md
