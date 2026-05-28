from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import subprocess
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable

import pdfplumber

from output_layout import NavigatorOutputLayout


SOURCE_REVIEW_STATUSES = {
    "source_page_review_required",
    "source_text_verified",
}


@dataclass
class PageCitation:
    citation_id: str
    asset: str
    query: str
    fact_family: str
    fact_id: str
    validation_status: str
    source_status: str
    seller_id: str | None
    original_path: str | None
    local_path: str | None
    converted_path: str | None
    source_type: str | None
    quality_labels: list[str]
    candidate_values: dict[str, list[str]]
    page_count: int | None
    page_numbers: list[int]
    page_images: list[str]
    page_selection_method: str
    page_selection_confidence: str
    snippet_anchor: str | None
    review_reason: str
    notes: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def now_utc() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True, default=str) + "\n")


def normalize_text(value: str | None) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def compact_text(value: str | None) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(value or "").lower()).strip()


def safe_slug(value: str | None, limit: int = 80) -> str:
    slug = re.sub(r"[^a-zA-Z0-9._-]+", "_", str(value or "unknown").lower()).strip("._-")
    return (slug[:limit] or "unknown").strip("._-")


def source_key(validation: dict[str, Any]) -> tuple[Any, ...]:
    return (
        validation.get("seller_id"),
        validation.get("local_path"),
        validation.get("converted_path"),
        validation.get("status"),
        normalize_text(validation.get("row_text") or validation.get("excerpt") or validation.get("snippet_text") or "")[:120],
    )


def iter_source_validations(validated_facts: list[dict[str, Any]]) -> Iterable[tuple[dict[str, Any], dict[str, Any]]]:
    seen: set[tuple[Any, ...]] = set()
    for fact in validated_facts:
        for validation in [*(fact.get("source_validations") or []), *(fact.get("supplemental_validations") or [])]:
            if validation.get("status") not in SOURCE_REVIEW_STATUSES:
                continue
            if not str(validation.get("local_path") or "").lower().endswith(".pdf"):
                continue
            key = (fact.get("fact_family"), *source_key(validation))
            if key in seen:
                continue
            seen.add(key)
            yield fact, validation


def pdf_page_count(path: Path) -> int | None:
    if not path.exists():
        return None
    try:
        with pdfplumber.open(path) as pdf:
            return len(pdf.pages)
    except Exception:
        return None


def find_anchor_offset(markdown_text: str, snippet_text: str | None) -> int | None:
    compact_markdown = compact_text(markdown_text)
    compact_snippet = compact_text(snippet_text)
    if not compact_markdown or not compact_snippet:
        return None
    probes = [
        compact_snippet[:280],
        compact_snippet[:180],
        compact_snippet[:100],
        compact_snippet[:60],
    ]
    for probe in probes:
        if len(probe) < 30:
            continue
        idx = compact_markdown.find(probe)
        if idx >= 0:
            return idx
    words = [word for word in compact_snippet.split() if len(word) > 4][:12]
    if len(words) >= 4:
        probe = " ".join(words[:8])
        idx = compact_markdown.find(probe)
        if idx >= 0:
            return idx
    return None


def estimate_page_from_markdown(converted_path: str | None, snippet_text: str | None, page_count: int | None) -> tuple[int | None, str]:
    if not converted_path or not page_count:
        return None, "no_converted_text"
    path = Path(converted_path)
    if not path.exists():
        return None, "converted_text_missing"
    text = path.read_text(encoding="utf-8", errors="ignore")
    offset = find_anchor_offset(text, snippet_text)
    if offset is None:
        return None, "snippet_not_located_in_converted_text"
    compact_len = max(1, len(compact_text(text)))
    ratio = min(0.999, max(0.0, offset / compact_len))
    page = int(ratio * page_count) + 1
    return max(1, min(page_count, page)), "estimated_from_ocr_markdown_position"


def selected_pages_for_validation(
    validation: dict[str, Any],
    *,
    page_count: int | None,
    short_doc_page_limit: int = 5,
    window: int = 1,
) -> tuple[list[int], str, str]:
    if validation.get("status") == "source_text_verified":
        pages = sorted(
            {
                int(hit.get("page"))
                for hit in validation.get("page_hits") or []
                if str(hit.get("page") or "").isdigit()
            }
        )
        return pages, "exact_native_text_page_hits", "HIGH"

    if not page_count:
        return [], "page_count_unavailable", "LOW"

    if page_count <= short_doc_page_limit:
        return list(range(1, page_count + 1)), "full_short_document", "HIGH"

    estimated_page, method = estimate_page_from_markdown(
        validation.get("converted_path"),
        validation.get("snippet_text") or validation.get("row_text") or " ".join(validation.get("matched_terms") or []),
        page_count,
    )
    if estimated_page is None:
        return list(range(1, min(page_count, short_doc_page_limit) + 1)), method + "_fallback_first_pages", "LOW"

    pages = list(range(max(1, estimated_page - window), min(page_count, estimated_page + window) + 1))
    return pages, method, "MEDIUM"


