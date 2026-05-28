from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable

from openpyxl import load_workbook

from output_layout import (
    NavigatorOutputLayout,
    first_existing,
    legacy_candidates,
)


KEYWORD_FAMILIES: dict[str, list[tuple[str, str]]] = {
    "ltsa_direct": [
        ("LTSA", r"\bLTSA\b"),
        ("long-term service", r"long[- ]?term service"),
        ("contractual service", r"contractual service"),
        ("OEM service", r"OEM service"),
        ("turbine service", r"turbine service"),
    ],
    "service_om": [
        ("NAES", r"\bNAES\b"),
        ("O&M", r"\bO&M\b"),
        ("OMA", r"\bOMA\b"),
        ("operations and maintenance", r"operations? and maintenance"),
        ("operating and maintenance", r"operating and maintenance"),
        ("maintenance agreement", r"maintenance agreement"),
    ],
    "commercial_context": [
        ("CSA", r"\bCSA\b"),
        ("EMA", r"\bEMA\b"),
        ("ISDA", r"\bISDA\b"),
        ("energy management", r"energy management"),
        ("guarantee", r"guarantee"),
    ],
    "financial_evidence": [
        ("trial balance", r"trial balance"),
        ("invoice", r"invoice"),
        ("monthly TB", r"monthly TB"),
        ("fixed fee", r"fixed fee"),
        ("EOH", r"\bEOH\b"),
        ("equivalent operating hours", r"equivalent operating hours"),
    ],
    "major_maintenance": [
        ("HGP", r"\bHGP\b"),
        ("hot gas path", r"hot gas path"),
        ("hot gas", r"hot gas"),
        ("major inspection", r"major inspection"),
        ("combustion inspection", r"combustion inspection"),
        ("outage report", r"outage report"),
    ],
    "performance_guarantee": [
        ("heat rate guarantee", r"heat rate guarantee"),
        ("availability guarantee", r"availability guarantee"),
        ("availability penalty", r"availability penalty"),
        ("heat rate penalty", r"heat rate penalty"),
        ("liquidated damages", r"liquidated damages"),
    ],
}

COMPILED_KEYWORDS: dict[str, list[tuple[str, re.Pattern[str]]]] = {
    family: [(label, re.compile(pattern, re.I)) for label, pattern in patterns]
    for family, patterns in KEYWORD_FAMILIES.items()
}

WORKBOOK_EXTENSIONS = {".xlsx", ".xlsm", ".xls"}
PDF_EXTENSIONS = {".pdf"}


@dataclass
class PdfRunResult:
    target: dict[str, Any]
    extraction_status: str
    triage: dict[str, Any] | None
    convert: dict[str, Any] | None
    validate: dict[str, Any] | None
    converted_path: str | None
    run_timestamp: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def load_jsonl(path: Path) -> list[dict[str, Any]]:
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
            handle.write(json.dumps(row, sort_keys=True) + "\n")


def top_section(original_path: str | None) -> str | None:
    parts = [part for part in str(original_path or "").split("/") if part]
    if len(parts) >= 2:
        return parts[1]
    return parts[0] if parts else None


def select_focused_targets(candidates: list[dict[str, Any]]) -> list[dict[str, Any]]:
    selected: list[dict[str, Any]] = []
    for candidate in candidates:
        tags = set(candidate.get("topic_tags") or [])
        extension = str(candidate.get("extension") or "").lower()
        section = top_section(candidate.get("original_path"))
        rank = int(candidate.get("rank") or 999999)
        reasons: list[str] = []

        if section == "Commercial Agreements":
            reasons.append("all_commercial")
        if "financial_evidence" in tags:
            reasons.append("financial_evidence")
        if "service_om" in tags and rank <= 40:
            reasons.append("top_service_om")
        if "major_maintenance" in tags and rank <= 60:
            reasons.append("top_major_maintenance")
        if extension in WORKBOOK_EXTENSIONS and rank <= 120:
            reasons.append("candidate_workbook")

        if not reasons:
            continue

        row = dict(candidate)
        row["selection_reasons"] = reasons
        row["top_section"] = section
        selected.append(row)

    selected.sort(key=lambda item: (int(item.get("rank") or 999999), str(item.get("original_path") or "")))
    return selected


