from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "navigator"))

from output_layout import NavigatorOutputLayout, first_existing, legacy_snippets  # noqa: E402


class NavigatorOutputLayoutTests(unittest.TestCase):
    def test_query_run_paths_are_grouped_by_query_and_phase(self) -> None:
        layout = NavigatorOutputLayout(Path("outputs/lockport"))
        ltsa = layout.query("ltsa")

        self.assertEqual(layout.navigation_md, Path("outputs/lockport/catalog/navigation.md"))
        self.assertEqual(ltsa.candidates_jsonl, Path("outputs/lockport/query_runs/ltsa/01_candidates/candidates.jsonl"))
        self.assertEqual(ltsa.snippets_jsonl, Path("outputs/lockport/query_runs/ltsa/search_index/snippets.jsonl"))
        self.assertEqual(ltsa.pdf_native_manifest, Path("outputs/lockport/query_runs/ltsa/02_search_surface/extraction/pdf_native/manifest.json"))
        self.assertEqual(ltsa.pdf_ocr_manifest, Path("outputs/lockport/query_runs/ltsa/03_ocr_unblock/extraction/pdf_ocr/manifest.json"))
        self.assertEqual(ltsa.clause_facts_jsonl, Path("outputs/lockport/query_runs/ltsa/04b_clause_review/clause_facts.jsonl"))
        self.assertEqual(ltsa.validated_facts_jsonl, Path("outputs/lockport/query_runs/ltsa/04c_source_validation/validated_facts.jsonl"))
        self.assertEqual(ltsa.source_review_queue_md, Path("outputs/lockport/query_runs/ltsa/04c_source_validation/source_review_queue.md"))
        self.assertEqual(ltsa.page_review_packet_md, Path("outputs/lockport/query_runs/ltsa/04d_page_citations/page_review_packet.md"))
        self.assertEqual(ltsa.page_citations_jsonl, Path("outputs/lockport/query_runs/ltsa/04d_page_citations/page_citations.jsonl"))

    def test_first_existing_supports_legacy_read_fallbacks(self) -> None:
        primary = Path("missing/primary.jsonl")
        legacy = legacy_snippets(Path("outputs/lockport"))

        self.assertEqual(first_existing(primary, legacy), primary)


if __name__ == "__main__":
    unittest.main()
