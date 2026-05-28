from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from output_layout import NavigatorOutputLayout


EXPECTED_INDEX_COLUMNS = ("Kind", "Index", "Name", "Original Path", "Updated Path")
IGNORED_FILENAMES = {".DS_Store"}

LOCAL_NUMERIC_PREFIX_RE = re.compile(r"^\d+(?:\.\d+)+\s+")

SOURCE_CLASS_RULES: list[tuple[str, re.Pattern[str], float]] = [
    ("commercial_agreement", re.compile(r"commercial agreements?|agreement|amendment|isda|ema|csa|guarantee|lgia", re.I), 0.88),
    ("financial_statement", re.compile(r"financial statements?|audited fs|trial balance|monthly cci invoice|monthly unaudited|invoice", re.I), 0.84),
    ("operating_report", re.compile(r"o&m reports?|monthly operating|monthly report|mOR\b|run times|daily logs", re.I), 0.84),
    ("maintenance_report", re.compile(r"maintenance|inspection|hgp|hot gas|major|outage report|transformer|veracity|naes", re.I), 0.82),
    ("environmental", re.compile(r"environmental|dmr|cems|air compliance|greenhouse|nov|title v|wastewater|cbs", re.I), 0.82),
    ("real_estate", re.compile(r"real estate|lease|deed|title|easement|mortgage|option agreement", re.I), 0.80),
    ("market_or_regulatory", re.compile(r"historical ucap|dmnc|gads|nerc|nyiso|ferc|gas price|tax|water invoices", re.I), 0.76),
]

TOPIC_TAG_RULES: list[tuple[str, re.Pattern[str]]] = [
    ("ltsa_direct", re.compile(r"\bltsa\b|long[- ]?term service|contractual service|oem service|turbine service", re.I)),
    ("service_om", re.compile(r"o&m agreements?|\boma\b|operations? and maintenance|operating and maintenance|maintenance agreement|naes", re.I)),
    ("financial_evidence", re.compile(r"trial balance|invoice|monthly tb|fixed fee|\beoh\b|equivalent operating hours|monthly cci", re.I)),
    ("major_maintenance", re.compile(r"\bhgp\b|hot gas path|hot gas|major inspection|combustion inspection|\bmajor\b|outage report", re.I)),
    ("commercial_context", re.compile(r"\bcsa\b|\bema\b|isda|energy management|guarantee", re.I)),
    ("mor", re.compile(r"monthly operating|monthly report|mOR\b", re.I)),
    ("gads", re.compile(r"\bgads\b|forced outage|eford", re.I)),
    ("dmnc_ucap", re.compile(r"\bdmnc\b|\bucap\b|icap|pmpc", re.I)),
    ("environmental", re.compile(r"\bdmr\b|\bcems\b|title v|air compliance|greenhouse|wastewater|nov", re.I)),
]

LTSA_TAG_WEIGHTS = {
    "ltsa_direct": 120,
    "service_om": 70,
    "financial_evidence": 25,
    "major_maintenance": 35,
    "commercial_context": 25,
}


@dataclass(frozen=True)
class SellerIndexRow:
    seller_kind: str
    seller_index: str | None
    name: str
    original_path: str | None
    updated_path: str | None


def strip_local_numeric_prefix(value: str) -> str:
    """Remove local data-room numbering prefixes without stripping seller filename numbers."""
    return LOCAL_NUMERIC_PREFIX_RE.sub("", value).strip()


def normalize_text(value: str | None) -> str:
    return str(value or "").strip().casefold()


def normalize_local_path_parts(asset_root: Path, path: Path) -> tuple[str, ...]:
    return tuple(normalize_text(strip_local_numeric_prefix(part)) for part in path.relative_to(asset_root).parts)


def normalize_seller_path_parts(original_path: str | None) -> tuple[str, ...]:
    return tuple(normalize_text(part) for part in str(original_path or "").split("/") if part)


