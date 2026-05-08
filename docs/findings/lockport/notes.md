# Lockport Diligence PDF Conversion — Per-Doc Notes

Evidence log for three real conversions. Each section: source profile → conversion stats → verbatim before/after snippets → verdict. Don't edit the three `.md` outputs alongside — they stay as raw evidence.

**Source PDFs (kept in Allen-Diligence folder, not copied):**

- `Allen-Diligence/3.0 Lockport/3.4 O&M Reports/3.4.20 Monthly Operating Reports/3.4.20.5 2025/3.4.20.5.1 1.2025 4 page data.pdf`
- `Allen-Diligence/3.0 Lockport/3.2 Financial Statements/3.2.1 Audited FS/3.2.1.4 ISSUED Financial Statements - Lockport Energy Associates, LP (Audit) 12-31-2021 v.pdf`
- `Allen-Diligence/3.0 Lockport/3.3 Environmental/3.3.10 DMRs/3.3.10.1 Lockport_2024 DMR.pdf`

---

## Doc 1 — Monthly Operating Report, January 2025

**Source:** 4 pages · 138 KB · native text (2,281 chars on page 1). Operational summary: daily generation, fuel use, steam output, CTG performance.

**Output:** [01_markitdown_mor_2025_jan.md](./01_markitdown_mor_2025_jan.md) · 16 KB · 258 lines.

### Finding 1.1: Tables *were* attempted — and some look OK at first glance

markitdown's PDF path uses `pdfplumber`, which tries table detection. On the MOR it produced genuine Markdown table syntax:

```markdown
| 1 20  | 0 4037    | -74.55 | 0.00  | 0     | 687 | 34  | 681 | 592 | 848   | 1,007 |
| ----- | --------- | ------ | ----- | ----- | --- | --- | --- | --- | ----- | ----- |
| 2 30  | 0 0       | -16.82 | 0.00  | 0     | 454 | 13  | 560 | 467 | 0     | 0     |
| 3 27  | 0 0       | -17.02 | 0.00  | 0     | 483 | 15  | 596 | 511 | 0     | 0     |
```

But: the first cell of each row fuses **two distinct columns** (`1 20` = day 1, ambient temp 20; `2 30` = day 2, ambient temp 30). Cell 2 fuses two more (`0 4037` = plant meter, net output). A reader parsing this table as a CSV would get one column with mixed semantics.

**Why this happens:** `pdfplumber` decides where column boundaries are based on whitespace thresholds. When two adjacent columns have narrow gaps (as they do here), it merges them.

### Finding 1.2: Vertical / diagonal watermarks become per-letter table rows

The source PDF has "Confidential Infrasure" stamped diagonally across each page. markitdown's table detector sees each letter as a separate row and inserts them into the nearest table:

```markdown
| 13 30 | 2410 2445 | 0.00 | 65.12 | 2,410l | 575 | 10  | 617 | 514 | 818 | 809 |
| ----- | --------- | ---- | ----- | ------ | --- | --- | --- | --- | --- | --- |
a
2,t8i75
| 14 20 | 2875 2919 | 0.00 | 56.68 |     | 576 | 15  | 671 | 573 | 1,028 | 1,031 |
| ----- | --------- | ---- | ----- | --- | --- | --- | --- | --- | ----- | ----- |
n
e
| 15 22 | 3063 3096 | 0.00 | 63.48e3,063 |     | 552 | 13  | 682 | 576 | 1,039 | 1,024 |
```

The bare lines `a`, `n`, `e`, `u`, `d`, `r` etc. are letters from the watermark bleeding into cells (see `2,410l`, `63.48e3,063`, `28.6n4`). A real number `2,875` became `2,t8i75`. This is **silent data corruption**, not structural noise.

### Finding 1.3: Page labels leak

```markdown
Page 1/4
Page 2/4
Page 3/4
Page 4/4
```

Each page's rendered label ("Page 1/4") came through as a plain line. Easy to regex out (`^Page \d+/\d+$`), but must be removed — they break any downstream pagination.

### Verdict — MOR

Usable for **LLM-ingested summarization** ("what was January 2025 generation?") — the numbers are mostly present and readable to a language model despite the fusion.

Unusable for **anything numerical**: the tables cannot be trusted as a CSV source without manual verification against the original PDF, cell by cell. Any downstream pipeline that reads these tables would silently ingest wrong values.

**Recommendation:** for MORs and similar operational reports, treat markitdown output as a search index, not a data source. For extracting actual numbers, use `pdfplumber` directly with column hints, or escalate to docling.

