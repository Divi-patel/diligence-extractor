from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from pathlib import Path

import pdfplumber

SCANNED_TEXT_THRESHOLD = 50

DOC_CLASS_PATTERNS: list[tuple[str, re.Pattern[str], re.Pattern[str] | None]] = [
    ("financial_statement",
     re.compile(r"(financial\s+statement|audit|balance\s+sheet|trial\s+balance)", re.I),
     re.compile(r"(balance\s+sheet|statements?\s+of\s+loss|auditor'?s?\s+report)", re.I)),
    ("operational_report",
     re.compile(r"(monthly\s+operating|\bMOR\b|outage\s+report|operating\s+data)", re.I),
     re.compile(r"MONTHLY\s+OPERATING\s+DATA", re.I)),
    ("contract",
     re.compile(r"(amendment|agreement|ISDA|\bEMA\b|contract|addendum|schedule)", re.I),
     re.compile(r"(this\s+(agreement|amendment)|whereas|in\s+witness\s+whereof)", re.I)),
    ("regulatory_form",
     re.compile(r"(\bDMR\b|\bNOV\b|discharge\s+monitoring|air\s+compliance|greenhouse\s+gas)", re.I),
     None),
]


@dataclass
class TriageResult:
    source_pdf: str
    page_count: int
    scanned: bool
    doc_class: str
    encrypted: bool
    has_watermark: bool
    page1_text_length: int

    def to_dict(self) -> dict:
        return asdict(self)


def _classify_doc_class(filename: str, page1_text: str) -> str:
    for name, fn_pattern, txt_pattern in DOC_CLASS_PATTERNS:
        if fn_pattern.search(filename):
            return name
        if txt_pattern is not None and txt_pattern.search(page1_text):
            return name
    return "unknown"


def _detect_watermark(samples: list[str]) -> bool:
    if len(samples) < 3:
        return False
    lines_per_sample = [set(s.splitlines()) for s in samples]
    common = set.intersection(*lines_per_sample) if lines_per_sample else set()
    common = {line.strip() for line in common if line.strip()}
    return any(len(line) < 60 for line in common)


def classify(pdf_path: Path) -> TriageResult:
    pdf_path = Path(pdf_path)
    try:
        with pdfplumber.open(pdf_path) as pdf:
            pages = pdf.pages
            page_count = len(pages)
            page1_text = (pages[0].extract_text() or "").strip()
            sample_idx = [i for i in (0, page_count // 2, page_count - 1) if 0 <= i < page_count]
            samples = [(pages[i].extract_text() or "") for i in sample_idx]
            encrypted = False
    except Exception:
        return TriageResult(
            source_pdf=pdf_path.name, page_count=0, scanned=False,
            doc_class="unknown", encrypted=True, has_watermark=False,
            page1_text_length=0,
        )

    scanned = len(page1_text) < SCANNED_TEXT_THRESHOLD
    doc_class = _classify_doc_class(pdf_path.name, page1_text)
    has_watermark = _detect_watermark(samples)

    return TriageResult(
        source_pdf=pdf_path.name,
        page_count=page_count,
        scanned=scanned,
        doc_class=doc_class,
        encrypted=encrypted,
        has_watermark=has_watermark,
        page1_text_length=len(page1_text),
    )


if __name__ == "__main__":
    import json
    import sys

    for arg in sys.argv[1:]:
        result = classify(Path(arg))
        print(json.dumps(result.to_dict(), indent=2))
