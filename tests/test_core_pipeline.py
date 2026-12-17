"""src/core: pipeline hợp nhất, ghi nhận model thực tế, cấu trúc module (P2)."""

import json
import logging
import sys
import unittest
from pathlib import Path
from unittest import mock

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.core import generation, pipeline

Q_DOWNGRADE = "Em tích lũy 140 tín chỉ, GPA 8.65, bị khiển trách, học lại 4 tín chỉ. Em có bị hạ bậc tốt nghiệp không?"
Q_ANOMALY = "Điểm trung bình học kỳ là -1 thì bị cảnh báo không?"


def _final_text(events):
    """Nội dung người dùng thấy ở cuối luồng stream: `delta` nối thêm, `replace` thay toàn bộ."""
    text = ""
    for e in events:
        if e["type"] == "delta":
            text += e["content"]
        elif e["type"] == "replace":
            text = e["content"]
    return text


class _Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        logging.disable(logging.CRITICAL)

    @classmethod
    def tearDownClass(cls):
        logging.disable(logging.NOTSET)

    def run_both(self, question, llm_answer, **kw):
        kw.setdefault("use_rag", False)
        with mock.patch.object(generation, "generate_answer", return_value=llm_answer), \
             mock.patch("src.core.debug_logger.log_interaction"):
            sync = pipeline.rag_pipeline(question, **kw)
        with mock.patch.object(generation, "_is_ollama_available", return_value=True), \
             mock.patch.object(generation, "_stream_with_ollama", return_value=iter([llm_answer])), \
             mock.patch("src.core.debug_logger.log_interaction"):
            events = list(pipeline.rag_pipeline_stream(question, **kw))
        return sync, events


class TestSyncAndStreamAgree(_Base):
    """Một luồng xử lý duy nhất: hai chế độ phải cho cùng kết quả cuối."""

    def test_faithful_answer(self):
        sync, events = self.run_both(Q_DOWNGRADE, "Em không bị hạ bậc: học lại 2.86% (≤ 5%), giữ loại Giỏi.")
        self.assertEqual(_final_text(events), sync["answer"])

    def test_wrong_verdict_is_replaced_in_both(self):
        sync, events = self.run_both(Q_DOWNGRADE, "Em bị hạ bậc xuống loại Khá.")
        self.assertEqual(_final_text(events), sync["answer"])
        self.assertIn("KHÔNG BỊ HẠ BẬC TỐT NGHIỆP", sync["answer"])
        self.assertEqual([e["type"] for e in events if e["type"] == "replace"], ["replace"])

    def test_missing_number_is_appended_in_both(self):
        sync, events = self.run_both(Q_DOWNGRADE, "Em không bị hạ bậc tốt nghiệp.")
        self.assertEqual(_final_text(events), sync["answer"])
        self.assertIn("2.86%", sync["answer"])

    def test_smalltalk_and_anomaly(self):
        for question in ("Xin chào", Q_ANOMALY):
            with self.subTest(question=question):
                sync, events = self.run_both(question, "KHÔNG ĐƯỢC GỌI LLM")
                self.assertEqual(_final_text(events).strip(), sync["answer"].strip())

    def test_anomaly_bypasses_retrieval_and_llm(self):
        with mock.patch.object(pipeline, "retrieve_context", side_effect=AssertionError("Không được gọi retrieval")) as m_ret, \
             mock.patch.object(generation, "generate_answer", side_effect=AssertionError("Không được gọi LLM")), \
             mock.patch("src.core.debug_logger.log_interaction"):
            result = pipeline.rag_pipeline(Q_ANOMALY, use_rag=True)
        m_ret.assert_not_called()
        self.assertTrue(result["answer"])

    def test_event_order(self):
        _, events = self.run_both(Q_DOWNGRADE, "Em không bị hạ bậc: 2.86%, ngưỡng 5%.")
        types = [e["type"] for e in events if e["type"] != "step"]   # step: vết xử lý, có thể đến trước meta
        self.assertEqual(types[0], "meta")
        self.assertEqual(types[-1], "done")
        self.assertNotIn("meta", types[1:])

    def test_step_events_trace_pipeline(self):
        sync, events = self.run_both(Q_DOWNGRADE, "Bạn bị hạ bậc xuống loại Khá.")
        steps = [(e["id"], e["status"]) for e in events if e["type"] == "step"]
        self.assertIn(("rule_engine", "done"), steps)
        self.assertLess(steps.index(("generation", "start")), steps.index(("generation", "done")))
        guard = next(e for e in events if e["type"] == "step" and e["id"] == "guard")
        self.assertEqual(guard["detail"], "kết luận sai, thay bằng kết quả tính")
        self.assertNotIn("step", str(sync.keys()))   # kết quả không stream không đổi


