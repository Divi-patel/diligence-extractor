from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "navigator"))

import clause_review  # noqa: E402


class NavigatorClauseReviewTests(unittest.TestCase):
    def test_naes_term_and_fee_candidates_are_selected(self) -> None:
        snippets = [
            self._snippet(
                seller_id="D-64",
                original_path="/Lockport/Commercial Agreements/NAES O&M Agreements/Amendment 10.pdf",
                keyword_family="service_om",
                text=(
                    "NAES Operation and Maintenance Agreement Section 8.1 Term shall be extended "
                    "and expire on December 31, 2024."
                ),
            ),
            self._snippet(
                seller_id="D-64",
                original_path="/Lockport/Commercial Agreements/NAES O&M Agreements/Amendment 10.pdf",
                keyword_family="service_om",
                text="NAES Operation and Maintenance Agreement includes Management Fee and reimbursable cost terms.",
            ),
        ]

        facts = clause_review.build_clause_facts("lockport", "ltsa", snippets, [], [])
        by_family = {fact.fact_family: fact for fact in facts}

        self.assertEqual(by_family["naes_om_term"].status, "candidate_supported")
        self.assertEqual(by_family["naes_om_fee"].status, "candidate_supported")
        self.assertTrue(by_family["naes_om_term"].requires_source_page_review)
        self.assertTrue(by_family["naes_om_fee"].requires_source_page_review)

    def test_csa_false_positive_does_not_become_oem_ltsa(self) -> None:
        snippets = [
            self._snippet(
                seller_id="D-70",
                original_path="/Lockport/Commercial Agreements/CCI Energy Management/CCES CSA.pdf",
                keyword_family="commercial_context",
                text="CCES CSA and ISDA Credit Support Annex under the CCI Energy Management Agreement.",
            )
        ]

        facts = clause_review.build_clause_facts("lockport", "ltsa", snippets, [], [])
        by_family = {fact.fact_family: fact for fact in facts}

        self.assertEqual(by_family["commercial_false_positive_context"].status, "candidate_supported")
        self.assertEqual(by_family["oem_ltsa_direct_coverage"].status, "not_found_in_current_surface")
        self.assertEqual(by_family["oem_ltsa_direct_coverage"].source_refs, [])

    def test_direct_oem_ltsa_and_om_can_coexist(self) -> None:
        snippets = [
            self._snippet(
                seller_id="D-1",
                original_path="/Lockport/Commercial Agreements/NAES O&M Agreements/Base OMA.pdf",
                keyword_family="service_om",
                text="NAES Operation and Maintenance Agreement includes operator and management fee terms.",
            ),
            self._snippet(
                seller_id="D-2",
                original_path="/Lockport/Commercial Agreements/OEM LTSA.pdf",
                keyword_family="ltsa_direct",
                text="GE Contractual Service Agreement for turbine service, EOH, CI/MI and covered parts.",
            ),
        ]

        facts = clause_review.build_clause_facts("lockport", "ltsa", snippets, [], [])
        by_family = {fact.fact_family: fact for fact in facts}

        self.assertEqual(by_family["naes_om_fee"].status, "candidate_supported")
        self.assertEqual(by_family["oem_ltsa_direct_coverage"].status, "candidate_supported")
        self.assertEqual(by_family["oem_ltsa_direct_coverage"].contract_layer, "oem_ltsa_or_oem_csa")

    def test_ocr_quality_and_numeric_review_propagate(self) -> None:
        snippets = [
            self._snippet(
                seller_id="D-64",
                original_path="/Lockport/Commercial Agreements/NAES O&M Agreements/Amendment 10.pdf",
                keyword_family="service_om",
                text="NAES Operation and Maintenance Agreement Management Fee is $123,456 per month.",
            )
        ]
        quality_rows = [
            {
                "seller_id": "D-64",
                "original_path": snippets[0]["original_path"],
                "ocr_status": "ocr_converted_review",
                "quality_labels": ["numeric_integrity_review", "watermark_bleed_risk"],
            }
        ]

        facts = clause_review.build_clause_facts("lockport", "ltsa", snippets, [], quality_rows)
        fee_fact = next(fact for fact in facts if fact.fact_family == "naes_om_fee")

        self.assertIn("numeric_integrity_review", fee_fact.quality_labels)
        self.assertTrue(fee_fact.requires_source_page_review)
        self.assertEqual(fee_fact.recommended_gt_models_status, "placeholder_until_source_review")

    def test_report_rendering_preserves_review_boundary(self) -> None:
        snippets = [
            self._snippet(
                seller_id="D-64",
                original_path="/Lockport/Commercial Agreements/NAES O&M Agreements/Amendment 10.pdf",
                keyword_family="service_om",
                text="NAES Operation and Maintenance Agreement Management Fee and Term clauses.",
            )
        ]
        facts = clause_review.build_clause_facts("lockport", "ltsa", snippets, [], [])
        leaves = [{"path": "fixed_fee.monthly_usd", "status": "placeholder", "value": None}]
        placeholder_review = clause_review.build_placeholder_review(leaves, facts)
        d2_review = clause_review.build_capability_gap_review(["LTSA-related capability constraints"], facts)

        report = clause_review.render_clause_review_report(
            "lockport",
            "ltsa",
            facts,
            snippets,
            [],
            [],
            leaves,
            placeholder_review,
            d2_review,
        )

        self.assertIn("does not run new OCR", report)
        self.assertIn("source-page or workbook validation", report)
        self.assertIn("Keep OEM LTSA-shaped fields as placeholders", report)

    def test_run_clause_review_generates_drafts_without_mutating_gt_models(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = root / "outputs" / "lockport"
            gt_root = root / "gt_models" / "data" / "assets" / "lockport"
            query_root = out / "query_runs" / "ltsa"
            (query_root / "search_index").mkdir(parents=True)
            (query_root / "01_candidates").mkdir(parents=True)
            (query_root / "03_quality").mkdir(parents=True)
            gt_root.mkdir(parents=True)

            snippet = self._snippet(
                seller_id="D-64",
                original_path="/Lockport/Commercial Agreements/NAES O&M Agreements/Amendment 10.pdf",
                keyword_family="service_om",
                text="NAES Operation and Maintenance Agreement Management Fee and Term clauses.",
            )
            self._write_jsonl(query_root / "search_index" / "snippets.jsonl", [snippet])
            self._write_jsonl(query_root / "01_candidates" / "selected_targets.jsonl", [])
            self._write_jsonl(query_root / "03_quality" / "ocr_quality_manifest.jsonl", [])

            original_ltsa = {
                "fixed_fee": {
                    "monthly_usd": {"value": None, "status": "placeholder", "source": "test"}
                }
            }
            original_capability = {
                "phase_2_data_gaps": {
                    "tier_2_open_d2_dataroom": {"value": ["Steam-host CURRENT status + counterparty"]}
                }
            }
            (gt_root / "ltsa_terms.yaml").write_text(yaml.safe_dump(original_ltsa), encoding="utf-8")
            (gt_root / "capability_envelope.yaml").write_text(yaml.safe_dump(original_capability), encoding="utf-8")

            facts, report, ltsa_draft, capability_draft = clause_review.run_clause_review(
                "lockport",
                "ltsa",
                out,
                gt_root,
            )

            self.assertGreaterEqual(len(facts), 1)
            self.assertIn("PHASE_4B_CLAUSE_REVIEW_CANDIDATES_REVIEW_REQUIRED", ltsa_draft)
            self.assertIn("Capability Envelope D2 Clause Review Draft", capability_draft)
            self.assertIn("LTSA Clause Review", report)
            self.assertEqual(yaml.safe_load((gt_root / "ltsa_terms.yaml").read_text(encoding="utf-8")), original_ltsa)

    def _snippet(self, *, seller_id: str, original_path: str, keyword_family: str, text: str) -> dict:
        return {
            "asset": "lockport",
            "query": "ltsa",
            "source_type": "pdf",
            "seller_id": seller_id,
            "original_path": original_path,
            "local_path": f"data/lockport/{Path(original_path).name}",
            "converted_path": (
                "outputs/lockport/query_runs/ltsa/02_search_surface/extraction/pdf_native/"
                f"{Path(original_path).stem}.md"
            ),
            "sheet_name": None,
            "keyword_family": keyword_family,
            "matched_terms": [],
            "snippet_text": text,
            "extraction_status": "ocr_converted_review",
        }

    def _write_jsonl(self, path: Path, rows: list[dict]) -> None:
        path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


if __name__ == "__main__":
    unittest.main()
