"""Unit tests cho việc cắt prompt để không vượt cửa sổ ngữ cảnh (num_ctx) của Ollama."""

import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from unittest import mock

from src.backend import prompts
from src.backend.prompts import build_chat_messages, estimate_tokens


def _ctx(chunk_id: str, text: str, chunk_type: str = "regulation") -> dict:
    return {
        "text": text,
        "chunk_id": chunk_id,
        "metadata": {"source": "Quy chế", "chunk_id": chunk_id, "chunk_type": chunk_type},
    }


RULE_CTX = _ctx("rule_engine_graduation_downgrade", "[KẾT QUẢ ĐÃ TÍNH] Tỷ lệ học lại 2.86%", "rule_engine")
CONTEXTS = [RULE_CTX] + [_ctx(f"c{i}", f"Điều {i}. " + "nội dung quy chế " * 150) for i in range(4)]
HISTORY = [
    {"role": "user" if i % 2 == 0 else "assistant", "content": f"lượt {i} " + "trao đổi trước đó " * 120}
    for i in range(6)
]
QUESTION = "Em có bị hạ bậc tốt nghiệp không?"


class TestPromptBudget(unittest.TestCase):

    def test_no_budget_keeps_everything(self):
        msgs = build_chat_messages(QUESTION, CONTEXTS, True, HISTORY)
        self.assertEqual(len(msgs), 1 + len(HISTORY) + 1)

    def test_fits_budget_is_unchanged(self):
        full = build_chat_messages(QUESTION, CONTEXTS, True, HISTORY)
        trimmed = build_chat_messages(QUESTION, CONTEXTS, True, HISTORY,
                                      max_prompt_tokens=estimate_tokens(full) + 10)
        self.assertEqual(full, trimmed)

    def test_drops_oldest_history_first(self):
        full = build_chat_messages(QUESTION, CONTEXTS, True, HISTORY)
        budget = estimate_tokens(full) - 300
        msgs = build_chat_messages(QUESTION, CONTEXTS, True, HISTORY, max_prompt_tokens=budget)
        self.assertLessEqual(estimate_tokens(msgs), budget)
        kept = [m["content"] for m in msgs[1:-1]]
        self.assertTrue(kept, "Chỉ cần bỏ vài tin nhắn cũ, phải còn lịch sử")
        self.assertTrue(kept[-1].startswith("lượt 5"))   # lượt mới nhất được giữ
        self.assertFalse(any(k.startswith("lượt 0") for k in kept))
        # Chưa đụng tới trích dẫn
        for i in range(4):
            self.assertIn(f"ID: c{i}", msgs[-1]["content"])

    def test_drops_contexts_after_history_but_keeps_rule_engine(self):
        no_hist = build_chat_messages(QUESTION, CONTEXTS, True, [])
        budget = estimate_tokens(no_hist) - 200
        msgs = build_chat_messages(QUESTION, CONTEXTS, True, HISTORY, max_prompt_tokens=budget)
        self.assertLessEqual(estimate_tokens(msgs), budget)
        self.assertEqual(len(msgs), 2)  # system + user, toàn bộ lịch sử đã bị bỏ
        user = msgs[-1]["content"]
        self.assertIn("[KẾT QUẢ ĐÃ TÍNH]", user)
        self.assertIn(QUESTION, user)
        self.assertIn("ID: c0", user)        # trích dẫn đầu (liên quan nhất) được giữ
        self.assertNotIn("ID: c3", user)     # trích dẫn cuối bị bỏ trước

    def test_does_not_mutate_inputs(self):
        hist, ctxs = list(HISTORY), list(CONTEXTS)
        build_chat_messages(QUESTION, ctxs, True, hist, max_prompt_tokens=100)
        self.assertEqual(hist, HISTORY)
        self.assertEqual(ctxs, CONTEXTS)

    def test_char_fallback_overestimates(self):
        # Không có tokenizer: prompt có lịch sử markdown đo thực tế ~2.9 ký tự/token
        # (11335 ký tự = 3909 token theo Ollama) -> ước lượng phải không thấp hơn.
        with mock.patch.object(prompts, "_get_tokenizer", return_value=None):
            est = estimate_tokens([{"role": "user", "content": "x" * 11335}])
        self.assertGreaterEqual(est, 3909)

    @unittest.skipIf(prompts._get_tokenizer() is None, "Không có tokenizer Qwen trong máy")
    def test_tokenizer_counts_vietnamese(self):
        n = estimate_tokens([{"role": "user", "content": "Em có bị hạ bậc tốt nghiệp không?"}])
        self.assertTrue(5 < n < 40, n)


if __name__ == "__main__":
    unittest.main()
