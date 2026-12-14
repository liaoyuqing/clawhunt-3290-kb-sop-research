"""HYG：仓库内不得出现本机绝对路径、回环地址、裸 IP 或 40 位 commit sha。"""

import unittest

from sopkit import checks


class HygieneTest(unittest.TestCase):
    def test_hygiene_report_all_green(self):
        failed = [result.render_line() for result in checks.check_hygiene() if not result.passed]
        self.assertEqual([], failed)

    def test_repository_is_scanned(self):
        files = list(checks.iter_repo_files(checks.data.ROOT))
        self.assertGreaterEqual(len(files), 12)


if __name__ == "__main__":
    unittest.main()
