# markitdown PDF Conversion: The Nuances

Companion to [architecture.md](./architecture.md). Focuses exclusively on what happens when you feed markitdown a PDF — what breaks, what survives, and what to do about each failure. The architecture's validation layer is designed to catch most of these; the rest are documented so you know when to escalate.

For the original markitdown tool reference (install, CLI, formats), see `markitdown_guide.md` in the user's Learning vault.

> **How this guide was built.** We converted the same book — *Laws of Software Engineering* by Milan Milanovic — twice: once from its EPUB source, once from its PDF. The EPUB conversion gave us a high-fidelity "ground truth." Every difference in the PDF output is provably a PDF-path limitation, not a content issue. This is the cleanest possible way to characterize PDF failures: differential testing against your own baseline. Every nuance below is backed by a real before/after snippet from that experiment.

---

## Part 1: Why PDFs are hard

A PDF is not a document. It's a **visual layout** — a description of glyphs positioned at (x, y) coordinates on a page. There are no "paragraphs," no "headings," no "tables." Those are things a human sees when the glyphs happen to line up. When markitdown (via `pdfminer.six` + `pdfplumber`) extracts text from a PDF, it gets back a linear stream of strings with some positional hints. Reconstructing semantic structure from that is a hard, often impossible, problem.

Contrast this with EPUB, DOCX, or HTML, where headings, paragraphs, lists, and emphasis are explicitly tagged in the source. There's nothing to reconstruct — just a translation.

**Takeaway:** Every problem in this guide is downstream of that one fact. PDF conversion is best-effort text extraction, not structural conversion.

---

## Part 2: The experiment — numbers

Same book, two formats, one command each:

```bash
markitdown "Laws of Software Engineering.epub" -o "Laws of Software Engineering.md"
markitdown "Laws of Software Engineering.pdf"  -o "Laws of Software Engineering-from-pdf.md"
```

| Metric | EPUB path | PDF path | Difference |
|---|---|---|---|
| Source file size | 39 MB | 5.2 MB | — |
| Output `.md` size | 335 KB | 339 KB | ~same (content is there) |
| Output line count | 3,905 | 9,091 | **2.3× larger** (fragmentation) |
| Any heading (`^#`) | 374 | **0** | total loss |
| Chapter headings (`# N.`) | 58 | **0** | total loss |
| Image references (`![...]()`) | ~60 | **0** | total loss |
| Blank lines | ~33% of file | 49% of file | significant whitespace inflation |
| Lines with double-spaces | few | 1,204 | justification artifacts |

**The headline finding: zero headings in the PDF output.** Every chapter, every section, every subsection renders as plain text. The table of contents and the chapter body are indistinguishable by structure — only content differentiates them.

---

## Part 3: Failure modes, with real before/after

### 3.1 Headings collapse to plain text

**This is the #1 PDF conversion problem.** PDFs style headings with font size / weight / family, which carries no semantic meaning after text extraction.

**EPUB output (line 376):**
```markdown
# 1. Gall's Law

A complex system that works is invariably found to have evolved from a simple system that worked.

## Overview

John Gall observed that *successful complex systems start as successful simple systems.*
```

**PDF output (line 516):**
```markdown
1. Gall's Law

A complex system that works is invariably found to have evolved from a simple system that worked.

Overview

John Gall observed that successful complex systems start as successful simple systems. If you attempt
```

The `#` marker is gone. "Gall's Law" and "Overview" are plain paragraphs. In Obsidian this means: no outline panel, no clickable ToC, no folding, no heading search.

**Why it happens:** `pdfminer.six` gives markitdown text with font-size hints, but markitdown's PDF converter doesn't use them to infer heading levels. This is a deliberate design choice (heuristics are error-prone) — but it's the biggest accuracy cost.

### 3.2 Line-break fragmentation

PDFs have hard line-wrap baked into the visual layout. markitdown preserves those line breaks literally, turning every wrapped line in the source into a separate paragraph.

