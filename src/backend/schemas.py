"""Định nghĩa cấu trúc dữ liệu API bằng Pydantic."""

from pydantic import BaseModel


class QueryRequest(BaseModel):
    question: str


class QueryResponse(BaseModel):
    answer: str
    sources: list[str] = []
