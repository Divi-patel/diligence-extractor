from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable

import pdfplumber

import search_surface
from output_layout import (
    NavigatorOutputLayout,
    first_existing,
    legacy_pdf_ocr_manifest,
)


WATERMARK_TERMS = [
    "Confidential Infrasure",
    "Confidential",
    "Infrasure",
    "DRAFT",
    "Draft",
]

SPACED_CONFIDENTIAL_RE = re.compile(
    r"C\s+o\s+n\s+f\s+i\s+d\s+e\s+n\s+t\s+i\s+a\s+l(?:\s+I\s+n\s+f\s+r\s+a\s+s\s+u\s+r\s+e)?",
    re.I,
)
NUMERIC_ALPHA_RE = re.compile(r"\d[\d,.$() -]*[A-Za-z][\d,.$() -]*\d")
SCI_NOTATION_TRAP_RE = re.compile(r"\d+(?:\.\d+)?e\d[\d,]{2,}", re.I)
IMAGE_PLACEHOLDER_RE = re.compile(r"<!--\s*image\s*-->", re.I)
STAMP_TERMS_RE = re.compile(r"\b(confidential|draft|seal|stamp|notary|barcode|redacted)\b", re.I)


@dataclass
class PdfProfile:
    exists: bool
    error: str | None
    page_count: int
    orientation_counts: dict[str, int]
    rotation_counts: dict[str, int]
    mixed_orientation: bool
    rotated_page_count: int
    landscape_page_count: int
    sample_page_numbers: list[int]
    sample_text_lengths: list[int]
    sample_non_watermark_text_lengths: list[int]
    sample_image_coverage_ratios: list[float]
    image_heavy_sample_pages: int
    detected_text_terms: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class TextQualityProfile:
    exists: bool
    error: str | None
    char_count: int
    line_count: int
    unique_tokens: int
    unique_tokens_without_watermark: int
    non_watermark_char_count: int
    max_line_length: int
    table_line_count: int
    wide_table_line_count: int
    table_column_counts: dict[str, int]
    table_column_drift: bool
    watermark_term_count: int
    spaced_watermark_count: int
    fragmented_watermark_table_lines: int
    image_placeholder_count: int
    numeric_alpha_count: int
    scientific_notation_trap_count: int
    stamp_or_barcode_term_count: int
    sample_numeric_alpha_hits: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def now_utc() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    search_surface.write_jsonl(path, rows)


def strip_known_watermarks(text: str) -> str:
    stripped = text
    stripped = SPACED_CONFIDENTIAL_RE.sub(" ", stripped)
    for term in sorted(WATERMARK_TERMS, key=len, reverse=True):
        stripped = re.sub(re.escape(term), " ", stripped, flags=re.I)
    return re.sub(r"\s+", " ", stripped).strip()