**EPUB output (one paragraph, one line):**
```markdown
Instead, we start with a simple architecture and then learn from real-world usage. Then, you add features or complexity incrementally, ensuring each change still works.
```

**PDF output (same paragraph, fragmented):**
```markdown
Instead,  we  start  with  a  simple  architecture  and  then  learn  from  real-world  usage.  Then,  you  add

features or complexity incrementally, ensuring each change still works.
```

Notice two things: the mid-sentence line break (around "you add" / "features"), and the double-spaces from PDF text justification. This is why the PDF output has 2.3× more lines despite similar content size.

### 3.3 Text justification inserts extra spaces

Justified PDF text (fully aligned left and right margins) pads words with additional spaces to make the line length constant. Those extra spaces survive conversion verbatim.

**PDF:** `Instead,  we  start  with  a  simple  architecture` (double-spaces between most words)
**EPUB:** `Instead, we start with a simple architecture` (single spaces)

1,204 lines in our PDF output had at least one double-space. Readable enough, but ugly — and breaks any downstream tooling that assumes single-space tokenization.

### 3.4 URLs can split mid-link

When a URL in the source PDF wraps across a line break, markitdown preserves the break inside the URL — turning a single clickable link into two broken pieces.

**PDF output (Joel Spolsky URL split):**
```
coined the term

in a 2002 blog post (https://www.joelonsoftware.com/2002/11/11/the-law-of-leaky-

abstractions).
```

The URL is `the-law-of-leaky-\n\nabstractions` — neither half resolves. This is a content-level bug, not just cosmetic.

### 3.5 Emphasis (italics / bold) is lost

PDFs render italics by switching font variant. markitdown's PDF extractor doesn't track font style, so all emphasis becomes plain text.

**EPUB:** `John Gall observed that *successful complex systems start as successful simple systems.*`
**PDF:** `John Gall observed that successful complex systems start as successful simple systems.`

You lose every italicized book title, every bold callout, every deliberate emphasis. Not recoverable without re-inspection.

### 3.6 Images are dropped entirely

EPUB references survived as `![Image](images/image29.png)` — 60+ of them across the book. **The PDF output has zero image references.** `pdfminer.six` by default ignores the image streams in a PDF.

If figures matter, you need:
- The EPUB/DOCX source (prefer), or
- A different PDF tool with image extraction (docling, marker, Azure Document Intelligence), or
- A separate image-extraction pass via `pdfimages` (from `poppler`): `pdfimages -all book.pdf ./images/`

### 3.7 Callout / takeaway boxes lose their container

EPUB callouts render as single-cell tables (imperfect but recognizable). In PDF, they flatten to a heading-less section above bulleted content.

**EPUB output:**
```markdown
|  |
| --- |
| Key Takeaways |
| * *Don't build a complex system from scratch...* * *Successful large systems often grow organically...* |
```

**PDF output:**
```markdown
Key Takeaways

➢  Don't build a complex system from scratch. Instead, make a simple version that works, then

iterate and add complexity...
```

The "Key Takeaways" label becomes indistinguishable from a section heading (same visual treatment as "Overview"), but carries different semantics. You'd need to see the source to know the difference.

### 3.8 Bullet glyphs vary

The EPUB used standard Markdown `*` for bullets. The PDF preserved the original glyphs from the source typography:
- `➢` for Key Takeaways (188 occurrences)
- `•` for Related to / Further Reading lists

These render in Obsidian but they're not Markdown list syntax — they're just Unicode characters. So: no nested-list behavior, no checkbox conversion, no auto-numbering. To turn them into proper Markdown lists you have to post-process (see Part 5).

### 3.9 Unicode oddities sneak in

PDFs sometimes use non-breaking hyphens (`‑`, U+2011) or other visually-identical-but-semantically-different characters. Example from our output:

```
Brooks, F. P., Jr. (1995). The mythical man‑month
```

