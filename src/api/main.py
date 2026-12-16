"""FastAPI Server cho TDTU Student Assistant.

Endpoints:
    POST /api/ask       — Hỏi đáp chính (RAG pipeline)
    GET  /api/health    — Kiểm tra trạng thái hệ thống
    GET  /api/documents — Danh sách tài liệu đã index
    POST /api/feedback  — Ghi nhận đánh giá từ sinh viên

Khởi chạy:
    uvicorn src.api.main:app --reload
"""

import json
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from src.core.generation import is_llm_ready
from src.core.pipeline import rag_pipeline, rag_pipeline_stream
from src.core.retrieval import _ensure_retrieval, get_collection, get_embed_model
from src.api.schemas import (
    DocumentInfo,
    FeedbackRequest,
    FeedbackResponse,
    HealthResponse,
    QueryRequest,
    QueryResponse,
    SourceInfo,
)

logger = logging.getLogger(__name__)


# ============================================================
# Startup / Shutdown
# ============================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load embedding model + vector store khi server khởi động."""
    import os
    logger.info("🚀 Starting TDTU Student Assistant API...")
    _ensure_retrieval()
    if os.environ.get("PRELOAD_RERANKER") == "1":
        try:
            from src.common.io_utils import load_config
            from src.core.config import resolve_config_path
            from src.data_pipeline.reranker import get_reranker
            cfg = load_config(str(resolve_config_path("configs/config.yaml")))
            reranker_name = cfg.get("rag", {}).get("reranker_name", "BAAI/bge-reranker-v2-m3")
            get_reranker(reranker_name)
            logger.info("✅ Reranker preloaded: %s", reranker_name)
        except Exception as e:
            logger.warning("Preload reranker skipped: %s", e)
    logger.info("✅ Retrieval components loaded")
    yield
    logger.info("👋 Shutting down TDTU Student Assistant API")


# ============================================================
# App
# ============================================================

app = FastAPI(
    title="TDTU Student Assistant API",
    description="API Server xử lý hỏi đáp quy chế sinh viên TDTU dựa trên RAG + LLM",
    version="2.0.0",
    lifespan=lifespan,
)

# CORS middleware — cho phép Streamlit frontend kết nối
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# Endpoints
# ============================================================

@app.get("/")
def root():
    """Root endpoint — kiểm tra server đang chạy."""
    return {"message": "TDTU Student Assistant API is running", "version": "2.0.0"}


@app.post("/api/ask", response_model=QueryResponse)
def ask_endpoint(req: QueryRequest):
    """Endpoint hỏi đáp chính.

    Nhận câu hỏi, chạy RAG pipeline, trả về câu trả lời + nguồn trích dẫn.
    Hỗ trợ toggle RAG on/off và fine-tuned model on/off cho thí nghiệm A/B/C/D.
    """
    if not req.question.strip():
        raise HTTPException(status_code=400, detail="Câu hỏi không được để trống")

    try:
        history_list = [h.model_dump() for h in req.history] if req.history else []
        result = rag_pipeline(
            question=req.question,
            use_rag=req.use_rag,
            use_finetuned=req.use_finetuned,
            top_k=req.top_k,
            temperature=req.temperature,
            history=history_list,
            options=req.options,
        )

        # Convert sources to SourceInfo
        sources = [
            SourceInfo(
                document=s.get("document", ""),
                article=s.get("article", ""),
                clause=s.get("clause", ""),
                chunk_id=s.get("chunk_id", ""),
                relevance_score=s.get("relevance_score", 0.0),
                text=s.get("text", ""),
                page=s.get("page", 0),
                pdf_url=s.get("pdf_url", ""),
            )
            for s in result.get("sources", [])
        ]

        return QueryResponse(
            answer=result["answer"],
            sources=sources,
            config=result.get("config", "?"),
            processing_time_ms=result.get("processing_time_ms", 0),
            understood=result.get("understood"),
            model_used=result.get("model_used", ""),
            timings_ms=result.get("timings_ms"),
            rule_type=result.get("rule_type"),
            guard=result.get("guard"),
            grader=result.get("grader"),
            reflection=result.get("reflection"),
        )

    except Exception as e:
        logger.error("Error in /api/ask: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=f"Lỗi xử lý: {str(e)}")


@app.post("/api/ask/stream")
def ask_stream_endpoint(req: QueryRequest):
    """Endpoint hỏi đáp streaming qua Server-Sent Events (SSE).

    Stream token-by-token giúp giảm thời gian chờ đợi (perceived latency) tối đa.
    """
    if not req.question.strip():
        raise HTTPException(status_code=400, detail="Câu hỏi không được để trống")

    from fastapi.responses import StreamingResponse

    history_list = [h.model_dump() for h in req.history] if req.history else []

    def event_stream():
        try:
            for event in rag_pipeline_stream(
                question=req.question,
                use_rag=req.use_rag,
                use_finetuned=req.use_finetuned,
                top_k=req.top_k,
                temperature=req.temperature,
                history=history_list,
                options=req.options,
            ):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        except Exception as e:
            logger.error("Error in ask_stream_endpoint: %s", e, exc_info=True)
            err_event = {"type": "error", "error": str(e)}
            yield f"data: {json.dumps(err_event, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Content-Type": "text/event-stream; charset=utf-8",
        },
    )


