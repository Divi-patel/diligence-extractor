from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable

import pdfplumber
import yaml
from openpyxl import load_workbook

import service_structure_assessment as stack
from output_layout import NavigatorOutputLayout, first_existing, legacy_quality_manifest, legacy_snippets


HIGH_RISK_QUALITY_LABELS = {
    "image_heavy_pdf",
    "numeric_integrity_review",
    "orientation_review",
    "signature_or_stamp_image_review",
    "small_ocr_output_review",
    "stamp_or_barcode_review",
    "table_layout_review",
    "visual_artifact_review",
    "watermark_bleed_risk",
    "watermark_only_risk",
}

WORKBOOK_EXTENSIONS = {".xlsx", ".xlsm", ".xls"}
MONEY_RE = re.compile(r"\$?\s*\d{1,3}(?:,\d{3})+(?:\.\d+)?|\$\s*\d+(?:\.\d+)?")
DATE_RE = re.compile(
    r"\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|"
    r"Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{1,2},\s+\d{4}\b"
    r"|\b\d{1,2}/\d{1,2}/\d{2,4}\b"
    r"|\b\d{4}-\d{2}-\d{2}\b"
)
ROW_RE = re.compile(r"\brow\s+(\d+)\s*:", re.I)


@dataclass
class ValidatedFact:
    validation_id: str
    asset: str
    query: str
    fact_id: str
    fact_family: str
    contract_layer: str
    validation_status: str
    model_readiness: str
    candidate_value: str | None
    validated_value: str | None
    recommended_gt_models_status: str
    model_targets: list[str]
    source_validations: list[dict[str, Any]]
    supplemental_validations: list[dict[str, Any]]
    quality_labels: list[str]
    requires_human_review: bool
    review_instructions: str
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


def load_yaml(path: Path) -> Any:
    if not path.exists():
        return {}
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def normalize_text(value: str | None) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def parse_row_number(snippet_text: str | None) -> int | None:
    match = ROW_RE.search(snippet_text or "")
    return int(match.group(1)) if match else None


def extract_candidate_values(text: str | None) -> dict[str, list[str]]:
    clean = normalize_text(text)
    return {
        "amounts": sorted(set(MONEY_RE.findall(clean))),
        "dates": sorted(set(DATE_RE.findall(clean))),
    }


def source_key(ref: dict[str, Any]) -> tuple[Any, ...]:
    return (
        ref.get("seller_id"),
        ref.get("source_type"),
        ref.get("local_path"),
        ref.get("sheet_name"),
        parse_row_number(ref.get("snippet_text")),
        normalize_text(ref.get("snippet_text"))[:160],
    )


def dedupe_refs(refs: Iterable[dict[str, Any]], limit: int = 20) -> list[dict[str, Any]]:
    seen: set[tuple[Any, ...]] = set()
    deduped: list[dict[str, Any]] = []
    for ref in refs:
        key = source_key(ref)
        if key in seen:
            continue
        seen.add(key)
        deduped.append(ref)
        if len(deduped) >= limit:
            break
    return deduped


def workbook_like(ref: dict[str, Any]) -> bool:
    source_type = str(ref.get("source_type") or "").lower()
    ext = Path(str(ref.get("local_path") or "")).suffix.lower()
    return source_type == "workbook" or ext in WORKBOOK_EXTENSIONS


def high_risk_labels(ref: dict[str, Any]) -> list[str]:
    return sorted(set(ref.get("quality_labels") or []) & HIGH_RISK_QUALITY_LABELS)