That's `man‑month` with a non-breaking hyphen, not the usual ASCII `-`. Breaks full-text search, breaks regex like `man-month`, doesn't match against the EPUB version. These are hard to spot by eye.

### 3.10 Page numbers, running headers, and footers leak (usually)

The book test showed zero page-number leaks — that was **atypical**. In the follow-up [diligence PDF experiments](./findings/), both real-world PDFs leaked page artifacts:

- **Audited FS:** bare `3` on its own line where page 3 was printed.
- **MOR:** explicit page labels `Page 1/4`, `Page 2/4`, etc., one per page.

Treat leakage as the default. Strip with `sed '/^[0-9]\+$/d'` for bare numbers, `sed '/^Page [0-9]\+\/[0-9]\+$/d'` for "Page X/Y" labels. Always run `sort file.md | uniq -c | sort -rn | head -20` to spot running headers/footers unique to your PDF.

### 3.11 Watermarks extract as text — and on scanned docs they can be the *only* content

**Important distinction: watermark is a *symptom*, not a *cause*.** Confidentiality stamps, client overlays, and "DRAFT" watermarks are usually real PDF text objects sitting on top of each page, not flattened into the image layer. `pdfminer.six` extracts them exactly like any other text.

**On native-text PDFs:** watermarks appear interleaved with content — one instance per page — typically harmless, easy to `grep -v` out.

**On scanned PDFs:** watermark-only output is the *result* of the failure, not its cause. The actual cause is that the pages are raster images with no text layer, so the only real PDF text object on each page *is* the watermark overlay. `pdfminer.six` finds it and returns it.

**Diagnostic rule:** if two PDFs both have the same watermark and one extracts content while the other extracts only watermarks, the difference is scanning — not the watermark. A non-scanned PDF with the same stamp extracts content normally.

**Real example** ([lockport/03_dmr_2024.md](./findings/lockport/03_markitdown_dmr_2024.md)): an 87-page scanned Discharge Monitoring Report produced exactly 2,000 characters of output — the string `Confidential Infrasure` repeated 87 times (once per page), no other content. The MOR and Audited FS share the same watermark but extract content fine, confirming the diagnostic rule above.

**Detection** — unique-token count is the cleanest signal:

```bash
python3 -c "
import sys
tokens = set(open(sys.argv[1]).read().split())
print(f'Unique tokens: {len(tokens)}')
" converted.md
# A real document has thousands of unique tokens.
# A watermark-only failure has < 10.
```

**Cleanup for the merely-noisy case (native PDFs):**

```bash
grep -v "Confidential Infrasure" file.md > file-clean.md    # strip known watermark text
```

### 3.12 Multi-column sidebar blocks flatten into a single line

Vertical letterheads, partner-name directories running down a page edge, two-column footer blocks, and similar multi-column structures serialize as one very long line. Reading order sweeps each block top-to-bottom, left-to-right, ignoring the column boundaries.

**Real example** ([lockport/02_audited_fs_2021.md](./findings/lockport/02_markitdown_audited_fs_2021.md) line 70, 551 chars): the auditor's firm letterhead — address, phone, fax, website, and 15 partners with CPA credentials — all arrived as a single line. The next-longest line in that document is 148 chars.

**Detection** — outlier line lengths:

```bash
awk '{print length, NR}' file.md | sort -rn | head -5
```

If the top line is > 500 chars while the typical line is under 150, you have at least one layout-flatten artifact. Open the source PDF to that page, verify, then either delete the line or manually re-split it.

### 3.13 Financial table columns shatter into adjacent paragraphs

The most damaging failure for financial documents. When `pdfplumber` can't detect a multi-column table (usually because column gaps are wider than its detection threshold), text extracts in pure reading order — column-by-column, not row-by-row. A balance sheet with three columns becomes three separate paragraphs: all labels stacked, then all column-A values stacked, then all column-B values stacked.

**Real example** ([lockport/02_audited_fs_2021.md](./findings/lockport/02_markitdown_audited_fs_2021.md) lines 180-214):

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

