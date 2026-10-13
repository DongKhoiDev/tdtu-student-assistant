"""Unit tests cho Cross-Encoder Reranker (dùng model giả, không tải model thật)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.data_pipeline import reranker


class _FakeModel:
    def predict(self, pairs):
        # Điểm = độ dài text, để thứ tự đầu ra dự đoán được
        return [len(t) for _, t in pairs]


class TestReranker(unittest.TestCase):
    def setUp(self):
        reranker._RERANKERS.clear()
        self.ctx = [
            {"text": "a", "score": 0.9, "chunk_id": "c1"},
            {"text": "aaa", "score": 0.5, "chunk_id": "c2"},
            {"text": "aa", "score": 0.4, "chunk_id": "c3"},
        ]

    def test_rerank_orders_by_model_score(self):
        reranker._RERANKERS["fake"] = _FakeModel()
        out = reranker.rerank("q", self.ctx, top_k=2, model_name="fake")
        self.assertEqual([c["chunk_id"] for c in out], ["c2", "c3"])
        self.assertEqual(out[0]["rrf_score"], 0.5)

    def test_fallback_when_model_unavailable(self):
        reranker._RERANKERS["missing"] = None
        out = reranker.rerank("q", self.ctx, top_k=2, model_name="missing")
        self.assertEqual([c["chunk_id"] for c in out], ["c1", "c2"])

    def test_empty_contexts(self):
        self.assertEqual(reranker.rerank("q", [], 4, "x"), [])


if __name__ == "__main__":
    unittest.main()