def cell_value_to_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def validate_workbook_ref(ref: dict[str, Any]) -> dict[str, Any]:
    local_path = Path(str(ref.get("local_path") or ""))
    sheet_name = ref.get("sheet_name")
    row_number = parse_row_number(ref.get("snippet_text"))
    result = base_validation(ref)
    result["validation_method"] = "workbook_row"
    result["sheet_name"] = sheet_name
    result["row_number"] = row_number

    if not local_path.exists():
        result.update(status="source_missing", notes="Workbook path does not exist locally.")
        return result
    if not sheet_name:
        result.update(status="workbook_metadata_only", notes="Snippet did not include a sheet name.")
        return result
    if row_number is None:
        result.update(status="workbook_metadata_only", notes="Snippet did not include a parseable row number.")
        return result

    try:
        workbook = load_workbook(local_path, data_only=True, read_only=True)
        if sheet_name not in workbook.sheetnames:
            result.update(status="sheet_not_found", notes="Workbook exists, but the referenced sheet is missing.")
            return result
        sheet = workbook[sheet_name]
        cells = list(sheet[row_number])
    except Exception as exc:  # pragma: no cover - defensive around malformed workbooks
        result.update(status="workbook_read_error", notes=str(exc))
        return result

    non_empty = [
        {
            "cell": cell.coordinate,
            "value": cell.value,
        }
        for cell in cells
        if cell.value is not None
    ]
    row_text = " | ".join(cell_value_to_text(cell["value"]) for cell in non_empty)
    expected_terms = [str(term) for term in ref.get("matched_terms") or [] if str(term).strip()]
    term_hits = [term for term in expected_terms if term.lower() in row_text.lower()]
    candidate_values = extract_candidate_values(row_text)
    numeric_values = [
        {"cell": cell["cell"], "value": cell["value"]}
        for cell in non_empty
        if isinstance(cell["value"], int | float)
    ]
    status = "validated_from_workbook_row" if row_text and (not expected_terms or term_hits) else "row_found_term_mismatch"
    result.update(
        status=status,
        row_text=row_text[:2000],
        term_hits=term_hits,
        candidate_values=candidate_values,
        numeric_values=numeric_values[:20],
        cell_refs=non_empty[:30],
        notes="Workbook row loaded directly with openpyxl; formulas are data_only cached values.",
    )
    return result


def significant_terms(ref: dict[str, Any]) -> list[str]:
    terms = [str(term).strip() for term in ref.get("matched_terms") or [] if str(term).strip()]
    if terms:
        return terms[:8]
    text = normalize_text(ref.get("snippet_text"))
    words = re.findall(r"\b[A-Za-z][A-Za-z0-9&/-]{3,}\b", text)
    stop = {"confidential", "infrasure", "agreement", "section", "shall", "with", "that", "this"}
    result: list[str] = []
    for word in words:
        if word.lower() in stop:
            continue
        if word not in result:
            result.append(word)
        if len(result) >= 8:
            break
    return result


def page_excerpt(text: str, term: str, radius: int = 260) -> str:
    lowered = text.lower()
    idx = lowered.find(term.lower())
    if idx < 0:
        return normalize_text(text[: radius * 2])
    start = max(0, idx - radius)
    end = min(len(text), idx + len(term) + radius)
    return normalize_text(text[start:end])


def validate_pdf_ref(ref: dict[str, Any]) -> dict[str, Any]:
    result = base_validation(ref)
    result["validation_method"] = "pdf_source_text"
    extraction_status = str(ref.get("extraction_status") or "")
    labels = high_risk_labels(ref)

    if "ocr" in extraction_status or labels:
        result.update(
            status="source_page_review_required",
            quality_labels=labels,
            candidate_values=extract_candidate_values(ref.get("snippet_text")),
            notes="OCR or quality-risk labels prevent automatic source validation.",
        )
        return result

    local_path = Path(str(ref.get("local_path") or ""))
    if not local_path.exists():
        result.update(status="source_missing", notes="PDF path does not exist locally.")
        return result

    terms = significant_terms(ref)
    page_hits: list[dict[str, Any]] = []
    try:
        with pdfplumber.open(local_path) as pdf:
            for page_index, page in enumerate(pdf.pages, start=1):
                text = page.extract_text() or ""
                lowered = text.lower()
                matched = [term for term in terms if term.lower() in lowered]
                if not matched:
                    continue
                page_hits.append(
                    {
                        "page": page_index,
                        "matched_terms": matched,
                        "excerpt": page_excerpt(text, matched[0]),
                    }
                )
                if len(page_hits) >= 5:
                    break
    except Exception as exc:  # pragma: no cover - defensive around malformed PDFs
        result.update(status="pdf_read_error", notes=str(exc))
        return result

    if page_hits:
        result.update(
            status="source_text_verified",
            page_hits=page_hits,
            candidate_values=extract_candidate_values(ref.get("snippet_text")),
            notes="Native PDF text layer contains the matched terms. Page image review is still needed for signatures/stamps or final numeric use.",
        )
    else:
        result.update(
            status="source_text_not_found",
            searched_terms=terms,
            candidate_values=extract_candidate_values(ref.get("snippet_text")),
            notes="Native PDF opened, but terms from the snippet were not found in the text layer.",
        )
    return result


