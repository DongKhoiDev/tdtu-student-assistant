"""Định nghĩa cấu trúc dữ liệu API bằng Pydantic.

Schemas cho TDTU Student Assistant API:
- QueryRequest: Yêu cầu hỏi đáp (có toggle RAG/fine-tuned)
- QueryResponse: Phản hồi kèm câu trả lời, nguồn, config label
- SourceInfo: Thông tin chi tiết về nguồn trích dẫn
- HealthResponse: Trạng thái hệ thống
- DocumentInfo: Thông tin tài liệu đã index
- FeedbackRequest: Đánh giá từ sinh viên
"""

from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    """Yêu cầu hỏi đáp từ client."""

    question: str = Field(..., description="Câu hỏi của sinh viên")
    use_rag: bool = Field(True, description="Bật/tắt RAG retrieval")
    use_finetuned: bool = Field(False, description="Dùng fine-tuned model")
    top_k: int = Field(4, ge=1, le=10, description="Số chunks truy xuất")
    temperature: float = Field(0.3, ge=0.0, le=1.5, description="Nhiệt độ generation")


class SourceInfo(BaseModel):
    """Thông tin nguồn trích dẫn."""

    document: str = Field("", description="Tên văn bản quy chế")
    article: str = Field("", description="Điều")
    clause: str = Field("", description="Khoản (nếu có)")
    chunk_id: str = Field("", description="ID chunk")
    relevance_score: float = Field(0.0, description="Điểm tương đồng")


class QueryResponse(BaseModel):
    """Phản hồi hỏi đáp."""

    answer: str = Field(..., description="Câu trả lời")
    sources: list[SourceInfo] = Field(default_factory=list, description="Danh sách nguồn")
    config: str = Field("B", description="Config thí nghiệm: A/B/C/D")
    processing_time_ms: int = Field(0, description="Thời gian xử lý (ms)")


class HealthResponse(BaseModel):
    """Trạng thái hệ thống."""

    status: str = Field("ok", description="Trạng thái: ok / error")
    vector_store_loaded: bool = Field(False, description="ChromaDB đã load")
    total_chunks: int = Field(0, description="Số chunks trong vector store")
    llm_loaded: bool = Field(False, description="LLM đã load")
    embedding_loaded: bool = Field(False, description="Embedding model đã load")


class DocumentInfo(BaseModel):
    """Thông tin tài liệu đã index."""

    name: str = Field(..., description="Tên file")
    chunks: int = Field(0, description="Số chunks từ tài liệu")


class FeedbackRequest(BaseModel):
    """Đánh giá từ sinh viên."""

    question: str = Field(..., description="Câu hỏi đã hỏi")
    answer: str = Field(..., description="Câu trả lời đã nhận")
    rating: int = Field(..., ge=1, le=5, description="Đánh giá 1-5 sao")
    comment: str = Field("", description="Nhận xét thêm (tuỳ chọn)")


class FeedbackResponse(BaseModel):
    """Phản hồi khi nhận feedback."""

    status: str = Field("received", description="Trạng thái")
    message: str = Field("Cảm ơn bạn đã đánh giá!", description="Thông báo")
