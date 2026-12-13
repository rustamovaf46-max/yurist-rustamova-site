from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import audit_editorial_backlog as audit


class EditorialHistory(unittest.TestCase):
    def test_complete_history_is_accepted(self):
        with patch.object(audit, "git", return_value="false\n"):
            audit.require_complete_history()

    def test_shallow_history_and_unknown_state_do_not_generate_debt(self):
        for state in ("true\n", ""):
            with self.subTest(state=state), patch.object(audit, "git", return_value=state):
                with self.assertRaisesRegex(RuntimeError, "complete Git history"):
                    audit.collect(audit.NEW_START)

    def collect_fixture(self, as_of, rewrite_dates):
        introductions = {
            "legacy.html": date(2026, 11, 11),
            "new.html": date(2026, 11, 13),
        }
        with TemporaryDirectory() as directory:
            root = Path(directory)
            names = tuple(introductions)
            ru = "<article><h2>Section</h2>Body</article>"
            (root / "sudebnaya-praktika-i-obraztsy.html").write_text(
                "".join(f'<a href="/{p}" class="legal-article">{p}</a>' for p in names),
                encoding="utf-8",
            )
            (root / "praktika-vs-i-ks.html").write_text("", encoding="utf-8")
            (root / "sitemap.xml").write_text(
                "<urlset>" + "".join(f"<url><loc>https://example.com/{p}</loc></url>"
                                    for p in names) + "</urlset>",
                encoding="utf-8",
            )
            for name in names:
                (root / name).write_text(ru, encoding="utf-8")
            with (
                patch.object(audit, "ROOT", root),
                patch.object(audit, "require_complete_history"),
                patch.object(audit, "source_added_on", side_effect=introductions.get),
                patch.object(audit, "rewrite_days", side_effect=lambda path, _: rewrite_dates[path]),
            ):
                return audit.collect(as_of)

    def test_rewrites_continue_counting_after_original_library_is_complete(self):
        ledger = self.collect_fixture(date(2026, 11, 15), {
            "legacy.html": ["2026-11-12", "2026-11-13", "2026-11-14"],
            "new.html": ["2026-11-13", "2026-11-15"],
        })
        self.assertEqual(ledger["original_library_articles"], 1)
        self.assertEqual(ledger["original_articles_rewritten_candidates"], 1)
        self.assertEqual(ledger["rewrites_expected"], 4)
        self.assertEqual(ledger["substantial_rewrite_candidates_in_git"], 4)
        self.assertEqual(ledger["rewrite_source_deficit_lower_bound"], 0)
        self.assertNotIn({"path": "new.html", "date": "2026-11-13"},
                         ledger["rewrite_candidates"])
        self.assertEqual(len(ledger["translation_sets_missing_or_abbreviated_by_heuristic"]), 2)

    def test_backfill_does_not_hide_calendar_gap_or_credit_new_article_edit(self):
        history = {
            "legacy.html": ["2026-11-12", "2026-11-13", "2026-11-14"],
            "new.html": ["2026-11-13", "2026-11-14"],
        }
        ledger = self.collect_fixture(date(2026, 11, 15), history)
        self.assertEqual(ledger["rewrite_source_deficit_lower_bound"], 0)
        self.assertEqual(ledger["rewrite_absent_calendar_days"], ["2026-11-15"])

        history["legacy.html"].remove("2026-11-13")
        ledger = self.collect_fixture(date(2026, 11, 15), history)
        self.assertEqual(ledger["rewrite_source_deficit_lower_bound"], 1)
        self.assertEqual(ledger["rewrite_absent_calendar_days"],
                         ["2026-11-13", "2026-11-15"])
