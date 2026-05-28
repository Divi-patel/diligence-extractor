from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "navigator"))

import page_citations  # noqa: E402


class NavigatorPageCitationTests(unittest.TestCase):
    def test_native_pdf_text_hits_use_exact_pages(self) -> None:
        validation = {
            "status": "source_text_verified",
            "page_hits": [{"page": 5}, {"page": 2}, {"page": 5}],
        }

        pages, method, confidence = page_citations.selected_pages_for_validation(validation, page_count=10)

        self.assertEqual(pages, [2, 5])
        self.assertEqual(method, "exact_native_text_page_hits")
        self.assertEqual(confidence, "HIGH")

    def test_short_ocr_document_renders_all_pages(self) -> None:
        validation = {"status": "source_page_review_required", "converted_path": None}

        pages, method, confidence = page_citations.selected_pages_for_validation(validation, page_count=3)

        self.assertEqual(pages, [1, 2, 3])
        self.assertEqual(method, "full_short_document")
        self.assertEqual(confidence, "HIGH")

    def test_ocr_markdown_position_estimates_page_window(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ocr.md"
            text = "\n".join([f"prefix line {idx}" for idx in range(100)])
            text += "\nARTICLE X Billing and Payment steam invoice terms\n"
            text += "\n".join([f"tail line {idx}" for idx in range(100)])
            path.write_text(text, encoding="utf-8")
            validation = {
                "status": "source_page_review_required",
                "converted_path": path.as_posix(),
                "snippet_text": "ARTICLE X Billing and Payment steam invoice terms",
            }

            pages, method, confidence = page_citations.selected_pages_for_validation(validation, page_count=20)

        self.assertEqual(method, "estimated_from_ocr_markdown_position")
        self.assertEqual(confidence, "MEDIUM")
        self.assertEqual(len(pages), 3)
        self.assertTrue(all(1 <= page <= 20 for page in pages))

    def test_build_page_citations_preserves_original_paths_without_rendering(self) -> None:
        validated_facts = [
            {
                "fact_id": "lockport.ltsa.source_validation.naes_om_term",
                "fact_family": "naes_om_term",
                "validation_status": "queued_for_source_page_review",
                "source_validations": [
                    {
                        "status": "source_page_review_required",
                        "seller_id": "D-64",
                        "source_type": "pdf",
                        "original_path": "/Lockport/Commercial Agreements/NAES.pdf",
                        "local_path": "missing.pdf",
                        "converted_path": None,
                        "quality_labels": ["watermark_bleed_risk"],
                        "candidate_values": {"dates": ["December 31, 2024"], "amounts": []},
                    }
                ],
                "supplemental_validations": [],
            }
        ]

        citations = page_citations.build_page_citations(
            "lockport",
            "ltsa",
            validated_facts,
            Path("outputs/lockport/query_runs/ltsa/04d_page_citations/rendered_pages"),
            render_images=False,
        )

        self.assertEqual(len(citations), 1)
        self.assertEqual(citations[0].seller_id, "D-64")
        self.assertEqual(citations[0].original_path, "/Lockport/Commercial Agreements/NAES.pdf")
        self.assertEqual(citations[0].candidate_values["dates"], ["December 31, 2024"])


if __name__ == "__main__":
    unittest.main()
