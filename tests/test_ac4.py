"""AC4：公开来源不少于 8 条且都有访问日期；可借鉴点不少于 5 条。"""

import csv
import io
import unittest
from datetime import date

from sopkit import checks, data
from sopkit.checks import OFFICIAL_HOSTS


class Ac4SourcesTest(unittest.TestCase):
    def setUp(self):
        self.items = data.sources()
        self.transfer = data.transfer()

    def test_at_least_eight_sources_with_access_date(self):
        self.assertGreaterEqual(len(self.items), 8)
        for item in self.items:
            with self.subTest(source=item["id"]):
                parsed = date.fromisoformat(item["accessed_on"])
                self.assertLessEqual(parsed, date.today())
                self.assertTrue(item["url"].startswith("https://"))
                self.assertTrue(any(host in item["url"] for host in OFFICIAL_HOSTS))
                self.assertTrue(item["claims"])

    def test_urls_are_unique(self):
        urls = [item["url"] for item in self.items]
        self.assertEqual(len(urls), len(set(urls)))

    def test_every_tool_has_multiple_sources(self):
        counts = {}
        for item in self.items:
            counts[item["tool"]] = counts.get(item["tool"], 0) + 1
        self.assertEqual(3, len(counts))
        for tool, count in counts.items():
            self.assertGreaterEqual(count, 2, tool)

    def test_transfer_points_have_evidence(self):
        known = data.source_map()
        self.assertGreaterEqual(len(self.transfer["applicable"]), 5)
        self.assertGreaterEqual(len(self.transfer["not_applicable"]), 3)
        for item in self.transfer["applicable"]:
            self.assertTrue(item["maps_to"])
            self.assertTrue(item["evidence"])
            for source_id in item["evidence"]:
                self.assertIn(source_id, known)

    def test_csv_matches_registry(self):
        rows = list(csv.DictReader(io.StringIO(data.doc_text("sources.csv"))))
        self.assertEqual(len(self.items), len(rows))
        self.assertEqual({"id", "tool", "publisher", "title", "kind", "url", "accessed_on", "used_for", "claims"}, set(rows[0].keys()))
        self.assertEqual({item["id"] for item in self.items}, {row["id"] for row in rows})

    def test_ac4_report_all_green(self):
        failed = [result.render_line() for result in checks.check_ac4() if not result.passed]
        self.assertEqual([], failed)


if __name__ == "__main__":
    unittest.main()
