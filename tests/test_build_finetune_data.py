"""Dữ liệu fine-tune v2 (scripts/build_finetune_data.py): khung câu trả lời, ngữ cảnh RAG, không rò rỉ với bộ test."""

import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import yaml

from scripts import build_finetune_data as b
from src.core.prompts import RAG_SYSTEM_PROMPT, estimate_tokens


class TestFinetuneData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corpus = b.Corpus()
        cls.sch = yaml.safe_load(open(ROOT / "configs/academic_rules.yaml", encoding="utf-8"))["scholarship"]
        recs = b.load_jsonl(ROOT / "data/processed/qa/train.jsonl")[:120]
        cls.lookup, _ = b.build_lookup(cls.corpus, random.Random(1), recs, "t")
        cls.calc, _ = b.build_calc(cls.corpus, random.Random(2), 40, 8, "c", set(), set(), cls.sch)

    def test_calc_answers_follow_the_frame_and_use_rag_prompt(self):
        self.assertGreaterEqual(len(self.calc), 40)
        for s in self.calc:
            ans = s["messages"][-1]["content"]
            self.assertTrue(ans.startswith("**Kết luận:**"), ans[:60])
            self.assertIn("**Căn cứ:**", ans)
            self.assertEqual(s["messages"][0]["content"], RAG_SYSTEM_PROMPT)
            self.assertIn("[KẾT QUẢ", s["messages"][1]["content"])

    def test_partial_samples_ask_back_and_do_not_conclude(self):
        partial = [s for s in self.calc if s["kind"] == "partial"]
        self.assertTrue(partial)
        for s in partial:
            ans = s["messages"][-1]["content"]
            self.assertIn("Chưa đủ dữ kiện", ans)
            self.assertIn("cho biết thêm", ans)

    def test_calc_verdicts_match_rule_engine(self):
        """Câu kết luận phải khớp cờ Rule Engine (BỊ/KHÔNG BỊ hạ bậc)."""
        for s in self.calc:
            if s["meta"]["rule_type"] == "graduation_downgrade" and s["kind"] == "calc":
                first = s["messages"][-1]["content"].split("\n")[0]
                ctx = s["messages"][1]["content"]
                if "BỊ HẠ BẬC XUỐNG" in ctx:
                    self.assertIn("BỊ hạ một bậc", first)
                elif "KHÔNG BỊ HẠ BẬC" in ctx:
                    self.assertIn("KHÔNG bị hạ bậc", first)

    def test_lookup_structure_and_budget(self):
        self.assertGreater(len(self.lookup), 50)
        for s in self.lookup:
            self.assertEqual(s["messages"][-1]["role"], "assistant")
            if s["kind"] in ("lookup", "refusal"):
                self.assertIn("NGỮ CẢNH:", s["messages"][1]["content"])
            self.assertLessEqual(estimate_tokens(s["messages"]), b.MAX_PROMPT_TOKENS + 800)
            if s["kind"] == "lookup":
                self.assertIn("**Kết luận:**", s["messages"][-1]["content"])
                self.assertNotIn(".pdf'", s["messages"][-1]["content"])

    def test_refusal_uses_exact_phrase(self):
        for s in self.lookup:
            if s["kind"] == "refusal":
                self.assertTrue(s["messages"][-1]["content"].startswith(b.REFUSAL))

    def test_no_overlap_with_test_sets(self):
        forbidden = b.load_forbidden()
        for s in self.lookup + self.calc:
            self.assertNotIn(b.question_of(s), forbidden)


if __name__ == "__main__":
    unittest.main()
