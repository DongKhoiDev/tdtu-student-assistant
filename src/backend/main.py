"""File khởi chạy FastAPI Server."""

from fastapi import FastAPI

app = FastAPI(
    title="TDTU Student Assistant API",
    description="API Server xử lý hỏi đáp quy chế sinh viên TDTU",
    version="1.0.0",
)


@app.get("/")
def root():
    return {"message": "TDTU Student Assistant API is running"}