Labels (stanza 1) → 2021 column (stanza 2, after `$`) → 2020 column (stanza 3, after `$`). The row relationship is **unrecoverable without the source PDF**.

**No regex fix is possible.** This is a structural loss. Recovery paths:

1. Open the source PDF side-by-side and manually reconstruct — feasible for a 1-page balance sheet, infeasible for a full 10-K
2. Re-extract with docling — far better table awareness
3. Re-extract with `pdfplumber` directly with explicit column x-coordinates:
   ```python
   import pdfplumber
   with pdfplumber.open("financial.pdf") as pdf:
       page = pdf.pages[2]  # the balance sheet page
       table = page.extract_table(table_settings={
           "vertical_strategy": "explicit",
           "explicit_vertical_lines": [100, 350, 450, 550],  # tune per-PDF
       })
   ```
4. Escalate to Azure Document Intelligence for production-quality table extraction

### 3.14 Table-attempt false positives — plausible-looking tables that are silently wrong

When `pdfplumber` *does* detect a table, markitdown emits proper Markdown `| --- |` syntax. At a glance the output looks clean. On closer inspection, multiple silent data corruptions are typical.

**Real example** ([lockport/01_mor_2025_jan.md](./findings/lockport/01_markitdown_mor_2025_jan.md), Monthly Operating Report):

```markdown
| 1 20  | 0 4037    | -74.55 | 0.00  | 0     | 687 | 34  | 681 |
| 2 30  | 0 0       | -16.82 | 0.00  | 0     | 454 | 13  | 560 |
```

- First cell `1 20` is actually **two columns** (day = 1, ambient temp = 20) collapsed because the column gap was narrower than `pdfplumber`'s threshold.
- Second cell `0 4037` is also two columns (plant meter reading = 0, net output = 4037).
- Elsewhere in the same table, diagonal watermark text bled letter-by-letter into surrounding data cells — real value `2,875` became `2,t8i75` (a watermark "u" and "i" inserted between digits).

These tables look parseable by CSV tools. They are not. Any automation that assumes "markdown table = structured data" will silently ingest wrong numbers.

**Mitigation:**

- For tables you need as data, do not trust markitdown output — use docling or `pdfplumber` with explicit column hints.
- For tables you only need as search context (LLM Q&A over a body of documents), the approximate content is often good enough.
- If you must use markitdown table output, validate sampled cells against the source PDF.

### 3.15 Watermark letters embed *inside* numeric values (silent data corruption)

Worse than 3.14's column fusion: when a diagonal watermark crosses a number, individual watermark characters get inserted **between the digits** of that number. The result looks almost-right but is numerically wrong.

**Real examples** ([lockport/01_mor_2025_jan.md](./findings/lockport/01_markitdown_mor_2025_jan.md)):

| Line | Output | Should be | Inserted | Parser risk |
|---|---|---|---|---|
| 26 | `2,410l` | `2,410` | `l` | dropping non-digits → `2410` (correct) |
| 29 | `2,t8i75` | `2,875` | `t, i` | dropping non-digits → `28175` — **WRONG by 10×** |
| 34 | `63.48e3,063` | `63.48` + `3,063` (two cells) | `e` | parsed as `63.48e3063` = exponent form → `6.348e+64` — **CATASTROPHIC** |
| 38 | `85 .i98 4,s513` | `85.98` + `4,513` | `i, s` | split ambiguous |
| 41 | `r3,074` | `3,074` | `r` | safe strip |
| 46 | `28.6n4` | `28.64` | `n` | stripping → `28.64` (correct) or `28.6` (wrong) |
| 99 | `1i2793` | `12793` | `i` | stripping → `12793` (correct) |
| 163 | `1 4i20177s` | `1420177` | `i, s` | stripping → `1420177` (correct) |

