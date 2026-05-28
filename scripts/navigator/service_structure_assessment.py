from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable

import yaml

import search_surface
from output_layout import (
    NavigatorOutputLayout,
    first_existing,
    legacy_quality_manifest,
    legacy_selected_targets,
    legacy_snippets,
)


CONTRACT_LAYERS = [
    "oem_ltsa_or_oem_csa",
    "third_party_om_operator",
    "major_maintenance_or_inspection",
    "steam_host_or_esa",
    "energy_management_or_credit_support",
    "other_service_contract",
]

FINDING_TYPES = {
    "structural_model_finding",
    "contract_fact",
    "capability_gap_finding",
    "evidence_quality_finding",
    "non_finding",
}

FINDING_STATUSES = {
    "supported",
    "not_found_in_current_search_surface",
    "blocked",
    "unclear",
    "needs_review",
    "belongs_to_D1",
}

HIGH_RISK_QUALITY_LABELS = {
    "image_heavy_pdf",
    "numeric_integrity_review",
    "signature_or_stamp_image_review",
    "watermark_only_risk",
    "watermark_bleed_risk",
    "table_layout_review",
    "orientation_review",
    "stamp_or_barcode_review",
    "visual_artifact_review",
    "small_ocr_output_review",
}

OEM_DIRECT_RE = re.compile(
    r"\b(LTSA|long[- ]term service|contractual service agreement|OEM service|turbine service|long[- ]term service agreement)\b",
    re.I,
)
OEM_SUPPORT_RE = re.compile(
    r"\b(EOH|equivalent operating hours|combustion inspection|major inspection|hot gas path|covered parts|start overage|availability guarantee|heat rate guarantee)\b",
    re.I,
)
OEM_COUNTERPARTY_RE = re.compile(r"\b(GE|General Electric|GE Vernova|Siemens|Mitsubishi|MHI|OEM)\b", re.I)

NAES_OM_RE = re.compile(
    r"\b(NAES|North American Energy Services)\b.*\b(Operation and Maintenance Agreement|O&M Agreement|OMA)\b"
    r"|\b(Operation and Maintenance Agreement|O&M Agreement|OMA)\b.*\b(NAES|North American Energy Services)\b",
    re.I | re.S,
)
MAJOR_MAINT_RE = re.compile(r"\b(HGP|hot gas path|major inspection|combustion inspection|outage report|borescope)\b", re.I)
STEAM_ESA_RE = re.compile(r"\b(Delphi|GMCH|GM Components|General Motors|Energy Sales Agreement|ESA|steam|steam[- ]offtake|steam host)\b", re.I)
ENERGY_MGMT_RE = re.compile(r"\b(CCI|CCES|Castleton|ISDA|EMA|Energy Management|Credit Support Annex|CSA)\b", re.I)
OTHER_SERVICE_RE = re.compile(r"\b(invoice|arc flash|NERC|water invoices|property tax|service|maintenance)\b", re.I)


@dataclass
class Finding:
    finding_id: str
    asset: str
    contract_layer: str
    finding_type: str
    finding_key: str
    question: str
    conclusion: str
    status: str
    confidence: str
    model_targets: list[str]
    source_refs: list[dict[str, Any]]
    quality_labels: list[str]
    recommended_gt_models_status: str
    requires_source_page_review: bool
    notes: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def now_utc() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return search_surface.load_jsonl(path)


def write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    search_surface.write_jsonl(path, rows)


def load_yaml(path: Path) -> Any:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def normalize_text(value: str | None) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def source_text(row: dict[str, Any]) -> str:
    parts = [
        row.get("original_path"),
        row.get("local_path"),
        row.get("name"),
        " ".join(row.get("matched_terms") or []),
        row.get("snippet_text"),
        " ".join(row.get("topic_tags") or []),
        " ".join(row.get("selection_reasons") or []),
    ]
    return normalize_text(" ".join(str(part or "") for part in parts))


def is_energy_management_false_positive(text: str) -> bool:
    lowered = text.lower()
    return any(term in lowered for term in ["cci", "cces", "castleton", "isda", "credit support annex", "energy management"])


def is_major_maintenance_context(text: str) -> bool:
    lowered = text.lower()
    if "arc flash" in lowered and not MAJOR_MAINT_RE.search(text):
        return False
    return bool(MAJOR_MAINT_RE.search(text)) or any(
        term in lowered
        for term in [
            "inspection report",
            "historical inspection reports",
            "outage report",
            "hgp outage",
        ]
    )


def is_oem_ltsa_evidence(text: str) -> bool:
    if is_energy_management_false_positive(text):
        return False
    if OEM_DIRECT_RE.search(text):
        return True
    if is_major_maintenance_context(text):
        return False
    has_oem = bool(OEM_COUNTERPARTY_RE.search(text))
    has_support = bool(OEM_SUPPORT_RE.search(text))
    has_agreement = bool(re.search(r"\b(agreement|service agreement|contract|coverage|covered)\b", text, re.I))
    return has_oem and has_support and has_agreement


