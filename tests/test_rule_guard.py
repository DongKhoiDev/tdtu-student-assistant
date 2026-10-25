"""Unit tests cho Rule Guard và luồng LLM + Rule Engine trong rag_pipeline.

Không cần Ollama/ChromaDB: generate_answer được mock để mô phỏng LLM trả lời đúng / sai.
"""

import sys
import unittest
from pathlib import Path
from unittest import mock

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.core import generation, pipeline
from src.rules.rule_engine import detect_calculation_intent, evaluate
from src.rules.rule_guard import (
    apply_rule_guard,
    build_rule_context,
    should_bypass_llm,
    verify_rule_answer,
)


def _fact(question: str) -> dict:
    intent = detect_calculation_intent(question)
    assert intent is not None, f"Không nhận diện được intent: {question}"
    fact = evaluate(intent)
    assert fact is not None
    return fact


Q_WARNING = "Học kỳ 2 em đạt ĐTBHK là 2.45 thì có bị cảnh báo học vụ không?"
Q_DOWNGRADE = (
    "Em tích lũy 140 tín chỉ, GPA 8.65, bị khiển trách, học lại 4 tín chỉ. "
    "Em có bị hạ bậc tốt nghiệp không?"
)
Q_SCHOLARSHIP = "GPA 9.2 và điểm rèn luyện 95, đăng ký 12 tín chỉ, em có được học bổng không?"
Q_ANOMALY = "Điểm trung bình học kỳ là -1 thì bị cảnh báo không?"


class TestRuleGuard(unittest.TestCase):
    """Guard chấp nhận diễn giải trung thực và chặn sai số / đảo kết luận."""

    def test_accepts_faithful_paraphrase_warning(self):
        answer = (
            "Ở học kỳ 2, ngưỡng cảnh báo là 2,50. ĐTBHK của bạn là 2.45 nên bạn "
            "bị cảnh báo kết quả học tập (Điều 17)."
        )
        self.assertEqual(verify_rule_answer(answer, _fact(Q_WARNING)), [])

    def test_rejects_wrong_number(self):
        answer = "ĐTBHK 2.45 so với ngưỡng 2.00 nên bạn bị cảnh báo kết quả học tập."
        problems = verify_rule_answer(answer, _fact(Q_WARNING))
        self.assertTrue(any("threshold_gpa" in p for p in problems), problems)

    def test_rejects_flipped_verdict_warning(self):
        answer = "ĐTBHK 2.45, ngưỡng 2.50, bạn không bị cảnh báo học vụ."
        problems = verify_rule_answer(answer, _fact(Q_WARNING))
        self.assertTrue(any("BỊ cảnh báo" in p for p in problems), problems)

    def test_downgrade_not_applied_faithful(self):
        answer = (
            "Tỷ lệ học lại là 4/140 = 2,86%, không vượt 5%. Kỷ luật khiển trách "
            "không làm hạ bậc, nên bạn không bị hạ bậc và vẫn tốt nghiệp loại Giỏi."
        )
        self.assertEqual(verify_rule_answer(answer, _fact(Q_DOWNGRADE)), [])

    def test_downgrade_flipped_verdict_rejected(self):
        answer = "Tỷ lệ học lại là 2.86%. Bạn bị hạ bậc xuống loại Khá."
        problems = verify_rule_answer(answer, _fact(Q_DOWNGRADE))
        self.assertTrue(any("KHÔNG bị hạ bậc" in p for p in problems), problems)

    def test_scholarship_disqualified_must_be_stated(self):
        fact = _fact(Q_SCHOLARSHIP)
        self.assertTrue(fact["disqualified"])
        self.assertTrue(verify_rule_answer("Bạn được nhận học bổng loại Xuất sắc.", fact))
        ok = "Bạn không đủ điều kiện vì chỉ đăng ký 12 tín chỉ, dưới mức tối thiểu 14."
        self.assertEqual(verify_rule_answer(ok, fact), [])

    def test_scholarship_below_every_threshold_is_not_eligible(self):
        """ĐRL 60 < 65: không vi phạm điều kiện chung nhưng cũng không đạt loại nào (matched=False)."""
        fact = _fact("Em GPA 8.1, rèn luyện 60, đăng ký 15 tín chỉ, có học bổng không?")
        self.assertFalse(fact["matched"])
        self.assertFalse(fact.get("disqualified"))
        text = build_rule_context(fact)["text"]
        self.assertIn("KẾT LUẬN CUỐI CÙNG: KHÔNG ĐẠT HỌC BỔNG", text)
        self.assertNotIn("ĐẠT HỌC BỔNG LOẠI", text)
        self.assertTrue(verify_rule_answer("Em được nhận học bổng loại Giỏi.", fact))
        self.assertEqual(verify_rule_answer("Em chưa đủ điều kiện vì điểm rèn luyện 60 chưa đạt mức tối thiểu 65.", fact), [])

    def test_anomaly_bypasses_llm(self):
        fact = _fact(Q_ANOMALY)
        self.assertTrue(should_bypass_llm(fact))
        self.assertFalse(should_bypass_llm(_fact(Q_WARNING)))

    def test_rule_context_marks_chunk_type(self):
        ctx = build_rule_context(_fact(Q_WARNING))
        self.assertEqual(ctx["metadata"]["chunk_type"], "rule_engine")
        self.assertIn("KẾT QUẢ ĐÃ TÍNH TOÁN XÁC ĐỊNH", ctx["text"])

    def test_rule_context_has_precomputed_numbers(self):
        ctx = build_rule_context(_fact(Q_DOWNGRADE))
        self.assertIn("2.86%", ctx["text"])
        self.assertIn("KHÔNG BỊ HẠ BẬC", ctx["text"])


