from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable, Iterable

import yaml

import service_structure_assessment as stack
from output_layout import (
    NavigatorOutputLayout,
    first_existing,
    legacy_quality_manifest,
    legacy_selected_targets,
    legacy_snippets,
)


CLAUSE_STATUSES = {
    "candidate_supported",
    "not_found_in_current_surface",
    "needs_source_page_review",
    "blocked",
    "unclear",
}

CLAUSE_FACT_TYPES = {
    "contract_clause_candidate",
    "structural_non_finding",
    "capability_gap_candidate",
    "evidence_quality_guardrail",
}

AMOUNT_RE = re.compile(
    r"(?<![A-Z0-9])(?:\$|USD\s*)?\d{1,3}(?:,\d{3})+(?:\.\d+)?|\$\s*\d+(?:\.\d+)?",
    re.I,
)
NAES_TERM_RE = re.compile(
    r"\b(section\s+8\.1\s+term|term\s+of\s+(this|the)\s+agreement|"
    r"expire|expiration|extended|successive\s+one|termination|effective\s+date|commencing|scheduled\s+to\s+expir)",
    re.I,
)


@dataclass(frozen=True)
class ClauseFamily:
    key: str
    contract_layer: str
    fact_type: str
    question: str
    model_targets: list[str]
    review_instructions: str
    numeric_review_required: bool
    matcher: Callable[[dict[str, Any]], bool]


@dataclass
class ClauseFact:
    fact_id: str
    asset: str
    query: str
    fact_family: str
    contract_layer: str
    finding_type: str
    fact_key: str
    question: str
    candidate_value: str | None
    status: str
    confidence: str
    model_targets: list[str]
    source_refs: list[dict[str, Any]]
    quality_labels: list[str]
    recommended_gt_models_status: str
    requires_source_page_review: bool
    review_instructions: str
    notes: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def now_utc() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return stack.read_jsonl(path)


def write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    stack.write_jsonl(path, rows)


def load_yaml(path: Path) -> Any:
    if not path.exists():
        return {}
    return stack.load_yaml(path)


def row_text(row: dict[str, Any]) -> str:
    return stack.source_text(row)


def row_lower(row: dict[str, Any]) -> str:
    return row_text(row).lower()


def has_any(row: dict[str, Any], terms: Iterable[str]) -> bool:
    text = row_lower(row)
    return any(term.lower() in text for term in terms)


def has_layer(row: dict[str, Any], layer: str) -> bool:
    return layer in stack.classify_contract_layers(row)


def is_naes_om(row: dict[str, Any]) -> bool:
    return has_layer(row, "third_party_om_operator")


def is_energy_context(row: dict[str, Any]) -> bool:
    return has_layer(row, "energy_management_or_credit_support")


def is_oem_direct(row: dict[str, Any]) -> bool:
    if is_energy_context(row):
        return False
    return has_layer(row, "oem_ltsa_or_oem_csa")


def is_major_maintenance(row: dict[str, Any]) -> bool:
    return has_layer(row, "major_maintenance_or_inspection")


def is_steam_esa(row: dict[str, Any]) -> bool:
    return has_layer(row, "steam_host_or_esa")


def is_financial_magnitude(row: dict[str, Any]) -> bool:
    return row.get("keyword_family") == "financial_evidence" or has_any(
        row,
        [
            "trial balance",
            "monthly tb",
            "invoice",
            "fixed fee",
            "management fee",
            "reimbursable cost",
            "capacity incentive",
            "naes-in",
        ],
    )


def is_naes_term_clause(row: dict[str, Any]) -> bool:
    return is_naes_om(row) and bool(NAES_TERM_RE.search(row_text(row)))


def is_naes_fee_clause(row: dict[str, Any]) -> bool:
    return is_naes_om(row) and has_any(
        row,
        [
            "management fee",
            "reimbursable cost",
            "incentive",
            "capacity incentive",
            "fixed fee",
            "compensation",
            "billing period",
            "monthly",
        ],
    )


