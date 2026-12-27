import sys
import unittest
from pathlib import Path
from urllib.parse import urldefrag
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import reconcile_semantic_inventory as semantic
import audit_editorial_metadata as metadata

class EditorialAuditTests(unittest.TestCase):
    def test_map_valid_and_missing_explicit(self):
        rows, stats = semantic.reconcile(report_missing=True)
        self.assertEqual(len(rows),stats["unique_language_query_pairs"])
        self.assertEqual(stats["invalid_canonical_urls"],[])
        self.assertEqual(stats["covered_canonical_urls"] + len(stats["unmapped_canonical_urls"]),stats["sitemap_urls"])
    def test_strict_missing_not_silently_accepted(self):
        correct=semantic.read_rows
        existing,_=semantic.reconcile(report_missing=True)
        target=urldefrag(existing[0]["Основная страница"]).url
        def drop_row(path):
            return [r for r in correct(path) if urldefrag(r["Основная страница"]).url != target]
        with patch.object(semantic,"read_rows",side_effect=drop_row):
            with self.assertRaisesRegex(ValueError,"Unmapped:"):
                semantic.reconcile()
            _, result=semantic.reconcile(report_missing=True)
            self.assertTrue(result["unmapped_canonical_urls"])
    def test_official_link_classifier(self):
        self.assertFalse(metadata.official_specific("https://vsrf.ru/"))
        self.assertFalse(metadata.official_specific("https://vsrf.ru.example.com/act"))
        self.assertFalse(metadata.official_specific("https://www.consultant.ru/document/cons_doc_LAW_123/"))
        self.assertTrue(metadata.official_specific("https://vsrf.ru/documents/own/"))
    def test_metadata_and_source_queue(self):
        result=metadata.report()
        self.assertGreater(result["pages"],0)
        self.assertEqual(result["invalid_jsonld"],[])
        for row in result["legal_editorial_pages_for_primary_source_review"]:
            self.assertNotIn(Path(row["page"]).name,metadata.NONLEGAL_EDITORIAL)
if __name__=="__main__":unittest.main()