class TestSilentGuard(unittest.TestCase):
    """apply_rule_guard: giữ nguyên / nối 1 dòng / thay thế."""

    def test_correct_verdict_with_equivalent_number_is_kept(self):
        # Diễn đạt theo số tín chỉ (7.0) thay vì 2.86% vẫn được chấp nhận
        answer = "Bạn học lại 4 tín chỉ, chưa vượt mức tối đa 7.0 tín chỉ nên không bị hạ bậc."
        result = apply_rule_guard(answer, _fact(Q_DOWNGRADE))
        self.assertEqual(result.action, "keep")
        self.assertEqual(result.answer, answer)

    def test_comma_decimal_is_accepted(self):
        answer = "Tỷ lệ học lại 2,86%, ngưỡng 5%, bạn không bị hạ bậc."
        self.assertEqual(apply_rule_guard(answer, _fact(Q_DOWNGRADE)).action, "keep")

    def test_correct_verdict_missing_number_appends_one_line(self):
        answer = "Bạn không bị hạ bậc tốt nghiệp, vẫn giữ loại Giỏi."
        result = apply_rule_guard(answer, _fact(Q_DOWNGRADE))
        self.assertEqual(result.action, "append")
        self.assertTrue(result.answer.startswith(answer))
        self.assertNotIn("\n", result.addition.strip())
        self.assertIn("2.86%", result.addition)
        self.assertIn("ngưỡng 5%", result.addition)
        self.assertNotIn("Kết luận", result.addition)

    def test_wrong_verdict_is_replaced_not_appended(self):
        answer = "Tỷ lệ học lại là 2.86%. Bạn bị hạ bậc xuống loại Khá."
        result = apply_rule_guard(answer, _fact(Q_DOWNGRADE))
        self.assertEqual(result.action, "replace")
        self.assertNotIn(answer, result.answer)
        self.assertIn("KHÔNG BỊ HẠ BẬC TỐT NGHIỆP", result.answer)


class TestPipelineUsesLLM(unittest.TestCase):
    """rag_pipeline phải gọi LLM với facts, không trả lời thay LLM."""

    def _run(self, question: str, llm_answer: str, **kwargs):
        with mock.patch.object(generation, "generate_answer", return_value=llm_answer) as gen, \
             mock.patch("src.core.debug_logger.log_interaction"):
            result = pipeline.rag_pipeline(question, use_rag=False, **kwargs)
        return result, gen

    def test_llm_is_called_with_rule_context(self):
        llm = "ĐTBHK 2.45 thấp hơn ngưỡng 2.50 của học kỳ 2 nên bạn bị cảnh báo kết quả học tập."
        result, gen = self._run(Q_WARNING, llm)
        gen.assert_called_once()
        contexts = gen.call_args.kwargs["contexts"]
        self.assertEqual(contexts[0]["metadata"]["chunk_type"], "rule_engine")
        self.assertTrue(gen.call_args.kwargs["use_rag"])
        self.assertEqual(result["answer"], llm)

    def test_faithful_answer_is_kept(self):
        llm = "Bạn không bị hạ bậc: học lại 2.86% (≤ 5%), khiển trách không ảnh hưởng, giữ loại Giỏi."
        result, _ = self._run(Q_DOWNGRADE, llm)
        self.assertEqual(result["answer"], llm)

    def test_unfaithful_answer_is_replaced_with_facts(self):
        llm = "Bạn bị hạ bậc xuống loại Khá vì học lại 8%."
        result, _ = self._run(Q_DOWNGRADE, llm)
        self.assertNotIn(llm, result["answer"])
        self.assertIn("KHÔNG BỊ HẠ BẬC TỐT NGHIỆP", result["answer"])

    def test_missing_number_only_appends_short_line(self):
        llm = "Bạn không bị hạ bậc tốt nghiệp, vẫn giữ loại Giỏi."
        result, _ = self._run(Q_DOWNGRADE, llm)
        self.assertTrue(result["answer"].startswith(llm))
        self.assertEqual(result["answer"].count("KHÔNG BỊ HẠ BẬC"), 0)

    def test_timings_are_reported(self):
        llm = "Bạn không bị hạ bậc: học lại 2.86% (≤ 5%), giữ loại Giỏi."
        result, _ = self._run(Q_DOWNGRADE, llm)
        for key in ("rule_engine_ms", "retrieval_ms", "generation_ms", "guard_ms"):
            self.assertIn(key, result["timings_ms"])

    def test_anomaly_never_reaches_llm(self):
        with mock.patch.object(generation, "generate_answer") as gen, \
             mock.patch("src.core.debug_logger.log_interaction"):
            result = pipeline.rag_pipeline(Q_ANOMALY, use_rag=False)
        gen.assert_not_called()
        self.assertIn("KHÔNG HỢP LỆ", result["answer"])


