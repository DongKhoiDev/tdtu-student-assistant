# TDTU Student Assistant

HỆ THỐNG HỎI ĐÁP TỰ ĐỘNG VỀ QUY ĐỊNH HỌC VỤ VÀ QUY CHẾ CÔNG TÁC SINH VIÊN
TRƯỜNG ĐẠI HỌC TÔN ĐỨC THẮNG DỰA TRÊN MÔ HÌNH NGÔN NGỮ LỚN VÀ KỸ THUẬT RAG

[![Hugging Face Model](https://img.shields.io/badge/%F0%9F%A4%97%20Hugging%20Face-qwen2.5--7b--tdtu--lora-yellow)](https://huggingface.co/decoyy/qwen2.5-7b-tdtu-lora)
[![Hugging Face Dataset](https://img.shields.io/badge/%F0%9F%A4%97%20Hugging%20Face-tdtu--student--qa-blue)](https://huggingface.co/datasets/decoyy/tdtu-student-qa)

* **LoRA Adapter Hub**: [decoyy/qwen2.5-7b-tdtu-lora](https://huggingface.co/decoyy/qwen2.5-7b-tdtu-lora)
* **Dataset Hub**: [decoyy/tdtu-student-qa](https://huggingface.co/datasets/decoyy/tdtu-student-qa)
* **Base Model**: Qwen/Qwen2.5-7B-Instruct

## 📁 Cấu trúc thư mục

```text
tdtu-student-assistant/
│
├── data/                       # Nơi lưu trữ toàn bộ dữ liệu (KHÔNG đưa lên GitHub)
│   ├── raw/                    # File PDF quy chế gốc tải từ web trường
│   ├── processed/              # File JSON/CSV chứa các chunk đã được cắt
│   └── vector_store/           # Thư mục lưu trữ database cục bộ (ChromaDB/FAISS)
│
├── models/                     # Chứa trọng số mô hình (KHÔNG đưa lên GitHub)
│   ├── llm_finetuned/          # Trọng số LoRA sau khi Fine-tune bằng Unsloth
│   └── embeddings/             # Mô hình nhúng tải về máy (nếu có)
│
├── notebooks/                  # Các file Jupyter Notebook để thử nghiệm (Draft)
│   ├── 01_test_pdf_chunking.ipynb   # Thử code cắt Điều/Khoản
│   ├── 02_test_rag_pipeline.ipynb   # Thử truy xuất từ VectorDB
│   ├── 03_qlora_finetuning.ipynb    # Script chạy Fine-tuning
│   └── 04_evaluate_4configs.ipynb   # Đánh giá đối sánh 4 cấu hình RAG & LLM
│
├── docs/                       # Tài liệu báo cáo và kết quả thực nghiệm
│   ├── evaluation/             # Kết quả đánh giá đối sánh 4 cấu hình (metrics, figures)
│   ├── baocao.md               # Báo cáo đồ án tốt nghiệp chi tiết
│   └── weekly_report_w*.md     # Báo cáo tiến độ hàng tuần
│
├── src/                        # THƯ MỤC CHỨA MÃ NGUỒN CHÍNH
│   ├── data_pipeline/          # Các luồng xử lý dữ liệu tự động
│   │   ├── __init__.py
│   │   ├── parser.py           # Logic đọc và cắt file PDF
│   │   └── embedder.py         # Logic biến text thành vector và đẩy vào DB
│   │
│   ├── backend/                # API Server xử lý logic lõi
│   │   ├── __init__.py
│   │   ├── main.py             # File chạy FastAPI server
│   │   ├── rag_core.py         # Hàm kết nối VectorDB và Qwen2.5-1.5B
│   │   └── schemas.py          # Định nghĩa cấu trúc dữ liệu API (Pydantic)
│   │
│   └── frontend/               # Giao diện người dùng
│       ├── __init__.py
│       ├── app.py              # File chạy giao diện Streamlit
│       └── utils.py            # Các hàm phụ trợ cho UI (hiển thị chat, spinner)
│
├── configs/                    # Thư mục chứa cấu hình
│   └── config.yaml             # Lưu các hằng số: chunk_size, tên model, k_retrieval
│
├── .env                        # Chứa các biến môi trường, API keys (Mật)
├── .gitignore                  # File thiết lập các mục không push lên GitHub
├── requirements.txt            # Danh sách thư viện Python cần cài đặt
└── README.md                   # File giới thiệu và hướng dẫn chạy dự án
```

## 🚀 Hướng dẫn Cài đặt & Chạy ứng dụng

1. **Cài đặt môi trường Python:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Cấu hình môi trường:**
   Tạo và điền các tham số cần thiết vào file `.env`.

3. **Chạy Backend API (FastAPI):**
   ```bash
   uvicorn src.backend.main:app --reload
   ```

4. **Chạy Frontend Web Hiện đại (React + Vite + Tailwind):**
   ```bash
   cd frontend
   npm run dev
   ```
   *Truy cập tại: `http://localhost:3000`*

5. **Chạy Frontend Legacy (Streamlit):**
   ```bash
   streamlit run src/frontend/app.py
   ```