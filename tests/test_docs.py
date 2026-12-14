"""DOC：备忘录字数与五段结构、README 命令、生成文件齐全。"""

import unittest

from sopkit import checks, data


class DocsTest(unittest.TestCase):
    def test_memo_word_count(self):
        memo = data.doc_text("memo.md")
        words = data.char_count(memo)
        self.assertGreaterEqual(words, 3000)
        self.assertLessEqual(words, 5000)

    def test_memo_has_five_sections(self):
        memo = data.doc_text("memo.md")
        for heading in checks.MEMO_SECTIONS:
            self.assertIn(heading, memo, heading)
        self.assertIn("2026-12-14", memo)

    def test_readme_has_reproduce_commands(self):
        readme = (data.ROOT / "README.md").read_text(encoding="utf-8")
        for token in ("python -m sopkit render", "python -m sopkit check", "python -m unittest"):
            self.assertIn(token, readme)
        self.assertIn("git clone", readme)

    def test_generated_documents_exist(self):
        for name in ("permission-model.md", "permission-matrix.csv", "sop-standard-structure.md", "sop-example.md", "ai-qa-mechanism.md", "sources.md", "sources.csv", "borrowable-points.md"):
            self.assertTrue((data.DOCS_DIR / name).is_file(), name)

    def test_docs_report_all_green(self):
        failed = [result.render_line() for result in checks.check_docs() if not result.passed]
        self.assertEqual([], failed)


if __name__ == "__main__":
    unittest.main()
