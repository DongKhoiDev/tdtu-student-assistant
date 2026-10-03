"""Unit tests cho mô-đun Retrieval (BM25 và Hybrid Search RRF)."""

import unittest
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.data_pipeline.bm25_retriever import get_bm25_retriever


class TestRetrieval(unittest.TestCase):
    """Kiểm thử tầng truy xuất tài liệu quy chế."""

    @classmethod
    def setUpClass(cls):
        cls.bm25 = get_bm25_retriever()

    def test_bm25_index_loaded(self):
        """Kiểm tra BM25 index nạp thành công và có chứa chunks."""
        self.assertIsNotNone(self.bm25)
        self.assertGreater(len(self.bm25.chunks), 100)

    def test_bm25_keyword_exact_match(self):
        """Truy vấn chứa từ khóa đặc thù 'Điều 18' hoặc 'chuyển ngành' phải trích xuất đúng."""
        results = self.bm25.retrieve("Quy định về chuyển ngành học", top_k=4)
        self.assertEqual(len(results), 4)
        chunk_ids = [r["chunk_id"] for r in results]
        # Ít nhất 1 chunk phải chứa thông tin chuyển ngành (dieu18)
        has_transfer = any("dieu18" in cid for cid in chunk_ids)
        self.assertTrue(has_transfer, f"Không tìm thấy dieu18 trong top 4: {chunk_ids}")

    def test_bm25_scholarship_query(self):
        """Truy vấn học bổng phải trích xuất tài liệu học bổng."""
        results = self.bm25.retrieve("Học bổng khuyến khích học tập sinh viên năm 1", top_k=4)
        self.assertEqual(len(results), 4)
        sources = [r.get("metadata", {}).get("source", "") for r in results]
        has_hb = any("học bổng" in s.lower() for s in sources)
        self.assertTrue(has_hb, f"Không tìm thấy tài liệu học bổng trong: {sources}")


if __name__ == "__main__":
    unittest.main()
