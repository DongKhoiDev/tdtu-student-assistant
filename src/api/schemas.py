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


class ChatMessage(BaseModel):
    """Một tin nhắn trong lịch sử hội thoại."""

    role: str = Field(..., description="user hoặc assistant")
    content: str = Field(..., description="Nội dung tin nhắn")


class QueryRequest(BaseModel):
    """Yêu cầu hỏi đáp từ client."""

    question: str = Field(..., description="Câu hỏi của sinh viên")
    use_rag: bool = Field(True, description="Bật/tắt RAG retrieval")
    use_finetuned: bool = Field(False, description="Dùng fine-tuned model")
    top_k: int = Field(5, ge=1, le=30, description="Số chunks truy xuất")
    temperature: float = Field(0.3, ge=0.0, le=1.5, description="Nhiệt độ generation")
    history: list[ChatMessage] = Field(default_factory=list, description="Lịch sử hội thoại các lượt trước")
    options: dict | None = Field(None, description="Công tắc ablation: hybrid, rerank, rule_engine, guard, grader, reflection, topic_rules (None = mặc định của pipeline)")


class SourceInfo(BaseModel):
    """Thông tin nguồn trích dẫn."""

    document: str = Field("", description="Tên văn bản quy chế")
    article: str = Field("", description="Điều")
    clause: str = Field("", description="Khoản (nếu có)")
    chunk_id: str = Field("", description="ID chunk")
    relevance_score: float = Field(0.0, description="Điểm tương đồng")
    text: str = Field("", description="Nội dung trích đoạn")
    page: int = Field(0, description="Trang trong văn bản gốc")
    pdf_url: str = Field("", description="Đường dẫn xem PDF gốc")


class QueryResponse(BaseModel):
    """Phản hồi hỏi đáp."""

    answer: str = Field(..., description="Câu trả lời")
    sources: list[SourceInfo] = Field(default_factory=list, description="Danh sách nguồn")
    config: str = Field("B", description="Config thí nghiệm: A/B/C/D")
    processing_time_ms: int = Field(0, description="Thời gian xử lý (ms)")
    understood: dict | None = Field(None, description="Tham số Rule Engine đã hiểu từ câu hỏi (nếu là câu hỏi tính toán)")
    model_used: str = Field("", description="Model Ollama thực sự đã dùng (có thể khác cấu hình nếu fallback)")
    timings_ms: dict | None = Field(None, description="Thời gian từng bước của pipeline (ms)")
    rule_type: str | None = Field(None, description="Loại tính toán của Rule Engine nếu có")
    guard: dict | None = Field(None, description="Kết quả Rule Guard: action keep/append/replace, problems, raw_answer của LLM")
    grader: dict | None = Field(None, description="Kết quả Doc Grader: verdict, labels, kept, rewritten_query (nếu bật)")
    reflection: dict | None = Field(None, description="Kết quả tự kiểm tra: passed, critique, rewritten (nếu bật)")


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
