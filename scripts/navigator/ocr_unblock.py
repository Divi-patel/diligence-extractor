from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable, Iterable

import search_surface
from output_layout import (
    NavigatorOutputLayout,
    first_existing,
    legacy_pdf_native_manifest,
    legacy_snippets,
)


OCR_STATUSES = {"blocked_on_ocr", "failed"}
OCR_SNIPPET_STATUSES = {"ocr_converted", "ocr_converted_review", "ocr_cached"}


@dataclass
class OcrRunResult:
    target: dict[str, Any]
    source_phase2_status: str
    ocr_status: str
    priority_group: int | None
    priority_label: str | None
    model_mappings: list[str]
    selection_reasons: list[str]
    triage: dict[str, Any] | None
    converted_path: str | None
    page_count: int
    backend: str
    duration_sec: float
    exit_code: int | None
    stderr_excerpt: str
    validate: dict[str, Any] | None
    run_timestamp: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return search_surface.load_jsonl(path)


def write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    search_surface.write_jsonl(path, rows)


def classify_ocr_target(entry: dict[str, Any]) -> tuple[int | None, str | None, list[str], list[str]]:
    target = entry.get("target") or {}
    text = " ".join(
        str(value or "")
        for value in [
            target.get("original_path"),
            target.get("local_path"),
            target.get("name"),
            " ".join(target.get("topic_tags") or []),
            " ".join(target.get("reason_codes") or []),
        ]
    ).lower()
    reasons: list[str] = []
    mappings: list[str] = []

    if "naes o&m agreement" in text or ("naes" in text and ("o&m" in text or "oma" in text)):
        reasons.append("naes_om_agreement")
        mappings.extend(["ltsa_terms.yaml", "capability_envelope.d2.ltsa_related_constraints"])
        return 1, "NAES O&M agreements", mappings, reasons

    if any(term in text for term in ["delphi", " esa", "/esa", "exhibit j to esa", "steam", "dhts", "host"]):
        reasons.append("steam_host_or_esa")
        mappings.extend([
            "capability_envelope.d2.steam_host_status_post_2024",
            "capability_envelope.d2.active_steam_offtake_contract_terms",
        ])
        return 2, "steam-host / ESA / GM context", mappings, reasons

    if any(term in text for term in ["cces", "cci", " csa", "/csa", " ema", "/ema", "isda", "energy management"]):
        reasons.append("cci_cces_commercial_context")
        mappings.extend(["ltsa_terms.yaml.contract_metadata", "capability_envelope.d2.commercial_context"])
        return 3, "CCI/CCES commercial context", mappings, reasons

    if any(term in text for term in ["trial balance", "monthly tb", "naes invoice", "cci invoice", "fixed fee", " eoh"]):
        reasons.append("financial_evidence")
        mappings.extend(["ltsa_terms.yaml.fixed_fee", "ltsa_terms.yaml.eoh_reserve", "ltsa_terms.yaml.inspection_costs"])
        return 4, "trial-balance / invoice evidence", mappings, reasons

    if any(term in text for term in ["hgp", "hot gas", "major inspection", " major.pdf", "combustion inspection", "outage report", "event report"]):
        reasons.append("major_maintenance")
        mappings.extend(["ltsa_terms.yaml.inspection_ci", "ltsa_terms.yaml.inspection_mi", "capability_envelope.d2.ltsa_related_constraints"])
        return 5, "HGP / major-maintenance evidence", mappings, reasons

    if any(term in text for term in ["icap", "ucap", "dmnc", "capacity commitment"]):
        reasons.append("icap_dmnc")
        mappings.extend(["capability_envelope.d2.icap_commitment_letters"])
        return 6, "ICAP / DMNC evidence", mappings, reasons

    section = search_surface.top_section(target.get("original_path"))
    if section == "Commercial Agreements":
        reasons.append("commercial_context")
        mappings.extend(["ltsa_terms.yaml.contract_metadata", "capability_envelope.d2.commercial_context"])
        return 7, "other commercial context", mappings, reasons

    return None, None, [], []