def is_oem_clause(row: dict[str, Any]) -> bool:
    return is_oem_direct(row) and has_any(
        row,
        [
            "ltsa",
            "long-term service",
            "contractual service agreement",
            "oem service",
            "turbine service",
            "eoh",
            "equivalent operating hours",
            "combustion inspection",
            "major inspection",
            "covered parts",
            "start overage",
            "availability guarantee",
            "heat rate guarantee",
        ],
    )


def is_steam_clause(row: dict[str, Any]) -> bool:
    return is_steam_esa(row) and has_any(
        row,
        [
            "energy sales agreement",
            "delphi",
            "gmch",
            "gm components",
            "general motors",
            "steam",
            "steam-offtake",
            "steam offtake",
            "stand-by boiler",
            "host",
        ],
    )


def is_commercial_false_positive_context(row: dict[str, Any]) -> bool:
    return is_energy_context(row) and has_any(
        row,
        [
            "cci",
            "cces",
            "castleton",
            "isda",
            "ema",
            "energy management",
            "credit support annex",
            "csa",
            "guarantee",
        ],
    )


CLAUSE_FAMILIES = [
    ClauseFamily(
        key="naes_om_term",
        contract_layer="third_party_om_operator",
        fact_type="contract_clause_candidate",
        question="Which NAES O&M clauses support term, extension, expiration, and termination review?",
        model_targets=["ltsa_terms.contract_metadata", "operating_model.om_operator.term"],
        review_instructions="Review the cited NAES O&M pages for exact effective date, expiration, extension option, and termination language.",
        numeric_review_required=False,
        matcher=is_naes_term_clause,
    ),
    ClauseFamily(
        key="naes_om_fee",
        contract_layer="third_party_om_operator",
        fact_type="contract_clause_candidate",
        question="Which NAES O&M clauses support management fee, reimbursable cost, incentive, and compensation review?",
        model_targets=["ltsa_terms.fixed_fee", "opex.naes_service_fees", "operating_model.om_operator.compensation"],
        review_instructions="Review source pages and schedules before treating any fee, escalator, or incentive amount as model-ready.",
        numeric_review_required=True,
        matcher=is_naes_fee_clause,
    ),
    ClauseFamily(
        key="oem_ltsa_direct_coverage",
        contract_layer="oem_ltsa_or_oem_csa",
        fact_type="contract_clause_candidate",
        question="Do current snippets contain direct OEM LTSA/OEM CSA/turbine-service coverage clauses?",
        model_targets=[
            "ltsa_terms.eoh_reserve",
            "ltsa_terms.inspection_ci",
            "ltsa_terms.inspection_mi",
            "ltsa_terms.start_overage",
            "ltsa_terms.availability_penalty",
            "ltsa_terms.hr_penalty",
            "ltsa_terms.forced_outage_coverage",
        ],
        review_instructions="If no direct source appears, preserve OEM LTSA-shaped placeholders and request/search for direct turbine-service agreement evidence.",
        numeric_review_required=False,
        matcher=is_oem_clause,
    ),
    ClauseFamily(
        key="major_maintenance_history",
        contract_layer="major_maintenance_or_inspection",
        fact_type="contract_clause_candidate",
        question="Which HGP/inspection/outage snippets support major-maintenance history review?",
        model_targets=["ltsa_terms.inspection_ci", "ltsa_terms.inspection_mi", "capability_envelope.d2.ltsa_related_constraints"],
        review_instructions="Review the inspection report pages for unit, date, scope, replacement parts, run-time context, and whether the document implies coverage or only history.",
        numeric_review_required=True,
        matcher=is_major_maintenance,
    ),
    ClauseFamily(
        key="steam_host_esa_terms",
        contract_layer="steam_host_or_esa",
        fact_type="capability_gap_candidate",
        question="Which Delphi/GM/GMCH ESA snippets support steam-host and active steam-offtake D2 gap review?",
        model_targets=[
            "capability_envelope.d2.steam_host_current_status_counterparty",
            "capability_envelope.d2.active_steam_offtake_contract_terms",
        ],
        review_instructions="Review ESA pages for current counterparty, steam delivery obligation, term, termination, and host/cogen mechanics.",
        numeric_review_required=False,
        matcher=is_steam_clause,
    ),
    ClauseFamily(
        key="commercial_false_positive_context",
        contract_layer="energy_management_or_credit_support",
        fact_type="contract_clause_candidate",
        question="Which CCI/CCES CSA/EMA/ISDA snippets should be retained as commercial context and excluded from OEM LTSA proof?",
        model_targets=["commercial_context.energy_management", "ltsa_terms.contract_metadata.false_positive_context"],
        review_instructions="Use these as commercial context only unless a cited page explicitly describes turbine-service/OEM coverage.",
        numeric_review_required=False,
        matcher=is_commercial_false_positive_context,
    ),
    ClauseFamily(
        key="fee_magnitude_sources",
        contract_layer="other_service_contract",
        fact_type="contract_clause_candidate",
        question="Which invoices, trial balances, and fee snippets should be reviewed for service-fee magnitude candidates?",
        model_targets=["ltsa_terms.fixed_fee.monthly_usd", "opex.service_fee_lines", "trial_balance.service_costs"],
        review_instructions="Validate amounts against workbook cells or source page images before exporting any number.",
        numeric_review_required=True,
        matcher=is_financial_magnitude,
    ),
]