**Why "stripping letters" isn't a safe fix:** the `e` case at line 34 is the smoking gun — a watermark `e` between two numbers parses as scientific notation (`63.48e3063`), producing a number off by 60+ orders of magnitude. No numeric-integrity heuristic catches this without semantic understanding.

**The zone effect:** watermarks run diagonally through the page, so corruption is NOT uniform. Rows in the middle third of each page are wrecked; rows above and below are clean. Any validation that samples random cells may miss the damaged zone entirely. Must sample the diagonal explicitly.

**Mitigation:**

- Pre-strip watermark at the PDF text-layer level (PyMuPDF redaction, pikepdf content-stream edit) BEFORE conversion — safer than post-processing
- Validate post-conversion: regex-detect any numeric cell containing alphabetic characters (`re.search(r'\d[a-zA-Z]|[a-zA-Z]\d', cell)`) and flag for review
- Never trust markitdown-extracted numbers from a watermarked PDF for downstream automation

### 3.16 Table column counts drift row-to-row within the same table

When watermarks or other overlays disrupt cell boundaries mid-table, markitdown's table detection produces **inconsistent column counts across rows of the same logical table**.

**Real example** ([lockport/01_mor_2025_jan.md](./findings/lockport/01_markitdown_mor_2025_jan.md), January 2025 MOR):

| Rows | Line range | Column count | Clean? |
|---|---|---|---|
| 1-12 | 12-25 | 11 | yes |
| 13 | 26 | 11 | `2,410l` corruption |
| 14 | 30 | **10** (one column lost) | missed column |
| 15-17 | 34-46 | 11 | cells fused |
| 18-31 | 48-61 | 11 | clean |

The watermark diagonal cuts through rows 13-17; rows above and below are fine. Downstream CSV parsers expecting a fixed column schema will silently either pad or drop columns.

**Mitigation:** assert a single column count per table; flag rows that deviate. Simple Python:

```python
import re
from collections import Counter
rows = [re.findall(r'\|', line) for line in open(md).readlines() if line.startswith('|') and '---' not in line]
counts = Counter(len(r) for r in rows)
expected = counts.most_common(1)[0][0]
print(f'expected {expected} pipes; deviants:', [i for i, r in enumerate(rows) if len(r) != expected])
```

### 3.17 Multi-line PDF headers fragment into unparseable mixed output

Wide scientific/operational tables often have multi-row column headers in the PDF: column name wraps across 2-4 lines, with a units row on the bottom (e.g. `MWHRS` / `MMBTU` / `KLBS`). markitdown produces a mess of plain-text lines interleaved with partial table rows.

**Real example** (MOR page 1 header):

```
 Date Avg Amb  Net Output  Gross Output Station Load  S  t a  t i o  n    L  oad   N  e  t   S   t a  t io  n   DHTS...
Temp GT  (103/104)    (Meters) (Off-Line) (On-Line) Output  Steam  Cond  Thermal to Mass Flow...
| #2 (pre/    | Plant Meter |     |     | (Calc) | Load | Return | DHTS   | to DHTS  |     |     |
| ----------- | ----------- | --- | --- | ------ | ---- | ------ | ------ | -------- | --- | --- |
| post inlet  |             |     |     |        |      |        | (Calc) |          |     |     |
cooling)
oF MWHRS MWHRS MWHRS MWHRS MWHRS MMBTU MMBTU MMBTU KLBS MWHRS MWHRS
```

You cannot reconstruct "column 3 = Net Output in MWHRS" from this without opening the source PDF. The header's intent is destroyed.

Same table spans multiple pages; each page's header came out with a different column count (11 / 12 / 7 / 12 on pages 1-4). Page-spanning concatenation is therefore also broken.

**Mitigation:** docling or marker — they run a layout model that groups multi-row headers before extraction. Avoid markitdown entirely for wide operational tables.

### 3.18 Kerning / letter-spacing preserved literally

When PDF text is rendered with wide letter-spacing (kerning) — common for column labels that need to span a wide cell — markitdown preserves the literal spacing, making the text unparseable as normal words.