def select_ocr_targets(
    phase2_manifest: list[dict[str, Any]],
    *,
    max_pages_per_doc: int,
    max_total_pages: int,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    candidates: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []

    for entry in phase2_manifest:
        status = entry.get("extraction_status")
        target = entry.get("target") or {}
        if status not in OCR_STATUSES:
            continue
        if str(target.get("extension") or "").lower() != ".pdf":
            continue
        if status == "needs_decrypt":
            continue

        priority_group, priority_label, mappings, reasons = classify_ocr_target(entry)
        if priority_group is None:
            skipped.append(make_skip_entry(entry, "not_in_target_scope", None, None, [], []))
            continue

        triage = entry.get("triage") or {}
        page_count = int(triage.get("page_count") or 0)
        row = dict(entry)
        row["priority_group"] = priority_group
        row["priority_label"] = priority_label
        row["model_mappings"] = sorted(set(mappings))
        row["selection_reasons"] = reasons
        row["page_count"] = page_count
        candidates.append(row)

    candidates.sort(
        key=lambda row: (
            row["priority_group"],
            int((row.get("target") or {}).get("rank") or 999999),
            row["page_count"],
            str((row.get("target") or {}).get("original_path") or ""),
        )
    )

    selected: list[dict[str, Any]] = []
    total_pages = 0
    for row in candidates:
        page_count = int(row.get("page_count") or 0)
        if max_pages_per_doc and page_count > max_pages_per_doc:
            skipped.append(
                make_skip_entry(
                    row,
                    "skipped_page_limit",
                    row["priority_group"],
                    row["priority_label"],
                    row["model_mappings"],
                    row["selection_reasons"],
                )
            )
            continue
        if max_total_pages and total_pages + page_count > max_total_pages:
            skipped.append(
                make_skip_entry(
                    row,
                    "skipped_total_page_budget",
                    row["priority_group"],
                    row["priority_label"],
                    row["model_mappings"],
                    row["selection_reasons"],
                )
            )
            continue
        selected.append(row)
        total_pages += page_count

    return selected, skipped


def make_skip_entry(
    entry: dict[str, Any],
    status: str,
    priority_group: int | None,
    priority_label: str | None,
    mappings: list[str],
    reasons: list[str],
) -> dict[str, Any]:
    triage = entry.get("triage") or {}
    return OcrRunResult(
        target=entry.get("target") or {},
        source_phase2_status=str(entry.get("extraction_status") or ""),
        ocr_status=status,
        priority_group=priority_group,
        priority_label=priority_label,
        model_mappings=sorted(set(mappings)),
        selection_reasons=list(reasons),
        triage=triage,
        converted_path=None,
        page_count=int(triage.get("page_count") or entry.get("page_count") or 0),
        backend="not_run",
        duration_sec=0.0,
        exit_code=None,
        stderr_excerpt="",
        validate=None,
        run_timestamp=now_utc(),
    ).to_dict()


def now_utc() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def safe_stem(target: dict[str, Any], index: int) -> str:
    return search_surface.safe_stem(target, index)


def run_docling_ocr(
    pdf_path: Path,
    out_dir: Path,
    stem: str,
    *,
    engine: str,
    device: str,
    timeout_sec: int,
) -> tuple[int, str, Path | None, float, list[str]]:
    tmp_dir = out_dir / "_tmp" / stem
    tmp_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_md = out_dir / f"{stem}.md"
    cmd = [
        sys.executable,
        "-m",
        "docling.cli.main",
        str(pdf_path),
        "--to",
        "md",
        "--output",
        str(tmp_dir),
        "--ocr",
        "--ocr-engine",
        engine,
        "--image-export-mode",
        "placeholder",
        "--device",
        device,
    ]
    env = os.environ.copy()
    env.setdefault("DOCLING_DEVICE", device)
    start = time.time()
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_sec, env=env)
    duration = round(time.time() - start, 2)
    produced = tmp_dir / f"{pdf_path.stem}.md"
    if produced.exists():
        produced.replace(out_md)
    return proc.returncode, compact_stderr(proc.stderr), out_md if out_md.exists() else None, duration, cmd


def compact_stderr(stderr: str, limit: int = 700) -> str:
    lines = [line.strip() for line in stderr.splitlines() if line.strip()]
    tail = "\n".join(lines[-8:])
    return tail[-limit:]


OcrRunner = Callable[[Path, Path, str], tuple[int, str, Path | None, float, list[str]]]