class TestStreamPipelineGuard(unittest.TestCase):
    """rag_pipeline_stream: stream bình thường; guard chỉ phát 'replace' khi sai kết luận."""

    def _collect(self, question: str, tokens):
        with mock.patch.object(generation, "_is_ollama_available", return_value=True), \
             mock.patch.object(generation, "_stream_with_ollama", return_value=iter(tokens)), \
             mock.patch("src.core.debug_logger.log_interaction"):
            events = list(pipeline.rag_pipeline_stream(question, use_rag=False))
        text = "".join(e["content"] for e in events if e["type"] == "delta")
        return events, text

    def test_faithful_stream_is_not_modified(self):
        tokens = ["Bạn ", "không bị hạ bậc: ", "học lại 2.86% ", "(≤ 5%), giữ loại Giỏi."]
        events, text = self._collect(Q_DOWNGRADE, tokens)
        self.assertEqual(text, "".join(tokens))
        self.assertEqual(events[-1]["type"], "done")

    def test_unfaithful_stream_emits_replace(self):
        tokens = ["Bạn bị hạ bậc ", "xuống loại Khá."]
        events, text = self._collect(Q_DOWNGRADE, tokens)
        self.assertEqual(text, "".join(tokens))  # không nối thêm khối giải thích
        replaces = [e for e in events if e["type"] == "replace"]
        self.assertEqual(len(replaces), 1)
        self.assertIn("KHÔNG BỊ HẠ BẬC TỐT NGHIỆP", replaces[0]["content"])
        self.assertIn("timings_ms", events[-1])

    def test_missing_number_stream_appends_one_line(self):
        tokens = ["Bạn không bị hạ bậc ", "tốt nghiệp."]
        events, text = self._collect(Q_DOWNGRADE, tokens)
        self.assertFalse(any(e["type"] == "replace" for e in events))
        self.assertTrue(text.startswith("".join(tokens)))
        self.assertIn("2.86%", text[len("".join(tokens)):])

    def test_interrupted_stream_is_not_regenerated(self):
        def broken_stream(**_):
            yield "Bạn không bị hạ bậc, "
            raise RuntimeError("connection reset")

        with mock.patch.object(generation, "_is_ollama_available", return_value=True),              mock.patch.object(generation, "_stream_with_ollama", side_effect=broken_stream),              mock.patch.object(generation, "generate_answer") as gen,              mock.patch("src.core.debug_logger.log_interaction"):
            events = list(pipeline.rag_pipeline_stream(Q_DOWNGRADE, use_rag=False))
        gen.assert_not_called()
        text = "".join(e["content"] for e in events if e["type"] == "delta")
        self.assertEqual(text.count("Bạn không bị hạ bậc"), 1)
        self.assertEqual(events[-1]["type"], "done")

    def test_anomaly_stream_never_calls_llm(self):
        with mock.patch.object(generation, "_stream_with_ollama") as stream, \
             mock.patch("src.core.debug_logger.log_interaction"):
            events = list(pipeline.rag_pipeline_stream(Q_ANOMALY, use_rag=False))
        stream.assert_not_called()
        text = "".join(e["content"] for e in events if e["type"] == "delta")
        self.assertIn("KHÔNG HỢP LỆ", text)


if __name__ == "__main__":
    unittest.main()
