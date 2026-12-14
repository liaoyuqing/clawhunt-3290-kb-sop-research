"""AC2：权限对比表覆盖 3 款工具 × 5 个维度。"""

import unittest

from sopkit import checks, data


class Ac2PermissionMatrixTest(unittest.TestCase):
    def setUp(self):
        self.matrix = data.permission_matrix()
        self.tools = self.matrix["tools"]
        self.dimensions = self.matrix["dimensions"]
        self.cells = self.matrix["cells"]

    def test_three_tools_and_five_dimensions(self):
        self.assertEqual(3, len(self.tools))
        self.assertEqual(5, len(self.dimensions))
        self.assertEqual(
            {"空间级", "页面级", "继承与例外", "对外分享", "只读与可编辑"},
            {dimension["name"] for dimension in self.dimensions},
        )

    def test_all_fifteen_cells_are_filled(self):
        for dimension in self.dimensions:
            for tool in self.tools:
                with self.subTest(dimension=dimension["key"], tool=tool["key"]):
                    cell = self.cells[dimension["key"]][tool["key"]]
                    self.assertIn(cell["verdict"], checks.VERDICTS)
                    self.assertGreaterEqual(len(cell["summary"].strip()), 40)
                    self.assertGreaterEqual(len(cell["levels"].strip()), 4)
                    self.assertTrue(cell["sources"])

    def test_sources_are_registered(self):
        known = data.source_map()
        for dimension in self.dimensions:
            for tool in self.tools:
                for source_id in self.cells[dimension["key"]][tool["key"]]["sources"]:
                    self.assertIn(source_id, known)

    def test_document_states_full_coverage(self):
        doc = data.doc_text("permission-model.md")
        self.assertIn("15 / 15", doc)
        for dimension in self.dimensions:
            self.assertIn(dimension["name"], doc)
        for tool in self.tools:
            self.assertIn(tool["name"], doc)
        self.assertIn("限制与坑", doc)

    def test_csv_has_one_row_per_cell(self):
        rows = [line for line in data.doc_text("permission-matrix.csv").splitlines() if line.strip()]
        self.assertEqual(16, len(rows))
        self.assertIn("dimension", rows[0])
        self.assertIn("verdict", rows[0])

    def test_ac2_report_all_green(self):
        failed = [result.render_line() for result in checks.check_ac2() if not result.passed]
        self.assertEqual([], failed)


if __name__ == "__main__":
    unittest.main()