def parse_seller_index(index_path: Path) -> tuple[list[SellerIndexRow], list[SellerIndexRow]]:
    workbook = load_workbook(index_path, read_only=True, data_only=True)
    if "Index" not in workbook.sheetnames:
        raise ValueError(f"Seller index {index_path} does not contain sheet 'Index'")

    sheet = workbook["Index"]
    rows = sheet.iter_rows(values_only=True)
    try:
        header = [str(value).strip() if value is not None else "" for value in next(rows)]
    except StopIteration as exc:
        raise ValueError(f"Seller index {index_path} is empty") from exc

    missing = [column for column in EXPECTED_INDEX_COLUMNS if column not in header]
    if missing:
        raise ValueError(f"Seller index {index_path} missing columns: {missing}")

    col_idx = {column: header.index(column) for column in EXPECTED_INDEX_COLUMNS}
    files: list[SellerIndexRow] = []
    folders: list[SellerIndexRow] = []

    for raw in rows:
        kind = str(raw[col_idx["Kind"]] or "").strip().upper()
        if not kind:
            continue
        row = SellerIndexRow(
            seller_kind=kind,
            seller_index=_cell_str(raw[col_idx["Index"]]),
            name=str(raw[col_idx["Name"]] or "").strip(),
            original_path=_cell_str(raw[col_idx["Original Path"]]),
            updated_path=_cell_str(raw[col_idx["Updated Path"]]),
        )
        if row.seller_kind == "FILE":
            files.append(row)
        elif row.seller_kind == "FOLDER":
            folders.append(row)

    return files, folders