class TestModelUsed(_Base):

    def test_configured_model_when_no_fallback(self):
        sync, events = self.run_both(Q_DOWNGRADE, "Em không bị hạ bậc: 2.86%, ngưỡng 5%.")
        self.assertEqual(sync["model_used"], "qwen2.5:7b")
        self.assertNotIn("model_fallback_from", sync)
        self.assertEqual(events[-1]["model_used"], "qwen2.5:7b")

    def test_fallback_model_is_reported_and_logged(self):
        def fake_generate(**kwargs):
            kwargs["info"].update({"model": "qwen2.5:1.5b", "fallback_from": "qwen2.5:7b"})
            return "Em không bị hạ bậc: 2.86%, ngưỡng 5%."

        with mock.patch.object(generation, "generate_answer", side_effect=fake_generate), \
             mock.patch("src.core.debug_logger.log_interaction") as log:
            result = pipeline.rag_pipeline(Q_DOWNGRADE, use_rag=False)
        self.assertEqual(result["model_used"], "qwen2.5:1.5b")
        self.assertEqual(result["model_fallback_from"], "qwen2.5:7b")
        self.assertEqual(log.call_args.kwargs["model_name"], "qwen2.5:1.5b")   # log ghi model thật, không phải model cấu hình

    def test_resolve_target_switches_to_base_when_finetuned_missing(self):
        cfg = {"model": {"ollama_model": "qwen2.5:7b", "ollama_finetuned_model": "qwen2.5-tdtu"}}
        with mock.patch.object(generation, "_is_ollama_available", side_effect=lambda url, m: m == "qwen2.5:7b"):
            target = generation.resolve_ollama_target(cfg, use_finetuned=True)
        self.assertEqual((target["model"], target["requested"], target["available"]), ("qwen2.5:7b", "qwen2.5-tdtu", True))

    def test_resolve_target_unavailable(self):
        with mock.patch.object(generation, "_is_ollama_available", return_value=False):
            target = generation.resolve_ollama_target({"model": {}}, use_finetuned=False)
        self.assertFalse(target["available"])


class _FakeResponse:
    def __init__(self, ok, lines, fail_after=None):
        self.ok, self.lines, self.fail_after = ok, lines, fail_after

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def raise_for_status(self):
        if not self.ok:
            raise RuntimeError("model không có")

    def iter_lines(self):
        for i, line in enumerate(self.lines):
            if self.fail_after is not None and i >= self.fail_after:
                raise ConnectionError("đứt kết nối")
            yield line


def _chunk(text):
    return json.dumps({"message": {"content": text}})


def _fake_client(behaviour):
    class FakeClient:
        def __init__(self, *a, **k):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def stream(self, method, url, json=None):
            return behaviour(json["model"])
    return FakeClient