def base_validation(ref: dict[str, Any]) -> dict[str, Any]:
    return {
        "seller_id": ref.get("seller_id"),
        "source_type": ref.get("source_type"),
        "original_path": ref.get("original_path"),
        "local_path": ref.get("local_path"),
        "converted_path": ref.get("converted_path"),
        "extraction_status": ref.get("extraction_status"),
        "keyword_family": ref.get("keyword_family"),
        "matched_terms": ref.get("matched_terms") or [],
        "snippet_text": ref.get("snippet_text"),
        "quality_labels": ref.get("quality_labels") or [],
    }


def validate_source_ref(ref: dict[str, Any]) -> dict[str, Any]:
    if workbook_like(ref):
        return validate_workbook_ref(ref)
    if str(ref.get("source_type") or "").lower() == "pdf" or str(ref.get("local_path") or "").lower().endswith(".pdf"):
        return validate_pdf_ref(ref)
    result = base_validation(ref)
    result.update(
        validation_method="metadata_only",
        status="source_page_review_required",
        candidate_values=extract_candidate_values(ref.get("snippet_text")),
        notes="Source reference lacks a directly readable source type; queue for manual review.",
    )
    return result


def relevant_workbook_snippets(fact_family: str, snippets: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if fact_family not in {"naes_om_fee", "fee_magnitude_sources"}:
        return []
    rows: list[dict[str, Any]] = []
    pattern = re.compile(r"\b(NAES|incentive fee|management fee|fixed fee|trial balance|invoice|accrued)\b", re.I)
    for snippet in snippets:
        if not workbook_like(snippet):
            continue
        text = " ".join(
            [
                str(snippet.get("original_path") or ""),
                str(snippet.get("sheet_name") or ""),
                str(snippet.get("snippet_text") or ""),
            ]
        )
        if pattern.search(text):
            rows.append(snippet)
    rows.sort(key=lambda row: (str(row.get("original_path") or ""), str(row.get("sheet_name") or ""), parse_row_number(row.get("snippet_text")) or 0))
    return dedupe_refs(rows, limit=30)


def aggregate_status(source_validations: list[dict[str, Any]], supplemental_validations: list[dict[str, Any]], fact: dict[str, Any]) -> tuple[str, str, bool]:
    if fact.get("status") in {"not_found_in_current_surface", "not_found_in_current_search_surface"}:
        return "not_found_in_current_surface", "not_model_ready", False

    statuses = Counter(row.get("status") for row in [*source_validations, *supplemental_validations])
    if statuses.get("source_page_review_required") and (
        statuses.get("validated_from_workbook_row") or statuses.get("source_text_verified")
    ):
        return "partially_validated_source_review_remaining", "review_ready_not_model_ready", True
    if statuses.get("validated_from_workbook_row") or statuses.get("source_text_verified"):
        return "source_validated", "review_ready_not_model_ready", False
    if statuses.get("source_page_review_required"):
        return "queued_for_source_page_review", "not_model_ready", True
    if statuses:
        return "needs_review", "not_model_ready", True
    return "no_source_refs", "not_model_ready", True


def recommended_status(validation_status: str, fact: dict[str, Any]) -> str:
    if validation_status == "not_found_in_current_surface":
        return "placeholder_not_found_in_current_surface"
    if validation_status == "source_validated":
        if fact.get("fact_family") in {"commercial_false_positive_context", "major_maintenance_history"}:
            return "candidate_supported_source_verified"
        return "candidate_source_verified_requires_owner_acceptance"
    if validation_status == "partially_validated_source_review_remaining":
        return "placeholder_until_remaining_source_review"
    return "placeholder_until_source_review"


def candidate_value_for_fact(fact: dict[str, Any]) -> str | None:
    values = fact.get("candidate_value")
    if values:
        return str(values)
    snippets = [ref.get("snippet_text") for ref in fact.get("source_refs") or [] if ref.get("snippet_text")]
    if not snippets:
        return None
    extracted = extract_candidate_values(" ".join(snippets))
    parts = []
    if extracted["dates"]:
        parts.append("dates: " + ", ".join(extracted["dates"][:8]))
    if extracted["amounts"]:
        parts.append("amounts: " + ", ".join(extracted["amounts"][:8]))
    return "; ".join(parts) or normalize_text(snippets[0])[:400]


def validated_value_for_status(validation_status: str, source_validations: list[dict[str, Any]], supplemental_validations: list[dict[str, Any]]) -> str | None:
    if validation_status not in {"source_validated", "partially_validated_source_review_remaining"}:
        return None
    workbook_rows = [
        row
        for row in [*source_validations, *supplemental_validations]
        if row.get("status") == "validated_from_workbook_row"
    ]
    if workbook_rows:
        return f"{len(workbook_rows)} workbook row(s) validated; see source_validations for cells and row text."
    pdf_hits = [row for row in source_validations if row.get("status") == "source_text_verified"]
    if pdf_hits:
        return f"{len(pdf_hits)} native PDF source-text reference(s) verified; see page_hits."
    return None


def build_validated_facts(
    asset: str,
    query: str,
    clause_facts: list[dict[str, Any]],
    snippets: list[dict[str, Any]],
) -> list[ValidatedFact]:
    validated: list[ValidatedFact] = []
    for fact in clause_facts:
        refs = dedupe_refs(fact.get("source_refs") or [], limit=18)
        source_validations = [validate_source_ref(ref) for ref in refs]
        supplemental_refs = relevant_workbook_snippets(str(fact.get("fact_family")), snippets)
        supplemental_validations = [validate_source_ref(ref) for ref in supplemental_refs]
        validation_status, model_readiness, requires_review = aggregate_status(source_validations, supplemental_validations, fact)
        labels = sorted(
            set(fact.get("quality_labels") or [])
            | {label for row in source_validations for label in row.get("quality_labels") or []}
            | {label for row in supplemental_validations for label in row.get("quality_labels") or []}
        )
        rec_status = recommended_status(validation_status, fact)
        candidate = candidate_value_for_fact(fact)
        validated_value = validated_value_for_status(validation_status, source_validations, supplemental_validations)
        notes = "Phase 4C validation is conservative: OCR-derived values remain candidates until source-page review."
        if supplemental_validations and fact.get("fact_family") in {"naes_om_fee", "fee_magnitude_sources"}:
            notes += " Supplemental workbook rows were added from the full search index."
        validated.append(
            ValidatedFact(
                validation_id=f"{asset}.{query}.source_validation.{fact.get('fact_family')}",
                asset=asset,
                query=query,
                fact_id=str(fact.get("fact_id") or ""),
                fact_family=str(fact.get("fact_family") or ""),
                contract_layer=str(fact.get("contract_layer") or ""),
                validation_status=validation_status,
                model_readiness=model_readiness,
                candidate_value=candidate,
                validated_value=validated_value,
                recommended_gt_models_status=rec_status,
                model_targets=list(fact.get("model_targets") or []),
                source_validations=source_validations,
                supplemental_validations=supplemental_validations,
                quality_labels=labels,
                requires_human_review=requires_review or bool(set(labels) & HIGH_RISK_QUALITY_LABELS),
                review_instructions=str(fact.get("review_instructions") or ""),
                notes=notes,
            )
        )
    return validated


def build_validation_coverage(
    asset: str,
    query: str,
    validated_facts: list[ValidatedFact],
    snippets: list[dict[str, Any]],
    clause_facts: list[dict[str, Any]],
    quality_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    source_statuses = Counter(
        validation.get("status")
        for fact in validated_facts
        for validation in [*fact.source_validations, *fact.supplemental_validations]
    )
    workbook_rows = {
        (
            validation.get("local_path"),
            validation.get("sheet_name"),
            validation.get("row_number"),
        )
        for fact in validated_facts
        for validation in [*fact.source_validations, *fact.supplemental_validations]
        if validation.get("status") == "validated_from_workbook_row"
    }
    native_pdf_refs = {
        (
            validation.get("local_path"),
            tuple(hit.get("page") for hit in validation.get("page_hits") or []),
        )
        for fact in validated_facts
        for validation in [*fact.source_validations, *fact.supplemental_validations]
        if validation.get("status") == "source_text_verified"
    }
    return {
        "asset": asset,
        "query": query,
        "generated": now_utc(),
        "input_counts": {
            "clause_facts": len(clause_facts),
            "snippets": len(snippets),
            "quality_rows": len(quality_rows),
        },
        "fact_status_counts": Counter(fact.validation_status for fact in validated_facts),
        "model_readiness_counts": Counter(fact.model_readiness for fact in validated_facts),
        "source_validation_status_counts": source_statuses,
        "human_review_required": sum(1 for fact in validated_facts if fact.requires_human_review),
        "workbook_validated_rows": source_statuses.get("validated_from_workbook_row", 0),
        "native_pdf_verified_refs": source_statuses.get("source_text_verified", 0),
        "source_page_review_refs": source_statuses.get("source_page_review_required", 0),
        "unique_workbook_validated_rows": len(workbook_rows),
        "unique_native_pdf_verified_refs": len(native_pdf_refs),
    }


def markdown_escape(value: Any) -> str:
    return str(value if value is not None else "").replace("|", "\\|")


def render_source_review_queue(asset: str, query: str, validated_facts: list[ValidatedFact], coverage: dict[str, Any]) -> str:
    lines = [
        f"# {asset} {query.upper()} Source Validation Queue",
        "",
        f"> Generated: {coverage['generated']}",
        "",
        "## Boundary",
        "",
        "This Phase 4C artifact validates what can be validated from source files without changing `gt_models`. Workbook rows are checked directly with `openpyxl`; native PDF text is checked against the local PDF text layer; OCR-heavy sources remain queued for page-image review.",
        "",
        "A value is still not model-ready until the reviewer accepts the source reference and downstream field mapping.",
        "",
        "## Summary",
        "",
        f"- Clause facts inspected: {coverage['input_counts']['clause_facts']:,}",
        f"- Workbook row validations: {coverage['workbook_validated_rows']:,} ({coverage['unique_workbook_validated_rows']:,} unique rows)",
        f"- Native PDF source-text validations: {coverage['native_pdf_verified_refs']:,} ({coverage['unique_native_pdf_verified_refs']:,} unique source/page sets)",
        f"- Source refs still requiring page review: {coverage['source_page_review_refs']:,}",
        f"- Fact families requiring human review: {coverage['human_review_required']:,}",
        "",
        "## Fact-Level Status",
        "",
        "| Fact family | Layer | Validation status | Model readiness | Review? | Recommended downstream status |",
        "|---|---|---|---|---|---|",
    ]
    for fact in validated_facts:
        review = "yes" if fact.requires_human_review else "no"
        lines.append(
            "| "
            + " | ".join(
                [
                    f"`{fact.fact_family}`",
                    f"`{fact.contract_layer}`",
                    f"`{fact.validation_status}`",
                    f"`{fact.model_readiness}`",
                    review,
                    f"`{fact.recommended_gt_models_status}`",
                ]
            )
            + " |"
        )

    lines.extend(["", "## Source Review Queue", ""])
    for fact in validated_facts:
        lines.extend(
            [
                f"### `{fact.fact_family}`",
                "",
                f"- Validation status: `{fact.validation_status}`",
                f"- Model readiness: `{fact.model_readiness}`",
                f"- Candidate value: {fact.candidate_value or 'None'}",
                f"- Validated value: {fact.validated_value or 'None'}",
                f"- Quality labels: {', '.join(f'`{label}`' for label in fact.quality_labels) or 'None'}",
                f"- Review instruction: {fact.review_instructions or 'None'}",
                "",
                "| Source | Status | Evidence pointer | Notes |",
                "|---|---|---|---|",
            ]
        )
        validations = [*fact.source_validations, *fact.supplemental_validations]
        for row in validations[:12]:
            pointer = row.get("original_path") or row.get("local_path") or row.get("converted_path") or "<unknown>"
            if row.get("sheet_name"):
                pointer += f" :: {row.get('sheet_name')} row {row.get('row_number')}"
            elif row.get("page_hits"):
                pages = ", ".join(str(hit.get("page")) for hit in row["page_hits"])
                pointer += f" :: page(s) {pages}"
            notes = row.get("notes") or ""
            lines.append(
                f"| {markdown_escape(pointer)} | `{row.get('status')}` | `{row.get('validation_method')}` | {markdown_escape(notes)} |"
            )
        if len(validations) > 12:
            lines.append(f"| ... | ... | ... | {len(validations) - 12} additional validation rows in `validated_facts.jsonl`. |")
        lines.append("")

    lines.extend(
        [
            "## Interpretation Rules",
            "",
            "- `validated_from_workbook_row` means the row was re-opened from the workbook and matched the snippet terms.",
            "- `source_text_verified` means the native PDF text layer contains the snippet terms; it is not a signature/stamp or final numeric review.",
            "- `source_page_review_required` means the source is OCR-derived, image-heavy, or quality-labeled and must be reviewed against the source page image.",
            "- `not_found_in_current_surface` is still a scoped non-finding, not final proof of absence.",
            "",
        ]
    )
    return "\n".join(lines)


def render_ltsa_validated_draft(asset: str, query: str, validated_facts: list[ValidatedFact], leaves: list[dict[str, Any]]) -> str:
    draft = {
        "asset": asset,
        "query": query,
        "draft_status": "PHASE_4C_SOURCE_VALIDATION_REVIEW_REQUIRED",
        "generated": now_utc(),
        "boundary": "Review draft only; does not mutate gt_models and does not promote OCR-derived values to real_reported.",
        "value_status_leaf_count": len(leaves),
        "validated_facts": {
            fact.fact_family: {
                "validation_id": fact.validation_id,
                "validation_status": fact.validation_status,
                "model_readiness": fact.model_readiness,
                "recommended_gt_models_status": fact.recommended_gt_models_status,
                "requires_human_review": fact.requires_human_review,
                "candidate_value": fact.candidate_value,
                "validated_value": fact.validated_value,
                "model_targets": fact.model_targets,
                "quality_labels": fact.quality_labels,
            }
            for fact in validated_facts
        },
    }
    return yaml.safe_dump(draft, sort_keys=False, allow_unicode=False)


def render_capability_validated_draft(asset: str, query: str, validated_facts: list[ValidatedFact], d2_gaps: list[str]) -> str:
    by_family = {fact.fact_family: fact for fact in validated_facts}
    steam = by_family.get("steam_host_esa_terms")
    ltsa = by_family.get("oem_ltsa_direct_coverage")
    hgp = by_family.get("major_maintenance_history")
    lines = [
        f"# {asset} Capability Envelope D2 Source Validation Draft",
        "",
        f"> Generated: {now_utc()}",
        "",
        "This is a Phase 4C source-validation draft for `capability_envelope.yaml` D2 data-room gaps. It is a review artifact only.",
        "",
        "| D2 gap | Phase 4C treatment | Evidence families | Note |",
        "|---|---|---|---|",
    ]
    for gap in d2_gaps:
        lowered = gap.lower()
        if "steam" in lowered:
            families = ["steam_host_esa_terms"] if steam else []
            status = steam.validation_status if steam else "unclear"
            note = "ESA evidence remains page-review gated because the key source is OCR/image-heavy."
        elif "ltsa" in lowered or "cycle" in lowered or "eoh" in lowered:
            families = ["oem_ltsa_direct_coverage", "major_maintenance_history"]
            status = "needs_review"
            note = "Direct OEM LTSA remains a scoped non-finding; HGP evidence may inform maintenance history after source review."
            if hgp and hgp.validation_status == "source_validated":
                note += " Native HGP PDF text was source-verified."
        elif "purpa" in lowered or "qf" in lowered:
            families = []
            status = "belongs_to_D1_or_unclear"
            note = "No Phase 4C data-room source validation performed for public QF status."
        else:
            families = []
            status = ltsa.validation_status if ltsa and "icap" in lowered else "not_found_in_current_surface"
            note = "The LTSA/O&M source-validation scope did not validate this gap."
        lines.append(
            f"| {markdown_escape(gap)} | `{status}` | {', '.join(f'`{item}`' for item in families) or 'None'} | {markdown_escape(note)} |"
        )
    lines.append("")
    return "\n".join(lines)


def run_source_validation(
    asset: str,
    query: str,
    out: Path,
    gt_models_root: Path,
) -> tuple[list[ValidatedFact], dict[str, Any], str, str, str]:
    layout = NavigatorOutputLayout(out)
    query_paths = layout.query(query)
    clause_facts = read_jsonl(query_paths.clause_facts_jsonl)
    snippets = read_jsonl(first_existing(query_paths.snippets_jsonl, legacy_snippets(out)))
    quality_rows = read_jsonl(first_existing(query_paths.quality_manifest_jsonl, legacy_quality_manifest(out, query)))
    ltsa_yaml = load_yaml(gt_models_root / "ltsa_terms.yaml")
    capability_yaml = load_yaml(gt_models_root / "capability_envelope.yaml")
    leaves = stack.enumerate_value_status_leaves(ltsa_yaml)
    d2_gaps = stack.load_capability_d2_gaps(capability_yaml)

    if not clause_facts:
        raise FileNotFoundError(f"No clause facts found at {query_paths.clause_facts_jsonl}; run clause_review.py first")

    validated_facts = build_validated_facts(asset, query, clause_facts, snippets)
    coverage = build_validation_coverage(asset, query, validated_facts, snippets, clause_facts, quality_rows)
    report = render_source_review_queue(asset, query, validated_facts, coverage)
    ltsa_draft = render_ltsa_validated_draft(asset, query, validated_facts, leaves)
    capability_draft = render_capability_validated_draft(asset, query, validated_facts, d2_gaps)
    return validated_facts, coverage, report, ltsa_draft, capability_draft


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Lockport LTSA/O&M clause-review candidates against source files")
    parser.add_argument("asset", help="Asset folder name, e.g. lockport")
    parser.add_argument("--query", default="ltsa", choices=["ltsa"], help="Named query to validate")
    parser.add_argument("--out", type=Path, required=True, help="Asset output root, e.g. outputs/lockport")
    parser.add_argument("--gt-models-root", type=Path, required=True, help="Downstream gt_models asset root")
    args = parser.parse_args()

    validated_facts, coverage, report, ltsa_draft, capability_draft = run_source_validation(
        args.asset,
        args.query,
        args.out,
        args.gt_models_root,
    )

    layout = NavigatorOutputLayout(args.out)
    query_paths = layout.query(args.query)
    query_paths.source_validation_dir.mkdir(parents=True, exist_ok=True)
    query_paths.source_validation_model_dir.mkdir(parents=True, exist_ok=True)
    query_paths.source_review_queue_md.write_text(report, encoding="utf-8")
    write_jsonl(query_paths.validated_facts_jsonl, [fact.to_dict() for fact in validated_facts])
    query_paths.validation_coverage_json.write_text(
        json.dumps(coverage, indent=2, sort_keys=True, default=str) + "\n",
        encoding="utf-8",
    )
    query_paths.ltsa_terms_validated_draft.write_text(ltsa_draft, encoding="utf-8")
    query_paths.capability_d2_validated_draft_md.write_text(capability_draft, encoding="utf-8")

    print(f"Validated facts: {len(validated_facts)}")
    print(f"Fact statuses: {dict(Counter(fact.validation_status for fact in validated_facts))}")
    print(f"Source statuses: {dict(coverage['source_validation_status_counts'])}")
    print(f"Report: {query_paths.source_review_queue_md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
