from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "navigator"))

import service_structure_assessment as assessment  # noqa: E402


class NavigatorServiceStructureAssessmentTests(unittest.TestCase):
    def test_contract_layer_classification_separates_stack_layers(self) -> None:
        cases = [
            (
                "NAES Operation and Maintenance Agreement with management fee and reimbursable cost terms",
                "third_party_om_operator",
            ),
            (
                "GE Contractual Service Agreement for turbine service, EOH, CI/MI and covered parts",
                "oem_ltsa_or_oem_csa",
            ),
            (
                "GE Energy Services HGP outage report and hot gas path inspection findings",
                "major_maintenance_or_inspection",
            ),
            (
                "CCI ISDA Credit Support Annex and Energy Management Agreement for CCES",
                "energy_management_or_credit_support",
            ),
            (
                "GMCH Energy Sales Agreement for Delphi steam host and steam offtake",
                "steam_host_or_esa",
            ),
        ]

        for text, expected_layer in cases:
            with self.subTest(expected_layer=expected_layer):
                self.assertIn(expected_layer, assessment.classify_contract_layers(text))

    def test_false_positive_csa_does_not_count_as_oem_service_agreement(self) -> None:
        text = "CCES CSA and ISDA credit support schedule for CCI energy management"

        layers = assessment.classify_contract_layers(text)

        self.assertIn("energy_management_or_credit_support", layers)
        self.assertNotIn("oem_ltsa_or_oem_csa", layers)

    def test_placeholder_enumeration_from_ltsa_terms_yaml_shape(self) -> None:
        data = {
            "fixed_fee": {
                "monthly_usd": {"value": None, "status": "placeholder", "source": "Athens prototype"}
            },
            "inspection_ci": {
                "interval_eoh": {"value": 24000, "status": "placeholder"}
            },
            "metadata": {"note": "not a value/status leaf"},
        }

        leaves = assessment.enumerate_value_status_leaves(data)

        self.assertEqual([leaf["path"] for leaf in leaves], ["fixed_fee.monthly_usd", "inspection_ci.interval_eoh"])
        self.assertTrue(all("status" in leaf for leaf in leaves))

    def test_d2_gap_loading_from_capability_envelope_yaml_shape(self) -> None:
        data = {
            "phase_2_data_gaps": {
                "tier_2_open_d2_dataroom": {
                    "value": [
                        "Steam-host CURRENT status + counterparty",
                        "LTSA-related capability constraints",
                    ]
                }
            }
        }

        gaps = assessment.load_capability_d2_gaps(data)

        self.assertEqual(gaps, ["Steam-host CURRENT status + counterparty", "LTSA-related capability constraints"])

    def test_ocr_quality_labels_propagate_into_source_backed_findings(self) -> None:
        snippets = [
            self._snippet(
                seller_id="D-1",
                original_path="/Lockport/Commercial Agreements/NAES O&M Agreements/LEA O&M Agreement.pdf",
                text="NAES Operation and Maintenance Agreement includes management fee and reimbursable cost terms.",
            )
        ]
        quality_rows = [
            {
                "seller_id": "D-1",
                "original_path": snippets[0]["original_path"],
                "ocr_status": "ocr_converted_review",
                "quality_labels": ["numeric_integrity_review", "stamp_or_barcode_review"],
            }
        ]

        findings = assessment.build_findings(
            "lockport",
            snippets,
            [],
            quality_rows,
            [{"path": "fixed_fee.monthly_usd", "status": "placeholder", "value": None}],
            [],
        )

        naes = next(finding for finding in findings if finding.finding_key == "naes_om_operator_layer_supported")
        self.assertIn("numeric_integrity_review", naes.quality_labels)
        self.assertTrue(naes.requires_source_page_review)
        self.assertEqual(naes.recommended_gt_models_status, "placeholder_until_source_review")

    def test_report_rendering_allows_oem_ltsa_and_om_layers_simultaneously(self) -> None:
        snippets = [
            self._snippet(
                seller_id="D-1",
                original_path="/Lockport/Commercial Agreements/NAES O&M Agreements/LEA O&M Agreement.pdf",
                text="NAES Operation and Maintenance Agreement includes operator and management fee terms.",
            ),
            self._snippet(
                seller_id="D-2",
                original_path="/Lockport/Commercial Agreements/OEM LTSA.pdf",
                text="GE Contractual Service Agreement for turbine service, EOH, CI/MI and covered parts.",
            ),
        ]
        leaves = [{"path": "fixed_fee.monthly_usd", "status": "placeholder", "value": None}]
        findings = assessment.build_findings("lockport", snippets, [], [], leaves, [])
        coverage = assessment.build_source_coverage("lockport", snippets, [], [], findings, leaves, [])
        impact = assessment.ltsa_placeholder_impact(leaves, findings)

        report = assessment.render_contract_stack_report(
            "lockport",
            findings,
            coverage["contract_layers"],
            leaves,
            [],
            impact,
        )

        self.assertIn("third-party O&M operator layer is supported", report)
        self.assertIn("OEM LTSA/OEM CSA layer is supported", report)
        self.assertIn("Both layers can exist", report)

    def test_run_assessment_generates_draft_without_mutating_gt_models_root(self) -> None:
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
                seller_id="D-1",
                original_path="/Lockport/Commercial Agreements/NAES O&M Agreements/LEA O&M Agreement.pdf",
                text="NAES Operation and Maintenance Agreement includes operator terms.",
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

            findings, coverage, report, export_draft, capability_report = assessment.run_assessment(
                "lockport",
                "ltsa",
                out,
                gt_root,
            )

            self.assertGreaterEqual(len(findings), 1)
            self.assertIn("draft_status", export_draft)
            self.assertIn("Capability Envelope D2 Findings", capability_report)
            self.assertIn("Contract-Stack Assessment", report)
            self.assertEqual(yaml.safe_load((gt_root / "ltsa_terms.yaml").read_text(encoding="utf-8")), original_ltsa)
            self.assertEqual(coverage["input_counts"]["snippets"], 1)

    def _snippet(self, *, seller_id: str, original_path: str, text: str) -> dict:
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
            "keyword_family": "service_om",
            "matched_terms": ["NAES", "O&M Agreement"],
            "snippet_text": text,
            "extraction_status": "converted",
        }

    def _write_jsonl(self, path: Path, rows: list[dict]) -> None:
        path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


if __name__ == "__main__":
    unittest.main()