def ref_rank(row: dict[str, Any], family: ClauseFamily) -> tuple[int, int, int, str]:
    text = row_lower(row)
    original = str(row.get("original_path") or row.get("local_path") or "")
    score = 0
    if "snippet_text" not in row:
        score += 6
    if str(row.get("extraction_status") or "").startswith("ocr_"):
        score += 2
    if "naes o&m agreements" in original.lower():
        score -= 4
    if family.key == "naes_om_term" and NAES_TERM_RE.search(text):
        score -= 4
    if family.key == "naes_om_term" and ("section 8.1" in text or "expire" in text):
        score -= 4
    if family.key == "naes_om_fee" and ("7.3 fees" in text or "management fee" in text):
        score -= 4
    if family.key == "major_maintenance_history" and ("hgp" in text or "hot gas path" in text):
        score -= 4
    if family.key == "steam_host_esa_terms" and ("energy sales agreement" in text or "delphi esa" in text):
        score -= 4
    if family.key == "commercial_false_positive_context" and any(term in text for term in ["isda", "credit support annex", "ema"]):
        score -= 3
    if family.numeric_review_required and AMOUNT_RE.search(text):
        score -= 2
    snippet_len = len(str(row.get("snippet_text") or ""))
    return (score, -snippet_len, len(original), original.lower())


def pick_refs(
    rows: list[dict[str, Any]],
    quality_index: dict[str, dict[str, Any]],
    family: ClauseFamily,
    *,
    limit: int = 10,
) -> list[dict[str, Any]]:
    matched = sorted([row for row in rows if family.matcher(row)], key=lambda row: ref_rank(row, family))
    refs = [stack.source_ref(row, quality_index) for row in matched]
    return stack.dedupe_refs(refs, limit=limit)


def aggregate_quality_labels(refs: list[dict[str, Any]]) -> list[str]:
    return stack.aggregate_quality_labels(refs)


def needs_source_review(status: str, labels: list[str], refs: list[dict[str, Any]], numeric_required: bool) -> bool:
    if status in {"needs_source_page_review", "candidate_supported"}:
        return True
    if numeric_required:
        return True
    return stack.requires_review(labels, refs)


def recommended_gt_status(status: str, requires_review: bool) -> str:
    if status == "candidate_supported" and requires_review:
        return "placeholder_until_source_review"
    if status == "candidate_supported":
        return "real_reported_candidate_after_review"
    if status == "not_found_in_current_surface":
        return "placeholder_not_found_in_current_surface"
    if status == "blocked":
        return "placeholder_blocked"
    return "placeholder_or_needs_review"


