"""SYNC：docs 下的生成文件必须与数据渲染结果逐字一致，且为无 BOM 的 UTF-8。"""

import unittest

from sopkit import checks, data, render


class SyncTest(unittest.TestCase):
    def test_render_matches_committed_files(self):
        for name, expected in render.render_all().items():
            with self.subTest(file=name):
                path = data.DOCS_DIR / name
                self.assertTrue(path.is_file(), name)
                self.assertEqual(expected, path.read_text(encoding="utf-8"), name + " 与数据不一致")

    def test_files_have_no_bom(self):
        for name in render.render_all():
            with self.subTest(file=name):
                raw = (data.DOCS_DIR / name).read_bytes()
                self.assertFalse(raw.startswith(b"\xef\xbb\xbf"), name)

    def test_every_generated_file_has_generated_note(self):
        for name in render.render_all():
            if name.endswith(".csv"):
                continue
            with self.subTest(file=name):
                self.assertIn("python -m sopkit render", (data.DOCS_DIR / name).read_text(encoding="utf-8"))

    def test_sync_report_all_green(self):
        failed = [result.render_line() for result in checks.check_sync() if not result.passed]
        self.assertEqual([], failed)


if __name__ == "__main__":
    unittest.main()
