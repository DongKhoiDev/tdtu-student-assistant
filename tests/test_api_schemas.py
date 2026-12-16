"""Unit tests cho API Pydantic schemas."""

import unittest
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.api.schemas import QueryRequest, QueryResponse, SourceInfo, FeedbackRequest


class TestSchemas(unittest.TestCase):
    """Kiểm thử cấu trúc dữ liệu API."""

    def test_query_request_defaults(self):
        """Kiểm tra giá trị mặc định của QueryRequest."""
        req = QueryRequest(question="Quy chế chuyển ngành thế nào?")
        self.assertEqual(req.question, "Quy chế chuyển ngành thế nào?")
        self.assertTrue(req.use_rag)
        self.assertFalse(req.use_finetuned)
        self.assertEqual(req.top_k, 5)

    def test_query_response_serialization(self):
        """Kiểm tra serialize QueryResponse có kèm trích dẫn."""
        source = SourceInfo(
            document="2021_Quy chế tổ chức và quản lý đào tạo.pdf",
            article="Điều 18",
            clause="Khoản 1",
            chunk_id="dieu18_khoan1",
            relevance_score=0.95,
        )
        resp = QueryResponse(
            answer="Sinh viên được xét chuyển ngành khi...",
            sources=[source],
            config="D",
            processing_time_ms=120,
        )
        data = resp.model_dump()
        self.assertEqual(data["config"], "D")
        self.assertEqual(len(data["sources"]), 1)
        self.assertEqual(data["sources"][0]["article"], "Điều 18")

    def test_feedback_request_validation(self):
        """Kiểm tra rating hợp lệ (-1 hoặc 1)."""
        fb = FeedbackRequest(
            question="Cách tính điểm rèn luyện?",
            answer="Điểm rèn luyện tính theo...",
            rating=1,
            comment="Rất hữu ích",
        )
        self.assertEqual(fb.rating, 1)

    def test_raw_document_blocks_path_traversal(self):
        """Endpoint tải PDF phải chặn đường dẫn thoát khỏi data/raw."""
        from fastapi import HTTPException
        from src.api.main import get_raw_document

        for bad in ("../../.env", "..%2F..%2F.env", "..\\..\\README.md"):
            with self.subTest(bad=bad):
                with self.assertRaises(HTTPException) as ctx:
                    get_raw_document(bad)
                self.assertEqual(ctx.exception.status_code, 400)


if __name__ == "__main__":
    unittest.main()