class TestStreamFallbackRecording(_Base):

    def test_records_model_that_actually_streamed(self):
        behaviour = lambda m: _FakeResponse(m == "qwen2.5:1.5b", [_chunk("Xin "), _chunk("chào")])  # noqa: E731
        info = {}
        with mock.patch("httpx.Client", _fake_client(behaviour)):
            tokens = list(generation._stream_with_ollama(messages=[], model="qwen2.5:7b", info=info))
        self.assertEqual("".join(tokens), "Xin chào")
        self.assertEqual(info, {"model": "qwen2.5:1.5b", "fallback_from": "qwen2.5:7b"})

    def test_no_fallback_info_when_primary_works(self):
        info = {}
        with mock.patch("httpx.Client", _fake_client(lambda m: _FakeResponse(True, [_chunk("ok")]))):
            list(generation._stream_with_ollama(messages=[], model="qwen2.5:7b", info=info))
        self.assertEqual(info, {"model": "qwen2.5:7b"})

    def test_partial_stream_from_fallback_is_not_restarted_on_another_model(self):
        calls = []

        def behaviour(model):
            calls.append(model)
            if model == "qwen2.5:1.5b":                       # model dự phòng stream được 1 đoạn rồi đứt
                return _FakeResponse(True, [_chunk("Một "), _chunk("hai")], fail_after=1)
            return _FakeResponse(False, [])

        tokens = []
        with mock.patch("httpx.Client", _fake_client(behaviour)):
            with self.assertRaises(ConnectionError):
                for t in generation._stream_with_ollama(messages=[], model="qwen2.5:7b"):
                    tokens.append(t)
        self.assertEqual(tokens, ["Một "])
        self.assertEqual(calls, ["qwen2.5:7b", "qwen2.5:1.5b"])   # không thử tiếp qwen2.5:7b / tdtu / qwen:latest


class TestStructure(unittest.TestCase):

    def test_rag_core_is_gone_and_modules_are_small(self):
        self.assertFalse((PROJECT_ROOT / "src" / "backend" / "rag_core.py").exists())
        for path in (PROJECT_ROOT / "src" / "core").glob("*.py"):
            lines = len(path.read_text(encoding="utf-8").splitlines())
            self.assertLess(lines, 600, f"{path.name} có {lines} dòng")

    def test_single_pipeline_implementation(self):
        import inspect
        src = inspect.getsource(pipeline)
        self.assertEqual(src.count("generation.generate_answer("), 1)
        self.assertEqual(src.count("apply_rule_guard("), 2)   # nhánh stream + nhánh sinh một lần

    def test_state_accessors(self):
        from src.core import retrieval
        self.assertIs(retrieval.get_collection(), retrieval._COLLECTION)
        self.assertIs(retrieval.get_embed_model(), retrieval._EMBED_MODEL)

    def test_top_k_honored_up_to_8_and_capped(self):
        fake_chunks = [
            {"chunk_id": f"c{i}", "text": f"Điều {i}. Nội dung quy chế học bổng {i}", "score": 0.9 - i * 0.02,
             "metadata": {"source": "doc.pdf", "article": f"Điều {i}"}}
            for i in range(12)
        ]
        with (
            mock.patch.object(pipeline, "_detect_rule", return_value=(None, None)),
            mock.patch.object(pipeline, "retrieve_context", return_value=fake_chunks),
            mock.patch.object(pipeline, "build_sources", side_effect=lambda ctx: [{"chunk_id": c["chunk_id"]} for c in ctx]),
            mock.patch.object(pipeline.generation, "generate_answer", return_value="Trả lời thử"),
        ):
            res8 = pipeline.rag_pipeline("Điều kiện học bổng là gì?", use_rag=True, top_k=8,
                                         options={"grader": False, "reflection": False, "rule_engine": False})
            res15 = pipeline.rag_pipeline("Điều kiện học bổng là gì?", use_rag=True, top_k=15,
                                          options={"grader": False, "reflection": False, "rule_engine": False})
        self.assertEqual(len(res8["contexts"]), 8)
        self.assertEqual(len(res15["contexts"]), 8)


if __name__ == "__main__":
    unittest.main()
