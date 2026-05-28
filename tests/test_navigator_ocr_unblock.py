from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "navigator"))

import ocr_unblock  # noqa: E402


class NavigatorOcrUnblockTests(unittest.TestCase):
    def test_select_ocr_targets_prioritizes_model_facing_groups_and_page_caps(self) -> None:
        manifest = [
            self._entry(1, "blocked_on_ocr", "/Lockport/Commercial Agreements/NAES O&M Agreements/First Amendment.pdf", 3),
            self._entry(2, "blocked_on_ocr", "/Lockport/Commercial Agreements/Delphi ESA between GM and LEA 042817.pdf", 48),
            self._entry(3, "blocked_on_ocr", "/Lockport/O&M Reports/Historical Inspection Reports/2006 GT-3 HGP.pdf", 113),
            self._entry(4, "converted", "/Lockport/Other/Tax/NAES Invoices.pdf", 10),
            self._entry(5, "blocked_on_ocr", "/Lockport/Other/Unrelated.pdf", 1),
        ]

        selected, skipped = ocr_unblock.select_ocr_targets(manifest, max_pages_per_doc=80, max_total_pages=60)

        self.assertEqual([row["priority_label"] for row in selected], ["NAES O&M agreements", "steam-host / ESA / GM context"])
        self.assertEqual(sum(row["page_count"] for row in selected), 51)
        skipped_statuses = {row["ocr_status"] for row in skipped}
        self.assertIn("skipped_page_limit", skipped_statuses)
        self.assertIn("not_in_target_scope", skipped_statuses)
        self.assertIn("capability_envelope.d2.active_steam_offtake_contract_terms", selected[1]["model_mappings"])

    def test_process_ocr_targets_uses_runner_and_extracts_snippets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            pdf_path = tmp_path / "First Amendment.pdf"
            pdf_path.write_bytes(b"%PDF fake")
            selected = [
                {
                    **self._entry(1, "blocked_on_ocr", "/Lockport/Commercial Agreements/NAES O&M Agreements/First Amendment.pdf", 3),
                    "priority_group": 1,
                    "priority_label": "NAES O&M agreements",
                    "model_mappings": ["ltsa_terms.yaml"],
                    "selection_reasons": ["naes_om_agreement"],
                    "page_count": 3,
                }
            ]
            selected[0]["target"]["local_path"] = pdf_path.as_posix()

            def runner(_pdf_path: Path, out_dir: Path, stem: str):
                out_md = out_dir / f"{stem}.md"
                out_md.parent.mkdir(parents=True, exist_ok=True)
                out_md.write_text("NAES O&M Agreement\nManagement Fee $120,000\n", encoding="utf-8")
                return 0, "", out_md, 0.1, ["fake"]

            manifest, snippets = ocr_unblock.process_ocr_targets(
                "lockport",
                "ltsa",
                selected,
                [],
                tmp_path / "ocr",
                runner=runner,
            )

        self.assertEqual(len(manifest), 1)
        self.assertIn(manifest[0]["ocr_status"], {"ocr_converted", "ocr_converted_review"})
        self.assertTrue(any(snippet["keyword_family"] == "service_om" for snippet in snippets))
        self.assertTrue(any("NAES" in snippet["matched_terms"] for snippet in snippets))

    def test_merge_ocr_snippets_replaces_previous_ocr_rows(self) -> None:
        existing = [
            {
                "extraction_status": "converted",
                "converted_path": "outputs/lockport/query_runs/ltsa/02_search_surface/extraction/pdf_native/a.md",
            },
            {
                "extraction_status": "ocr_converted",
                "converted_path": "outputs/lockport/query_runs/ltsa/03_ocr_unblock/extraction/pdf_ocr/old.md",
            },
        ]
        new = [
            {
                "extraction_status": "ocr_converted",
                "converted_path": "outputs/lockport/query_runs/ltsa/03_ocr_unblock/extraction/pdf_ocr/new.md",
            }
        ]

        merged = ocr_unblock.merge_ocr_snippets(
            existing,
            new,
            Path("outputs/lockport/query_runs/ltsa/03_ocr_unblock/extraction/pdf_ocr"),
        )

        self.assertEqual(len(merged), 2)
        self.assertEqual(
            merged[-1]["converted_path"],
            "outputs/lockport/query_runs/ltsa/03_ocr_unblock/extraction/pdf_ocr/new.md",
        )

    def test_report_renders_model_bridge_and_statuses(self) -> None:
        manifest = [
            {
                "target": self._entry(1, "blocked_on_ocr", "/Lockport/Commercial Agreements/NAES O&M Agreements/First Amendment.pdf", 3)["target"],
                "source_phase2_status": "blocked_on_ocr",
                "ocr_status": "ocr_converted_review",
                "priority_group": 1,
                "priority_label": "NAES O&M agreements",
                "model_mappings": ["ltsa_terms.yaml", "capability_envelope.d2.ltsa_related_constraints"],
                "selection_reasons": ["naes_om_agreement"],
                "triage": {"page_count": 3},
                "converted_path": "outputs/lockport/query_runs/ltsa/03_ocr_unblock/extraction/pdf_ocr/a.md",
                "page_count": 3,
                "backend": "docling_rapidocr_cpu",
                "duration_sec": 1.0,
                "exit_code": 0,
                "stderr_excerpt": "",
                "validate": {"passed": False},
                "run_timestamp": "2026-05-26T00:00:00+00:00",
            }
        ]
        snippets = [{"keyword_family": "service_om", "original_path": "/Lockport/A.pdf", "local_path": None, "snippet_text": "NAES O&M Agreement"}]

        report = ocr_unblock.render_ocr_report("lockport", "ltsa", manifest, snippets, max_pages_per_doc=80, max_total_pages=240)

        self.assertIn("Phase 3 targeted OCR", report)
        self.assertIn("capability_envelope.d2.ltsa_related_constraints", report)
        self.assertIn("ocr_converted_review", report)

    def _entry(self, rank: int, status: str, original_path: str, page_count: int) -> dict:
        return {
            "extraction_status": status,
            "target": {
                "rank": rank,
                "seller_index": f"D-{rank}",
                "name": Path(original_path).name,
                "original_path": original_path,
                "local_path": f"data/lockport/{Path(original_path).name}",
                "extension": ".pdf",
                "topic_tags": [],
                "reason_codes": [],
            },
            "triage": {
                "source_pdf": Path(original_path).name,
                "page_count": page_count,
                "scanned": True,
                "doc_class": "contract",
                "encrypted": False,
                "has_watermark": True,
                "page1_text_length": 0,
            },
        }


if __name__ == "__main__":
    unittest.main()