---

## Doc 2 — Audited Financial Statements, 2021

**Source:** 14 pages · 458 KB · native text but only 122 chars on page 1 (cover page). Body has balance sheets, statements of loss, partners' capital, cash flows, and footnotes.

**Output:** [02_markitdown_audited_fs_2021.md](./02_markitdown_audited_fs_2021.md) · 26 KB · 1,030 lines. Heavily over-fragmented (~74 lines per page vs ~40 for a healthy PDF extraction).

### Finding 2.1: Cover page and auditor's prose — clean

The first pages (cover, table of contents, auditor's report text) extracted well. Narrative prose survives PDF extraction reliably. Here's the index:

```markdown
Independent Auditor's Report……...……………………………………………………...….….1-2

Financial Statements

Balance Sheets ………………………………………………………………………………….…….3

Statements of Loss ……………………………………………………………………………..……..4
```

Dotted tab leaders survive but they're harmless. Text wraps at the PDF's visual margin; soft wraps become blank lines.

### Finding 2.2: Multi-column sidebar flattens into one 551-character line

On page 1 of the source PDF, the auditor's firm (Brock, Schechter & Polakoff) has a letterhead running vertically down the side of the page — firm address, phone/fax, and a list of ~15 partners with CPA credentials. In the extraction, this entire multi-column block became a **single 551-character line**:

```
 Brock, Schechter & Polakoff, LLP 726 Exchange St. | Suite 822 | Buffalo, NY 14210 Phone: 716-854-5034 | Fax: 716-854-7195 www.BSPcpa.com  Robert J. Sommer, CPA David R. Di Matteo, CPA Raymond P. Crane, CPA Kevin M. Majchrowicz, CPA  Melissa A. Stevener, CPA  Jennifer N. Insalaco, CPA Peter J. Ruocco, CPA John Pawlak, CPA Michael J. Prinzbach, CPA Jeffery R. Kruszka, CPA   John Walczak, CPA Frank A. Kaczmarczyk, CPA Alison M. Clohessy, CPA Karen Dotterweich, CPA   Member of Confidential Infrasure
```

(That's line 70 of the output file. The next-longest line in the whole document is 148 chars. Line 70 is an extreme outlier — a reliable signature of multi-column flatten.)

**Detection heuristic:** `awk '{print length, NR}' file.md | sort -rn | head -5` — any line > 500 chars in a document where typical lines are under 150 is a layout-flatten artifact.

### Finding 2.3: Balance sheet columns shatter

This is the most damaging failure. In the source PDF, the balance sheet has labels in column 1, 2021 values in column 2, 2020 values in column 3. Three columns, cleanly aligned.

In the extraction, **each column's content is on its own line**, totally divorced from the row it belongs to:

```markdown
Accounts payable
Accrued expenses
Derivative financial instrument (Note 6)

Total current liabilities

$

565,672
490,664
235,686
1,292,022

$

112,656
425,013
-
537,669
```

Reading this: the labels stack (Accounts payable, Accrued expenses, Derivative…) — then a `$` — then the 2021 column of numbers (565,672 / 490,664 / 235,686 / 1,292,022) — then another `$` — then the 2020 column (112,656 / 425,013 / - / 537,669). The row structure is **unrecoverable without the source PDF**.

This is not line-wrap fragmentation. This is **column-to-row transposition** — a table's columns get serialized as adjacent paragraphs.

**Why:** `pdfplumber` didn't detect this as a table (probably because the column gaps are wider than its threshold). Without a table, text extracts in document order: label column top-to-bottom, then value column 1 top-to-bottom, then value column 2 top-to-bottom.

**No regex fix is possible.** The only recoveries are: read it side-by-side with the PDF, or re-extract with a table-aware tool (docling).

### Finding 2.4: Page numbers leak

The `3` on line 218 of the output is literally the page number "3" printed at the bottom of page 3 of the source. (The book test showed zero such leaks; this one has many. The book was atypical.)

### Finding 2.5: Watermark on every page

"Confidential Infrasure" appears ~14 times in the output — once per page. Here it's not disruptive (each instance is its own line between page breaks, easy to strip) — but see Doc 3 for the pathological version.

### Verdict — Audited FS

**Text prose:** usable. The auditor's report narrative survives intact and is searchable/quotable.

**Tables:** **unusable.** Numbers exist but have no structural relationship to their row labels or column headers. Opening the PDF directly is faster than trying to reconstruct the balance sheet from the Markdown.

**Recommendation:** for Audited FS and any document where the value is in the tables, skip markitdown entirely. Use docling, Azure Document Intelligence, or direct `pdfplumber` with manual column specifications. The conversion here serves only as a **search index for the prose sections** — not as a data extraction.

---

## Doc 3 — Discharge Monitoring Report, 2024

**Source:** 87 pages · 4.8 MB · **scanned** (41 chars on page 1 = essentially no text layer). Regulatory forms submitted to state environmental agency. Each page is an image of a filled-out form with signatures.

**Output:** [03_markitdown_dmr_2024.md](./03_markitdown_dmr_2024.md) · 2 KB · **one single line**.

### Finding 3.1: The entire 87-page regulatory document extracts as 87 repetitions of a watermark

The full output is literally:

```
Confidential InfrasureConfidential InfrasureConfidential Infrasure…
```

…repeated exactly **87 times** (one per page, verified by `grep -o "Confidential Infrasure" 03_dmr_2024.md | wc -l = 87`). Two thousand characters of zero signal.

**Why this is the most dangerous failure mode:**

- **Exit code 0.** The conversion "succeeded."
- **Non-empty output file** (2 KB). Size-based validity checks pass.
- **Legitimate-looking content.** A naive reviewer (or an automated pipeline) sees "Confidential Infrasure" — looks like a header — assumes the doc got extracted.
- Only a content inspection reveals the failure.

### Finding 3.2: Why only the watermark?

The source PDF is scanned (pages are raster images). Normally a scanned PDF with no text layer returns empty text. But this PDF had a **text watermark overlay** applied after scanning — the "Confidential Infrasure" stamp is a real PDF text object sitting on top of each page image. markitdown (via `pdfminer.six`) extracts the text layer, sees only the watermark, and returns it. The 87 pages of scanned forms underneath are invisible to any non-OCR tool.

### Finding 3.3: Detection signature for this failure mode

```bash
# If unique content (sans watermark) is < 1% of file size, it's a watermark-only extraction
python3 -c "
import re, sys
text = open(sys.argv[1]).read()
stripped = re.sub(r'Confidential Infrasure', '', text).strip()
print(f'Total chars: {len(text)}, non-watermark chars: {len(stripped)}')
" 03_dmr_2024.md
# → Total chars: 2000, non-watermark chars: 0
```

Or more generically, detect highly repetitive output:

```bash
# Count unique tokens
python3 -c "
import sys
tokens = set(open(sys.argv[1]).read().split())
print(f'Unique tokens: {len(tokens)}')
" 03_dmr_2024.md
# → Unique tokens: 2  (just 'Confidential' and 'Infrasure')
```

A real 87-page extraction would have thousands of unique tokens. Any document with fewer than ~100 unique tokens is probably a scan-only failure.

### Verdict — DMR

**Conversion completely failed.** Output has negative information value (actively misleading).

**Recommendation:** before converting any diligence PDF, check if it's scanned. From the pre-flight survey we ran earlier:

```python
import pdfplumber
with pdfplumber.open(path) as pdf:
    page1_text = (pdf.pages[0].extract_text() or '').strip()
    if len(page1_text) < 50:
        print("SCANNED — markitdown will produce garbage. Use OCR pipeline.")
```

For scanned PDFs, route to:

1. **markitdown with `markitdown-ocr` plugin** (simplest; uses vision LLM)
2. **tesseract via `pypdf` + `pdf2image`** (free, local, decent for typed forms)
3. **docling** (best structural output for scanned docs with forms)
4. **Azure Document Intelligence** (best accuracy, costs money)

---

## Summary across the three docs

| Doc | Conversion quality | Primary failure mode | Action |
|---|---|---|---|
| MOR | Moderate (tables plausible, not trustworthy) | Column fusion, watermark-as-letter-rows | Use as search index, not data source |
| Audited FS | Mixed (prose good, tables destroyed) | Column-to-row transposition | Escalate tables to docling |
| DMR | Total failure (watermark-only output) | Scanned PDF without OCR | Route to OCR pipeline |

What's common across all three: **watermarks present**, **tables struggle**, **silent failures are possible** (exit 0 + non-empty file ≠ success). Any diligence PDF workflow needs content-level validation, not just size checks.

For the durable cross-cutting lessons distilled from these three, see [../README.md](../README.md) and the [nuances catalog](../../nuances.md).