**Real example** (MOR line 5): `S  t a  t i o  n    L  oad` where the source is "Station Load" with kerning applied. A full-text search for "Station" matches, but "Station Load" misses.

**Mitigation:**
- Post-process regex: collapse repeated single-letter + whitespace patterns back to contiguous words. Tricky — easy to over-collapse real abbreviations.
- Use docling, which reconstructs reading order.

### 3.19 Landscape pages with rotated column headers (scanned scientific tables)

Common in lab analysis reports and regulatory filings. The PDF page is landscape (e.g. 792×612), and the table has 20-30 narrow columns with column headers rotated 90° (vertical text reading top-to-bottom). Markitdown cannot handle this: it has no OCR, no layout model, and no text-rotation awareness. Docling handles it better but still struggles.

**Real example** (DMR 2024 page 23, EPA 625.1 semivolatile analysis): page dimensions 792×612 (landscape), column headers like `Benzo(a)anthracene`, `Fluorene`, `Phenanthrene`, `Pyrene` rendered vertically to fit ~30 analyte columns on one page. Each analyte has its own `Result / Qualifier / Units / RL / MDL` columns.

Even perfect OCR on this page produces strings that need **spatial** reconstruction — mapping "the vertical text at x=450 is the column header for the data at x=450". Tesseract with `-l osd` detects rotation but doesn't bind rotated headers to columns. Vision-LLM OCR (Claude, Gemini, Mistral OCR) handles this natively because they reason about layout.

**Mitigation:** route scanned-landscape docs to a vision-LLM OCR path. Expect even good OCR to mis-align some columns on very wide tables.

---

## Part 4: What survives the PDF path (the good news)

It's not all bad. If you drop your expectation of structure, the PDF path still delivers:

- **All the text is there.** Word-for-word, verbatim, in reading order.
- **Curly quotes, em-dashes, special characters** — preserved.
- **Acknowledgments, prefaces, tables of contents as text** — all present.
- **Reading order is correct** — multi-column layouts may break this, but single-column PDFs read in order.
- **Numbered references** ( `1.`, `25.`) are preserved even though they're not `# headings`.
- **Quotes and attributions** preserved with em-dash attribution format (`—Author Name`).

For "throw this book at an LLM so it can answer questions" — the PDF output is fine. For "I want to read this in Obsidian with a proper outline" — the EPUB path is hugely better.

---

## Part 5: Recovery recipes — post-processing after markitdown PDF

None of these are magic. They're pragmatic fixes for the common failure modes. Apply the ones you need; skip the ones that don't match your PDF.

### 5.1 Collapse line-wrap fragmentation (the biggest win)

Merge adjacent non-empty lines that are actually a wrapped paragraph. Treat a blank line as a real paragraph break; treat a single line break between two non-empty lines as a soft wrap to unify.

Python one-liner (safest, handles edge cases better than sed):

```bash
python3 -c "
import re, sys
text = open(sys.argv[1]).read()
# Collapse runs of 3+ blank lines to 2
text = re.sub(r'\n{3,}', '\n\n', text)
# Merge soft-wrap: single newline between non-empty lines → space (keep paragraph breaks)
text = re.sub(r'(?<=\S)\n(?=\S)', ' ', text)
# Collapse double-spaces from PDF justification
text = re.sub(r'  +', ' ', text)
open(sys.argv[1].replace('.md', '-clean.md'), 'w').write(text)
" "Laws of Software Engineering-from-pdf.md"
```

This is the single most valuable post-process — it turns a 9,091-line PDF extraction into something much closer to the 3,905-line EPUB output in shape.

### 5.2 Restore chapter headings

If the book has a predictable chapter naming pattern (`1. Name`, `2. Name`, ...), promote matching lines to `#` headings:

```python
import re, sys
text = open(sys.argv[1]).read()
# Promote "N. Title" at start of paragraph to H1 (tune the regex per book)
text = re.sub(r'(?m)^(\d{1,2})\. ([A-Z][^\n]{2,80})$', r'# \1. \2', text)
# Promote known section names to H2
for section in ['Overview', 'Origins', 'Examples', 'Related to', 'Further Reading', 'Key Takeaways']:
    text = re.sub(rf'(?m)^{section}$', f'## {section}', text)
open(sys.argv[1].replace('.md', '-headings.md'), 'w').write(text)
```

Always sanity-check the diff — `N. Title` patterns can collide with reference entries ("Brooks, F. P., Jr. (1995). *The mythical man-month*..." — the `1.` isn't a chapter). Regex knows nothing about context.

### 5.3 Convert glyph-bullets to Markdown bullets

```bash
sed -i '' 's/^➢  /- /g; s/^•  /- /g' file.md    # macOS
sed -i    's/^➢  /- /g; s/^•  /- /g' file.md    # Linux
```

Two spaces after the glyph is the PDF's indentation — adjust if yours differs.

### 5.4 Normalize Unicode oddities

```bash
python3 -c "
import unicodedata, sys
text = open(sys.argv[1]).read()
# NFKC normalizes compatibility characters (non-breaking hyphens → regular hyphens, etc.)
text = unicodedata.normalize('NFKC', text)
open(sys.argv[1], 'w').write(text)
" file.md
```

Use this cautiously — NFKC is aggressive. Check the diff.

### 5.5 Strip repeated headers / footers (if present)

```bash
# See the top-20 most repeated lines
sort file.md | uniq -c | sort -rn | head -20
# If you spot a running header that appears on every page, remove it
grep -v "^LAWS OF SOFTWARE ENGINEERING$" file.md > file-clean.md
```

### 5.6 Fix broken URLs

Find URLs split across line breaks:

```bash
grep -nE 'https?://[^ ]*-$' file.md     # URLs ending with a hyphen are suspects
```

Must be fixed by hand — there's no reliable regex to rejoin a URL without a domain-suffix dictionary.

---

## Part 6: Decision tree — when to use what for a PDF

```
You have a PDF. You want Markdown.
│
├─ Is there an EPUB, DOCX, or HTML source available?
│  │
│  └─ Yes → Use that source with markitdown. Stop reading.
│
├─ Is the PDF native text (selectable in Preview)?
│  │
│  ├─ No (scanned image-only) → markitdown will return ~empty output.
│  │                            Use [markitdown-ocr] plugin, tesseract, or docling.
│  │
│  └─ Yes → Try markitdown. Run Part 10 checklist from main guide.
│           │
│           ├─ Good enough for your use (LLM ingestion, quick reference)?
│           │  └─ Yes → post-process with Part 5 recipes and ship.
│           │
│           └─ Not good enough (need tables, images, heading structure)?
│              └─ Escalate: docling > marker > Azure Document Intelligence.
│
└─ Tables or figures are load-bearing?
   └─ Skip markitdown entirely. Start with docling.
```

---

## Part 7: Pre-flight checklist for every new PDF

Before you even run markitdown, spend 30 seconds on these:

- [ ] Can you select text in Preview? (If no → OCR needed)
- [ ] Does it have multi-column layout? (Can break reading order)
- [ ] Are there critical tables or figures? (markitdown will drop them)
- [ ] Does it have running page headers/footers? (Will leak as repeated lines)
- [ ] Is it encrypted / password-protected? (Decrypt first: `qpdf --decrypt`)
- [ ] How many pages? (Huge PDFs are slow; split first with `pdftk` or `qpdf`)

After the conversion:

- [ ] Output file size > 10 KB? (If not, silent failure)
- [ ] **Unique-token count > 100?** (If not, you have a watermark-only scanned-failure. See Part 3.11.) Run: `python3 -c "import sys; print(len(set(open(sys.argv[1]).read().split())))" file.md`
- [ ] Any headings at all? (`grep -c '^#' file.md` — typically 0 for PDFs, that's expected)
- [ ] Any 500+ char lines? (Multi-column flatten artifact — see Part 3.12.) Run: `awk '{print length, NR}' file.md | sort -rn | head -5`
- [ ] Sort/uniq top-20 — any suspicious repeated lines (running headers, watermarks)?
- [ ] Spot-check 3 passages — does the text match the PDF verbatim?
- [ ] For any `| --- |` tables in the output: sample 2-3 cells against the source PDF. (Part 3.14 — table false positives.)
- [ ] Sample the blank-line ratio: `awk 'NF==0{b++}END{print b/NR}' file.md` — 0.5+ means heavy fragmentation, run the Part 5.1 cleanup.

---

## Part 8: Worked example — numbers for this experiment

| Check | Result | Interpretation |
|---|---|---|
| File size | 339 KB | Healthy. Similar to EPUB output (335 KB), so content volume is intact |
| Lines | 9,091 | 2.3× EPUB's 3,905. Heavy line-break fragmentation |
| `^#` headings | 0 | Total heading loss. Expected for PDFs |
| `^[0-9]+$` lines | 0 | No page-number leaks. PDF is well-typeset |
| Repeated top lines | None surprising | No header/footer leaks |
| `![...]()` images | 0 | 60+ image references lost vs EPUB |
| Double-space lines | 1,204 | Text-justification artifacts |
| Blank-line ratio | 49% | Very high; Part 5.1 cleanup recommended |

Run time: a few seconds. No errors, no warnings.

**Overall verdict for this PDF:** content is all there, structure is gone. For an LLM-ingestion pipeline, the raw PDF output is acceptable. For human reading in Obsidian, apply the Part 5.1 line-merge cleanup at minimum — probably also the 5.2 heading promotion if you want an outline.

---

## Part 9: What this guide covers, and what it doesn't yet

The nuances documented here are drawn from two calibrations:

1. **The book** (*Laws of Software Engineering*, PDF vs EPUB differential) — covered the baseline PDF failure modes: heading loss, line fragmentation, text justification, URL splits, emphasis loss, image drops, bullet-glyph handling, Unicode oddities.
2. **Real diligence PDFs** (Lockport dataset — MOR, Audited FS, DMR) — added: watermark extraction, multi-column flatten, financial column shatter, table-attempt false positives, scanned-doc silent failure, routine page-number leakage. Evidence log at [findings/README.md](./findings/README.md) and the per-doc [findings/lockport/notes.md](./findings/lockport/notes.md).

**Not yet characterized** (will surface when encountered):

- **Complex tables** beyond financial column-shatter — rate schedules, multi-header tables, merged cells
- **Math / equations** — PDFs usually embed LaTeX-rendered equations as vector shapes; completely lost
- **Code blocks** — often lose monospace formatting and indentation
- **Footnotes at page bottom** — interleave into the main text flow unpredictably
- **Right-to-left scripts** — can reverse within lines
- **Signed contracts with exhibit schedules** — how does markitdown handle signature pages, exhibits, appendix numbering?
- **Scanned legal documents with stamps/seals** — likely similar to DMR but worth confirming

When you hit any of these in real work, extend the [experiment folder](./findings/) with a new sub-asset, run the three-doc methodology on representative samples, and fold the durable findings back here. Methodology stays the same: convert, diff against a known-good source (or against the source PDF by eye), characterize, document.

---

## Part 10: The meta-lesson

The cheapest way to get good at any file-conversion tool is to **find or create a ground-truth output**, then systematically diff against it. You learn:

1. What the tool does well (skip that — don't invent unnecessary post-processing)
2. What it does badly (build recipes for exactly those cases)
3. When it does so badly that you should reach for something else (calibrate the escalation threshold)

You now have this for PDF + markitdown. For every new PDF, run the Part 7 checklist, apply the Part 5 recipes selectively, and escalate when needed. When you hit a new failure mode not in this guide, add it.