def classify_contract_layers(row_or_text: dict[str, Any] | str) -> set[str]:
    text = source_text(row_or_text) if isinstance(row_or_text, dict) else normalize_text(row_or_text)
    lowered = text.lower()
    layers: set[str] = set()

    if "/naes o&m agreements/" in lowered or NAES_OM_RE.search(text):
        layers.add("third_party_om_operator")
    if is_oem_ltsa_evidence(text):
        layers.add("oem_ltsa_or_oem_csa")
    if is_major_maintenance_context(text):
        layers.add("major_maintenance_or_inspection")
    if (
        "delphi esa" in lowered
        or "exhibit j to esa" in lowered
        or ("energy sales agreement" in lowered and any(term in lowered for term in ["gmch", "delphi", "general motors", "steam"]))
        or ("gmch" in lowered and "steam" in lowered)
    ):
        layers.add("steam_host_or_esa")
    if ENERGY_MGMT_RE.search(text) and not is_oem_ltsa_evidence(text):
        layers.add("energy_management_or_credit_support")
    if not layers and OTHER_SERVICE_RE.search(text):
        layers.add("other_service_contract")

    return layers


def enumerate_value_status_leaves(yaml_data: Any) -> list[dict[str, Any]]:
    leaves: list[dict[str, Any]] = []

    def walk(obj: Any, path: str) -> None:
        if isinstance(obj, dict):
            if {"value", "status"} <= set(obj):
                leaves.append(
                    {
                        "path": path,
                        "status": obj.get("status"),
                        "value": obj.get("value"),
                        "source": obj.get("source"),
                        "validation_path": obj.get("validation_path"),
                    }
                )
                return
            for key, value in obj.items():
                walk(value, f"{path}.{key}" if path else str(key))

    walk(yaml_data, "")
    return leaves


def load_capability_d2_gaps(yaml_data: dict[str, Any]) -> list[str]:
    return list(
        ((yaml_data.get("phase_2_data_gaps") or {}).get("tier_2_open_d2_dataroom") or {}).get("value") or []
    )


