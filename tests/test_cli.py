"""CLI：命令行入口可运行，check 会写出分组日志，render --check 干净退出。"""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from sopkit import data


class CliTest(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, "-m", "sopkit", *args],
            cwd=data.ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )

    def test_version(self):
        result = self.run_cli("--version")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("sopkit", result.stdout)

    def test_render_check_is_clean(self):
        result = self.run_cli("render", "--check")
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)

    def test_full_check_writes_logs(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.run_cli("check", "--log-dir", tmp)
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            names = {path.name for path in Path(tmp).glob("*.log")}
            self.assertEqual({"ac1.log", "ac2.log", "ac3.log", "ac4.log", "doc.log", "sync.log", "hyg.log"}, names)
            self.assertIn("失败 0 项", result.stdout)
            self.assertTrue((Path(tmp) / "summary.json").is_file())

    def test_single_group_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.run_cli("check", "--ac", "AC3", "--log-dir", tmp)
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            self.assertEqual({"ac3.log"}, {path.name for path in Path(tmp).glob("*.log")})


if __name__ == "__main__":
    unittest.main()
