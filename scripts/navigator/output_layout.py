from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class QueryRunPaths:
    asset_root: Path
    query: str

    @property
    def root(self) -> Path:
        return self.asset_root / "query_runs" / self.query

    @property
    def search_index_dir(self) -> Path:
        return self.root / "search_index"

    @property
    def candidates_dir(self) -> Path:
        return self.root / "01_candidates"

    @property
    def search_surface_dir(self) -> Path:
        return self.root / "02_search_surface"

    @property
    def search_surface_extraction_dir(self) -> Path:
        return self.search_surface_dir / "extraction"

    @property
    def pdf_native_dir(self) -> Path:
        return self.search_surface_extraction_dir / "pdf_native"

    @property
    def ocr_dir(self) -> Path:
        return self.root / "03_ocr_unblock"

    @property
    def pdf_ocr_dir(self) -> Path:
        return self.ocr_dir / "extraction" / "pdf_ocr"

    @property
    def quality_dir(self) -> Path:
        return self.root / "03_quality"

    @property
    def contract_stack_dir(self) -> Path:
        return self.root / "04a_contract_stack"

    @property
    def contract_stack_model_dir(self) -> Path:
        return self.contract_stack_dir / "model_exports"

    @property
    def clause_review_dir(self) -> Path:
        return self.root / "04b_clause_review"

    @property
    def clause_review_model_dir(self) -> Path:
        return self.clause_review_dir / "model_exports"

    @property
    def source_validation_dir(self) -> Path:
        return self.root / "04c_source_validation"

    @property
    def source_validation_model_dir(self) -> Path:
        return self.source_validation_dir / "model_exports"

    @property
    def page_citations_dir(self) -> Path:
        return self.root / "04d_page_citations"

    @property
    def page_citation_images_dir(self) -> Path:
        return self.page_citations_dir / "rendered_pages"

    @property
    def candidates_jsonl(self) -> Path:
        return self.candidates_dir / "candidates.jsonl"

    @property
    def candidates_md(self) -> Path:
        return self.candidates_dir / "candidates.md"

    @property
    def selected_targets_jsonl(self) -> Path:
        return self.candidates_dir / "selected_targets.jsonl"

    @property
    def search_surface_report(self) -> Path:
        return self.search_surface_dir / "search_surface.md"

    @property
    def pdf_native_manifest(self) -> Path:
        return self.pdf_native_dir / "manifest.json"

    @property
    def workbooks_jsonl(self) -> Path:
        return self.search_surface_extraction_dir / "workbooks.jsonl"

    @property
    def snippets_jsonl(self) -> Path:
        return self.search_index_dir / "snippets.jsonl"

    @property
    def snippet_summary_md(self) -> Path:
        return self.search_index_dir / "snippet_summary.md"

    @property
    def ocr_targets_jsonl(self) -> Path:
        return self.ocr_dir / "ocr_targets.jsonl"

    @property
    def ocr_unblock_report(self) -> Path:
        return self.ocr_dir / "ocr_unblock.md"

    @property
    def pdf_ocr_manifest(self) -> Path:
        return self.pdf_ocr_dir / "manifest.json"

    @property
    def ocr_snippets_jsonl(self) -> Path:
        return self.search_index_dir / "ocr_snippets.jsonl"

    @property
    def quality_manifest_jsonl(self) -> Path:
        return self.quality_dir / "ocr_quality_manifest.jsonl"

    @property
    def quality_summary_md(self) -> Path:
        return self.quality_dir / "ocr_quality_summary.md"

    @property
    def quality_audit_report(self) -> Path:
        return self.quality_dir / "ocr_quality_audit.md"

    @property
    def contract_stack_report(self) -> Path:
        return self.contract_stack_dir / "contract_stack_assessment.md"

    @property
    def service_findings_jsonl(self) -> Path:
        return self.contract_stack_dir / "service_findings.jsonl"

    @property
    def source_coverage_json(self) -> Path:
        return self.contract_stack_dir / "source_coverage.json"

    @property
    def ltsa_terms_draft(self) -> Path:
        return self.contract_stack_model_dir / "ltsa_terms.yaml.draft"

    @property
    def capability_d2_findings_md(self) -> Path:
        return self.contract_stack_model_dir / "capability_envelope_d2_findings.md"

    @property
    def clause_review_report(self) -> Path:
        return self.clause_review_dir / "clause_review.md"

    @property
    def clause_facts_jsonl(self) -> Path:
        return self.clause_review_dir / "clause_facts.jsonl"

    @property
    def ltsa_terms_review_draft(self) -> Path:
        return self.clause_review_model_dir / "ltsa_terms.yaml.review_draft"

    @property
    def capability_d2_review_draft_md(self) -> Path:
        return self.clause_review_model_dir / "capability_envelope_d2.review_draft.md"

    @property
    def source_review_queue_md(self) -> Path:
        return self.source_validation_dir / "source_review_queue.md"

    @property
    def validated_facts_jsonl(self) -> Path:
        return self.source_validation_dir / "validated_facts.jsonl"

    @property
    def validation_coverage_json(self) -> Path:
        return self.source_validation_dir / "validation_coverage.json"

    @property
    def ltsa_terms_validated_draft(self) -> Path:
        return self.source_validation_model_dir / "ltsa_terms.yaml.validated_draft"

    @property
    def capability_d2_validated_draft_md(self) -> Path:
        return self.source_validation_model_dir / "capability_envelope_d2.validated_draft.md"

    @property
    def page_review_packet_md(self) -> Path:
        return self.page_citations_dir / "page_review_packet.md"

    @property
    def page_citations_jsonl(self) -> Path:
        return self.page_citations_dir / "page_citations.jsonl"

    @property
    def page_citation_coverage_json(self) -> Path:
        return self.page_citations_dir / "page_citation_coverage.json"