def _cell_str(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    return text


def find_seller_index(asset_root: Path) -> Path | None:
    matches = sorted(asset_root.glob("index-*.xlsx"))
    return matches[0] if matches else None


def iter_asset_files(asset_root: Path) -> list[Path]:
    files: list[Path] = []
    for path in sorted(asset_root.rglob("*")):
        if not path.is_file():
            continue
        if path.name in IGNORED_FILENAMES:
            continue
        if path.parent == asset_root and path.name.startswith("index-") and path.suffix.lower() == ".xlsx":
            continue
        files.append(path)
    return files


def build_local_file_map(asset_root: Path) -> dict[tuple[str, ...], Path]:
    local_map: dict[tuple[str, ...], Path] = {}
    duplicates: dict[tuple[str, ...], list[Path]] = {}
    for path in iter_asset_files(asset_root):
        key = normalize_local_path_parts(asset_root, path)
        if key in local_map:
            duplicates.setdefault(key, [local_map[key]]).append(path)
            continue
        local_map[key] = path
    if duplicates:
        dupes = {"/".join(key): [str(path) for path in paths] for key, paths in duplicates.items()}
        raise ValueError(f"Duplicate normalized local paths under {asset_root}: {dupes}")
    return local_map


def build_catalog(asset: str, data_root: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    asset_root = data_root / asset
    if not asset_root.exists():
        raise FileNotFoundError(f"Asset data root does not exist: {asset_root}")

    run_timestamp = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    index_path = find_seller_index(asset_root)
    records: list[dict[str, Any]]
    folder_count = 0

    if index_path:
        seller_files, seller_folders = parse_seller_index(index_path)
        folder_count = len(seller_folders)
        local_map = build_local_file_map(asset_root)
        records = [_record_from_seller_row(asset, asset_root, row, local_map) for row in seller_files]
    else:
        records = [_record_from_filesystem(asset, asset_root, path) for path in iter_asset_files(asset_root)]

    for record in records:
        source_class, confidence, tags = classify_record(record)
        record["source_class"] = source_class
        record["topic_tags"] = tags
        record["classification_confidence"] = confidence

    summary = build_summary(asset, asset_root, records, folder_count, index_path, run_timestamp)
    return records, summary


def _record_from_seller_row(
    asset: str,
    asset_root: Path,
    row: SellerIndexRow,
    local_map: dict[tuple[str, ...], Path],
) -> dict[str, Any]:
    key = normalize_seller_path_parts(row.original_path)
    local_path = local_map.get(key)
    match_status = "matched" if local_path else "missing_local_file"
    if local_path is None:
        size_bytes = None
        extension = Path(row.name).suffix.lower()
        folder_path = _folder_from_seller_path(row.original_path)
    else:
        size_bytes = local_path.stat().st_size
        extension = local_path.suffix.lower()
        folder_path = _folder_from_local_path(asset_root, local_path)

    return {
        "asset": asset,
        "seller_kind": row.seller_kind,
        "seller_index": row.seller_index,
        "name": row.name,
        "original_path": row.original_path,
        "updated_path": row.updated_path,
        "local_path": local_path.as_posix() if local_path else None,
        "extension": extension,
        "size_bytes": size_bytes,
        "top_section": infer_top_section(row.original_path, local_path, asset_root),
        "folder_path": folder_path,
        "source_class": None,
        "topic_tags": [],
        "classification_confidence": 0.0,
        "match_status": match_status,
    }


def _record_from_filesystem(asset: str, asset_root: Path, path: Path) -> dict[str, Any]:
    return {
        "asset": asset,
        "seller_kind": None,
        "seller_index": None,
        "name": strip_local_numeric_prefix(path.name),
        "original_path": None,
        "updated_path": None,
        "local_path": path.as_posix(),
        "extension": path.suffix.lower(),
        "size_bytes": path.stat().st_size,
        "top_section": infer_top_section(None, path, asset_root),
        "folder_path": _folder_from_local_path(asset_root, path),
        "source_class": None,
        "topic_tags": [],
        "classification_confidence": 0.0,
        "match_status": "filesystem_only",
    }


def _folder_from_seller_path(original_path: str | None) -> str | None:
    if not original_path:
        return None
    parts = [part for part in original_path.split("/") if part]
    return "/".join(parts[:-1]) if len(parts) > 1 else None


def _folder_from_local_path(asset_root: Path, path: Path) -> str:
    parts = [strip_local_numeric_prefix(part) for part in path.relative_to(asset_root).parent.parts]
    return "/".join(parts)


def infer_top_section(original_path: str | None, local_path: Path | None, asset_root: Path) -> str | None:
    if original_path:
        parts = [part for part in original_path.split("/") if part]
        if len(parts) >= 2:
            return parts[1]
        if parts:
            return parts[0]
    if local_path:
        parts = [strip_local_numeric_prefix(part) for part in local_path.relative_to(asset_root).parts]
        if len(parts) >= 2:
            return parts[1]
        if parts:
            return parts[0]
    return None


def classify_record(record: dict[str, Any]) -> tuple[str, float, list[str]]:
    haystack = " ".join(
        str(record.get(key) or "")
        for key in ("name", "original_path", "updated_path", "folder_path", "top_section")
    )

    source_class = "unknown"
    confidence = 0.20
    for candidate_class, pattern, candidate_confidence in SOURCE_CLASS_RULES:
        if pattern.search(haystack):
            source_class = candidate_class
            confidence = candidate_confidence
            break

    tags = [tag for tag, pattern in TOPIC_TAG_RULES if pattern.search(haystack)]
    if tags and source_class == "unknown":
        source_class = "candidate_evidence"
        confidence = 0.55
    elif tags:
        confidence = min(0.98, confidence + 0.04)

    return source_class, round(confidence, 2), tags


def build_summary(
    asset: str,
    asset_root: Path,
    records: list[dict[str, Any]],
    seller_folder_count: int,
    index_path: Path | None,
    run_timestamp: str,
) -> dict[str, Any]:
    file_count = len(records)
    matched_count = sum(1 for record in records if record["match_status"] == "matched")
    size_bytes = sum(record["size_bytes"] or 0 for record in records)
    return {
        "asset": asset,
        "asset_root": asset_root.as_posix(),
        "run_timestamp": run_timestamp,
        "seller_index_path": index_path.as_posix() if index_path else None,
        "seller_folder_count": seller_folder_count,
        "file_count": file_count,
        "matched_file_count": matched_count,
        "match_rate": round(matched_count / file_count, 6) if file_count else None,
        "total_size_bytes": size_bytes,
        "extensions": dict(Counter(record["extension"] or "<none>" for record in records).most_common()),
        "top_sections": dict(Counter(record["top_section"] or "<none>" for record in records).most_common()),
        "source_classes": dict(Counter(record["source_class"] for record in records).most_common()),
        "topic_tags": dict(Counter(tag for record in records for tag in record["topic_tags"]).most_common()),
        "match_status": dict(Counter(record["match_status"] for record in records).most_common()),
    }


def rank_ltsa_candidates(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    for record in records:
        tags = set(record.get("topic_tags") or [])
        score = sum(LTSA_TAG_WEIGHTS.get(tag, 0) for tag in tags)
        if record.get("top_section") == "Commercial Agreements":
            score += 25
        if record.get("top_section") == "Financial Statements":
            score += 12
        if record.get("top_section") == "O&M Reports":
            score += 10
        if record.get("source_class") == "commercial_agreement":
            score += 15
        if record.get("source_class") == "maintenance_report":
            score += 6
        if score <= 0:
            continue
        reason_codes = [tag for tag in LTSA_TAG_WEIGHTS if tag in tags]
        if record.get("top_section"):
            reason_codes.append(f"section:{record['top_section']}")
        candidates.append(
            {
                "rank": 0,
                "score": score,
                "seller_index": record.get("seller_index"),
                "name": record.get("name"),
                "original_path": record.get("original_path"),
                "local_path": record.get("local_path"),
                "extension": record.get("extension"),
                "source_class": record.get("source_class"),
                "topic_tags": record.get("topic_tags"),
                "reason_codes": reason_codes,
                "match_status": record.get("match_status"),
            }
        )

    candidates.sort(key=lambda item: (-item["score"], str(item["original_path"] or item["local_path"] or "")))
    for idx, candidate in enumerate(candidates, start=1):
        candidate["rank"] = idx
    return candidates


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True) + "\n")


def write_outputs(asset: str, out_root: Path, records: list[dict[str, Any]], summary: dict[str, Any]) -> None:
    layout = NavigatorOutputLayout(out_root)
    query_paths = layout.query("ltsa")
    layout.catalog_dir.mkdir(parents=True, exist_ok=True)
    query_paths.candidates_dir.mkdir(parents=True, exist_ok=True)

    write_jsonl(layout.catalog_files_jsonl, records)
    layout.catalog_summary_json.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    candidates = rank_ltsa_candidates(records)
    write_jsonl(query_paths.candidates_jsonl, candidates)
    layout.navigation_md.write_text(render_navigation(asset, records, summary, candidates), encoding="utf-8")
    query_paths.candidates_md.write_text(render_ltsa_candidates(asset, summary, candidates), encoding="utf-8")


def render_navigation(
    asset: str,
    records: list[dict[str, Any]],
    summary: dict[str, Any],
    candidates: list[dict[str, Any]],
) -> str:
    lines = [
        f"# {asset} Data Room Navigation",
        "",
        f"> Generated: {summary['run_timestamp']}",
        f"> Seller index: `{summary['seller_index_path']}`",
        "",
        "## Summary",
        "",
        f"- Files cataloged: {summary['file_count']:,}",
        f"- Seller folders: {summary['seller_folder_count']:,}",
        f"- Matched local files: {summary['matched_file_count']:,} ({summary['match_rate']:.1%})",
        f"- Total size: {_format_bytes(summary['total_size_bytes'])}",
        "",
        "## Top Sections",
        "",
        "| Section | Files |",
        "|---|---:|",
    ]
    for section, count in summary["top_sections"].items():
        lines.append(f"| {section} | {count:,} |")

    lines.extend([
        "",
        "## Extensions",
        "",
        "| Extension | Files |",
        "|---|---:|",
    ])
    for extension, count in summary["extensions"].items():
        lines.append(f"| `{extension}` | {count:,} |")

    lines.extend([
        "",
        "## Source Classes",
        "",
        "| Source class | Files |",
        "|---|---:|",
    ])
    for source_class, count in summary["source_classes"].items():
        lines.append(f"| `{source_class}` | {count:,} |")

    lines.extend([
        "",
        "## LTSA / Service Candidate Snapshot",
        "",
        "Metadata-only result. This is a candidate list, not a conclusion about whether an LTSA exists.",
        "",
        "| Rank | Score | Seller ID | Source | Reason codes |",
        "|---:|---:|---|---|---|",
    ])
    for candidate in candidates[:25]:
        source = candidate["original_path"] or candidate["local_path"] or candidate["name"]
        reasons = ", ".join(candidate["reason_codes"])
        lines.append(f"| {candidate['rank']} | {candidate['score']} | {candidate['seller_index'] or ''} | `{source}` | {reasons} |")

    lines.extend([
        "",
        "## Match Status",
        "",
        "| Status | Files |",
        "|---|---:|",
    ])
    for status, count in summary["match_status"].items():
        lines.append(f"| `{status}` | {count:,} |")

    lines.append("")
    return "\n".join(lines)


def render_ltsa_candidates(asset: str, summary: dict[str, Any], candidates: list[dict[str, Any]]) -> str:
    direct = [candidate for candidate in candidates if "ltsa_direct" in candidate["topic_tags"]]
    lines = [
        f"# {asset} LTSA / Service Candidate Report",
        "",
        f"> Generated: {summary['run_timestamp']}",
        "",
        "## Conclusion",
        "",
    ]
    if direct:
        lines.append("Metadata search found direct LTSA-style filename/path hits. These still require content extraction before any contract conclusion.")
    else:
        lines.append("Metadata search found **no direct LTSA filename/path hit** using terms like `LTSA`, `long-term service`, `contractual service`, `OEM service`, or `turbine service`.")
        lines.append("")
        lines.append("This is not evidence that no LTSA exists. Phase 1 only searches metadata; content extraction, OCR, and spreadsheet line-item review are still required.")

    lines.extend([
        "",
        "## Candidate Documents",
        "",
        "| Rank | Score | Seller ID | Source class | Tags | Source |",
        "|---:|---:|---|---|---|---|",
    ])
    for candidate in candidates:
        tags = ", ".join(candidate["topic_tags"])
        source = candidate["original_path"] or candidate["local_path"] or candidate["name"]
        lines.append(
            f"| {candidate['rank']} | {candidate['score']} | {candidate['seller_index'] or ''} | "
            f"`{candidate['source_class']}` | {tags} | `{source}` |"
        )

    lines.extend([
        "",
        "## What This Phase Can And Cannot Say",
        "",
        "- Can say: which files are likely service, O&M, commercial, invoice, trial-balance, or major-maintenance candidates from metadata.",
        "- Cannot say: whether a document's clauses create an LTSA, what the fee terms are, or whether absent metadata means absent contract evidence.",
        "- Next step: run Phase 2 searchable extraction on ranked candidates, then Phase 4 LTSA assessment.",
        "",
    ])
    return "\n".join(lines)


def _format_bytes(size: int) -> str:
    value = float(size)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
        value /= 1024
    return f"{value:.1f} GB"


def main() -> int:
    parser = argparse.ArgumentParser(description="Build data-room inventory and metadata navigation artifacts")
    parser.add_argument("asset", help="Asset folder name under --data-root, e.g. lockport")
    parser.add_argument("--data-root", type=Path, default=Path("data"), help="Root containing asset data folders")
    parser.add_argument("--out", type=Path, required=True, help="Output root for this asset, e.g. outputs/lockport")
    args = parser.parse_args()

    records, summary = build_catalog(args.asset, args.data_root)
    write_outputs(args.asset, args.out, records, summary)

    print(f"Cataloged {summary['file_count']} file(s) for {args.asset}")
    print(f"Seller folders: {summary['seller_folder_count']}")
    print(f"Matched local files: {summary['matched_file_count']} ({summary['match_rate']:.1%})")
    layout = NavigatorOutputLayout(args.out)
    print(f"Navigation: {layout.navigation_md}")
    print(f"LTSA candidates: {layout.query('ltsa').candidates_md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
