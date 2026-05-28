from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "navigator"))

import ocr_quality_audit  # noqa: E402


class NavigatorOcrQualityAuditTests(unittest.TestCase):
    def test_profile_text_labels_watermark_bleed_and_numeric_risk(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            md_path = Path(tmp) / "ocr.md"
            md_path.write_text(
                "\n".join(
                    [
                        "C o n f i d e n t i a l I n f r a s u r e",
                        "| Account | Value |",
                        "|---|---:|",
                        "| Fuel | 2,t8i75 |",
                        "| Confidential Infrasure |",
                    ]
                ),
                encoding="utf-8",
            )

            text_profile = ocr_quality_audit.profile_text(md_path)
            entry = self._entry("ocr_converted_review")
            labels = ocr_quality_audit.assign_quality_labels(entry, self._pdf_profile(), text_profile)

        self.assertIn("watermark_bleed_risk", labels)
        self.assertIn("numeric_integrity_review", labels)
        self.assertGreater(text_profile.numeric_alpha_count, 0)

    def test_profile_text_labels_watermark_only_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            md_path = Path(tmp) / "ocr.md"
            md_path.write_text("Confidential Infrasure\n" * 5, encoding="utf-8")

            text_profile = ocr_quality_audit.profile_text(md_path)
            entry = self._entry(
                "ocr_converted_review",
                validate={"failed_checks": ["unique tokens 2 < 100 - watermark-only output suspected"], "warnings": []},
            )
            labels = ocr_quality_audit.assign_quality_labels(entry, self._pdf_profile(), text_profile)

        self.assertIn("watermark_only_risk", labels)
        self.assertEqual(ocr_quality_audit.review_priority("ocr_converted_review", labels, entry), "high")

    def test_orientation_and_image_heavy_profiles_drive_visual_review(self) -> None:
        entry = self._entry("ocr_converted")
        pdf_profile = self._pdf_profile(landscape_page_count=2, image_heavy_sample_pages=1)
        text_profile = ocr_quality_audit.TextQualityProfile(
            exists=True,
            error=None,
            char_count=1000,
            line_count=10,
            unique_tokens=200,
            unique_tokens_without_watermark=200,
            non_watermark_char_count=1000,
            max_line_length=120,
            table_line_count=0,
            wide_table_line_count=0,
            table_column_counts={},
            table_column_drift=False,
            watermark_term_count=0,
            spaced_watermark_count=0,
            fragmented_watermark_table_lines=0,
            image_placeholder_count=1,
            numeric_alpha_count=0,
            scientific_notation_trap_count=0,
            stamp_or_barcode_term_count=0,
            sample_numeric_alpha_hits=[],
        )

        labels = ocr_quality_audit.assign_quality_labels(entry, pdf_profile, text_profile)

        self.assertIn("orientation_review", labels)
        self.assertIn("visual_artifact_review", labels)
        self.assertIn("stamp_or_barcode_review", labels)
        self.assertIn("signature_or_stamp_image_review", labels)

    def test_render_quality_report_includes_guardrails(self) -> None:
        row = {
            "seller_id": "D-1",
            "ocr_status": "ocr_converted_review",
            "review_priority": "high",
            "quality_labels": ["watermark_only_risk", "visual_artifact_review"],
            "priority_label": "NAES O&M agreements",
            "original_path": "/Lockport/Commercial Agreements/NAES O&M Agreements/First Amendment.pdf",
            "local_path": None,
            "name": "First Amendment.pdf",
            "recommended_action": "Do not use the OCR text as evidence.",
        }

        report = ocr_quality_audit.render_quality_report("lockport", "ltsa", [row])

        self.assertIn("Prior OCR Lessons Captured", report)
        self.assertIn("watermark_only_risk", report)
        self.assertIn("no LTSA absence conclusion", report)

    def _entry(self, status: str, validate: dict | None = None) -> dict:
        return {
            "ocr_status": status,
            "priority_group": 1,
            "page_count": 3,
            "target": {
                "seller_index": "D-1",
                "name": "First Amendment.pdf",
                "original_path": "/Lockport/Commercial Agreements/NAES O&M Agreements/First Amendment.pdf",
                "local_path": "data/lockport/First Amendment.pdf",
            },
            "triage": {"scanned": True},
            "validate": validate or {"failed_checks": [], "warnings": []},
        }

    def _pdf_profile(self, landscape_page_count: int = 0, image_heavy_sample_pages: int = 0) -> ocr_quality_audit.PdfProfile:
        return ocr_quality_audit.PdfProfile(
            exists=True,
            error=None,
            page_count=3,
            orientation_counts={"landscape": landscape_page_count} if landscape_page_count else {"portrait": 3},
            rotation_counts={"0": 3},
            mixed_orientation=False,
            rotated_page_count=0,
            landscape_page_count=landscape_page_count,
            sample_page_numbers=[1, 2, 3],
            sample_text_lengths=[0, 0, 0],
            sample_non_watermark_text_lengths=[0, 0, 0],
            sample_image_coverage_ratios=[0.9] if image_heavy_sample_pages else [0.0],
            image_heavy_sample_pages=image_heavy_sample_pages,
            detected_text_terms=[],
        )


if __name__ == "__main__":
    unittest.main()
