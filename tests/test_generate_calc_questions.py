"""Bộ câu tính toán sinh tự động (scripts/generate_calc_questions.py): số lượng, cân bằng kết luận, trích dẫn nguyên văn."""

import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts import generate_calc_questions as g


class TestCalcQuestions(unittest.TestCase):
    def setUp(self):
        self.items = g.build()

    def test_count_and_unique_ids(self):
        self.assertEqual(len(self.items), 40)
        self.assertEqual(len({i["id"] for i in self.items}), 40)

    def test_quotes_are_verbatim(self):
        self.assertEqual(g.check_quotes(self.items), [])

    def test_downgrade_and_warning_verdicts_balanced(self):
        down = Counter(i["expected"]["is_downgraded"] for i in self.items if i["id"].startswith("calc_down"))
        warn = Counter(i["expected"]["is_warned"] for i in self.items if i["id"].startswith("calc_warn"))
        self.assertGreaterEqual(min(down.values()), 4)
        self.assertGreaterEqual(min(warn.values()), 3)

    def test_rule_engine_agrees_with_independent_answers(self):
        self.assertEqual(g.crosscheck(self.items), [])

    def test_independent_arithmetic(self):
        it = next(i for i in self.items if i["id"] == "calc_gpa_01")
        self.assertEqual(it["key_numbers"], [8.31])         # (3×8,5 + 2×7 + 3×9) / 8
        it = next(i for i in self.items if i["id"] == "calc_proj_02")
        self.assertEqual(it["key_numbers"], [6.93])         # (147×6,89 + 5×8) / 152


if __name__ == "__main__":
    unittest.main()