def candidate_value_for(family: ClauseFamily, refs: list[dict[str, Any]]) -> str | None:
    if not refs:
        return None
    if family.key == "naes_om_term":
        return "Candidate NAES O&M term / extension / termination language found; exact values require source-page review."
    if family.key == "naes_om_fee":
        return "Candidate NAES O&M fee / reimbursable cost / incentive language found; amounts require source-page or schedule review."
    if family.key == "oem_ltsa_direct_coverage":
        return "Candidate direct OEM LTSA/OEM CSA coverage language found; confirm counterparty and turbine-service scope."
    if family.key == "major_maintenance_history":
        return "Candidate HGP / inspection / outage-history evidence found; it supports maintenance history, not LTSA existence by itself."
    if family.key == "steam_host_esa_terms":
        return "Candidate GM/Delphi/GMCH ESA steam-host evidence found; exact active status and terms require page review."
    if family.key == "commercial_false_positive_context":
        return "Candidate CCI/CCES EMA/ISDA/CSA commercial context found; retain as false-positive guardrail for OEM LTSA search."
    if family.key == "fee_magnitude_sources":
        return "Candidate invoice / trial-balance / fee magnitude sources found; amounts require workbook or source-page validation."
    return "Candidate evidence found; review source refs."


def confidence_for(family: ClauseFamily, refs: list[dict[str, Any]], status: str) -> str:
    if status == "not_found_in_current_surface":
        return "MEDIUM" if family.key == "oem_ltsa_direct_coverage" else "LOW"
    if not refs:
        return "LOW"
    if family.key in {"naes_om_term", "naes_om_fee", "major_maintenance_history", "steam_host_esa_terms"}:
        return "HIGH"
    return "MEDIUM"


def make_clause_fact(
    asset: str,
    query: str,
    family: ClauseFamily,
    refs: list[dict[str, Any]],
) -> ClauseFact:
    if family.contract_layer not in stack.CONTRACT_LAYERS:
        raise ValueError(f"Unknown contract layer: {family.contract_layer}")

    if refs:
        status = "candidate_supported"
    elif family.key == "oem_ltsa_direct_coverage":
        status = "not_found_in_current_surface"
    else:
        status = "unclear"
    fact_type = "structural_non_finding" if status == "not_found_in_current_surface" else family.fact_type
    if fact_type not in CLAUSE_FACT_TYPES:
        raise ValueError(f"Unknown clause fact type: {fact_type}")

    labels = aggregate_quality_labels(refs)
    review_required = needs_source_review(status, labels, refs, family.numeric_review_required)
    return ClauseFact(
        fact_id=f"{asset}.{query}.clause_review.{family.key}",
        asset=asset,
        query=query,
        fact_family=family.key,
        contract_layer=family.contract_layer,
        finding_type=fact_type,
        fact_key=family.key,
        question=family.question,
        candidate_value=candidate_value_for(family, refs),
        status=status,
        confidence=confidence_for(family, refs, status),
        model_targets=family.model_targets,
        source_refs=refs,
        quality_labels=labels,
        recommended_gt_models_status=recommended_gt_status(status, review_required),
        requires_source_page_review=review_required,
        review_instructions=family.review_instructions,
        notes=notes_for_family(family, status),
    )


def notes_for_family(family: ClauseFamily, status: str) -> str:
    if family.key == "oem_ltsa_direct_coverage" and status == "not_found_in_current_surface":
        return "Scoped non-finding only. Do not infer absence until requested/supplied OEM service documents and remaining blockers are reviewed."
    if family.key == "commercial_false_positive_context":
        return "`CSA` in CCI/CCES context is treated as commercial credit/support context, not OEM contractual service agreement evidence."
    if family.numeric_review_required:
        return "Numeric/table values are not model-ready until reviewed against source pages or workbook cells."
    return "Candidate clause grouping generated from existing snippets and metadata."


