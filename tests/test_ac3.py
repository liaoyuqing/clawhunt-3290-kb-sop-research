"""AC3：AI 问答小节写明各工具是否引用来源、是否遵守页面权限。"""

import unittest

from sopkit import checks, data


class Ac3AiQaTest(unittest.TestCase):
    def setUp(self):
        self.payload = data.ai_qa()
        self.tools = self.payload["tools"]

    def test_three_tools_documented(self):
        self.assertEqual(3, len(self.tools))
        self.assertEqual({"Notion", "飞书知识库", "Confluence"}, {tool["tool"] for tool in self.tools})

    def test_each_tool_answers_both_axes(self):
        known = data.source_map()
        for tool in self.tools:
            with self.subTest(tool=tool["tool"]):
                for axis in ("cites", "permission"):
                    self.assertIn(tool[axis]["value"], checks.QA_VALUES)
                    self.assertGreaterEqual(len(tool[axis]["detail"].strip()), 30)
                    self.assertTrue(tool[axis]["sources"])
                    for source_id in tool[axis]["sources"]:
                        self.assertIn(source_id, known)

    def test_document_has_two_axis_table_and_requirements(self):
        doc = data.doc_text("ai-qa-mechanism.md")
        self.assertIn("是否引用来源", doc)
        self.assertIn("是否遵守页面权限", doc)
        for tool in self.tools:
            self.assertIn(tool["tool"], doc)
            self.assertIn(tool["mechanism"], doc)
        self.assertIn("无来源拒答", doc)

    def test_ac3_report_all_green(self):
        failed = [result.render_line() for result in checks.check_ac3() if not result.passed]
        self.assertEqual([], failed)


if __name__ == "__main__":
    unittest.main()
