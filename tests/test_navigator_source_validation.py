from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import yaml
from openpyxl import Workbook

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "navigator"))

import source_validation  # noqa: E402


class NavigatorSourceValidationTests(unittest.TestCase):
    def test_parse_row_number_from_workbook_snippet(self) -> None:
        self.assertEqual(source_validation.parse_row_number("row 37: Accrued Incentive Fee--NAES"), 37)
        self.assertIsNone(source_validation.parse_row_number("NAES Incentive Fee"))

    def test_validate_workbook_ref_loads_row_and_cells(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fees.xlsx"
            workbook = Workbook()
            sheet = workbook.active
            sheet.title = "Sheet1"
            sheet.append(["Account", "Description", "Ending Balance"])
            sheet.append(["21040", "Accrued Incentive Fee--NAES", -82775.62])
            workbook.save(path)

            ref = {
                "source_type": "workbook",
                "local_path": path.as_posix(),
                "sheet_name": "Sheet1",
                "snippet_text": "row 2: 21040 | Accrued Incentive Fee--NAES | -82775.62",
                "matched_terms": ["NAES"],
                "original_path": "/Lockport/Trial Balance.xlsx",
            }

            validation = source_validation.validate_source_ref(ref)

        self.assertEqual(validation["status"], "validated_from_workbook_row")
        self.assertEqual(validation["row_number"], 2)
        self.assertIn("Accrued Incentive Fee--NAES", validation["row_text"])
        self.assertTrue(any(cell["cell"] == "B2" for cell in validation["cell_refs"]))
        self.assertTrue(any(cell["cell"] == "C2" for cell in validation["numeric_values"]))

    def test_ocr_quality_ref_is_queued_not_validated(self) -> None:
        ref = {
            "source_type": "pdf",
            "local_path": "missing.pdf",
            "extraction_status": "ocr_converted_review",
            "quality_labels": ["watermark_bleed_risk", "table_layout_review"],
            "snippet_text": "Management Fee $100,000",
        }

        validation = source_validation.validate_source_ref(ref)

        self.assertEqual(validation["status"], "source_page_review_required")
        self.assertIn("watermark_bleed_risk", validation["quality_labels"])
        self.assertIn("$100,000", validation["candidate_values"]["amounts"])

    def test_build_validated_facts_adds_workbook_supplement_for_fee_facts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "trial_balance.xlsx"
            workbook = Workbook()
            sheet = workbook.active
            sheet.title = "022026 LEA"
            sheet.append(["Account", "Description", "Ending Balance"])
            sheet.append(["21040", "Accrued Incentive Fee--NAES", -82775.62])
            workbook.save(path)

            facts = [
                {
                    "fact_id": "lockport.ltsa.clause_review.naes_om_fee",
                    "fact_family": "naes_om_fee",
                    "contract_layer": "third_party_om_operator",
                    "status": "candidate_supported",
                    "candidate_value": "Candidate NAES fee language found.",
                    "model_targets": ["ltsa_terms.fixed_fee"],
                    "source_refs": [
                        {
                            "source_type": "pdf",
                            "local_path": "missing.pdf",
                            "extraction_status": "ocr_converted",
                            "quality_labels": ["watermark_bleed_risk"],
                            "snippet_text": "Management Fee $100,000",
                        }
                    ],
                    "quality_labels": ["watermark_bleed_risk"],
                    "review_instructions": "Review source pages.",
                }
            ]
            snippets = [
                {
                    "source_type": "workbook",
                    "local_path": path.as_posix(),
                    "sheet_name": "022026 LEA",
                    "snippet_text": "row 2: 21040 | Accrued Incentive Fee--NAES | -82775.62",
                    "matched_terms": ["NAES"],
                    "original_path": "/Lockport/Trial Balance.xlsx",
                }
            ]

            validated = source_validation.build_validated_facts("lockport", "ltsa", facts, snippets)

        self.assertEqual(len(validated), 1)
        self.assertEqual(validated[0].validation_status, "partially_validated_source_review_remaining")
        self.assertEqual(validated[0].supplemental_validations[0]["status"], "validated_from_workbook_row")
        self.assertEqual(validated[0].recommended_gt_models_status, "placeholder_until_remaining_source_review")

    def test_run_source_validation_writes_review_drafts_without_mutating_gt_models(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = root / "outputs" / "lockport"
            query_root = out / "query_runs" / "ltsa"
            gt_root = root / "gt_models" / "data" / "assets" / "lockport"
            (query_root / "04b_clause_review").mkdir(parents=True)
            (query_root / "search_index").mkdir(parents=True)
            (query_root / "03_quality").mkdir(parents=True)
            gt_root.mkdir(parents=True)

            fact = {
                "fact_id": "lockport.ltsa.clause_review.oem_ltsa_direct_coverage",
                "fact_family": "oem_ltsa_direct_coverage",
                "contract_layer": "oem_ltsa_or_oem_csa",
                "status": "not_found_in_current_surface",
                "candidate_value": None,
                "model_targets": ["ltsa_terms.eoh_reserve"],
                "source_refs": [],
                "quality_labels": [],
                "review_instructions": "Preserve placeholders.",
            }
            self._write_jsonl(query_root / "04b_clause_review" / "clause_facts.jsonl", [fact])
            self._write_jsonl(query_root / "search_index" / "snippets.jsonl", [])
            self._write_jsonl(query_root / "03_quality" / "ocr_quality_manifest.jsonl", [])

            original_ltsa = {"eoh_reserve": {"value": None, "status": "placeholder"}}
            original_capability = {
                "phase_2_data_gaps": {
                    "tier_2_open_d2_dataroom": {"value": ["LTSA-related capability constraints"]}
                }
            }
            (gt_root / "ltsa_terms.yaml").write_text(yaml.safe_dump(original_ltsa), encoding="utf-8")
            (gt_root / "capability_envelope.yaml").write_text(yaml.safe_dump(original_capability), encoding="utf-8")

            validated, coverage, report, ltsa_draft, capability_draft = source_validation.run_source_validation(
                "lockport",
                "ltsa",
                out,
                gt_root,
            )

        self.assertEqual(validated[0].validation_status, "not_found_in_current_surface")
        self.assertIn("PHASE_4C_SOURCE_VALIDATION_REVIEW_REQUIRED", ltsa_draft)
        self.assertIn("Capability Envelope D2 Source Validation Draft", capability_draft)
        self.assertIn("Source Validation Queue", report)
        self.assertEqual(coverage["input_counts"]["clause_facts"], 1)

    def _write_jsonl(self, path: Path, rows: list[dict]) -> None:
        path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


if __name__ == "__main__":
    unittest.main()