def build_evidence_quality_guardrail(
    asset: str,
    query: str,
    quality_rows: list[dict[str, Any]],
    quality_index: dict[str, dict[str, Any]],
) -> ClauseFact:
    refs = [stack.source_ref(row, quality_index) for row in quality_rows[:12]]
    labels = aggregate_quality_labels(refs)
    return ClauseFact(
        fact_id=f"{asset}.{query}.clause_review.ocr_quality_guardrail",
        asset=asset,
        query=query,
        fact_family="ocr_quality_guardrail",
        contract_layer="other_service_contract",
        finding_type="evidence_quality_guardrail",
        fact_key="ocr_quality_guardrail",
        question="Can Phase 4B promote OCR/search snippets directly into model-ready values?",
        candidate_value="No. OCR/search snippets are review candidates; source-page or workbook validation controls downstream status.",
        status="needs_source_page_review",
        confidence="HIGH",
        model_targets=["all_clause_exports", "all_model_exports"],
        source_refs=refs,
        quality_labels=labels,
        recommended_gt_models_status="placeholder_until_source_review",
        requires_source_page_review=True,
        review_instructions="Propagate OCR quality labels into every model-facing value and require source-page/workbook validation for numeric/table values.",
        notes="This guardrail is intentionally output as a fact so downstream export code cannot ignore quality risk.",
    )


def build_clause_facts(
    asset: str,
    query: str,
    snippets: list[dict[str, Any]],
    targets: list[dict[str, Any]],
    quality_rows: list[dict[str, Any]],
) -> list[ClauseFact]:
    quality_index = stack.build_quality_index(quality_rows)
    all_rows = snippets + targets
    facts = [
        make_clause_fact(asset, query, family, pick_refs(all_rows, quality_index, family, limit=12))
        for family in CLAUSE_FAMILIES
    ]
    facts.append(build_evidence_quality_guardrail(asset, query, quality_rows, quality_index))
    return facts


def fact_index(facts: list[ClauseFact]) -> dict[str, ClauseFact]:
    return {fact.fact_family: fact for fact in facts}


def build_placeholder_review(leaves: list[dict[str, Any]], facts: list[ClauseFact]) -> dict[str, dict[str, Any]]:
    by_family = fact_index(facts)
    top_paths = sorted({leaf["path"].split(".")[0] for leaf in leaves})
    review: dict[str, dict[str, Any]] = {}
    for top in top_paths:
        if top == "fixed_fee":
            review[top] = {
                "phase_4b_treatment": "candidate_sources_found_but_structurally_mismatched",
                "finding_ids": [
                    by_family["naes_om_fee"].fact_id,
                    by_family["fee_magnitude_sources"].fact_id,
                ],
                "note": "NAES fee evidence supports an O&M operator cost layer. It should not automatically populate OEM LTSA fixed-fee fields.",
            }
        elif top in {"inspection_ci", "inspection_mi"}:
            review[top] = {
                "phase_4b_treatment": "candidate_major_maintenance_history_found",
                "finding_ids": [by_family["major_maintenance_history"].fact_id],
                "note": "HGP/inspection evidence can inform timing and scope after page review; coverage and cost remain unverified.",
            }
        elif top == "contract_metadata":
            review[top] = {
                "phase_4b_treatment": "candidate_metadata_for_naes_om_and_esa_not_oem_ltsa",
                "finding_ids": [
                    by_family["naes_om_term"].fact_id,
                    by_family["steam_host_esa_terms"].fact_id,
                    by_family["commercial_false_positive_context"].fact_id,
                ],
                "note": "Metadata is supported for NAES O&M, ESA, and commercial context; direct OEM LTSA metadata remains a scoped non-finding unless supplied.",
            }
        elif top in {"eoh_reserve", "start_overage", "availability_penalty", "hr_penalty", "forced_outage_coverage"}:
            review[top] = {
                "phase_4b_treatment": "not_supported_by_direct_oem_ltsa_current_surface",
                "finding_ids": [by_family["oem_ltsa_direct_coverage"].fact_id],
                "note": "Keep OEM LTSA-shaped placeholders until direct turbine-service agreement clauses are found and reviewed.",
            }
        else:
            review[top] = {
                "phase_4b_treatment": "needs_review",
                "finding_ids": [],
                "note": "No specific Phase 4B replacement proposed.",
            }
    return review


