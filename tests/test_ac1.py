"""AC1：SOP 标准结构参考稿至少 7 章，每章有用途与一个虚构示例。"""

import unittest

from sopkit import checks, data


class Ac1SopStructureTest(unittest.TestCase):
    def test_section_count_at_least_seven(self):
        sections = data.sop_sections()
        self.assertGreaterEqual(len(sections), 7, "参考稿章节数不足 7")
        self.assertEqual(list(range(1, len(sections) + 1)), [section["no"] for section in sections])

    def test_every_chapter_has_purpose_and_fictional_example(self):
        for section in data.sop_sections():
            with self.subTest(section=section["id"]):
                self.assertGreaterEqual(len(section["purpose"].strip()), 30)
                self.assertGreaterEqual(len(section["example"].strip()), 50)
                self.assertIn("虚构", section["example"], "示例必须显式标注虚构")
                self.assertGreaterEqual(len(section["example_full"].strip()), 40)

    def test_chapters_map_to_system_fields(self):
        payload = data.load("sop_sections.json")
        section_ids = {section["id"] for section in payload["sections"]}
        mapped = {item["section"] for item in payload["system_mapping"]}
        self.assertEqual(section_ids, mapped)

    def test_structure_document_mentions_every_chapter(self):
        doc = data.doc_text("sop-standard-structure.md")
        for section in data.sop_sections():
            self.assertIn(section["title"], doc)
        self.assertIn("虚构示例", doc)

    def test_ac1_report_all_green(self):
        failed = [result.render_line() for result in checks.check_ac1() if not result.passed]
        self.assertEqual([], failed)


if __name__ == "__main__":
    unittest.main()
