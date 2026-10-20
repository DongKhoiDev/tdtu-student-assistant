"""P1.3–P1.4: "Hệ thống hiểu" và không ép kết luận khi tham số mơ hồ."""

import logging
import sys
import unittest
from pathlib import Path
from unittest import mock

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.core import generation, pipeline
from src.backend.rule_engine import detect_calculation_intent, evaluate
from src.backend.rule_guard import apply_rule_guard, build_rule_context


def _fact(q):
    return evaluate(detect_calculation_intent(q))


class TestUnderstood(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        logging.disable(logging.CRITICAL)

    @classmethod
    def tearDownClass(cls):
        logging.disable(logging.NOTSET)

    def test_clear_question_is_confident_and_summarised(self):
        u = _fact("Mình học lại 4 môn (mỗi môn 3 tín) trên tổng 140 tín, GPA 3.6 hệ 4, có bị hạ loại tốt nghiệp không?")["understood"]
        self.assertTrue(u["confident"])
        values = {i["label"]: i["value"] for i in u["items"]}
        self.assertEqual(values["Tín chỉ học lại"], "12/140 (8,57%)")
        self.assertEqual(values["ĐTB tích lũy"], "3,6 (thang 4)")

    def test_missing_total_credits_is_not_confident(self):
        f = _fact("GPA 8.65, học lại 4 tín chỉ, có bị hạ bậc tốt nghiệp không?")
        self.assertFalse(f["confident"])
        self.assertIn("tổng số tín chỉ của chương trình đào tạo", f["understood"]["missing"])

    def test_warning_without_semester_in_ambiguous_band(self):
        f = _fact("ĐTBHK của em là 2.3, em có bị cảnh báo học vụ không?")
        self.assertFalse(f["confident"])
        f = _fact("ĐTBHK của em là 1.5, em có bị cảnh báo học vụ không?")   # dưới 2,00: học kỳ nào cũng bị
        self.assertTrue(f["confident"])

    def test_unused_number_is_flagged(self):
        f = _fact("GPA 8.65 và 7.9, học lại 4/140 tín chỉ, em có bị hạ bậc không?")
        self.assertFalse(f["confident"])
        self.assertTrue(any("7,9" in a for a in f["understood"]["ambiguous"]))

    def test_structural_numbers_are_not_flagged(self):
        f = _fact("GPA 8,9 thang 10, học lại 6 tín chỉ trong tổng số 130 tín chỉ, bị khiển trách 1 lần, có bị hạ một bậc không?")
        self.assertEqual(f["understood"]["ambiguous"], [])


class TestNoForcingWhenUnsure(unittest.TestCase):

    def test_guard_keeps_answer_when_not_confident(self):
        fact = _fact("GPA 8.65, học lại 4 tín chỉ, có bị hạ bậc tốt nghiệp không?")
        answer = "Nếu tổng chương trình dưới 80 tín chỉ thì em bị hạ bậc; em cho biết thêm tổng số tín chỉ nhé."
        result = apply_rule_guard(answer, fact)
        self.assertEqual(result.action, "keep")
        self.assertEqual(result.answer, answer)

    def test_guard_still_replaces_when_confident(self):
        fact = _fact("Em tích lũy 140 tín chỉ, GPA 8.65, học lại 4 tín chỉ. Em có bị hạ bậc tốt nghiệp không?")
        self.assertTrue(fact["confident"])
        self.assertEqual(apply_rule_guard("Em bị hạ bậc xuống loại Khá.", fact).action, "replace")

    def test_context_tells_llm_to_answer_conditionally(self):
        text = build_rule_context(_fact("GPA 8.65, học lại 4 tín chỉ, có bị hạ bậc tốt nghiệp không?"))["text"]
        self.assertIn("[THAM SỐ CHƯA CHẮC CHẮN]", text)
        self.assertIn("Hệ thống hiểu:", text)
        # Không đưa kết luận / số tính từ giả định "tổng tín chỉ = 0"
        self.assertNotIn("KẾT LUẬN CUỐI CÙNG", text)
        self.assertNotIn("4/0", text)
        self.assertIn("từ 80 trở lên", text)                 # 4 tín chỉ ≤ 5% ⇔ CTĐT ≥ 80 tín chỉ

    def test_context_for_warning_without_semester_gives_both_cases(self):
        text = build_rule_context(_fact("ĐTBHK của em là 2.3, em có bị cảnh báo học vụ không?"))["text"]
        self.assertIn("học kỳ đầu của khóa học (ngưỡng 2,00): KHÔNG bị", text)
        self.assertIn("các học kỳ tiếp theo (ngưỡng 2,50): BỊ", text)

    def test_confident_context_keeps_final_conclusion(self):
        fact = _fact("Em tích lũy 140 tín chỉ, GPA 8.65, học lại 4 tín chỉ. Em có bị hạ bậc tốt nghiệp không?")
        self.assertIn("KẾT LUẬN CUỐI CÙNG", build_rule_context(fact)["text"])


class TestPipelineExposesUnderstood(unittest.TestCase):

    def test_stream_meta_contains_understood(self):
        q = "Em tích lũy 140 tín chỉ, GPA 8.65, học lại 4 tín chỉ. Em có bị hạ bậc tốt nghiệp không?"
        with mock.patch.object(generation, "_is_ollama_available", return_value=True), \
             mock.patch.object(generation, "_stream_with_ollama", return_value=iter(["Em không bị hạ bậc, 2.86%."])), \
             mock.patch("src.backend.debug_logger.log_interaction"):
            events = list(pipeline.rag_pipeline_stream(q, use_rag=False))
        meta = next(e for e in events if e["type"] == "meta")
        self.assertTrue(meta["understood"]["confident"])
        self.assertEqual(meta["understood"]["topic"], "Xếp loại / hạ bậc tốt nghiệp")

    def test_non_calculation_question_has_no_understood(self):
        with mock.patch.object(generation, "generate_answer", return_value="..."), \
             mock.patch("src.backend.debug_logger.log_interaction"):
            result = pipeline.rag_pipeline("Điều kiện để được xét tốt nghiệp là gì?", use_rag=False)
        self.assertIsNone(result["understood"])


if __name__ == "__main__":
    unittest.main()
