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
│   ├── api/                    # API FastAPI
│   │   ├── main.py             # Endpoint: /api/ask, /api/ask/stream, /api/health, /api/documents...
│   │   └── schemas.py          # Cấu trúc dữ liệu API (Pydantic)
│   │
│   ├── core/                   # Lõi RAG (không phụ thuộc FastAPI)
│   │   ├── pipeline.py         # Pipeline hợp nhất: Rule Engine → truy xuất → prompt → sinh → Rule Guard
│   │   │                       #   (rag_pipeline = chạy hết; rag_pipeline_stream = phát sự kiện)
│   │   ├── retrieval.py        # Nạp embedding + ChromaDB, truy xuất hybrid BM25 + dense + rerank
│   │   ├── query.py            # Câu hỏi nối tiếp, mở rộng truy vấn, lọc ngữ cảnh lạc đề
│   │   ├── generation.py       # Sinh câu trả lời qua Ollama (stream), ghi model thực sự đã dùng
│   │   ├── local_llm.py        # Dự phòng: model HuggingFace chạy cục bộ (4-bit, LoRA)
│   │   ├── prompts.py          # Prompt, đếm token, cắt prompt theo cửa sổ ngữ cảnh
│   │   ├── sources.py          # Trích dẫn nguồn: số trang PDF, đường dẫn PDF gốc
│   │   ├── conversation.py     # Chào hỏi / cảm ơn (trả lời cố định)
│   │   ├── debug_logger.py     # Ghi log từng lượt hỏi–đáp (logs/)
│   │   └── config.py           # Đường dẫn cấu hình
│   │
│   └── rules/                  # Quy tắc học vụ tất định (tính bằng Python, không để LLM nhẩm)
│       ├── rule_engine.py      # Cửa vào: detect_calculation_intent(), evaluate()
│       ├── extraction.py       # Nhận diện câu hỏi tính toán, trích tham số
│       ├── graduation.py       # Xếp loại / hạ bậc tốt nghiệp (Khoản 6 Điều 31)
│       ├── warning.py          # Cảnh báo học tập, buộc thôi học (Điều 17)
│       ├── scholarship.py      # Học bổng khuyến khích học tập
│       ├── grading.py          # Quy đổi điểm, xếp loại rèn luyện, tính ĐTBHK, xếp loại học lực
│       ├── understanding.py    # "Hệ thống hiểu" + mức chắc chắn
│       ├── loader.py           # Nạp configs/academic_rules.yaml
│       └── rule_guard.py       # Đối chiếu câu trả lời của LLM với kết quả Rule Engine
│
├── archive/                    # Mã đã ngừng dùng (xem archive/README.md)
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

3. **Khởi động 1-Click (Khuyến nghị cho Demo):**
   - Trên CMD / File Explorer: Nhấp đúp chuột vào file `start_all.bat`
   - Trên PowerShell: `.\start_all.ps1`
   *(Hệ thống tự động khởi động đồng thời cả Backend API và Web Chat trong 2 cửa sổ terminal riêng biệt)*

4. **Khởi động Thủ công (Từng phần):**
   - **Backend API (FastAPI):**
     ```bash
     uvicorn src.api.main:app --reload
     ```
   - **Frontend Web Hiện đại (React + Vite + Tailwind):**
     ```bash
     cd frontend
     npm run dev
     ```
     *Truy cập tại: `http://localhost:3000`*

5. **Giao diện Streamlit cũ** đã chuyển vào `archive/streamlit_frontend/` (không còn được bảo trì; giao diện chính là React ở trên).
   Muốn chạy lại: `pip install streamlit` rồi `streamlit run archive/streamlit_frontend/app.py`.

---

## 📊 Kết quả Thực nghiệm Nghiên cứu (Benchmark Results)

### 1. Đối sánh 4 Cấu hình (Ma trận A/B/C/D) trên 225 câu hỏi test:

| Cấu hình | Mô tả | BLEU-4 | ROUGE-1 | ROUGE-L | BERTScore F1 | Chunk Hit Rate | Document Hit Rate | Độ trễ TB (A100) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **Config A** | Base Qwen 7B (No RAG) | 0.0770 | 0.6174 | 0.3450 | 0.7062 | N/A | N/A | ~31.0 s (Local) |
| **Config B** | Base Qwen 7B + RAG | 0.0839 | 0.4934 | 0.3168 | 0.7007 | **69.00%** | **95.50%** | **2.35 s** ⚡ |
| **Config C** | Fine-tuned 7B (No RAG) | 0.8632 | 0.9430 | 0.9215 | 0.9638 | N/A | N/A | ~23.6 s (Local) |
| **Config D** | **Fine-tuned 7B + RAG (Đề xuất)** | **0.3675** | **0.7421** | **0.5811** | **0.8190** | **69.00%** | **95.50%** | **1.35 s** ⚡ |

> *Ghi chú học thuật:* Config C có điểm BLEU cao do hiện tượng ghi nhớ tham số (memorization) của tập template. Config D tuy có BLEU thấp hơn do dịch chuyển câu chữ sang văn bản quy chế thật, nhưng đạt **tính xác thực (factuality) vượt trội và luôn có trích dẫn nguồn văn bản**, khắc phục triệt để hiện tượng ảo giác. Chi tiết xem tại [bleu_anomaly_analysis.md](docs/evaluation/bleu_anomaly_analysis.md).

### 2. Đối sánh Mô-đun Retrieval (Dense vs BM25 vs Hybrid Search RRF) trên 200 câu hỏi:

| Phương pháp | Chunk Hit Rate | Recall@4 | MRR@4 | Document Hit Rate | Độ trễ TB |
|---|---:|---:|---:|---:|---:|
| **Dense-only (Vector ChromaDB)** | 56.50% | 26.73% | 0.4383 | 87.50% | 21.2 ms |
| **Sparse-only (BM25)** | 70.00% | 35.26% | 0.5046 | 95.00% | **5.3 ms** |
| **Hybrid Search (Dense + BM25 qua RRF)** | **69.00%** | **34.99%** | **0.5542** 🏆 | **95.50%** 🏆 | **29.3 ms** |

*Trong chuyên đề cốt lõi **Học vụ & Đào tạo**, Hybrid Search đạt Chunk Hit Rate lên tới **92.98%** (Recall: 63.00%).*

---

## 🎯 Các Tính năng Đột phá Cốt lõi

1. **Trích dẫn Minh bạch Chống Ảo giác (Anti-Hallucination):** Mỗi câu trả lời đều ghim chính xác tên file PDF, số hiệu Điều, Khoản và đoạn trích dẫn đối chứng.
2. **Hybrid Search (Dense + BM25 via RRF):** Giải quyết triệt để "khoảng cách từ vựng", định vị chính xác cả câu hỏi tự nhiên lẫn câu hỏi chứa số hiệu Điều/Khoản.
3. **Neuro-Symbolic Rule Engine:** Tích hợp mô-đun luật học vụ tất định (`academic_rules.yaml`), giải quyết chính xác các bài toán định lượng (tính toán tỷ lệ tín chỉ học lại, điều kiện hạ bậc tốt nghiệp).
4. **Phản hồi Tức thì (SSE Streaming):** Frontend React hỗ trợ Server-Sent Events, hiển thị từng token thời gian thực, triệt tiêu cảm giác chờ đợi của người dùng.