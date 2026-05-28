from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "navigator"))

import inventory  # noqa: E402


class NavigatorInventoryTests(unittest.TestCase):
    def test_strip_local_numeric_prefix_preserves_seller_filename_numbers(self) -> None:
        self.assertEqual(inventory.strip_local_numeric_prefix("3.1.2.10 Eighth Amendment.pdf"), "Eighth Amendment.pdf")
        self.assertEqual(inventory.strip_local_numeric_prefix("3.0 Lockport"), "Lockport")
        self.assertEqual(inventory.strip_local_numeric_prefix("12 - F2D CBS Registration.pdf"), "12 - F2D CBS Registration.pdf")

    def test_parse_seller_index_splits_files_and_folders(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "index.xlsx"
            self._write_index(
                path,
                [
                    ("FOLDER", "F-1", "Commercial Agreements", "/Lockport/Commercial Agreements/", None),
                    ("FILE", "D-1", "LEA O&M Agreement w Addendum.pdf", "/Lockport/Commercial Agreements/NAES O&M Agreements/LEA O&M Agreement w Addendum.pdf", None),
                ],
            )

            files, folders = inventory.parse_seller_index(path)

        self.assertEqual(len(files), 1)
        self.assertEqual(len(folders), 1)
        self.assertEqual(files[0].seller_index, "D-1")
        self.assertEqual(files[0].name, "LEA O&M Agreement w Addendum.pdf")

    def test_seller_paths_match_numbered_local_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            asset_root = Path(tmp) / "lockport"
            local = asset_root / "3.0 Lockport" / "3.1 Commercial Agreements" / "3.1.2 NAES O&M Agreements"
            local.mkdir(parents=True)
            file_path = local / "3.1.2.12 LEA O&M Agreement w Addendum.pdf"
            file_path.write_text("placeholder", encoding="utf-8")

            local_map = inventory.build_local_file_map(asset_root)
            key = inventory.normalize_seller_path_parts(
                "/Lockport/Commercial Agreements/NAES O&M Agreements/LEA O&M Agreement w Addendum.pdf"
            )

        self.assertEqual(local_map[key], file_path)

    def test_classify_record_assigns_source_class_and_tags(self) -> None:
        record = {
            "name": "Lockport Trial Balances 2024- Feb 2026.xlsx",
            "original_path": "/Lockport/Financial Statements/Trial Balances/Lockport Trial Balances 2024- Feb 2026.xlsx",
            "updated_path": None,
            "folder_path": "Lockport/Financial Statements/Trial Balances",
            "top_section": "Financial Statements",
        }

        source_class, confidence, tags = inventory.classify_record(record)

        self.assertEqual(source_class, "financial_statement")
        self.assertGreaterEqual(confidence, 0.8)
        self.assertIn("financial_evidence", tags)

    def test_ltsa_candidate_ranking_prioritizes_direct_hits(self) -> None:
        records = [
            self._record("Trial Balance.xlsx", "Financial Statements", ["financial_evidence"], "financial_statement"),
            self._record("LEA O&M Agreement w Addendum.pdf", "Commercial Agreements", ["service_om"], "commercial_agreement"),
            self._record("OEM Long-Term Service Agreement.pdf", "Commercial Agreements", ["ltsa_direct"], "commercial_agreement"),
        ]

        ranked = inventory.rank_ltsa_candidates(records)

        self.assertEqual(ranked[0]["name"], "OEM Long-Term Service Agreement.pdf")
        self.assertEqual(ranked[0]["rank"], 1)
        self.assertGreater(ranked[0]["score"], ranked[1]["score"])

    def test_build_catalog_uses_index_and_matches_all_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            data_root = Path(tmp) / "data"
            asset_root = data_root / "lockport"
            local = asset_root / "3.0 Lockport" / "3.1 Commercial Agreements" / "3.1.2 NAES O&M Agreements"
            local.mkdir(parents=True)
            (local / "3.1.2.12 LEA O&M Agreement w Addendum.pdf").write_text("placeholder", encoding="utf-8")
            self._write_index(
                asset_root / "index-2026.xlsx",
                [
                    ("FOLDER", "F-17", "NAES O&M Agreements", "/Lockport/Commercial Agreements/NAES O&M Agreements/", None),
                    ("FILE", "D-68", "LEA O&M Agreement w Addendum.pdf", "/Lockport/Commercial Agreements/NAES O&M Agreements/LEA O&M Agreement w Addendum.pdf", None),
                ],
            )

            records, summary = inventory.build_catalog("lockport", data_root)

        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["match_status"], "matched")
        self.assertEqual(summary["seller_folder_count"], 1)
        self.assertEqual(summary["matched_file_count"], 1)

    def _write_index(self, path: Path, rows: list[tuple[str, str, str, str, str | None]]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Index"
        sheet.append(["Kind", "Index", "Name", "Original Path", "Updated Path"])
        for row in rows:
            sheet.append(list(row))
        workbook.save(path)

    def _record(self, name: str, section: str, tags: list[str], source_class: str) -> dict:
        return {
            "seller_index": None,
            "name": name,
            "original_path": f"/Lockport/{section}/{name}",
            "local_path": None,
            "extension": Path(name).suffix.lower(),
            "top_section": section,
            "source_class": source_class,
            "topic_tags": tags,
            "match_status": "matched",
        }


if __name__ == "__main__":
    unittest.main()