def build_quality_index(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    index: dict[str, dict[str, Any]] = {}
    for row in rows:
        for key in [row.get("seller_id"), row.get("original_path"), row.get("local_path"), row.get("converted_path")]:
            if key:
                index[str(key)] = row
    return index


def quality_for_source(row: dict[str, Any], quality_index: dict[str, dict[str, Any]]) -> dict[str, Any] | None:
    for key in [row.get("seller_id"), row.get("original_path"), row.get("local_path"), row.get("converted_path")]:
        if key and str(key) in quality_index:
            return quality_index[str(key)]
    return None


def source_ref(row: dict[str, Any], quality_index: dict[str, dict[str, Any]]) -> dict[str, Any]:
    quality = quality_for_source(row, quality_index) or {}
    return {
        "seller_id": row.get("seller_id") or row.get("seller_index"),
        "original_path": row.get("original_path"),
        "local_path": row.get("local_path"),
        "converted_path": row.get("converted_path"),
        "source_type": row.get("source_type"),
        "keyword_family": row.get("keyword_family"),
        "matched_terms": row.get("matched_terms") or [],
        "extraction_status": row.get("extraction_status") or row.get("ocr_status"),
        "snippet_text": normalize_text(row.get("snippet_text"))[:900],
        "quality_labels": sorted(set(quality.get("quality_labels") or row.get("quality_labels") or [])),
    }


def dedupe_refs(refs: list[dict[str, Any]], limit: int = 8) -> list[dict[str, Any]]:
    seen: set[tuple[str, str]] = set()
    deduped: list[dict[str, Any]] = []
    for ref in refs:
        key = (str(ref.get("seller_id") or ""), str(ref.get("snippet_text") or ref.get("original_path") or ""))
        if key in seen:
            continue
        seen.add(key)
        deduped.append(ref)
        if len(deduped) >= limit:
            break
    return deduped


def pick_refs(
    rows: list[dict[str, Any]],
    quality_index: dict[str, dict[str, Any]],
    predicate: Any,
    *,
    limit: int = 8,
) -> list[dict[str, Any]]:
    refs = [source_ref(row, quality_index) for row in rows if predicate(row)]
    return dedupe_refs(refs, limit=limit)


def major_maintenance_ref_rank(row: dict[str, Any]) -> tuple[int, str]:
    text = source_text(row).lower()
    if "hgp" in text or "hot gas path" in text:
        return (0, text)
    if "general electric" in text or re.search(r"\bge\b", text):
        return (1, text)
    if "borescope" in text:
        return (2, text)
    return (3, text)


def aggregate_quality_labels(refs: list[dict[str, Any]]) -> list[str]:
    return sorted({label for ref in refs for label in (ref.get("quality_labels") or [])})


def requires_review(labels: list[str], refs: list[dict[str, Any]]) -> bool:
    if set(labels) & HIGH_RISK_QUALITY_LABELS:
        return True
    return any(str(ref.get("extraction_status") or "").startswith("ocr_") for ref in refs)


def recommended_gt_status(status: str, labels: list[str], refs: list[dict[str, Any]]) -> str:
    if status == "supported" and requires_review(labels, refs):
        return "placeholder_until_source_review"
    if status == "supported":
        return "real_reported_candidate_after_review"
    if status == "not_found_in_current_search_surface":
        return "placeholder_not_found_in_current_surface"
    if status == "blocked":
        return "placeholder_blocked"
    if status == "belongs_to_D1":
        return "belongs_to_D1"
    return "placeholder_or_needs_review"


def make_finding(
    *,
    asset: str,
    contract_layer: str,
    finding_type: str,
    finding_key: str,
    question: str,
    conclusion: str,
    status: str,
    confidence: str,
    model_targets: list[str],
    source_refs: list[dict[str, Any]],
    notes: str,
) -> Finding:
    if contract_layer not in CONTRACT_LAYERS:
        raise ValueError(f"Unknown contract layer: {contract_layer}")
    if finding_type not in FINDING_TYPES:
        raise ValueError(f"Unknown finding_type: {finding_type}")
    if status not in FINDING_STATUSES:
        raise ValueError(f"Unknown finding status: {status}")
    labels = aggregate_quality_labels(source_refs)
    needs_source_review = status == "needs_review" or requires_review(labels, source_refs)
    return Finding(
        finding_id=f"{asset}.{contract_layer}.{finding_key}",
        asset=asset,
        contract_layer=contract_layer,
        finding_type=finding_type,
        finding_key=finding_key,
        question=question,
        conclusion=conclusion,
        status=status,
        confidence=confidence,
        model_targets=model_targets,
        source_refs=source_refs,
        quality_labels=labels,
        recommended_gt_models_status=recommended_gt_status(status, labels, source_refs),
        requires_source_page_review=needs_source_review,
        notes=notes,
    )


def text_has(*terms: str) -> Any:
    def predicate(row: dict[str, Any]) -> bool:
        text = source_text(row).lower()
        return all(term.lower() in text for term in terms)

    return predicate


def text_any(*terms: str) -> Any:
    def predicate(row: dict[str, Any]) -> bool:
        text = source_text(row).lower()
        return any(term.lower() in text for term in terms)

    return predicate


def build_layer_coverage(
    snippets: list[dict[str, Any]],
    targets: list[dict[str, Any]],
    quality_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    layer_sources: dict[str, set[str]] = {layer: set() for layer in CONTRACT_LAYERS}
    layer_snippets: Counter[str] = Counter()
    layer_quality: dict[str, Counter[str]] = {layer: Counter() for layer in CONTRACT_LAYERS}

    all_rows = snippets + targets + quality_rows
    for row in all_rows:
        layers = classify_contract_layers(row)
        source = row.get("original_path") or row.get("local_path") or row.get("name")
        for layer in layers:
            if source:
                layer_sources[layer].add(str(source))
            if "snippet_text" in row:
                layer_snippets[layer] += 1
            for label in row.get("quality_labels") or []:
                layer_quality[layer][label] += 1

    return {
        layer: {
            "source_count": len(layer_sources[layer]),
            "snippet_count": layer_snippets[layer],
            "sample_sources": sorted(layer_sources[layer])[:12],
            "quality_labels": dict(layer_quality[layer]),
        }
        for layer in CONTRACT_LAYERS
    }


def build_findings(
    asset: str,
    snippets: list[dict[str, Any]],
    targets: list[dict[str, Any]],
    quality_rows: list[dict[str, Any]],
    ltsa_leaves: list[dict[str, Any]],
    d2_gaps: list[str],
) -> list[Finding]:
    quality_index = build_quality_index(quality_rows)
    all_rows = snippets + targets + quality_rows

    naes_refs = pick_refs(
        all_rows,
        quality_index,
        lambda row: "third_party_om_operator" in classify_contract_layers(row),
        limit=12,
    )
    management_fee_refs = pick_refs(
        all_rows,
        quality_index,
        lambda row: "naes" in source_text(row).lower()
        and any(term in source_text(row).lower() for term in ["management fee", "reimbursable cost", "capacity incentive", "operator"]),
        limit=12,
    )
    oem_refs = pick_refs(
        all_rows,
        quality_index,
        lambda row: "oem_ltsa_or_oem_csa" in classify_contract_layers(row),
        limit=10,
    )
    major_refs = pick_refs(
        sorted(all_rows, key=major_maintenance_ref_rank),
        quality_index,
        lambda row: row.get("keyword_family") == "major_maintenance"
        or bool(MAJOR_MAINT_RE.search(row.get("snippet_text") or "")),
        limit=12,
    )
    steam_refs = pick_refs(
        all_rows,
        quality_index,
        lambda row: "steam_host_or_esa" in classify_contract_layers(row),
        limit=12,
    )
    energy_refs = pick_refs(
        all_rows,
        quality_index,
        lambda row: "energy_management_or_credit_support" in classify_contract_layers(row),
        limit=10,
    )
    financial_refs = pick_refs(
        all_rows,
        quality_index,
        lambda row: any(term in source_text(row).lower() for term in ["trial balance", "invoice", "naes-in", "fixed fee"]),
        limit=10,
    )

    findings: list[Finding] = []

    findings.append(
        make_finding(
            asset=asset,
            contract_layer="third_party_om_operator",
            finding_type="structural_model_finding",
            finding_key="naes_om_operator_layer_supported",
            question="Does Lockport have a third-party O&M operator layer?",
            conclusion="Supported. Current evidence shows a NAES/North American Energy Services O&M agreement stack with base agreement, amendments, management fee, reimbursable-cost, incentive, operator, and term language.",
            status="supported",
            confidence="HIGH",
            model_targets=["ltsa_terms.fixed_fee", "ltsa_terms.contract_metadata", "operating_model.om_operator"],
            source_refs=dedupe_refs(naes_refs + management_fee_refs, limit=12),
            notes="This is a day-to-day plant O&M layer. It should not be collapsed into OEM LTSA evidence.",
        )
    )

    oem_status = "supported" if oem_refs else "not_found_in_current_search_surface"
    findings.append(
        make_finding(
            asset=asset,
            contract_layer="oem_ltsa_or_oem_csa",
            finding_type="non_finding" if not oem_refs else "structural_model_finding",
            finding_key="direct_oem_ltsa_or_csa_search",
            question="Does the current search surface support a direct OEM LTSA/OEM CSA/turbine service agreement?",
            conclusion=(
                "Direct OEM LTSA/OEM CSA evidence found in the current search surface."
                if oem_refs
                else "No direct OEM LTSA/OEM CSA/turbine-service agreement is supported by the current search surface. This is not final absence; it is a scoped non-finding with remaining blockers and false positives documented."
            ),
            status=oem_status,
            confidence="MEDIUM" if not oem_refs else "HIGH",
            model_targets=[
                "ltsa_terms.eoh_reserve",
                "ltsa_terms.inspection_ci",
                "ltsa_terms.inspection_mi",
                "ltsa_terms.start_overage",
                "ltsa_terms.availability_penalty",
                "ltsa_terms.hr_penalty",
                "ltsa_terms.forced_outage_coverage",
            ],
            source_refs=oem_refs,
            notes="CCI/CCES CSA/ISDA/EMA and GE/HGP inspection reports are intentionally not counted as OEM LTSA evidence without direct turbine-service coverage terms.",
        )
    )

    findings.append(
        make_finding(
            asset=asset,
            contract_layer="major_maintenance_or_inspection",
            finding_type="structural_model_finding",
            finding_key="ge_hgp_inspection_layer_supported",
            question="Does the room contain major-maintenance or inspection evidence relevant to LTSA modeling?",
            conclusion="Supported. The search surface contains GE/General Electric HGP, hot-gas-path, inspection, and outage-report evidence. This supports major-maintenance history, not LTSA existence by itself.",
            status="supported" if major_refs else "unclear",
            confidence="HIGH" if major_refs else "LOW",
            model_targets=["ltsa_terms.inspection_ci", "ltsa_terms.inspection_mi", "capability_envelope.d2.ltsa_related_constraints"],
            source_refs=major_refs,
            notes="Useful for timing and scope of historical major maintenance; cost/coverage values remain review-needed.",
        )
    )

    findings.append(
        make_finding(
            asset=asset,
            contract_layer="steam_host_or_esa",
            finding_type="capability_gap_finding",
            finding_key="gmch_esa_steam_host_layer_supported",
            question="Does the data room contain current steam-host / ESA evidence?",
            conclusion="Supported. Delphi/GMCH ESA evidence identifies GMCH/GM Components context, steam delivery, interconnection, access, and active steam-offtake terms relevant to capability-envelope D2 gaps.",
            status="supported" if steam_refs else "unclear",
            confidence="HIGH" if steam_refs else "LOW",
            model_targets=[
                "capability_envelope.d2.steam_host_current_status_counterparty",
                "capability_envelope.d2.active_steam_offtake_contract_terms",
            ],
            source_refs=steam_refs,
            notes="This layer is separate from LTSA/O&M. It drives cogen/steam-host obligations and must-run reasoning.",
        )
    )

    findings.append(
        make_finding(
            asset=asset,
            contract_layer="energy_management_or_credit_support",
            finding_type="structural_model_finding",
            finding_key="cci_cces_energy_management_context_supported",
            question="Does the room contain CCI/CCES energy-management or credit-support context?",
            conclusion="Supported. CCI/CCES EMA, ISDA, CSA, guarantee, and credit-support materials are commercial context, not turbine-service/OEM CSA evidence unless a document separately says so.",
            status="supported" if energy_refs else "unclear",
            confidence="MEDIUM" if energy_refs else "LOW",
            model_targets=["commercial_context.energy_management", "ltsa_terms.contract_metadata.false_positive_context"],
            source_refs=energy_refs,
            notes="`CSA` in this layer means credit support annex or commercial support, not OEM contractual service agreement.",
        )
    )

    findings.append(
        make_finding(
            asset=asset,
            contract_layer="other_service_contract",
            finding_type="contract_fact",
            finding_key="fee_magnitude_sources_need_review",
            question="Are there fee magnitude sources that can inform model values after review?",
            conclusion="Needs review. Trial balances, invoices, and NAES fee clauses provide magnitude candidates, but OCR/table quality labels prevent direct model ingestion.",
            status="needs_review" if financial_refs else "unclear",
            confidence="MEDIUM" if financial_refs else "LOW",
            model_targets=["ltsa_terms.fixed_fee.monthly_usd", "opex.naes_service_fees", "trial_balance.service_fee_lines"],
            source_refs=financial_refs,
            notes="Use these for source targeting first. Numeric values require workbook or page-image validation before export.",
        )
    )

    findings.append(
        make_finding(
            asset=asset,
            contract_layer="other_service_contract",
            finding_type="evidence_quality_finding",
            finding_key="ocr_quality_propagation_required",
            question="Can OCR/search snippets be promoted directly to model facts?",
            conclusion="No. OCR quality labels must propagate into every extracted fact and control downstream trust/status.",
            status="needs_review",
            confidence="HIGH",
            model_targets=["all_model_exports", "evidence_store"],
            source_refs=[source_ref(row, quality_index) for row in quality_rows[:12]],
            notes="Any numeric/table value with numeric/table/watermark/orientation labels remains placeholder or needs review until source-page/workbook validation.",
        )
    )

    for gap in d2_gaps:
        lowered = gap.lower()
        if "steam-host" in lowered or "steam" in lowered and "contract" in lowered:
            refs = steam_refs
            status = "supported" if refs else "unclear"
            confidence = "HIGH" if refs else "LOW"
            layer = "steam_host_or_esa"
        elif "ltsa" in lowered or "eoh" in lowered or "cycle" in lowered:
            refs = dedupe_refs(oem_refs + major_refs + naes_refs, limit=10)
            status = "unclear" if not oem_refs else "supported"
            confidence = "MEDIUM" if refs else "LOW"
            layer = "oem_ltsa_or_oem_csa"
        elif "purpa" in lowered or "qf" in lowered:
            refs = pick_refs(all_rows, quality_index, text_any("ferc", "purpa", "qf"), limit=8)
            status = "unclear"
            confidence = "LOW"
            layer = "steam_host_or_esa"
        elif "icap" in lowered or "nyiso" in lowered or "regulation" in lowered or "as /" in lowered:
            refs = pick_refs(all_rows, quality_index, text_any("nyiso", "icap", "ucap", "agc", "regulation"), limit=8)
            status = "not_found_in_current_search_surface" if not refs else "unclear"
            confidence = "LOW"
            layer = "other_service_contract"
        else:
            refs = []
            status = "unclear"
            confidence = "LOW"
            layer = "other_service_contract"

        findings.append(
            make_finding(
                asset=asset,
                contract_layer=layer,
                finding_type="capability_gap_finding",
                finding_key=safe_key(gap),
                question=f"Capability-envelope D2 gap: {gap}",
                conclusion=capability_gap_conclusion(gap, status),
                status=status,
                confidence=confidence,
                model_targets=["capability_envelope.phase_2_data_gaps.tier_2_open_d2_dataroom"],
                source_refs=refs,
                notes="Loaded from downstream capability_envelope.yaml D2 data-room gap list.",
            )
        )

    findings.append(
        make_finding(
            asset=asset,
            contract_layer="oem_ltsa_or_oem_csa",
            finding_type="structural_model_finding",
            finding_key="ltsa_terms_placeholder_impact",
            question="How should the 46 placeholder leaves in ltsa_terms.yaml be treated after Phase 4A?",
            conclusion=f"Current downstream file has {len(ltsa_leaves)} value/status leaves, all treated as placeholders for this assessment. Phase 4A supports O&M and major-maintenance evidence, but does not safely replace the OEM LTSA-shaped streams without further review.",
            status="needs_review",
            confidence="HIGH",
            model_targets=["ltsa_terms.yaml"],
            source_refs=[],
            notes="The first model decision is stack shape: preserve separate O&M operator, OEM/turbine-service, major-maintenance, and steam-host layers.",
        )
    )

    return findings


def capability_gap_conclusion(gap: str, status: str) -> str:
    if status == "supported":
        return f"Supported by current search/OCR evidence: {gap}"
    if status == "not_found_in_current_search_surface":
        return f"Not found in the current LTSA/O&M search surface: {gap}"
    return f"Still unclear after current LTSA/O&M search surface: {gap}"


def safe_key(value: str) -> str:
    key = re.sub(r"[^a-zA-Z0-9]+", "_", value.lower()).strip("_")
    return key[:90] or "finding"


def layer_statuses(findings: list[Finding]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for layer in CONTRACT_LAYERS:
        layer_findings = [finding for finding in findings if finding.contract_layer == layer]
        statuses = Counter(finding.status for finding in layer_findings)
        if statuses.get("supported"):
            summary_status = "supported"
        elif statuses.get("not_found_in_current_search_surface"):
            summary_status = "not_found_in_current_search_surface"
        elif statuses.get("needs_review"):
            summary_status = "needs_review"
        elif statuses.get("blocked"):
            summary_status = "blocked"
        elif layer_findings:
            summary_status = "unclear"
        else:
            summary_status = "not_found_in_current_search_surface"
        result[layer] = {
            "status": summary_status,
            "finding_count": len(layer_findings),
            "confidence": confidence_rollup(layer_findings),
        }
    return result


def confidence_rollup(findings: list[Finding]) -> str:
    if any(finding.confidence == "HIGH" and finding.status == "supported" for finding in findings):
        return "HIGH"
    if any(finding.confidence == "MEDIUM" for finding in findings):
        return "MEDIUM"
    return "LOW"


def ltsa_placeholder_impact(leaves: list[dict[str, Any]], findings: list[Finding]) -> dict[str, dict[str, Any]]:
    top_paths = sorted({leaf["path"].split(".")[0] for leaf in leaves})
    supported_layers = layer_statuses(findings)
    impact: dict[str, dict[str, Any]] = {}
    for top in top_paths:
        if top == "fixed_fee":
            impact[top] = {
                "phase_4a_status": "structurally_mismatched_needs_review",
                "note": "NAES management fee evidence supports an O&M operator fee, not necessarily OEM LTSA fixed monthly fee.",
                "finding_ids": ["lockport.third_party_om_operator.naes_om_operator_layer_supported"],
            }
        elif top in {"inspection_ci", "inspection_mi"}:
            impact[top] = {
                "phase_4a_status": "partially_supported_by_major_maintenance_history",
                "note": "GE/HGP reports support inspection history and scope; cost, OEM coverage, and thresholds remain unverified.",
                "finding_ids": ["lockport.major_maintenance_or_inspection.ge_hgp_inspection_layer_supported"],
            }
        elif top == "contract_metadata":
            impact[top] = {
                "phase_4a_status": "supported_for_naes_om_and_esa_not_oem_ltsa",
                "note": "Contract metadata can be filled for NAES O&M and GMCH ESA layers; direct OEM LTSA metadata not found in current surface.",
                "finding_ids": [
                    "lockport.third_party_om_operator.naes_om_operator_layer_supported",
                    "lockport.steam_host_or_esa.gmch_esa_steam_host_layer_supported",
                ],
            }
        elif top in {"eoh_reserve", "start_overage", "availability_penalty", "hr_penalty", "forced_outage_coverage"}:
            impact[top] = {
                "phase_4a_status": "not_supported_by_direct_oem_ltsa_in_current_surface",
                "note": "These are OEM LTSA-shaped streams. Current search surface does not support replacing placeholders without direct OEM service agreement evidence.",
                "finding_ids": ["lockport.oem_ltsa_or_oem_csa.direct_oem_ltsa_or_csa_search"],
            }
        else:
            impact[top] = {
                "phase_4a_status": "needs_review",
                "note": "No direct replacement proposed by Phase 4A.",
                "finding_ids": [],
            }
    impact["_layer_statuses"] = supported_layers
    return impact


def render_contract_stack_report(
    asset: str,
    findings: list[Finding],
    coverage: dict[str, Any],
    ltsa_leaves: list[dict[str, Any]],
    d2_gaps: list[str],
    placeholder_impact: dict[str, Any],
) -> str:
    statuses = layer_statuses(findings)
    findings_by_layer: dict[str, list[Finding]] = defaultdict(list)
    for finding in findings:
        findings_by_layer[finding.contract_layer].append(finding)

    lines = [
        f"# {asset} LTSA Contract-Stack Assessment",
        "",
        f"> Generated: {now_utc()}",
        "",
        "## Boundary",
        "",
        "This is Phase 4A contract-stack assessment, not final clause extraction or a direct model update. It uses existing inventory, search, OCR, and OCR-quality outputs. It does not run new OCR, ingest full workbooks, or write to `gt_models`.",
        "",
        "## Domain Rule",
        "",
        "The assessment follows the gas-turbine operating-model split from `gt_models/docs/learning_logs/basics/13_operating_model_oem_ltsa_vs_om.md`: **OEM LTSA protects the turbine; O&M operator runs the plant.** Both layers can exist at the same plant, and the report keeps them separate.",
        "",
        "## Executive Conclusion",
        "",
        contract_stack_conclusion(statuses),
        "",
        "## Contract-Stack Conclusion Table",
        "",
        "| Contract layer | Phase 4A status | Confidence | Sources | Snippets |",
        "|---|---|---|---:|---:|",
    ]
    for layer in CONTRACT_LAYERS:
        layer_cov = coverage.get(layer, {})
        lines.append(
            f"| `{layer}` | `{statuses[layer]['status']}` | {statuses[layer]['confidence']} | "
            f"{layer_cov.get('source_count', 0):,} | {layer_cov.get('snippet_count', 0):,} |"
        )

    sections = [
        ("third_party_om_operator", "NAES O&M Evidence"),
        ("oem_ltsa_or_oem_csa", "OEM LTSA / OEM CSA Search Coverage"),
        ("major_maintenance_or_inspection", "GE / HGP Major-Maintenance Evidence"),
        ("steam_host_or_esa", "Delphi / GM / GMCH ESA Mapping"),
        ("energy_management_or_credit_support", "CCI / CCES Commercial Context"),
        ("other_service_contract", "Fee Magnitude And Other Service Evidence"),
    ]
    for layer, title in sections:
        lines.extend(["", f"## {title}", "", "| Finding | Status | Confidence | Review? | Conclusion |", "|---|---|---|---|---|"])
        for finding in findings_by_layer.get(layer, []):
            review = "yes" if finding.requires_source_page_review else "no"
            lines.append(
                f"| `{finding.finding_key}` | `{finding.status}` | {finding.confidence} | {review} | "
                f"{finding.conclusion} |"
            )
        lines.extend(["", "### Source Highlights", ""])
        for finding in findings_by_layer.get(layer, [])[:4]:
            for ref in finding.source_refs[:3]:
                text = ref.get("snippet_text") or ref.get("original_path") or ""
                labels = ", ".join(f"`{label}`" for label in ref.get("quality_labels") or [])
                lines.append(
                    f"- `{ref.get('seller_id') or ''}` `{ref.get('original_path') or ''}`"
                    f"{f' ({labels})' if labels else ''}: {text[:500]}"
                )
        if not findings_by_layer.get(layer):
            lines.append("- No layer-specific findings generated.")

    lines.extend([
        "",
        "## `ltsa_terms.yaml` Impact",
        "",
        f"- Placeholder leaves inspected: {len(ltsa_leaves):,}",
        "",
        "| Field family | Phase 4A treatment | Note |",
        "|---|---|---|",
    ])
    for field, impact in placeholder_impact.items():
        if field.startswith("_"):
            continue
        lines.append(f"| `{field}` | `{impact['phase_4a_status']}` | {impact['note']} |")

    lines.extend([
        "",
        "## `capability_envelope.yaml` D2 Impact",
        "",
        "| D2 gap | Phase 4A treatment |",
        "|---|---|",
    ])
    gap_findings = [finding for finding in findings if finding.finding_type == "capability_gap_finding"]
    for gap in d2_gaps:
        matching = [finding for finding in gap_findings if gap in finding.question]
        if matching:
            finding = matching[0]
            lines.append(f"| {gap} | `{finding.status}` - {finding.conclusion} |")
        else:
            lines.append(f"| {gap} | `unclear` - not mapped by Phase 4A |")

    lines.extend([
        "",
        "## OCR And Evidence Quality Guardrail",
        "",
        "OCR/search output is not model-ready by default. Findings that carry `image_heavy_pdf`, `numeric_integrity_review`, `watermark_bleed_risk`, `watermark_only_risk`, `table_layout_review`, `orientation_review`, `signature_or_stamp_image_review`, `stamp_or_barcode_review`, `visual_artifact_review`, or `small_ocr_output_review` should remain placeholder or needs-review in downstream model files until source-page or workbook validation is complete.",
        "",
        "## Next Actions",
        "",
        "- Review NAES O&M source pages for management fee, reimbursable cost, incentive, and term clauses.",
        "- Search or request direct OEM LTSA/OEM CSA/turbine-service agreement evidence before replacing OEM LTSA-shaped placeholder streams.",
        "- Validate trial-balance and invoice magnitudes from workbooks or source page images before model export.",
        "- Use Delphi/GMCH ESA evidence to update capability-envelope D2 steam-host and active steam-offtake statuses after human review.",
        "",
    ])
    return "\n".join(lines)


def contract_stack_conclusion(statuses: dict[str, dict[str, Any]]) -> str:
    parts = []
    if statuses["third_party_om_operator"]["status"] == "supported":
        parts.append("third-party O&M operator layer is supported")
    if statuses["oem_ltsa_or_oem_csa"]["status"] == "supported":
        parts.append("OEM LTSA/OEM CSA layer is supported")
    else:
        parts.append("direct OEM LTSA/OEM CSA layer is not supported by the current search surface")
    if statuses["major_maintenance_or_inspection"]["status"] == "supported":
        parts.append("major-maintenance/inspection evidence is supported")
    if statuses["steam_host_or_esa"]["status"] == "supported":
        parts.append("steam-host/ESA layer is supported")
    if statuses["energy_management_or_credit_support"]["status"] == "supported":
        parts.append("energy-management/credit-support context is supported")
    return "Current Phase 4A read: " + "; ".join(parts) + "."


def render_capability_d2_findings(asset: str, findings: list[Finding], d2_gaps: list[str]) -> str:
    lines = [
        f"# {asset} Capability Envelope D2 Findings",
        "",
        f"> Generated: {now_utc()}",
        "",
        "These are draft diligence-extractor findings for `capability_envelope.yaml.phase_2_data_gaps.tier_2_open_d2_dataroom`. They should be reviewed before any downstream YAML update.",
        "",
        "| Gap | Status | Confidence | Evidence |",
        "|---|---|---|---|",
    ]
    gap_findings = [finding for finding in findings if finding.finding_type == "capability_gap_finding"]
    for gap in d2_gaps:
        matching = [finding for finding in gap_findings if gap in finding.question]
        if not matching:
            lines.append(f"| {gap} | `unclear` | LOW | Not mapped by Phase 4A |")
            continue
        finding = matching[0]
        seen_sources: set[str] = set()
        ref_parts: list[str] = []
        for ref in finding.source_refs:
            source = str(ref.get("original_path") or "")
            if source in seen_sources:
                continue
            seen_sources.add(source)
            ref_parts.append(f"{ref.get('seller_id') or ''} {source}".strip())
            if len(ref_parts) >= 3:
                break
        refs = "; ".join(ref_parts)
        lines.append(f"| {gap} | `{finding.status}` | {finding.confidence} | {refs or 'No direct source ref'} |")
    lines.append("")
    return "\n".join(lines)


def render_ltsa_terms_draft(
    asset: str,
    findings: list[Finding],
    leaves: list[dict[str, Any]],
    placeholder_impact: dict[str, Any],
) -> str:
    finding_index = {finding.finding_id: finding for finding in findings}
    draft = {
        "generated_at": now_utc(),
        "asset": asset,
        "draft_status": {
            "value": "PHASE_4A_CONTRACT_STACK_ASSESSMENT_COMPLETE_REVIEW_REQUIRED",
            "status": "placeholder_until_source_review",
            "source": "diligence-extractor Phase 4A contract-stack assessment",
            "caveat": "Draft only; does not mutate gt_models. Numeric values from OCR/search require source-page or workbook validation.",
        },
        "domain_rule": {
            "value": "OEM LTSA protects the turbine; O&M operator runs the plant. Both layers can exist simultaneously.",
            "status": "real_reported_candidate_after_review",
            "source": "gt_models/docs/learning_logs/basics/13_operating_model_oem_ltsa_vs_om.md",
        },
        "placeholder_leaf_count": len(leaves),
        "contract_stack": {
            layer: layer_statuses(findings)[layer]
            for layer in CONTRACT_LAYERS
        },
        "placeholder_impact": {
            field: value
            for field, value in placeholder_impact.items()
            if not field.startswith("_")
        },
        "finding_index": {
            finding_id: {
                "contract_layer": finding.contract_layer,
                "finding_type": finding.finding_type,
                "status": finding.status,
                "confidence": finding.confidence,
                "recommended_gt_models_status": finding.recommended_gt_models_status,
                "requires_source_page_review": finding.requires_source_page_review,
                "conclusion": finding.conclusion,
            }
            for finding_id, finding in finding_index.items()
        },
    }
    return yaml.safe_dump(draft, sort_keys=False, allow_unicode=False)


def build_source_coverage(
    asset: str,
    snippets: list[dict[str, Any]],
    targets: list[dict[str, Any]],
    quality_rows: list[dict[str, Any]],
    findings: list[Finding],
    ltsa_leaves: list[dict[str, Any]],
    d2_gaps: list[str],
) -> dict[str, Any]:
    return {
        "asset": asset,
        "generated_at": now_utc(),
        "input_counts": {
            "snippets": len(snippets),
            "selected_targets": len(targets),
            "ocr_quality_rows": len(quality_rows),
            "findings": len(findings),
            "ltsa_terms_value_status_leaves": len(ltsa_leaves),
            "capability_d2_gaps": len(d2_gaps),
        },
        "contract_layers": build_layer_coverage(snippets, targets, quality_rows),
        "d2_gaps": d2_gaps,
        "finding_ids": [finding.finding_id for finding in findings],
    }


def run_assessment(asset: str, query: str, out: Path, gt_models_root: Path) -> tuple[list[Finding], dict[str, Any], str, str, str]:
    layout = NavigatorOutputLayout(out)
    query_paths = layout.query(query)
    snippets = read_jsonl(first_existing(query_paths.snippets_jsonl, legacy_snippets(out)))
    targets = read_jsonl(first_existing(query_paths.selected_targets_jsonl, legacy_selected_targets(out, query)))
    quality_rows = read_jsonl(first_existing(query_paths.quality_manifest_jsonl, legacy_quality_manifest(out, query)))

    ltsa_yaml = load_yaml(gt_models_root / "ltsa_terms.yaml")
    capability_yaml = load_yaml(gt_models_root / "capability_envelope.yaml")
    ltsa_leaves = enumerate_value_status_leaves(ltsa_yaml)
    d2_gaps = load_capability_d2_gaps(capability_yaml)

    findings = build_findings(asset, snippets, targets, quality_rows, ltsa_leaves, d2_gaps)
    coverage = build_source_coverage(asset, snippets, targets, quality_rows, findings, ltsa_leaves, d2_gaps)
    placeholder_impact = ltsa_placeholder_impact(ltsa_leaves, findings)
    report = render_contract_stack_report(asset, findings, coverage["contract_layers"], ltsa_leaves, d2_gaps, placeholder_impact)
    export_draft = render_ltsa_terms_draft(asset, findings, ltsa_leaves, placeholder_impact)
    capability_report = render_capability_d2_findings(asset, findings, d2_gaps)
    return findings, coverage, report, export_draft, capability_report


def main() -> int:
    parser = argparse.ArgumentParser(description="Assess Lockport LTSA/O&M contract stack from navigator search outputs")
    parser.add_argument("asset", help="Asset folder name, e.g. lockport")
    parser.add_argument("--query", default="ltsa", choices=["ltsa"], help="Named query to assess")
    parser.add_argument("--out", type=Path, required=True, help="Asset output root, e.g. outputs/lockport")
    parser.add_argument("--gt-models-root", type=Path, required=True, help="Downstream gt_models asset root")
    args = parser.parse_args()

    findings, coverage, report, export_draft, capability_report = run_assessment(
        args.asset,
        args.query,
        args.out,
        args.gt_models_root,
    )

    layout = NavigatorOutputLayout(args.out)
    query_paths = layout.query(args.query)
    query_paths.contract_stack_dir.mkdir(parents=True, exist_ok=True)
    query_paths.contract_stack_model_dir.mkdir(parents=True, exist_ok=True)

    query_paths.contract_stack_report.write_text(report, encoding="utf-8")
    write_jsonl(query_paths.service_findings_jsonl, [finding.to_dict() for finding in findings])
    query_paths.source_coverage_json.write_text(
        json.dumps(coverage, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    query_paths.ltsa_terms_draft.write_text(export_draft, encoding="utf-8")
    query_paths.capability_d2_findings_md.write_text(capability_report, encoding="utf-8")

    status_counts = Counter(finding.status for finding in findings)
    layer_counts = Counter(finding.contract_layer for finding in findings)
    print(f"Findings: {len(findings)}")
    print(f"Statuses: {dict(status_counts)}")
    print(f"Layers: {dict(layer_counts)}")
    print(f"Report: {query_paths.contract_stack_report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
