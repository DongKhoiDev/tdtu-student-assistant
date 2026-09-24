# TDTU Student Assistant - Frontend Web UI

Giao diện người dùng web hiện đại cho Hệ thống Trợ lý Học vụ Sinh viên TDTU (Trường Đại học Tôn Đức Thắng).

## Công nghệ sử dụng
- React 18 + TypeScript
- Vite
- Lucide React (Icons)
- Tailwind / CSS tùy chỉnh giao diện ấm áp (Terracotta & Warm Paper)
- Server-Sent Events (SSE) streaming câu trả lời từ FastAPI

## Hướng dẫn cài đặt & Khởi chạy

1. Cài đặt các thư viện phụ thuộc:
   ```bash
   npm install
   ```

2. Khởi chạy dev server:
   ```bash
   npm run dev
   ```
   Ứng dụng sẽ chạy tại: `http://localhost:3000`

3. Đảm bảo Backend FastAPI đã khởi chạy tại `http://127.0.0.1:8000`:
   ```bash
   python -m uvicorn src.backend.main:app --port 8000
   ```
