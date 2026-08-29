"""File khởi chạy FastAPI Server."""

from fastapi import FastAPI, HTTPException
from src.backend.schemas import QueryRequest, QueryResponse
from src.backend.rag_core import retrieve_context, generate_answer

app = FastAPI(
    title="TDTU Student Assistant API",
    description="API Server xử lý hỏi đáp quy chế sinh viên TDTU",
    version="1.0.0",
)


@app.get("/")
def root():
    return {"message": "TDTU Student Assistant API is running"}


@app.post("/query", response_model=QueryResponse)
def query_endpoint(req: QueryRequest):
    try:
        contexts = retrieve_context(req.question)
        if not contexts:
            return QueryResponse(answer="Không tìm thấy ngữ cảnh phù hợp.", sources=[])
        out = generate_answer(req.question, contexts)
        return QueryResponse(answer=out.get("answer", ""), sources=out.get("sources", []))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