def build_capability_gap_review(d2_gaps: list[str], facts: list[ClauseFact]) -> list[dict[str, Any]]:
    by_family = fact_index(facts)
    rows: list[dict[str, Any]] = []
    for gap in d2_gaps:
        lowered = gap.lower()
        if "steam" in lowered:
            fact = by_family["steam_host_esa_terms"]
            status = fact.status
            finding_ids = [fact.fact_id]
            note = "ESA/steam-host evidence should be reviewed for current counterparty and active steam-offtake terms."
        elif "ltsa" in lowered or "eoh" in lowered or "cycle" in lowered:
            finding_ids = [
                by_family["oem_ltsa_direct_coverage"].fact_id,
                by_family["major_maintenance_history"].fact_id,
            ]
            status = "needs_source_page_review"
            note = "Direct OEM LTSA coverage is not supported by the current surface, while HGP evidence may inform operating constraints after review."
        elif "purpa" in lowered or "qf" in lowered:
            finding_ids = []
            status = "unclear"
            note = "This remains primarily D1/open-data plus source-document review if a Form 556 or QF filing appears in the room."
        elif "icap" in lowered or "regulation" in lowered or "as /" in lowered or "nyiso" in lowered:
            finding_ids = []
            status = "not_found_in_current_surface"
            note = "The LTSA/O&M clause surface did not find a direct capability-market or ancillary-service source."
        else:
            finding_ids = []
            status = "unclear"
            note = "No Phase 4B mapping rule defined."
        rows.append(
            {
                "gap": gap,
                "phase_4b_status": status,
                "finding_ids": finding_ids,
                "note": note,
            }
        )
    return rows


def render_clause_review_report(
    asset: str,
    query: str,
    facts: list[ClauseFact],
    snippets: list[dict[str, Any]],
    targets: list[dict[str, Any]],
    quality_rows: list[dict[str, Any]],
    leaves: list[dict[str, Any]],
    placeholder_review: dict[str, dict[str, Any]],
    d2_review: list[dict[str, Any]],
) -> str:
    status_counts = Counter(fact.status for fact in facts)
    family_counts = Counter(ref.get("keyword_family") or "<none>" for fact in facts for ref in fact.source_refs)
    lines = [
        f"# {asset} LTSA Clause Review",
        "",
        f"> Generated: {now_utc()}",
        "",
        "## Boundary",
        "",
        "This is Phase 4B candidate clause review over the existing Phase 2-4A search/OCR surface. It does not run new OCR, visually validate PDF pages, ingest full workbooks, mutate `gt_models`, or produce final model-ready numbers.",
        "",
        "A fact is only model-ready after source-page or workbook validation. This report intentionally marks source-backed clause candidates as review-required.",
        "",
        "## Inputs",
        "",
        f"- Snippets searched: {len(snippets):,}",
        f"- Selected targets available: {len(targets):,}",
        f"- OCR quality rows available: {len(quality_rows):,}",
        f"- `ltsa_terms.yaml` value/status leaves inspected: {len(leaves):,}",
        "",
        "## Status Summary",
        "",
        "| Status | Facts |",
        "|---|---:|",
    ]
    for status, count in status_counts.most_common():
        lines.append(f"| `{status}` | {count:,} |")

    lines.extend([
        "",
        "## Clause Family Conclusions",
        "",
        "| Family | Layer | Status | Confidence | Review? | Candidate value |",
        "|---|---|---|---|---|---|",
    ])
    for fact in facts:
        review = "yes" if fact.requires_source_page_review else "no"
        candidate = (fact.candidate_value or "No candidate value").replace("|", "\\|")
        lines.append(
            f"| `{fact.fact_family}` | `{fact.contract_layer}` | `{fact.status}` | {fact.confidence} | {review} | {candidate} |"
        )

    facts_by_layer: dict[str, list[ClauseFact]] = defaultdict(list)
    for fact in facts:
        facts_by_layer[fact.contract_layer].append(fact)

    layer_titles = {
        "third_party_om_operator": "NAES O&M Clause Candidates",
        "oem_ltsa_or_oem_csa": "OEM LTSA / OEM CSA Direct Coverage",
        "major_maintenance_or_inspection": "Major-Maintenance / HGP Candidates",
        "steam_host_or_esa": "Steam Host / ESA Candidates",
        "energy_management_or_credit_support": "Commercial Context And False Positives",
        "other_service_contract": "Fee Magnitude And Quality Guardrails",
    }
    for layer in stack.CONTRACT_LAYERS:
        lines.extend(["", f"## {layer_titles[layer]}", ""])
        for fact in facts_by_layer.get(layer, []):
            lines.extend([
                f"### `{fact.fact_family}`",
                "",
                f"- Status: `{fact.status}`",
                f"- Recommended downstream status: `{fact.recommended_gt_models_status}`",
                f"- Review required: {'yes' if fact.requires_source_page_review else 'no'}",
                f"- Question: {fact.question}",
                f"- Review instruction: {fact.review_instructions}",
                "",
                "Source highlights:",
            ])
            if not fact.source_refs:
                lines.append("- No source refs in current surface.")
            for ref in fact.source_refs[:5]:
                labels = ", ".join(f"`{label}`" for label in ref.get("quality_labels") or [])
                text = str(ref.get("snippet_text") or ref.get("original_path") or "")[:700]
                lines.append(
                    f"- `{ref.get('seller_id') or ''}` `{ref.get('original_path') or ''}`"
                    f"{f' ({labels})' if labels else ''}: {text}"
                )
            lines.append("")

    lines.extend([
        "## `ltsa_terms.yaml` Review Draft Impact",
        "",
        "| Field family | Phase 4B treatment | Note |",
        "|---|---|---|",
    ])
    for field, impact in placeholder_review.items():
        lines.append(f"| `{field}` | `{impact['phase_4b_treatment']}` | {impact['note']} |")

    lines.extend([
        "",
        "## `capability_envelope.yaml` D2 Review Draft Impact",
        "",
        "| D2 gap | Phase 4B status | Note |",
        "|---|---|---|",
    ])
    for row in d2_review:
        lines.append(f"| {row['gap']} | `{row['phase_4b_status']}` | {row['note']} |")

    lines.extend([
        "",
        "## Keyword Family Coverage",
        "",
        "| Keyword family | Source refs |",
        "|---|---:|",
    ])
    for family, count in family_counts.most_common():
        lines.append(f"| `{family}` | {count:,} |")

    lines.extend([
        "",
        "## Next Review Actions",
        "",
        "1. Open the NAES O&M source pages for term, extension, management fee, reimbursable cost, and incentive schedules.",
        "2. Validate any fee magnitudes against workbook cells or source page images before touching downstream model values.",
        "3. Keep OEM LTSA-shaped fields as placeholders unless direct turbine-service agreement clauses are supplied or found.",
        "4. Use Delphi/GMCH ESA source-page review to update steam-host and active steam-offtake D2 gaps.",
        "5. Preserve OCR quality labels in every exported evidence record.",
        "",
    ])
    return "\n".join(lines)