def render_page(pdf_path: Path, page: int, out_dir: Path, *, dpi: int = 150, force: bool = False) -> Path | None:
    out_dir.mkdir(parents=True, exist_ok=True)
    image_path = out_dir / f"page_{page:03d}.png"
    if image_path.exists() and not force:
        return image_path
    if not shutil.which("pdftoppm"):
        return None
    prefix = out_dir / f"page_{page:03d}"
    cmd = [
        "pdftoppm",
        "-f",
        str(page),
        "-l",
        str(page),
        "-singlefile",
        "-png",
        "-r",
        str(dpi),
        str(pdf_path),
        str(prefix),
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    produced = prefix.with_suffix(".png")
    if produced.exists() and produced != image_path:
        produced.replace(image_path)
    return image_path if image_path.exists() else produced if produced.exists() else None


def build_page_citations(
    asset: str,
    query: str,
    validated_facts: list[dict[str, Any]],
    images_dir: Path,
    *,
    render_images: bool = True,
    force: bool = False,
) -> list[PageCitation]:
    citations: list[PageCitation] = []
    render_cache: dict[tuple[str, int], str] = {}
    counters: Counter[str] = Counter()

    for fact, validation in iter_source_validations(validated_facts):
        local_path = validation.get("local_path")
        pdf_path = Path(str(local_path or ""))
        page_count = pdf_page_count(pdf_path)
        pages, method, confidence = selected_pages_for_validation(validation, page_count=page_count)
        seller_id = validation.get("seller_id") or "unknown"
        source_dir = images_dir / f"{safe_slug(str(seller_id))}_{safe_slug(Path(str(local_path or 'source')).stem, 48)}"
        page_images: list[str] = []
        if render_images and pdf_path.exists():
            for page in pages:
                cache_key = (str(pdf_path), page)
                if cache_key not in render_cache:
                    rendered = render_page(pdf_path, page, source_dir, force=force)
                    if rendered:
                        render_cache[cache_key] = rendered.as_posix()
                if cache_key in render_cache:
                    page_images.append(render_cache[cache_key])

        fact_family = str(fact.get("fact_family") or "unknown")
        counters[fact_family] += 1
        review_reason = "Verify source page image before model use."
        if validation.get("status") == "source_text_verified":
            review_reason = "Native text hit verified; use rendered page for visual/numeric/signature review if needed."
        elif method.startswith("estimated"):
            review_reason = "OCR output lacks explicit page boundary; rendered page window is estimated from OCR markdown position."
        elif method == "full_short_document":
            review_reason = "Short OCR document; all pages rendered for review."

        citations.append(
            PageCitation(
                citation_id=f"{asset}.{query}.page_citation.{fact_family}.{counters[fact_family]:03d}",
                asset=asset,
                query=query,
                fact_family=fact_family,
                fact_id=str(fact.get("fact_id") or ""),
                validation_status=str(fact.get("validation_status") or ""),
                source_status=str(validation.get("status") or ""),
                seller_id=validation.get("seller_id"),
                original_path=validation.get("original_path"),
                local_path=local_path,
                converted_path=validation.get("converted_path"),
                source_type=validation.get("source_type"),
                quality_labels=list(validation.get("quality_labels") or []),
                candidate_values=validation.get("candidate_values") or {},
                page_count=page_count,
                page_numbers=pages,
                page_images=page_images,
                page_selection_method=method,
                page_selection_confidence=confidence,
                snippet_anchor=normalize_text(
                    validation.get("row_text")
                    or validation.get("excerpt")
                    or validation.get("snippet_text")
                    or " ".join(validation.get("matched_terms") or [])
                )[:500],
                review_reason=review_reason,
                notes="Page images are review aids; final accepted facts still need reviewer approval.",
            )
        )
    return citations


def build_coverage(asset: str, query: str, citations: list[PageCitation]) -> dict[str, Any]:
    unique_sources = {citation.local_path for citation in citations if citation.local_path}
    unique_images = {image for citation in citations for image in citation.page_images}
    return {
        "asset": asset,
        "query": query,
        "generated": now_utc(),
        "citation_count": len(citations),
        "unique_source_files": len(unique_sources),
        "rendered_page_images": len(unique_images),
        "source_status_counts": dict(Counter(citation.source_status for citation in citations)),
        "page_selection_method_counts": dict(Counter(citation.page_selection_method for citation in citations)),
        "page_selection_confidence_counts": dict(Counter(citation.page_selection_confidence for citation in citations)),
        "fact_family_counts": dict(Counter(citation.fact_family for citation in citations)),
    }


def md_link(path: str) -> str:
    return f"`{path}`"


def render_review_packet(asset: str, query: str, citations: list[PageCitation], coverage: dict[str, Any]) -> str:
    by_family: dict[str, list[PageCitation]] = defaultdict(list)
    for citation in citations:
        by_family[citation.fact_family].append(citation)

    lines = [
        f"# {asset} {query.upper()} Page Citation Packet",
        "",
        f"> Generated: {coverage['generated']}",
        "",
        "## Boundary",
        "",
        "This packet adds page-image review aids to the Phase 4C source-validation output. Native PDF text hits use exact page hits from the local PDF text layer. OCR-derived citations are labeled as estimated windows or full short-document packets because the OCR markdown does not reliably preserve page boundaries.",
        "",
        "These page images are provenance aids, not final model acceptance.",
        "",
        "## Summary",
        "",
        f"- Page citation rows: {coverage['citation_count']:,}",
        f"- Unique source files: {coverage['unique_source_files']:,}",
        f"- Rendered page images: {coverage['rendered_page_images']:,}",
        "",
        "## Citation Status",
        "",
        "| Fact family | Citations |",
        "|---|---:|",
    ]
    for family, count in Counter(citation.fact_family for citation in citations).most_common():
        lines.append(f"| `{family}` | {count:,} |")

    lines.extend(["", "## Review Items", ""])
    for family, family_citations in by_family.items():
        lines.extend([f"### `{family}`", ""])
        for citation in family_citations:
            pages = ", ".join(str(page) for page in citation.page_numbers) or "None"
            images = ", ".join(md_link(image) for image in citation.page_images) or "No rendered image"
            values = citation.candidate_values or {}
            value_text = []
            if values.get("dates"):
                value_text.append("dates: " + ", ".join(values["dates"][:6]))
            if values.get("amounts"):
                value_text.append("amounts: " + ", ".join(values["amounts"][:6]))
            lines.extend(
                [
                    f"#### `{citation.citation_id}`",
                    "",
                    f"- Seller ID: `{citation.seller_id or '<none>'}`",
                    f"- Original path: `{citation.original_path or '<none>'}`",
                    f"- Local path: `{citation.local_path or '<none>'}`",
                    f"- Converted path: `{citation.converted_path or '<none>'}`",
                    f"- Source status: `{citation.source_status}`",
                    f"- Page selection: `{citation.page_selection_method}` / `{citation.page_selection_confidence}`",
                    f"- Page count: {citation.page_count or 'unknown'}; pages rendered: {pages}",
                    f"- Candidate values: {'; '.join(value_text) if value_text else 'None'}",
                    f"- Quality labels: {', '.join(f'`{label}`' for label in citation.quality_labels) or 'None'}",
                    f"- Snippet anchor: {citation.snippet_anchor or 'None'}",
                    f"- Review reason: {citation.review_reason}",
                    f"- Page images: {images}",
                    "",
                ]
            )
    return "\n".join(lines)


def run_page_citations(
    asset: str,
    query: str,
    out: Path,
    *,
    render_images: bool = True,
    force: bool = False,
) -> tuple[list[PageCitation], dict[str, Any], str]:
    layout = NavigatorOutputLayout(out)
    query_paths = layout.query(query)
    validated_facts = read_jsonl(query_paths.validated_facts_jsonl)
    if not validated_facts:
        raise FileNotFoundError(f"No validated facts found at {query_paths.validated_facts_jsonl}; run source_validation.py first")
    citations = build_page_citations(
        asset,
        query,
        validated_facts,
        query_paths.page_citation_images_dir,
        render_images=render_images,
        force=force,
    )
    coverage = build_coverage(asset, query, citations)
    report = render_review_packet(asset, query, citations, coverage)
    return citations, coverage, report


def main() -> int:
    parser = argparse.ArgumentParser(description="Build page-image citation packets for source-review-gated navigator evidence")
    parser.add_argument("asset", help="Asset folder name, e.g. lockport")
    parser.add_argument("--query", default="ltsa", choices=["ltsa"], help="Named query to cite")
    parser.add_argument("--out", type=Path, required=True, help="Asset output root, e.g. outputs/lockport")
    parser.add_argument("--no-render", action="store_true", help="Write citation rows without rendering PNG page images")
    parser.add_argument("--force-render", action="store_true", help="Re-render existing PNG page images")
    args = parser.parse_args()

    citations, coverage, report = run_page_citations(
        args.asset,
        args.query,
        args.out,
        render_images=not args.no_render,
        force=args.force_render,
    )

    layout = NavigatorOutputLayout(args.out)
    query_paths = layout.query(args.query)
    query_paths.page_citations_dir.mkdir(parents=True, exist_ok=True)
    query_paths.page_review_packet_md.write_text(report, encoding="utf-8")
    write_jsonl(query_paths.page_citations_jsonl, [citation.to_dict() for citation in citations])
    query_paths.page_citation_coverage_json.write_text(
        json.dumps(coverage, indent=2, sort_keys=True, default=str) + "\n",
        encoding="utf-8",
    )

    print(f"Page citations: {len(citations)}")
    print(f"Rendered images: {coverage['rendered_page_images']}")
    print(f"Methods: {coverage['page_selection_method_counts']}")
    print(f"Report: {query_paths.page_review_packet_md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