@dataclass(frozen=True)
class NavigatorOutputLayout:
    asset_root: Path

    @property
    def catalog_dir(self) -> Path:
        return self.asset_root / "catalog"

    @property
    def catalog_files_jsonl(self) -> Path:
        return self.catalog_dir / "files.jsonl"

    @property
    def catalog_summary_json(self) -> Path:
        return self.catalog_dir / "summary.json"

    @property
    def navigation_md(self) -> Path:
        return self.catalog_dir / "navigation.md"

    def query(self, query: str) -> QueryRunPaths:
        return QueryRunPaths(self.asset_root, query)


def first_existing(*paths: Path) -> Path:
    for path in paths:
        if path.exists():
            return path
    return paths[0]


def legacy_candidates(asset_root: Path, query: str) -> Path:
    return asset_root / "queries" / f"{query}_candidates.jsonl"


def legacy_selected_targets(asset_root: Path, query: str) -> Path:
    return asset_root / "queries" / f"{query}_selected_targets.jsonl"


def legacy_search_surface_report(asset_root: Path, query: str) -> Path:
    return asset_root / "queries" / f"{query}_search_surface.md"


def legacy_pdf_native_manifest(asset_root: Path, query: str) -> Path:
    return asset_root / "extraction" / "pdfs" / f"{query}_focus" / "manifest.json"


def legacy_pdf_native_dir(asset_root: Path, query: str) -> Path:
    return asset_root / "extraction" / "pdfs" / f"{query}_focus"


def legacy_workbooks(asset_root: Path) -> Path:
    return asset_root / "extraction" / "tabular_inventory" / "workbooks.jsonl"


def legacy_snippets(asset_root: Path) -> Path:
    return asset_root / "search" / "snippets.jsonl"


def legacy_ocr_snippets(asset_root: Path) -> Path:
    return asset_root / "search" / "ocr_snippets.jsonl"


def legacy_snippet_summary(asset_root: Path) -> Path:
    return asset_root / "search" / "snippet_summary.md"


def legacy_pdf_ocr_manifest(asset_root: Path, query: str) -> Path:
    return asset_root / "extraction" / "pdfs" / f"{query}_ocr" / "manifest.json"


def legacy_pdf_ocr_dir(asset_root: Path, query: str) -> Path:
    return asset_root / "extraction" / "pdfs" / f"{query}_ocr"


def legacy_ocr_targets(asset_root: Path, query: str) -> Path:
    return asset_root / "queries" / f"{query}_ocr_targets.jsonl"


def legacy_ocr_unblock_report(asset_root: Path, query: str) -> Path:
    return asset_root / "queries" / f"{query}_ocr_unblock.md"


def legacy_quality_manifest(asset_root: Path, query: str) -> Path:
    return asset_root / "quality" / f"{query}_ocr_quality_manifest.jsonl"


def legacy_quality_summary(asset_root: Path, query: str) -> Path:
    return asset_root / "quality" / f"{query}_ocr_quality_summary.md"


def legacy_quality_audit_report(asset_root: Path, query: str) -> Path:
    return asset_root / "queries" / f"{query}_ocr_quality_audit.md"


def legacy_contract_stack_report(asset_root: Path, query: str) -> Path:
    return asset_root / "queries" / f"{query}_contract_stack_assessment.md"


def legacy_service_findings(asset_root: Path, query: str) -> Path:
    return asset_root / "evidence" / f"{query}_service_findings.jsonl"


def legacy_source_coverage(asset_root: Path, query: str) -> Path:
    return asset_root / "evidence" / f"{query}_source_coverage.json"


def legacy_ltsa_terms_draft(asset_root: Path) -> Path:
    return asset_root / "model_exports" / "ltsa_terms.yaml.draft"


def legacy_capability_d2_findings(asset_root: Path) -> Path:
    return asset_root / "model_exports" / "capability_envelope_d2_findings.md"


def legacy_clause_review_report(asset_root: Path, query: str) -> Path:
    return asset_root / "queries" / f"{query}_clause_review.md"


def legacy_clause_facts(asset_root: Path, query: str) -> Path:
    return asset_root / "evidence" / f"{query}_clause_facts.jsonl"


def legacy_ltsa_terms_review_draft(asset_root: Path) -> Path:
    return asset_root / "model_exports" / "ltsa_terms.yaml.review_draft"


def legacy_capability_d2_review_draft(asset_root: Path) -> Path:
    return asset_root / "model_exports" / "capability_envelope_d2.review_draft.md"