def render_ltsa_terms_review_draft(
    asset: str,
    query: str,
    facts: list[ClauseFact],
    leaves: list[dict[str, Any]],
    placeholder_review: dict[str, dict[str, Any]],
) -> str:
    draft = {
        "generated_at": now_utc(),
        "asset": asset,
        "query": query,
        "draft_status": {
            "value": "PHASE_4B_CLAUSE_REVIEW_CANDIDATES_REVIEW_REQUIRED",
            "status": "placeholder_until_source_review",
            "source": "diligence-extractor Phase 4B clause review",
            "caveat": "Draft only; does not mutate gt_models. Candidate values are not model-ready until source-page/workbook validation.",
        },
        "placeholder_leaf_count": len(leaves),
        "contract_stack_guardrail": {
            "value": "OEM LTSA/OEM CSA, third-party O&M, major-maintenance, steam-host, and commercial context are separate layers and may coexist.",
            "status": "real_reported_candidate_after_review",
            "source": "diligence-extractor Phase 4A/4B",
        },
        "placeholder_review": placeholder_review,
        "clause_facts": {
            fact.fact_family: {
                "fact_id": fact.fact_id,
                "contract_layer": fact.contract_layer,
                "status": fact.status,
                "confidence": fact.confidence,
                "recommended_gt_models_status": fact.recommended_gt_models_status,
                "requires_source_page_review": fact.requires_source_page_review,
                "candidate_value": fact.candidate_value,
                "quality_labels": fact.quality_labels,
                "source_ref_count": len(fact.source_refs),
            }
            for fact in facts
        },
    }
    return yaml.safe_dump(draft, sort_keys=False, allow_unicode=False)