def process_ocr_targets(
    asset: str,
    query: str,
    selected: list[dict[str, Any]],
    skipped: list[dict[str, Any]],
    ocr_out_dir: Path,
    *,
    runner: OcrRunner,
    force: bool = False,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    scripts_pdf = Path(__file__).resolve().parents[1] / "pdf"
    sys.path.insert(0, str(scripts_pdf))
    from validate import validate

    manifest: list[dict[str, Any]] = list(skipped)
    snippets: list[dict[str, Any]] = []

    for idx, row in enumerate(selected, start=1):
        target = row["target"]
        triage = row.get("triage") or {}
        local_path = Path(str(target["local_path"]))
        stem = safe_stem(target, idx)
        out_md = ocr_out_dir / f"{stem}.md"
        run_timestamp = now_utc()
        exit_code: int | None = None
        stderr_excerpt = ""
        duration = 0.0
        command: list[str] = []

        if out_md.exists() and not force:
            converted_path = out_md.as_posix()
            ocr_status = "ocr_cached"
        else:
            try:
                exit_code, stderr_excerpt, produced_path, duration, command = runner(local_path, ocr_out_dir, stem)
            except subprocess.TimeoutExpired as exc:
                produced_path = None
                exit_code = None
                stderr_excerpt = f"timeout after {exc.timeout} seconds"
                duration = float(exc.timeout or 0)
            converted_path = produced_path.as_posix() if produced_path else None
            ocr_status = "ocr_failed"

        validate_result = None
        if converted_path and Path(converted_path).exists():
            triage_obj = make_triage_result(triage)
            validate_result = validate(Path(converted_path), triage_obj)
            ocr_status = "ocr_converted" if validate_result.passed else "ocr_converted_review"
            text = Path(converted_path).read_text(encoding="utf-8", errors="replace")
            snippets.extend(
                search_surface.extract_text_snippets(
                    text,
                    asset=asset,
                    query=query,
                    source=target,
                    converted_path=converted_path,
                    extraction_status=ocr_status,
                    max_per_family=20,
                )
            )

        manifest.append(
            OcrRunResult(
                target=target,
                source_phase2_status=str(row.get("extraction_status") or ""),
                ocr_status=ocr_status,
                priority_group=row.get("priority_group"),
                priority_label=row.get("priority_label"),
                model_mappings=row.get("model_mappings") or [],
                selection_reasons=row.get("selection_reasons") or [],
                triage=triage,
                converted_path=converted_path,
                page_count=int(row.get("page_count") or triage.get("page_count") or 0),
                backend="docling_rapidocr_cpu",
                duration_sec=duration,
                exit_code=exit_code,
                stderr_excerpt=stderr_excerpt,
                validate=validate_result.to_dict() if validate_result else None,
                run_timestamp=run_timestamp,
            ).to_dict()
        )

    manifest.sort(
        key=lambda item: (
            item["priority_group"] if item["priority_group"] is not None else 999,
            int((item.get("target") or {}).get("rank") or 999999),
            str((item.get("target") or {}).get("original_path") or ""),
        )
    )
    return manifest, snippets


def make_triage_result(triage: dict[str, Any]):
    scripts_pdf = Path(__file__).resolve().parents[1] / "pdf"
    sys.path.insert(0, str(scripts_pdf))
    from triage import TriageResult

    return TriageResult(
        source_pdf=str(triage.get("source_pdf") or ""),
        page_count=int(triage.get("page_count") or 0),
        scanned=bool(triage.get("scanned")),
        doc_class=str(triage.get("doc_class") or "unknown"),
        encrypted=bool(triage.get("encrypted")),
        has_watermark=bool(triage.get("has_watermark")),
        page1_text_length=int(triage.get("page1_text_length") or 0),
    )


def merge_ocr_snippets(existing: list[dict[str, Any]], ocr_snippets: list[dict[str, Any]], ocr_out_dir: Path) -> list[dict[str, Any]]:
    prefix = ocr_out_dir.as_posix().rstrip("/") + "/"
    retained = [
        snippet
        for snippet in existing
        if not (
            snippet.get("extraction_status") in OCR_SNIPPET_STATUSES
            or str(snippet.get("converted_path") or "").startswith(prefix)
        )
    ]
    return retained + ocr_snippets


def render_ocr_report(
    asset: str,
    query: str,
    manifest: list[dict[str, Any]],
    snippets: list[dict[str, Any]],
    *,
    max_pages_per_doc: int,
    max_total_pages: int,
) -> str:
    statuses = Counter(row["ocr_status"] for row in manifest)
    priorities = Counter(row.get("priority_label") or "not targeted" for row in manifest)
    snippet_families = Counter(snippet["keyword_family"] for snippet in snippets)
    mappings: dict[str, Counter[str]] = defaultdict(Counter)
    for row in manifest:
        for mapping in row.get("model_mappings") or ["unmapped"]:
            mappings[mapping][row["ocr_status"]] += 1

    lines = [
        f"# {asset} {query.upper()} OCR Unblock Report",
        "",
        f"> Generated: {now_utc()}",
        "",
        "## Boundary",
        "",
        "This is Phase 3 targeted OCR, not an LTSA conclusion. It unblocks selected scanned or failed Phase 2 candidates so Phase 4 can assess contract terms and model-facing evidence.",
        "",
        "## Run Budget",
        "",
        f"- Max pages per document: {max_pages_per_doc or 'unlimited'}",
        f"- Max total OCR pages: {max_total_pages or 'unlimited'}",
        "",
        "## OCR Status",
        "",
        "| Status | Files |",
        "|---|---:|",
    ]
    for status, count in statuses.most_common():
        lines.append(f"| `{status}` | {count:,} |")

    lines.extend(["", "## Target Groups", "", "| Group | Files |", "|---|---:|"])
    for label, count in priorities.most_common():
        lines.append(f"| {label} | {count:,} |")

    lines.extend(["", "## Model-Facing Coverage", "", "| Mapping | Files by status |", "|---|---|"])
    for mapping, status_counts in sorted(mappings.items()):
        status_text = ", ".join(f"`{status}` {count}" for status, count in status_counts.most_common())
        lines.append(f"| `{mapping}` | {status_text} |")

    lines.extend(["", "## OCR Snippet Families", "", "| Family | Snippets |", "|---|---:|"])
    for family, count in snippet_families.most_common():
        lines.append(f"| `{family}` | {count:,} |")

    lines.extend(["", "## Converted Or Reviewable Documents", "", "| Status | Seller ID | Pages | Source | Output |", "|---|---|---:|---|---|"])
    for row in [item for item in manifest if item["ocr_status"] in {"ocr_converted", "ocr_converted_review", "ocr_cached"}]:
        target = row["target"]
        lines.append(
            f"| `{row['ocr_status']}` | {target.get('seller_index') or ''} | {row.get('page_count') or 0} | "
            f"`{target.get('original_path') or target.get('local_path')}` | `{row.get('converted_path') or ''}` |"
        )

    lines.extend(["", "## Still Blocked Or Skipped", "", "| Status | Seller ID | Pages | Source | Reason |", "|---|---|---:|---|---|"])
    for row in [item for item in manifest if item["ocr_status"] not in {"ocr_converted", "ocr_converted_review", "ocr_cached"}]:
        target = row["target"]
        reason = row.get("stderr_excerpt") or ", ".join(row.get("selection_reasons") or [])
        lines.append(
            f"| `{row['ocr_status']}` | {target.get('seller_index') or ''} | {row.get('page_count') or 0} | "
            f"`{target.get('original_path') or target.get('local_path')}` | {reason[:300]} |"
        )

    lines.extend(["", "## Top OCR Snippets", ""])
    by_family: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for snippet in snippets:
        by_family[snippet["keyword_family"]].append(snippet)
    for family in search_surface.KEYWORD_FAMILIES:
        family_snippets = by_family.get(family) or []
        if not family_snippets:
            continue
        lines.extend([f"### `{family}`", ""])
        for snippet in family_snippets[:8]:
            source = snippet.get("original_path") or snippet.get("local_path")
            text = snippet["snippet_text"].replace("\n", " ")
            lines.append(f"- `{source}`: {text[:500]}")
        lines.append("")

    lines.extend([
        "## Next Actions",
        "",
        "- Use the OCRed NAES/O&M and commercial snippets in Phase 4 contract assessment.",
        "- Keep page-budget-skipped high-page-count files in the open queue; raise OCR budget only when they are needed for a model-facing gap.",
        "- Do not update `gt_models` from this report alone; this is an unblock/search artifact, not reviewed fact evidence.",
        "",
    ])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run targeted OCR on blocked Phase 2 navigator candidates")
    parser.add_argument("asset", help="Asset folder name, e.g. lockport")
    parser.add_argument("--query", default="ltsa", choices=["ltsa"], help="Named query to unblock")
    parser.add_argument("--scope", default="targeted", choices=["targeted"], help="OCR selection scope")
    parser.add_argument("--out", type=Path, required=True, help="Asset output root, e.g. outputs/lockport")
    parser.add_argument("--ocr-engine", default="rapidocr", help="Docling OCR engine")
    parser.add_argument("--device", default="cpu", help="Docling accelerator device; cpu avoids current MPS float64 failures")
    parser.add_argument("--max-pages-per-doc", type=int, default=80, help="Skip larger docs unless explicitly raised")
    parser.add_argument("--max-total-pages", type=int, default=300, help="Stop selecting OCR targets after this page budget")
    parser.add_argument("--timeout-sec", type=int, default=1200, help="Timeout per OCR document")
    parser.add_argument("--force", action="store_true", help="Re-run OCR even when cached markdown exists")
    args = parser.parse_args()

    layout = NavigatorOutputLayout(args.out)
    query_paths = layout.query(args.query)
    phase2_manifest_path = first_existing(
        query_paths.pdf_native_manifest,
        legacy_pdf_native_manifest(args.out, args.query),
    )
    if not phase2_manifest_path.exists():
        raise FileNotFoundError(f"Missing Phase 2 PDF manifest: {phase2_manifest_path}")

    phase2_manifest = load_json(phase2_manifest_path)
    selected, skipped = select_ocr_targets(
        phase2_manifest,
        max_pages_per_doc=args.max_pages_per_doc,
        max_total_pages=args.max_total_pages,
    )

    ocr_out_dir = query_paths.pdf_ocr_dir
    runner = lambda pdf_path, out_dir, stem: run_docling_ocr(
        pdf_path,
        out_dir,
        stem,
        engine=args.ocr_engine,
        device=args.device,
        timeout_sec=args.timeout_sec,
    )
    manifest, ocr_snippets = process_ocr_targets(
        args.asset,
        args.query,
        selected,
        skipped,
        ocr_out_dir,
        runner=runner,
        force=args.force,
    )

    query_paths.ocr_dir.mkdir(parents=True, exist_ok=True)
    query_paths.search_index_dir.mkdir(parents=True, exist_ok=True)
    ocr_out_dir.mkdir(parents=True, exist_ok=True)

    existing_snippets = read_jsonl(first_existing(query_paths.snippets_jsonl, legacy_snippets(args.out)))
    merged_snippets = merge_ocr_snippets(existing_snippets, ocr_snippets, ocr_out_dir)

    query_paths.pdf_ocr_manifest.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    write_jsonl(query_paths.ocr_targets_jsonl, [row for row in manifest if row["ocr_status"] not in {"not_in_target_scope"}])
    write_jsonl(query_paths.snippets_jsonl, merged_snippets)
    write_jsonl(query_paths.ocr_snippets_jsonl, ocr_snippets)
    query_paths.snippet_summary_md.write_text(
        search_surface.render_snippet_summary(args.asset, args.query, merged_snippets),
        encoding="utf-8",
    )
    query_paths.ocr_unblock_report.write_text(
        render_ocr_report(
            args.asset,
            args.query,
            manifest,
            ocr_snippets,
            max_pages_per_doc=args.max_pages_per_doc,
            max_total_pages=args.max_total_pages,
        ),
        encoding="utf-8",
    )

    statuses = Counter(row["ocr_status"] for row in manifest)
    print(f"Selected OCR targets: {len(selected)}")
    print(f"Skipped/report-only targets: {len(skipped)}")
    print(f"OCR snippets: {len(ocr_snippets)}")
    print(f"OCR status: {dict(statuses)}")
    print(f"Report: {query_paths.ocr_unblock_report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