# Legacy endpoint — backward compatible
@app.post("/query", response_model=QueryResponse)
def query_endpoint_legacy(req: QueryRequest):
    """Legacy endpoint (backward compatible với code cũ)."""
    return ask_endpoint(req)


@app.get("/api/health", response_model=HealthResponse)
def health_endpoint():
    """Kiểm tra trạng thái hệ thống."""
    collection = get_collection()
    total_chunks = 0
    vector_loaded = collection is not None
    if vector_loaded:
        try:
            total_chunks = collection.count()
        except Exception as e:
            # Không nuốt lỗi im lặng: "0 chunk" ở health từng che mất việc kho vector không đọc được
            logger.error("Không đọc được số chunk của vector store: %s: %s", type(e).__name__, e)

    return HealthResponse(
        status="ok",
        vector_store_loaded=vector_loaded,
        total_chunks=total_chunks,
        llm_loaded=is_llm_ready(),
        embedding_loaded=get_embed_model() is not None,
    )


@app.get("/api/documents", response_model=list[DocumentInfo])
def documents_endpoint():
    """Liệt kê các tài liệu đã được index trong vector store."""
    collection = get_collection()
    if collection is None:
        return []

    try:
        # Lấy tất cả metadatas để đếm chunks theo source
        all_data = collection.get(include=["metadatas"])
        metadatas = all_data.get("metadatas", [])

        # Đếm chunks theo source file
        source_counts: dict[str, int] = {}
        for meta in metadatas:
            source = meta.get("source", "unknown") if meta else "unknown"
            source_counts[source] = source_counts.get(source, 0) + 1

        return [
            DocumentInfo(name=name, chunks=count)
            for name, count in sorted(source_counts.items())
        ]

    except Exception as e:
        logger.error("Error listing documents: %s", e)
        return []


@app.get("/api/documents/raw/{filename:path}")
def get_raw_document(filename: str):
    """Phục vụ file PDF quy chế gốc để người dùng xem trực tiếp trên trình duyệt."""
    import urllib.parse
    from fastapi.responses import FileResponse

    project_root = Path(__file__).resolve().parents[2]
    raw_dir = (project_root / "data" / "raw").resolve()
    decoded = urllib.parse.unquote(filename).strip()
    if not decoded or "\x00" in decoded:
        raise HTTPException(status_code=400, detail="Tên file không hợp lệ")

    file_path = (raw_dir / decoded).resolve()
    if not file_path.is_relative_to(raw_dir):
        raise HTTPException(status_code=400, detail="Đường dẫn file không hợp lệ")

    if not file_path.exists():
        safe_name = Path(decoded).name
        stem = Path(safe_name).stem[:15]
        matches = [
            p.resolve()
            for p in raw_dir.glob(f"*{stem}*.pdf")
            if p.resolve().is_relative_to(raw_dir)
        ] if stem else []
        if matches:
            file_path = matches[0]
        else:
            raise HTTPException(status_code=404, detail=f"Không tìm thấy file: {safe_name}")

    if not file_path.is_file() or file_path.suffix.lower() != ".pdf":
        raise HTTPException(status_code=400, detail="Chỉ cho phép truy cập tài liệu PDF")

    return FileResponse(
        str(file_path),
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{urllib.parse.quote(file_path.name)}"'},
    )



@app.post("/api/feedback", response_model=FeedbackResponse)
def feedback_endpoint(req: FeedbackRequest):
    """Ghi nhận đánh giá từ sinh viên.

    Lưu feedback vào file JSONL để phân tích sau.
    """
    try:
        # Lưu feedback vào file
        project_root = Path(__file__).resolve().parents[2]
        feedback_dir = project_root / "data" / "feedback"
        feedback_dir.mkdir(parents=True, exist_ok=True)
        feedback_file = feedback_dir / "feedback.jsonl"

        feedback_data = {
            "question": req.question,
            "answer": req.answer,
            "rating": req.rating,
            "comment": req.comment,
        }

        with open(feedback_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(feedback_data, ensure_ascii=False) + "\n")

        logger.info("Feedback received: rating=%d", req.rating)

        return FeedbackResponse(
            status="received",
            message="Cảm ơn bạn đã đánh giá!",
        )

    except Exception as e:
        logger.error("Error saving feedback: %s", e)
        raise HTTPException(status_code=500, detail=f"Lỗi lưu feedback: {str(e)}")


@app.get("/api/debug/last")
def get_last_debug_log():
    """Xem toàn bộ thông tin Input và Output thực tế của lượt gọi AI gần nhất."""
    from src.core.debug_logger import get_last_interaction
    data = get_last_interaction()
    if not data:
        raise HTTPException(status_code=404, detail="Chưa có dữ liệu tương tác nào được ghi nhận.")
    return data


@app.get("/api/debug/history")
def get_debug_history(limit: int = 10):
    """Xem danh sách N lượt tương tác AI gần nhất."""
    from src.core.debug_logger import get_interaction_history
    return get_interaction_history(limit=limit)