def sample_indices(page_count: int, max_samples: int = 5) -> list[int]:
    if page_count <= 0:
        return []
    candidates = [0, page_count // 4, page_count // 2, (3 * page_count) // 4, page_count - 1]
    if max_samples <= 3:
        candidates = [0, page_count // 2, page_count - 1]
    seen: set[int] = set()
    ordered: list[int] = []
    for idx in candidates:
        idx = max(0, min(page_count - 1, idx))
        if idx not in seen:
            ordered.append(idx)
            seen.add(idx)
    return ordered[:max_samples]


def orientation_for(width: float, height: float) -> str:
    if width > height:
        return "landscape"
    if height > width:
        return "portrait"
    return "square"


def image_coverage_ratio(page: Any) -> float:
    page_area = float(page.width or 0) * float(page.height or 0)
    if page_area <= 0:
        return 0.0
    image_area = 0.0
    for image in getattr(page, "images", []) or []:
        try:
            width = max(0.0, float(image.get("x1", 0)) - float(image.get("x0", 0)))
            height = max(0.0, float(image.get("bottom", 0)) - float(image.get("top", 0)))
        except (TypeError, ValueError):
            continue
        image_area += width * height
    return round(min(image_area / page_area, 1.0), 3)


def profile_pdf(pdf_path: Path | None, *, max_samples: int = 5) -> PdfProfile:
    if pdf_path is None or not pdf_path.exists():
        return PdfProfile(
            exists=False,
            error="source PDF missing",
            page_count=0,
            orientation_counts={},
            rotation_counts={},
            mixed_orientation=False,
            rotated_page_count=0,
            landscape_page_count=0,
            sample_page_numbers=[],
            sample_text_lengths=[],
            sample_non_watermark_text_lengths=[],
            sample_image_coverage_ratios=[],
            image_heavy_sample_pages=0,
            detected_text_terms=[],
        )

    try:
        with pdfplumber.open(pdf_path) as pdf:
            pages = pdf.pages
            orientations = Counter(orientation_for(float(page.width), float(page.height)) for page in pages)
            rotations = Counter(str(getattr(page, "rotation", 0) or 0) for page in pages)
            indices = sample_indices(len(pages), max_samples=max_samples)
            sample_texts: list[str] = []
            image_ratios: list[float] = []
            for idx in indices:
                page = pages[idx]
                sample_texts.append(page.extract_text() or "")
                image_ratios.append(image_coverage_ratio(page))
    except Exception as exc:
        return PdfProfile(
            exists=True,
            error=f"{type(exc).__name__}: {exc}",
            page_count=0,
            orientation_counts={},
            rotation_counts={},
            mixed_orientation=False,
            rotated_page_count=0,
            landscape_page_count=0,
            sample_page_numbers=[],
            sample_text_lengths=[],
            sample_non_watermark_text_lengths=[],
            sample_image_coverage_ratios=[],
            image_heavy_sample_pages=0,
            detected_text_terms=[],
        )

    combined_samples = "\n".join(sample_texts)
    detected_terms = sorted({term for term in WATERMARK_TERMS if re.search(re.escape(term), combined_samples, re.I)})
    non_watermark_lengths = [len(strip_known_watermarks(text)) for text in sample_texts]
    rotated_page_count = sum(count for rotation, count in rotations.items() if rotation not in {"0", "0.0", ""})
    return PdfProfile(
        exists=True,
        error=None,
        page_count=len(pages),
        orientation_counts=dict(orientations),
        rotation_counts=dict(rotations),
        mixed_orientation=len([name for name, count in orientations.items() if count]) > 1,
        rotated_page_count=rotated_page_count,
        landscape_page_count=orientations.get("landscape", 0),
        sample_page_numbers=[idx + 1 for idx in indices],
        sample_text_lengths=[len(text) for text in sample_texts],
        sample_non_watermark_text_lengths=non_watermark_lengths,
        sample_image_coverage_ratios=image_ratios,
        image_heavy_sample_pages=sum(1 for ratio in image_ratios if ratio >= 0.60),
        detected_text_terms=detected_terms,
    )


def table_column_counts(lines: list[str]) -> Counter[int]:
    counts: Counter[int] = Counter()
    for line in lines:
        if "|" not in line:
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) <= 1:
            continue
        if set("".join(cells).strip()) <= {"-", ":", " "}:
            continue
        counts[len(cells)] += 1
    return counts


def looks_like_fragmented_watermark_table(line: str) -> bool:
    if "|" not in line:
        return False
    cells = [cell.strip().lower().replace(" ", "") for cell in line.strip().strip("|").split("|")]
    cells = [cell for cell in cells if cell]
    if not cells:
        return False
    alphabet = set("confidentialinfrasure")
    watermarkish = [cell for cell in cells if set(cell) <= alphabet and len(cell) <= 14]
    return len(watermarkish) >= max(1, int(0.75 * len(cells)))


def numeric_alpha_hits(lines: list[str], *, max_hits: int = 8) -> tuple[int, int, list[str]]:
    count = 0
    sci_count = 0
    samples: list[str] = []
    for line in lines:
        if "|" not in line:
            continue
        for cell in [part.strip() for part in line.strip().strip("|").split("|")]:
            if not cell:
                continue
            matches = NUMERIC_ALPHA_RE.findall(cell)
            sci_matches = SCI_NOTATION_TRAP_RE.findall(cell)
            count += len(matches)
            sci_count += len(sci_matches)
            if (matches or sci_matches) and len(samples) < max_hits:
                samples.append(cell[:180])
    return count, sci_count, samples


def profile_text(md_path: Path | None) -> TextQualityProfile:
    if md_path is None or not md_path.exists():
        return TextQualityProfile(
            exists=False,
            error="converted markdown missing",
            char_count=0,
            line_count=0,
            unique_tokens=0,
            unique_tokens_without_watermark=0,
            non_watermark_char_count=0,
            max_line_length=0,
            table_line_count=0,
            wide_table_line_count=0,
            table_column_counts={},
            table_column_drift=False,
            watermark_term_count=0,
            spaced_watermark_count=0,
            fragmented_watermark_table_lines=0,
            image_placeholder_count=0,
            numeric_alpha_count=0,
            scientific_notation_trap_count=0,
            stamp_or_barcode_term_count=0,
            sample_numeric_alpha_hits=[],
        )

    try:
        text = md_path.read_text(encoding="utf-8", errors="replace")
    except Exception as exc:
        return TextQualityProfile(
            exists=True,
            error=f"{type(exc).__name__}: {exc}",
            char_count=0,
            line_count=0,
            unique_tokens=0,
            unique_tokens_without_watermark=0,
            non_watermark_char_count=0,
            max_line_length=0,
            table_line_count=0,
            wide_table_line_count=0,
            table_column_counts={},
            table_column_drift=False,
            watermark_term_count=0,
            spaced_watermark_count=0,
            fragmented_watermark_table_lines=0,
            image_placeholder_count=0,
            numeric_alpha_count=0,
            scientific_notation_trap_count=0,
            stamp_or_barcode_term_count=0,
            sample_numeric_alpha_hits=[],
        )

    lines = text.splitlines()
    stripped_text = strip_known_watermarks(text)
    column_counts = table_column_counts(lines)
    numeric_alpha_count, sci_count, samples = numeric_alpha_hits(lines)
    table_lines = [line for line in lines if "|" in line]
    return TextQualityProfile(
        exists=True,
        error=None,
        char_count=len(text),
        line_count=len(lines),
        unique_tokens=len(set(text.split())),
        unique_tokens_without_watermark=len(set(stripped_text.split())),
        non_watermark_char_count=len(stripped_text),
        max_line_length=max((len(line) for line in lines), default=0),
        table_line_count=len(table_lines),
        wide_table_line_count=sum(1 for line in table_lines if len(line) >= 500),
        table_column_counts={str(cols): count for cols, count in sorted(column_counts.items())},
        table_column_drift=len(column_counts) > 1 and sum(column_counts.values()) >= 4,
        watermark_term_count=sum(len(re.findall(re.escape(term), text, re.I)) for term in WATERMARK_TERMS),
        spaced_watermark_count=len(SPACED_CONFIDENTIAL_RE.findall(text)),
        fragmented_watermark_table_lines=sum(1 for line in table_lines if looks_like_fragmented_watermark_table(line)),
        image_placeholder_count=len(IMAGE_PLACEHOLDER_RE.findall(text)),
        numeric_alpha_count=numeric_alpha_count,
        scientific_notation_trap_count=sci_count,
        stamp_or_barcode_term_count=len(STAMP_TERMS_RE.findall(text)),
        sample_numeric_alpha_hits=samples,
    )


def validation_texts(entry: dict[str, Any]) -> list[str]:
    validate = entry.get("validate") or {}
    return list(validate.get("failed_checks") or []) + list(validate.get("warnings") or [])


def assign_quality_labels(entry: dict[str, Any], pdf: PdfProfile, text: TextQualityProfile) -> list[str]:
    labels: set[str] = set()
    status = str(entry.get("ocr_status") or "")
    triage = entry.get("triage") or {}
    source = " ".join(
        str(value or "")
        for value in [
            (entry.get("target") or {}).get("original_path"),
            (entry.get("target") or {}).get("name"),
            entry.get("priority_label"),
        ]
    ).lower()

    if status in {"skipped_page_limit", "skipped_total_page_budget"}:
        labels.add("blocked_by_page_budget")
    if status == "not_in_target_scope":
        labels.add("not_in_target_scope")
    if status in {"ocr_failed", "needs_decrypt"}:
        labels.add("blocked_by_conversion")

    if pdf.landscape_page_count or pdf.mixed_orientation or pdf.rotated_page_count:
        labels.add("orientation_review")
    if pdf.image_heavy_sample_pages:
        labels.add("image_heavy_pdf")

    if bool(triage.get("scanned")) or pdf.image_heavy_sample_pages or text.image_placeholder_count:
        labels.add("visual_artifact_review")
        labels.add("stamp_or_barcode_review")
    if text.stamp_or_barcode_term_count:
        labels.add("stamp_or_barcode_review")
    if text.image_placeholder_count and any(term in source for term in ["agreement", "amendment", "certificate", "exhibit"]):
        labels.add("signature_or_stamp_image_review")

    if text.unique_tokens_without_watermark < 40 and (text.exists or "watermark-only" in " ".join(validation_texts(entry)).lower()):
        labels.add("watermark_only_risk")
    if any("unique tokens" in item for item in validation_texts(entry)):
        labels.add("watermark_only_risk")
    if text.spaced_watermark_count or text.fragmented_watermark_table_lines or text.watermark_term_count >= max(3, int((entry.get("page_count") or 1))):
        labels.add("watermark_bleed_risk")

    if any("size " in item for item in validation_texts(entry)):
        labels.add("small_ocr_output_review")

    if text.max_line_length >= 500 or text.wide_table_line_count or text.table_column_drift:
        labels.add("table_layout_review")

    financialish = any(
        term in source
        for term in ["trial balance", "invoice", "tb", "financial", "fee", "hgp", "outage", "inspection"]
    )
    if text.numeric_alpha_count or text.scientific_notation_trap_count:
        labels.add("numeric_integrity_review")
    elif financialish and ("table_layout_review" in labels or "watermark_bleed_risk" in labels):
        labels.add("numeric_integrity_review")

    return sorted(labels)


def review_priority(status: str, labels: list[str], entry: dict[str, Any]) -> str:
    label_set = set(labels)
    priority_group = entry.get("priority_group")
    if status in {"ocr_failed", "needs_decrypt"}:
        return "high"
    if "watermark_only_risk" in label_set or "numeric_integrity_review" in label_set:
        return "high"
    if "blocked_by_page_budget" in label_set and (priority_group is None or int(priority_group) <= 5):
        return "high"
    if label_set & {"orientation_review", "watermark_bleed_risk", "table_layout_review", "small_ocr_output_review"}:
        return "medium"
    if label_set - {"visual_artifact_review", "signature_or_stamp_image_review", "stamp_or_barcode_review", "not_in_target_scope"}:
        return "medium"
    return "low"


def recommended_action(status: str, labels: list[str]) -> str:
    label_set = set(labels)
    if status in {"skipped_page_limit", "skipped_total_page_budget"}:
        return "Keep queued; raise OCR page budget only if the Phase 4 model gap needs this document."
    if "watermark_only_risk" in label_set:
        return "Do not use the OCR text as evidence; rerun with a layout/vision OCR path or manually inspect source pages."
    if "numeric_integrity_review" in label_set:
        return "Use for search only; verify every numeric/table value against the page image before model export."
    if "orientation_review" in label_set or "table_layout_review" in label_set:
        return "Use for search and clause discovery; route tables or rotated pages to layout-aware extraction before facts."
    if "small_ocr_output_review" in label_set:
        return "Review the source and OCR side by side; small scanned contracts may be usable but failed generic size validation."
    if "visual_artifact_review" in label_set:
        return "Check page images for signatures, stamps, seals, barcode labels, and handwritten marks not captured as text."
    return "Usable for keyword search; still needs citation-level review before fact extraction."


def build_quality_row(asset: str, query: str, entry: dict[str, Any], *, max_samples: int = 5) -> dict[str, Any]:
    target = entry.get("target") or {}
    local_path = Path(str(target.get("local_path"))) if target.get("local_path") else None
    converted_path = Path(str(entry.get("converted_path"))) if entry.get("converted_path") else None
    pdf_profile = profile_pdf(local_path, max_samples=max_samples)
    text_profile = profile_text(converted_path)
    labels = assign_quality_labels(entry, pdf_profile, text_profile)
    status = str(entry.get("ocr_status") or "")
    priority = review_priority(status, labels, entry)
    return {
        "asset": asset,
        "query": query,
        "seller_id": target.get("seller_index"),
        "name": target.get("name"),
        "original_path": target.get("original_path"),
        "local_path": target.get("local_path"),
        "converted_path": entry.get("converted_path"),
        "ocr_status": status,
        "priority_group": entry.get("priority_group"),
        "priority_label": entry.get("priority_label"),
        "source_phase2_status": entry.get("source_phase2_status"),
        "page_count": entry.get("page_count"),
        "quality_labels": labels,
        "review_priority": priority,
        "recommended_action": recommended_action(status, labels),
        "pdf_profile": pdf_profile.to_dict(),
        "text_profile": text_profile.to_dict(),
        "validate": entry.get("validate"),
        "run_timestamp": now_utc(),
    }


def render_quality_report(asset: str, query: str, rows: list[dict[str, Any]]) -> str:
    statuses = Counter(row["ocr_status"] for row in rows)
    priorities = Counter(row["review_priority"] for row in rows)
    labels = Counter(label for row in rows for label in row["quality_labels"])
    by_group = Counter(row.get("priority_label") or "not targeted" for row in rows)
    high_rows = [row for row in rows if row["review_priority"] == "high"]
    medium_rows = [row for row in rows if row["review_priority"] == "medium"]

    category_rows = categorize_rows(rows)

    lines = [
        f"# {asset} {query.upper()} OCR Quality Audit",
        "",
        f"> Generated: {now_utc()}",
        "",
        "## Boundary",
        "",
        "This is a Phase 3 quality audit over the targeted OCR/search surface. It does not conclude whether an LTSA exists and it does not produce model-ready facts. Its purpose is to label which OCR outputs are safe for search only, which require source-page review, and which remain blocked.",
        "",
        "## Prior OCR Lessons Captured",
        "",
        "- Scanned documents can return non-empty but useless watermark-only text.",
        "- Page orientation and landscape tables matter before OCR or table extraction.",
        "- Confidential stamps and watermarks can be text overlays, image artifacts, or both.",
        "- Watermarks can bleed into words, table cells, and numeric values; extracted numbers are not model-safe until validated.",
        "- Image placeholders may hide signatures, seals, notary stamps, red confidential stamps, barcode labels, handwritten marks, and other non-text evidence.",
        "",
        "## Status Summary",
        "",
        "| OCR status | Files |",
        "|---|---:|",
    ]
    for status, count in statuses.most_common():
        lines.append(f"| `{status}` | {count:,} |")

    lines.extend(["", "## Review Priority", "", "| Priority | Files |", "|---|---:|"])
    for priority in ["high", "medium", "low"]:
        if priorities.get(priority):
            lines.append(f"| `{priority}` | {priorities[priority]:,} |")

    lines.extend(["", "## Quality Labels", "", "| Label | Files |", "|---|---:|"])
    for label, count in labels.most_common():
        lines.append(f"| `{label}` | {count:,} |")

    lines.extend(["", "## Model-Facing Target Groups", "", "| Group | Files |", "|---|---:|"])
    for group, count in by_group.most_common():
        lines.append(f"| {group} | {count:,} |")

    lines.extend(["", "## Practical Document Categories", "", "| Category | Files | What it means |", "|---|---:|---|"])
    category_notes = {
        "small_scanned_contracts": "Mostly short scanned agreements/amendments; often good for search but needs side-by-side source review.",
        "watermark_or_stamp_bleed": "Confidential stamp/watermark text is entering the OCR layer or table cells.",
        "landscape_or_table_risk": "Landscape, wide tables, or column drift make row/cell extraction unsafe without layout-aware review.",
        "numeric_review": "Do not use extracted numeric values directly; verify against the page image.",
        "visual_artifact_review": "OCR text may omit signatures, seals, stamps, barcode labels, or other image-only evidence.",
        "stamp_or_barcode_review": "The run cannot yet prove barcode/red-stamp handling; inspect page images before relying on status marks.",
        "still_blocked": "Not converted in this run because of page budget, scope, or conversion blocker.",
    }
    for category, category_count in category_rows.most_common():
        lines.append(f"| `{category}` | {category_count:,} | {category_notes.get(category, '')} |")

    lines.extend(["", "## High-Priority Review Queue", "", "| Seller ID | Status | Labels | Source | Action |", "|---|---|---|---|---|"])
    for row in high_rows[:30]:
        lines.append(format_review_row(row))

    lines.extend(["", "## Medium-Priority Review Queue", "", "| Seller ID | Status | Labels | Source | Action |", "|---|---|---|---|---|"])
    for row in medium_rows[:30]:
        lines.append(format_review_row(row))

    lines.extend([
        "",
        "## Phase 4 Guardrails",
        "",
        "- Use OCR text for search and triage first; only promote a clause or value after source-page review.",
        "- Do not ingest trial-balance, invoice, inspection, or outage tables from OCR markdown directly.",
        "- Treat `watermark_only_risk` as blocked evidence, even when the OCR command succeeded.",
        "- Treat `visual_artifact_review` and `stamp_or_barcode_review` as review flags, not computer-vision proof that every barcode or red stamp was found.",
        "- Preserve the earlier discipline: no LTSA absence conclusion from metadata, search snippets, or OCR quality labels alone.",
        "",
    ])
    return "\n".join(lines)


def categorize_rows(rows: list[dict[str, Any]]) -> Counter[str]:
    categories: Counter[str] = Counter()
    for row in rows:
        labels = set(row.get("quality_labels") or [])
        source = " ".join(str(row.get(key) or "") for key in ["original_path", "name"]).lower()
        if row["ocr_status"] in {"skipped_page_limit", "skipped_total_page_budget", "ocr_failed", "needs_decrypt", "not_in_target_scope"}:
            categories["still_blocked"] += 1
        if "small_ocr_output_review" in labels and any(term in source for term in ["agreement", "amendment", "addendum"]):
            categories["small_scanned_contracts"] += 1
        if "watermark_bleed_risk" in labels or "watermark_only_risk" in labels:
            categories["watermark_or_stamp_bleed"] += 1
        if "orientation_review" in labels or "table_layout_review" in labels:
            categories["landscape_or_table_risk"] += 1
        if "numeric_integrity_review" in labels:
            categories["numeric_review"] += 1
        if "visual_artifact_review" in labels or "signature_or_stamp_image_review" in labels:
            categories["visual_artifact_review"] += 1
        if "stamp_or_barcode_review" in labels:
            categories["stamp_or_barcode_review"] += 1
    return categories


def format_review_row(row: dict[str, Any]) -> str:
    labels = ", ".join(f"`{label}`" for label in row.get("quality_labels") or [])
    source = row.get("original_path") or row.get("local_path") or ""
    action = row.get("recommended_action") or ""
    return (
        f"| {row.get('seller_id') or ''} | `{row.get('ocr_status')}` | {labels} | "
        f"`{source}` | {action} |"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit targeted OCR output for real-world quality risks")
    parser.add_argument("asset", help="Asset folder name, e.g. lockport")
    parser.add_argument("--query", default="ltsa", choices=["ltsa"], help="Named OCR query to audit")
    parser.add_argument("--out", type=Path, required=True, help="Asset output root, e.g. outputs/lockport")
    parser.add_argument("--max-sample-pages", type=int, default=5, help="Maximum source PDF pages sampled for text/image diagnostics")
    args = parser.parse_args()

    layout = NavigatorOutputLayout(args.out)
    query_paths = layout.query(args.query)
    manifest_path = first_existing(
        query_paths.pdf_ocr_manifest,
        legacy_pdf_ocr_manifest(args.out, args.query),
    )
    if not manifest_path.exists():
        raise FileNotFoundError(f"Missing Phase 3 OCR manifest: {manifest_path}")

    manifest = load_json(manifest_path)
    rows = [
        build_quality_row(args.asset, args.query, entry, max_samples=args.max_sample_pages)
        for entry in manifest
    ]

    query_paths.quality_dir.mkdir(parents=True, exist_ok=True)

    write_jsonl(query_paths.quality_manifest_jsonl, rows)
    report = render_quality_report(args.asset, args.query, rows)
    query_paths.quality_summary_md.write_text(report, encoding="utf-8")
    query_paths.quality_audit_report.write_text(report, encoding="utf-8")

    print(f"Audited OCR rows: {len(rows)}")
    print(f"Review priority: {dict(Counter(row['review_priority'] for row in rows))}")
    print(f"Quality labels: {dict(Counter(label for row in rows for label in row['quality_labels']))}")
    print(f"Report: {query_paths.quality_summary_md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
