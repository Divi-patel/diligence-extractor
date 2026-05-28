from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "navigator"))

import search_surface  # noqa: E402


class NavigatorSearchSurfaceTests(unittest.TestCase):
    def test_select_focused_targets_uses_phase_2_rules(self) -> None:
        candidates = [
            self._candidate(1, "/Lockport/Commercial Agreements/NAES O&M Agreements/A.pdf", ".pdf", ["service_om"]),
            self._candidate(90, "/Lockport/Financial Statements/Trial Balances/TB.xlsx", ".xlsx", ["financial_evidence"]),
            self._candidate(39, "/Lockport/O&M Reports/Inspection.pdf", ".pdf", ["major_maintenance"]),
            self._candidate(121, "/Lockport/O&M Reports/Late Workbook.xlsx", ".xlsx", []),
            self._candidate(150, "/Lockport/O&M Reports/Noise.pdf", ".pdf", []),
        ]

        selected = search_surface.select_focused_targets(candidates)

        paths = {row["original_path"] for row in selected}
        self.assertIn("/Lockport/Commercial Agreements/NAES O&M Agreements/A.pdf", paths)
        self.assertIn("/Lockport/Financial Statements/Trial Balances/TB.xlsx", paths)
        self.assertIn("/Lockport/O&M Reports/Inspection.pdf", paths)
        self.assertNotIn("/Lockport/O&M Reports/Late Workbook.xlsx", paths)
        self.assertNotIn("/Lockport/O&M Reports/Noise.pdf", paths)

    def test_keyword_matching_and_text_snippet_extraction(self) -> None:
        text = "\n".join(
            [
                "Header",
                "This O&M Agreement is with NAES.",
                "The CSA includes an availability guarantee.",
                "Footer",
            ]
        )
        source = self._candidate(1, "/Lockport/Commercial Agreements/NAES O&M Agreements/A.pdf", ".pdf", ["service_om"])

        snippets = search_surface.extract_text_snippets(
            text,
            asset="lockport",
            query="ltsa",
            source=source,
            converted_path="outputs/lockport/query_runs/ltsa/02_search_surface/extraction/pdf_native/a.md",
            extraction_status="converted",
        )

        families = {snippet["keyword_family"] for snippet in snippets}
        self.assertIn("service_om", families)
        self.assertIn("commercial_context", families)
        self.assertIn("performance_guarantee", families)
        self.assertTrue(any("NAES" in snippet["matched_terms"] for snippet in snippets))
        self.assertFalse(any(r"\bNAES\b" in snippet["matched_terms"] for snippet in snippets))
        self.assertTrue(any("O&M Agreement" in snippet["snippet_text"] for snippet in snippets))

    def test_profile_workbook_collects_metadata_and_snippets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "trial_balance.xlsx"
            workbook = Workbook()
            sheet = workbook.active
            sheet.title = "022026 LEA"
            sheet.append(["Account", "Description", "Ending Balance"])
            sheet.append(["50010", "NAES fixed fee invoice", 123.45])
            sheet.append(["50020", "Equivalent operating hours reserve", 456.78])
            workbook.save(path)

            target = self._candidate(82, "/Lockport/Financial Statements/Trial Balances/TB.xlsx", ".xlsx", ["financial_evidence"])
            target["local_path"] = path.as_posix()

            profile, snippets = search_surface.profile_workbook("lockport", "ltsa", target)

        self.assertEqual(profile["status"], "profiled")
        self.assertEqual(profile["sheets"][0]["sheet_name"], "022026 LEA")
        self.assertGreaterEqual(profile["sheets"][0]["keyword_hits"]["service_om"], 1)
        self.assertGreaterEqual(profile["sheets"][0]["keyword_hits"]["financial_evidence"], 1)
        self.assertTrue(any(snippet["source_type"] == "workbook" for snippet in snippets))

    def test_report_rendering_includes_status_and_next_actions(self) -> None:
        target = self._candidate(1, "/Lockport/Commercial Agreements/NAES O&M Agreements/A.pdf", ".pdf", ["service_om"])
        pdf_manifest = [
            {
                "target": target,
                "extraction_status": "blocked_on_ocr",
                "triage": {"scanned": True, "encrypted": False, "doc_class": "contract"},
            }
        ]
        snippets = [
            {
                "keyword_family": "service_om",
                "original_path": target["original_path"],
                "local_path": target["local_path"],
                "sheet_name": None,
                "snippet_text": "This O&M Agreement mentions NAES.",
                "extraction_status": "converted",
            }
        ]

        report = search_surface.render_search_surface_report("lockport", "ltsa", [target], pdf_manifest, [], snippets)

        self.assertIn("blocked_on_ocr", report)
        self.assertIn("service_om", report)
        self.assertIn("Do not update `gt_models`", report)

    def _candidate(self, rank: int, original_path: str, extension: str, tags: list[str]) -> dict:
        return {
            "rank": rank,
            "score": 100 - rank,
            "seller_index": f"D-{rank}",
            "name": Path(original_path).name,
            "original_path": original_path,
            "local_path": f"data/lockport/3.0 Lockport/{Path(original_path).name}",
            "extension": extension,
            "source_class": "commercial_agreement",
            "topic_tags": tags,
            "match_status": "matched",
        }


if __name__ == "__main__":
    unittest.main()