def render_capability_review_draft(asset: str, query: str, d2_review: list[dict[str, Any]]) -> str:
    lines = [
        f"# {asset} Capability Envelope D2 Clause Review Draft",
        "",
        f"> Generated: {now_utc()}",
        "",
        "This is a Phase 4B review draft for `capability_envelope.yaml` D2 data-room gaps. It does not mutate `gt_models`.",
        "",
        "| D2 gap | Phase 4B status | Finding IDs | Note |",
        "|---|---|---|---|",
    ]
    for row in d2_review:
        finding_ids = ", ".join(f"`{finding_id}`" for finding_id in row["finding_ids"]) or "None"
        lines.append(f"| {row['gap']} | `{row['phase_4b_status']}` | {finding_ids} | {row['note']} |")
    lines.append("")
    return "\n".join(lines)


def run_clause_review(
    asset: str,
    query: str,
    out: Path,
    gt_models_root: Path,
) -> tuple[list[ClauseFact], str, str, str]:
    layout = NavigatorOutputLayout(out)
    query_paths = layout.query(query)
    snippets = read_jsonl(first_existing(query_paths.snippets_jsonl, legacy_snippets(out)))
    targets = read_jsonl(first_existing(query_paths.selected_targets_jsonl, legacy_selected_targets(out, query)))
    quality_rows = read_jsonl(first_existing(query_paths.quality_manifest_jsonl, legacy_quality_manifest(out, query)))
    ltsa_yaml = load_yaml(gt_models_root / "ltsa_terms.yaml")
    capability_yaml = load_yaml(gt_models_root / "capability_envelope.yaml")
    leaves = stack.enumerate_value_status_leaves(ltsa_yaml)
    d2_gaps = stack.load_capability_d2_gaps(capability_yaml)

    facts = build_clause_facts(asset, query, snippets, targets, quality_rows)
    placeholder_review = build_placeholder_review(leaves, facts)
    d2_review = build_capability_gap_review(d2_gaps, facts)
    report = render_clause_review_report(
        asset,
        query,
        facts,
        snippets,
        targets,
        quality_rows,
        leaves,
        placeholder_review,
        d2_review,
    )
    ltsa_draft = render_ltsa_terms_review_draft(asset, query, facts, leaves, placeholder_review)
    capability_draft = render_capability_review_draft(asset, query, d2_review)
    return facts, report, ltsa_draft, capability_draft


def main() -> int:
    parser = argparse.ArgumentParser(description="Build a Lockport LTSA/O&M clause-review package from navigator outputs")
    parser.add_argument("asset", help="Asset folder name, e.g. lockport")
    parser.add_argument("--query", default="ltsa", choices=["ltsa"], help="Named query to review")
    parser.add_argument("--out", type=Path, required=True, help="Asset output root, e.g. outputs/lockport")
    parser.add_argument("--gt-models-root", type=Path, required=True, help="Downstream gt_models asset root")
    args = parser.parse_args()

    facts, report, ltsa_draft, capability_draft = run_clause_review(
        args.asset,
        args.query,
        args.out,
        args.gt_models_root,
    )

    layout = NavigatorOutputLayout(args.out)
    query_paths = layout.query(args.query)
    query_paths.clause_review_dir.mkdir(parents=True, exist_ok=True)
    query_paths.clause_review_model_dir.mkdir(parents=True, exist_ok=True)

    query_paths.clause_review_report.write_text(report, encoding="utf-8")
    write_jsonl(query_paths.clause_facts_jsonl, [fact.to_dict() for fact in facts])
    query_paths.ltsa_terms_review_draft.write_text(ltsa_draft, encoding="utf-8")
    query_paths.capability_d2_review_draft_md.write_text(capability_draft, encoding="utf-8")

    status_counts = Counter(fact.status for fact in facts)
    print(f"Clause facts: {len(facts)}")
    print(f"Statuses: {dict(status_counts)}")
    print(f"Report: {query_paths.clause_review_report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