def matched_keyword_families(text: str) -> dict[str, list[str]]:
    matches: dict[str, list[str]] = {}
    for family, patterns in COMPILED_KEYWORDS.items():
        family_hits: list[str] = []
        for label, pattern in patterns:
            if pattern.search(text):
                family_hits.append(label)
        if family_hits:
            matches[family] = family_hits
    return matches


def extract_text_snippets(
    text: str,
    *,
    asset: str,
    query: str,
    source: dict[str, Any],
    converted_path: str | None,
    extraction_status: str,
    max_per_family: int = 12,
    context_lines: int = 2,
) -> list[dict[str, Any]]:
    lines = text.splitlines()
    snippets: list[dict[str, Any]] = []
    per_family: Counter[str] = Counter()

    for idx, line in enumerate(lines):
        families = matched_keyword_families(line)
        if not families:
            continue
        start = max(0, idx - context_lines)
        end = min(len(lines), idx + context_lines + 1)
        snippet_text = "\n".join(part for part in lines[start:end] if part.strip())
        for family, terms in families.items():
            if per_family[family] >= max_per_family:
                continue
            per_family[family] += 1
            snippets.append(
                make_snippet(
                    asset=asset,
                    query=query,
                    source_type="pdf",
                    source=source,
                    extraction_status=extraction_status,
                    keyword_family=family,
                    matched_terms=terms,
                    snippet_text=snippet_text[:2000],
                    converted_path=converted_path,
                    page_or_sheet=None,
                )
            )

    return snippets


def make_snippet(
    *,
    asset: str,
    query: str,
    source_type: str,
    source: dict[str, Any],
    extraction_status: str,
    keyword_family: str,
    matched_terms: list[str],
    snippet_text: str,
    converted_path: str | None,
    page_or_sheet: str | None,
) -> dict[str, Any]:
    return {
        "asset": asset,
        "query": query,
        "source_type": source_type,
        "seller_id": source.get("seller_index"),
        "original_path": source.get("original_path"),
        "local_path": source.get("local_path"),
        "converted_path": converted_path,
        "sheet_name": page_or_sheet,
        "keyword_family": keyword_family,
        "matched_terms": matched_terms,
        "snippet_text": re.sub(r"\n{3,}", "\n\n", snippet_text.strip()),
        "extraction_status": extraction_status,
    }


def process_pdf_targets(asset: str, query: str, targets: list[dict[str, Any]], pdf_out_dir: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    pdf_targets = [target for target in targets if str(target.get("extension") or "").lower() in PDF_EXTENSIONS]
    if not pdf_targets:
        return [], []

    scripts_pdf = Path(__file__).resolve().parents[1] / "pdf"
    sys.path.insert(0, str(scripts_pdf))
    try:
        from convert import convert
        from triage import classify
        from validate import validate
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "PDF dependencies are not available. Run `.venv/bin/python -m pip install -r requirements.txt`."
        ) from exc

    manifest: list[dict[str, Any]] = []
    snippets: list[dict[str, Any]] = []
    pdf_out_dir.mkdir(parents=True, exist_ok=True)

    for target in pdf_targets:
        run_timestamp = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        local_path = Path(str(target["local_path"]))
        triage_result = classify(local_path)
        triage_dict = triage_result.to_dict()

        if triage_result.encrypted:
            result = PdfRunResult(target, "needs_decrypt", triage_dict, None, None, None, run_timestamp)
            manifest.append(result.to_dict())
            continue

        if triage_result.scanned:
            result = PdfRunResult(target, "blocked_on_ocr", triage_dict, None, None, None, run_timestamp)
            manifest.append(result.to_dict())
            continue

        stem = safe_stem(target, len(manifest) + 1)
        convert_result = convert(local_path, triage_result, pdf_out_dir, stem)
        validate_result = None
        converted_path = None
        extraction_status = "failed"

        if convert_result.output_path:
            converted_full_path = pdf_out_dir.parent / convert_result.output_path
            converted_path = converted_full_path.as_posix()
            validate_result = validate(converted_full_path, triage_result)
            extraction_status = "converted" if validate_result.passed else "failed"
            if converted_full_path.exists():
                snippets.extend(
                    extract_text_snippets(
                        converted_full_path.read_text(errors="replace"),
                        asset=asset,
                        query=query,
                        source=target,
                        converted_path=converted_path,
                        extraction_status=extraction_status,
                    )
                )

        result = PdfRunResult(
            target=target,
            extraction_status=extraction_status,
            triage=triage_dict,
            convert=convert_result.to_dict(),
            validate=validate_result.to_dict() if validate_result else None,
            converted_path=converted_path,
            run_timestamp=run_timestamp,
        )
        manifest.append(result.to_dict())

    return manifest, snippets


