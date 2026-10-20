"""Chạy bộ câu hỏi Rule Engine (đáp án tính tay theo quy chế) như một phần của test suite.

- tests/data/rule_engine_cases.jsonl   : bộ phát triển (61 câu, 1 câu xfail là giới hạn đã biết)
- tests/data/rule_engine_holdout.jsonl : bộ 15 câu viết sau khi sửa lỗi; ĐÃ dùng để sửa 3 lỗi nên
                                         không còn độc lập — đánh giá cuối dùng bộ test_v2 (P3)
Chi tiết từng câu sai: python scripts/eval_rule_engine.py [--cases <file>]
"""

import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from scripts.eval_rule_engine import load_cases, run_all, summarize

DATA = PROJECT_ROOT / "tests" / "data"


class TestRuleEngineCases(unittest.TestCase):

    def _check(self, file_name):
        s = summarize(run_all(load_cases(DATA / file_name)))
        msg = "\n".join(f"[{r['id']}] {r['question']}\n    " + "\n    ".join(r["errors"]) for r in s["failures"])
        self.assertEqual(s["failures"], [], "\n" + msg)
        self.assertEqual(s["xfail_unexpected_pass"], [], "Bỏ cờ xfail cho các câu đã đúng")

    def test_development_set(self):
        self._check("rule_engine_cases.jsonl")

    def test_holdout_set(self):
        self._check("rule_engine_holdout.jsonl")

    def test_case_files_are_well_formed(self):
        ids = set()
        for name in ("rule_engine_cases.jsonl", "rule_engine_holdout.jsonl"):
            for c in load_cases(DATA / name):
                self.assertNotIn(c["id"], ids, f"id trùng: {c['id']}")
                ids.add(c["id"])
                self.assertIn("expect_rule_type", c)
                if c["expect_rule_type"] is not None and not c.get("xfail"):
                    self.assertTrue(c.get("expect_result"), f"{c['id']}: thiếu expect_result")


if __name__ == "__main__":
    unittest.main()