def safe_stem(target: dict[str, Any], index: int) -> str:
    seller_id = re.sub(r"\W+", "_", str(target.get("seller_index") or f"row_{index}")).strip("_").lower()
    name = re.sub(r"[^\w\-. ]", "_", Path(str(target.get("name") or "document")).stem)
    name = re.sub(r"\s+", "_", name).lower()
    return f"{index:03d}_{seller_id}_{name[:70]}"


def profile_workbook(asset: str, query: str, target: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    path = Path(str(target["local_path"]))
    extension = path.suffix.lower()
    if extension in {".xlsx", ".xlsm"}:
        return profile_xlsx_workbook(asset, query, target, path)
    if extension == ".xls":
        return profile_xls_workbook(asset, query, target, path)
    return {
        "target": target,
        "status": "unsupported_workbook_extension",
        "sheets": [],
        "error": f"Unsupported workbook extension: {extension}",
    }, []


def profile_xlsx_workbook(asset: str, query: str, target: dict[str, Any], path: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    workbook = load_workbook(path, read_only=True, data_only=True)
    sheets: list[dict[str, Any]] = []
    snippets: list[dict[str, Any]] = []

    for sheet_name in workbook.sheetnames:
        worksheet = workbook[sheet_name]
        rows = list(iter_sample_rows(worksheet.iter_rows(values_only=True), limit=120))
        sheet_info, sheet_snippets = profile_rows(asset, query, target, sheet_name, worksheet.max_row, worksheet.max_column, rows)
        sheets.append(sheet_info)
        snippets.extend(sheet_snippets)

    return {"target": target, "status": "profiled", "sheets": sheets}, snippets


def profile_xls_workbook(asset: str, query: str, target: dict[str, Any], path: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    try:
        import xlrd
    except ModuleNotFoundError as exc:
        return {
            "target": target,
            "status": "missing_dependency",
            "sheets": [],
            "error": str(exc),
        }, []

    workbook = xlrd.open_workbook(path)
    sheets: list[dict[str, Any]] = []
    snippets: list[dict[str, Any]] = []
    for sheet in workbook.sheets():
        rows = [sheet.row_values(row_idx) for row_idx in range(min(sheet.nrows, 120))]
        sheet_info, sheet_snippets = profile_rows(asset, query, target, sheet.name, sheet.nrows, sheet.ncols, rows)
        sheets.append(sheet_info)
        snippets.extend(sheet_snippets)

    return {"target": target, "status": "profiled", "sheets": sheets}, snippets


def iter_sample_rows(rows: Iterable[tuple[Any, ...]], limit: int) -> Iterable[tuple[Any, ...]]:
    for idx, row in enumerate(rows):
        if idx >= limit:
            break
        yield row


def profile_rows(
    asset: str,
    query: str,
    target: dict[str, Any],
    sheet_name: str,
    max_row: int,
    max_column: int,
    rows: list[Iterable[Any]],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    header_like_rows: list[list[str]] = []
    snippets: list[dict[str, Any]] = []
    hit_count_by_family: Counter[str] = Counter()

    for row_idx, row_values in enumerate(rows, start=1):
        values = [cell_to_text(value) for value in row_values]
        non_empty = [value for value in values if value]
        if non_empty and len(header_like_rows) < 8:
            header_like_rows.append(non_empty[:12])

        row_text = " | ".join(non_empty)
        if not row_text:
            continue
        families = matched_keyword_families(row_text)
        for family, terms in families.items():
            hit_count_by_family[family] += 1
            if hit_count_by_family[family] > 12:
                continue
            snippets.append(
                make_snippet(
                    asset=asset,
                    query=query,
                    source_type="workbook",
                    source=target,
                    extraction_status="metadata_profiled",
                    keyword_family=family,
                    matched_terms=terms,
                    snippet_text=f"row {row_idx}: {row_text[:1800]}",
                    converted_path=None,
                    page_or_sheet=sheet_name,
                )
            )

    return {
        "sheet_name": sheet_name,
        "max_row": max_row,
        "max_column": max_column,
        "sampled_rows": len(rows),
        "header_like_rows": header_like_rows,
        "keyword_hits": dict(hit_count_by_family),
    }, snippets


def cell_to_text(value: Any) -> str:
    if value is None:
        return ""
    text = str(value).strip()
    return re.sub(r"\s+", " ", text)


def profile_workbooks(asset: str, query: str, targets: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    workbook_targets = [target for target in targets if str(target.get("extension") or "").lower() in WORKBOOK_EXTENSIONS]
    profiles: list[dict[str, Any]] = []
    snippets: list[dict[str, Any]] = []

    for target in workbook_targets:
        try:
            profile, workbook_snippets = profile_workbook(asset, query, target)
        except Exception as exc:
            profile = {
                "target": target,
                "status": "failed",
                "sheets": [],
                "error": f"{type(exc).__name__}: {exc}",
            }
            workbook_snippets = []
        profiles.append(profile)
        snippets.extend(workbook_snippets)

    return profiles, snippets


def render_snippet_summary(asset: str, query: str, snippets: list[dict[str, Any]]) -> str:
    by_family = Counter(snippet["keyword_family"] for snippet in snippets)
    by_status = Counter(snippet["extraction_status"] for snippet in snippets)
    lines = [
        f"# {asset} {query.upper()} Snippet Summary",
        "",
        "## Keyword Families",
        "",
        "| Family | Snippets |",
        "|---|---:|",
    ]
    for family, count in by_family.most_common():
        lines.append(f"| `{family}` | {count:,} |")

    lines.extend([
        "",
        "## Extraction Status",
        "",
        "| Status | Snippets |",
        "|---|---:|",
    ])
    for status, count in by_status.most_common():
        lines.append(f"| `{status}` | {count:,} |")
    lines.append("")
    return "\n".join(lines)


def render_search_surface_report(
    asset: str,
    query: str,
    targets: list[dict[str, Any]],
    pdf_manifest: list[dict[str, Any]],
    workbook_profiles: list[dict[str, Any]],
    snippets: list[dict[str, Any]],
) -> str:
    selected_exts = Counter(str(target.get("extension") or "<none>").lower() for target in targets)
    pdf_status = Counter(entry["extraction_status"] for entry in pdf_manifest)
    workbook_status = Counter(profile["status"] for profile in workbook_profiles)
    snippet_families = Counter(snippet["keyword_family"] for snippet in snippets)
    blocked = [entry for entry in pdf_manifest if entry["extraction_status"] in {"blocked_on_ocr", "needs_decrypt", "failed"}]

    lines = [
        f"# {asset} LTSA Search Surface",
        "",
        f"> Generated: {dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')}",
        "",
        "## Conclusion",
        "",
        "This is a searchable extraction surface, not an LTSA conclusion. It identifies converted text, workbook metadata hits, and blocked documents for the next LTSA assessment phase.",
        "",
        "## Selected Targets",
        "",
        f"- Total selected files: {len(targets):,}",
    ]
    for extension, count in selected_exts.most_common():
        lines.append(f"- `{extension}`: {count:,}")

    lines.extend([
        "",
        "## PDF Conversion Status",
        "",
        "| Status | Files |",
        "|---|---:|",
    ])
    for status, count in pdf_status.most_common():
        lines.append(f"| `{status}` | {count:,} |")

    lines.extend([
        "",
        "## Workbook Profile Status",
        "",
        "| Status | Workbooks |",
        "|---|---:|",
    ])
    for status, count in workbook_status.most_common():
        lines.append(f"| `{status}` | {count:,} |")

    lines.extend([
        "",
        "## Snippet Families",
        "",
        "| Family | Snippets |",
        "|---|---:|",
    ])
    for family, count in snippet_families.most_common():
        lines.append(f"| `{family}` | {count:,} |")

    lines.extend([
        "",
        "## Blocked Or Failed PDFs",
        "",
        "| Status | Seller ID | Source | Reason |",
        "|---|---|---|---|",
    ])
    for entry in blocked[:80]:
        target = entry["target"]
        reason = ""
        if entry.get("triage"):
            reason = f"scanned={entry['triage'].get('scanned')}; encrypted={entry['triage'].get('encrypted')}; class={entry['triage'].get('doc_class')}"
        if entry.get("convert") and entry["convert"].get("stderr_excerpt"):
            reason = entry["convert"]["stderr_excerpt"][:160]
        lines.append(
            f"| `{entry['extraction_status']}` | {target.get('seller_index') or ''} | "
            f"`{target.get('original_path') or target.get('local_path')}` | {reason} |"
        )

    lines.extend([
        "",
        "## Top Snippets By Family",
        "",
    ])
    snippets_by_family: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for snippet in snippets:
        snippets_by_family[snippet["keyword_family"]].append(snippet)
    for family in KEYWORD_FAMILIES:
        family_snippets = snippets_by_family.get(family, [])
        if not family_snippets:
            continue
        lines.extend([f"### `{family}`", ""])
        for snippet in family_snippets[:8]:
            source = snippet.get("original_path") or snippet.get("local_path")
            sheet = f" ({snippet['sheet_name']})" if snippet.get("sheet_name") else ""
            text = snippet["snippet_text"].replace("\n", " ")
            lines.append(f"- `{source}`{sheet}: {text[:500]}")
        lines.append("")

    lines.extend([
        "## Workbook Metadata Hits",
        "",
        "| Workbook | Sheets | Status |",
        "|---|---:|---|",
    ])
    for profile in workbook_profiles:
        target = profile["target"]
        lines.append(
            f"| `{target.get('original_path') or target.get('local_path')}` | {len(profile.get('sheets') or [])} | `{profile['status']}` |"
        )

    lines.extend([
        "",
        "## Next Actions",
        "",
        "- Use converted snippets to narrow Phase 4 LTSA/O&M document review.",
        "- Pull Phase 3 OCR forward for high-ranked `blocked_on_ocr` agreements or amendments.",
        "- Use workbook hits to decide whether trial-balance line-item extraction should run before contract clause extraction.",
        "- Do not update `gt_models` from this report alone; it is a search surface, not extracted fact evidence.",
        "",
    ])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build a focused searchable extraction surface for navigator queries")
    parser.add_argument("asset", help="Asset folder name, e.g. lockport")
    parser.add_argument("--query", default="ltsa", choices=["ltsa"], help="Named query to build")
    parser.add_argument("--scope", default="focused", choices=["focused"], help="Target-selection scope")
    parser.add_argument("--data-root", type=Path, default=Path("data"), help="Unused for Phase 2; retained for CLI consistency")
    parser.add_argument("--out", type=Path, required=True, help="Asset output root, e.g. outputs/lockport")
    args = parser.parse_args()

    layout = NavigatorOutputLayout(args.out)
    query_paths = layout.query(args.query)
    candidate_path = first_existing(query_paths.candidates_jsonl, legacy_candidates(args.out, args.query))
    if not candidate_path.exists():
        raise FileNotFoundError(f"Missing Phase 1 candidates file: {candidate_path}")

    candidates = load_jsonl(candidate_path)
    targets = select_focused_targets(candidates)

    query_paths.candidates_dir.mkdir(parents=True, exist_ok=True)
    query_paths.search_index_dir.mkdir(parents=True, exist_ok=True)
    query_paths.search_surface_extraction_dir.mkdir(parents=True, exist_ok=True)
    pdf_out_dir = query_paths.pdf_native_dir

    write_jsonl(query_paths.selected_targets_jsonl, targets)

    pdf_manifest, pdf_snippets = process_pdf_targets(args.asset, args.query, targets, pdf_out_dir)
    workbook_profiles, workbook_snippets = profile_workbooks(args.asset, args.query, targets)
    snippets = pdf_snippets + workbook_snippets

    write_jsonl(query_paths.workbooks_jsonl, workbook_profiles)
    write_jsonl(query_paths.snippets_jsonl, snippets)
    query_paths.snippet_summary_md.write_text(render_snippet_summary(args.asset, args.query, snippets), encoding="utf-8")
    query_paths.pdf_native_manifest.write_text(json.dumps(pdf_manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    query_paths.search_surface_report.write_text(
        render_search_surface_report(args.asset, args.query, targets, pdf_manifest, workbook_profiles, snippets),
        encoding="utf-8",
    )

    print(f"Selected targets: {len(targets)}")
    print(f"PDFs processed: {len(pdf_manifest)}")
    print(f"Workbook profiles: {len(workbook_profiles)}")
    print(f"Snippets: {len(snippets)}")
    print(f"Report: {query_paths.search_surface_report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
