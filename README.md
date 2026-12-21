# TDTU Student Assistant: Neuro-Symbolic Corrective RAG & RAFT for Vietnamese University Regulations

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](requirements.txt)
[![Hugging Face LoRA](https://img.shields.io/badge/%F0%9F%A4%97%20Hugging%20Face-qwen2.5--7b--tdtu--lora-yellow)](https://huggingface.co/decoyy/qwen2.5-7b-tdtu-lora)
[![Base Model](https://img.shields.io/badge/Base%20Model-Qwen2.5--7B--Instruct-purple)](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct)
[![Tests](https://img.shields.io/badge/pytest-245%20passed-brightgreen)](tests/)

Hệ thống hỏi đáp tự động về **quy định học vụ và quy chế công tác sinh viên** của Trường Đại học Tôn Đức Thắng (TDTU), kết hợp **Hybrid Retrieval + Cross-Encoder Reranking**, **Mô-đun suy luận dựa trên luật tất định (Rule Engine)**, **Corrective RAG (CRAG)**, **Self-Verification**, và tinh chỉnh **QLoRA theo phương pháp RAFT** trên mô hình ngôn ngữ lớn cục bộ 4-bit (`Qwen2.5-7B-Instruct`).

> **Đồ án Tốt nghiệp (Khoa CNTT — Đại học Tôn Đức Thắng, HK1 2026–2027)**
> - **Nhóm thực hiện:** Trần Nhựt Đông Khởi (`52300121`) · Nguyễn Quốc Bảo (`52300094`)
> - **Giảng viên hướng dẫn:** TS. Trần Thanh Phước

---

## 1. Kiến trúc hệ thống & Giao diện Demo

<p align="center">
  <img src="docs/luan_van/figures/hinh_4_1.png" alt="System Architecture" width="760"/>
</p>

Hệ thống xử lý mỗi câu hỏi qua 7 lớp có thể bật/tắt độc lập (`L0`–`L7` phục vụ *ablation study*):
1. **Rule Engine (`L4`–`L5`):** Nhận diện 8 loại bài toán học vụ (xếp loại/hạ bậc tốt nghiệp, cảnh báo học vụ, quy đổi điểm rèn luyện, điểm thực tập, ĐTBHK…), tính tất định bằng Python theo `configs/academic_rules.yaml`, từ chối ngay đầu vào phi lý và hậu kiểm kết luận của LLM (*Rule Guard*).
2. **Hybrid Retrieval + Reranking (`L1`–`L3`):** Kết hợp `BM25Okapi` (giữ nguyên số hiệu Điều/Khoản) và dense vector (`bkai-foundation-models/vietnamese-bi-encoder`, 768 chiều, ChromaDB) bằng Reciprocal Rank Fusion (RRF), sau đó xếp hạng lại bằng `BAAI/bge-reranker-v2-m3`.
3. **Corrective RAG (`L6`):** Đánh giá độ liên quan từng đoạn truy xuất, viết lại truy vấn nếu thiếu căn cứ và áp dụng chỉ dẫn theo chủ đề.
4. **Self-Verification (`L7`) & RAFT QLoRA (`L7-ft`):** Tự đối chiếu câu trả lời với đoạn trích đối với câu tra cứu; tinh chỉnh QLoRA trên 467 mẫu huấn luyện / 56 mẫu validation dựng theo RAFT (giới hạn mẫu từ chối ≤ 15%).

<p align="center">
  <img src="docs/luan_van/figures/hinh_6_2.png" alt="Web Application UI" width="820"/>
</p>

---

## 2. Kết quả thực nghiệm chính (Held-out Test Set: 115 câu)

Đánh giá chạy **một lần duy nhất** trên tập kiểm thử độc lập gồm **115 câu** (75 câu hỏi thật ẩn danh hóa từ diễn đàn sinh viên TDTU + 40 câu tính toán học vụ), xác thực tính toàn vẹn bằng mã băm SHA-256 (`b8c67762feeb403e`). Chi tiết đầy đủ xem tại [`docs/evaluation/test_v3/`](docs/evaluation/test_v3/).

### 2.1 Ablation Study trên Qwen2.5-7B (`L0` → `L7` & `L7-ft`)

| Cấu hình | Mô tả thành phần bổ sung | Dữ kiện then chốt (%) | Recall đoạn chuẩn (%) | Trích dẫn đúng (%) | Trích dẫn ảo (%) | Từ chối nhầm (%) | p50 / p90 (s) |
|---|---|---:|---:|---:|---:|---:|---:|
| **L0** | Chỉ mô hình nền (`Qwen2.5-7B-Instruct`) | 34,9 | 0,0 | 0,0 | 0,0 | 1,0 | 3,0 / 4,9 |
| **L1** | + Truy xuất dense vector | 49,6 | 49,6 | 37,6 | 8,7 | 19,2 | 2,7 / 4,3 |
| **L2** | + Truy xuất lai (BM25 + RRF) | 46,7 | 64,3 | 51,5 | 7,0 | 14,1 | 2,8 / 4,7 |
| **L3** | + Xếp hạng lại (`bge-reranker-v2-m3`) | 45,3 | 74,8 | 59,6 | 7,0 | 14,1 | 3,1 / 4,7 |
| **L4** | + Mô-đun suy luận dựa trên luật | 60,8 | 73,9 | 61,9 | 10,4 | 15,2 | 3,4 / 4,5 |
| **L5** | + Hậu kiểm kết luận bằng luật (*Rule Guard*) | 61,6 | 73,9 | 63,5 | 10,4 | 16,2 | 3,2 / 4,8 |
| **L6** | + Bộ đánh giá truy xuất (CRAG) | 61,8 | **80,9** | **67,2** | 12,2 | **8,1** | 4,5 / 6,4 |
| **L7** | + Tự kiểm chứng câu trả lời | 60,8 | 80,0 | 66,7 | 12,2 | 9,1 | 5,1 / 8,8 |
| **L7-ft** | **L7 + QLoRA RAFT (`qwen2.5-7b-tdtu-lora`)** | **61,8** | 79,1 | 67,0 | **4,3** | 22,2 | 5,3 / 9,0 |

### 2.2 Chấm mù bằng LLM-as-a-Judge ở cấu hình L7 (115 câu, thang 1–5)

| Hệ thống | Tính đúng (1–5) | Trung thực (1–5) | Đầy đủ (1–5) | Nội dung bịa (%) ↓ | Trích dẫn ảo (%) ↓ | Từ chối nhầm (%) ↓ |
|---|---:|---:|---:|---:|---:|---:|
| Qwen2.5-3B (L7) | 2,90 | 2,92 | 2,76 | 51,3 | 13,0 | 10,1 |
| Llama-3.1-8B (L7) | 2,98 | 3,28 | 2,76 | 46,1 | 15,7 | 13,1 |
| Qwen2.5-7B (L7) | 3,25 | 3,30 | 2,99 | 43,5 | 12,2 | **9,1** |
| **Qwen2.5-7B RAFT (L7-ft)** | **3,51** *(p = 0,013)* | **3,88** | **3,20** | **25,2** | **4,3** | 22,2 |

<p align="center">
  <img src="docs/luan_van/figures/hinh_5_2.png" alt="LLM-as-a-Judge & RAFT Trade-off" width="760"/>
</p>

---

## 3. ML Code Completeness & Reproducibility Checklist

Kho lưu trữ tuân thủ 5 tiêu chí của **Papers With Code / NeurIPS ML Code Completeness Checklist**:

| Tiêu chí | Tài nguyên trong kho lưu trữ |
|---|---|
| **1. Dependencies** | [`requirements.txt`](requirements.txt) (Python backend & eval), [`frontend/package.json`](frontend/package.json) (React 19 + Vite + TypeScript) |
| **2. Training Scripts** | [`scripts/build_raft_contexts.py`](scripts/build_raft_contexts.py), [`scripts/build_raft_dataset.py`](scripts/build_raft_dataset.py), [`notebooks/10_qlora_raft_7b.ipynb`](notebooks/10_qlora_raft_7b.ipynb) |
| **3. Evaluation Scripts** | [`scripts/run_eval.py`](scripts/run_eval.py), [`scripts/blind_judge.py`](scripts/blind_judge.py), [`scripts/judge_summary.py`](scripts/judge_summary.py), [`scripts/make_tables.py`](scripts/make_tables.py), [`scripts/eval_rule_engine.py`](scripts/eval_rule_engine.py), [`notebooks/12_test_v3_cuoi_a100.ipynb`](notebooks/12_test_v3_cuoi_a100.ipynb) |
| **4. Pre-trained Models** | LoRA Adapter: [`decoyy/qwen2.5-7b-tdtu-lora`](https://huggingface.co/decoyy/qwen2.5-7b-tdtu-lora) · Base LLM: [`Qwen/Qwen2.5-7B-Instruct`](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct) · Bi-encoder: [`bkai-foundation-models/vietnamese-bi-encoder`](https://huggingface.co/bkai-foundation-models/vietnamese-bi-encoder) · Reranker: [`BAAI/bge-reranker-v2-m3`](https://huggingface.co/BAAI/bge-reranker-v2-m3) |
| **5. Reproducible Results** | Bảng tổng hợp & CSV tại [`docs/evaluation/test_v3/`](docs/evaluation/test_v3/), 245 unit test tự động tại [`tests/`](tests/), hướng dẫn chạy lại từng bước bên dưới |

---

## 4. Hướng dẫn Cài đặt & Tái lập thực nghiệm

### 4.1 Cài đặt môi trường

```bash
git clone https://github.com/DongKhoiDev/tdtu-student-assistant.git
cd tdtu-student-assistant

python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Linux / macOS:
# source .venv/bin/activate

pip install -r requirements.txt
```

### 4.2 Dựng chỉ mục văn bản & chạy kiểm thử tự động

```bash
# Dựng ChromaDB từ 953 đoạn quy chế đã xử lý (data/processed/chunks.json)
python -m src.data_pipeline.embedder

# Chạy 245 unit tests (Rule Engine, Retrieval, Pipeline, API)
pytest -q

# Đánh giá riêng mô-đun suy luận dựa trên luật trên 40 câu tính toán
python scripts/eval_rule_engine.py
```

### 4.3 Tái lập huấn luyện QLoRA RAFT & đánh giá L0–L7 (Google Colab A100)

- **Huấn luyện QLoRA RAFT (Qwen2.5-7B, 4-bit, r=16, alpha=32, 3 epoch):** Mở và chạy [`notebooks/10_qlora_raft_7b.ipynb`](notebooks/10_qlora_raft_7b.ipynb).
- **Chạy thực nghiệm L0–L7 trên tập kiểm thử (Qwen2.5-7B, Qwen2.5-3B, Llama-3.1-8B, L7-ft):** Mở và chạy [`notebooks/12_test_v3_cuoi_a100.ipynb`](notebooks/12_test_v3_cuoi_a100.ipynb) hoặc chạy trực tiếp qua CLI:
  ```bash
  python scripts/run_eval.py --test-file data/eval/test_v2_calc.jsonl --configs L0 L1 L2 L3 L4 L5 L6 L7
  python scripts/make_tables.py
  ```

### 4.4 Chạy ứng dụng Web Demo (Local hoặc Colab GPU)

- **Khởi động nhanh trên Windows:** chạy `.\start_all.ps1` (hoặc nhấp đúp `start_all.bat`).
- **Khởi động thủ công:**
  ```bash
  # Terminal 1 — FastAPI Backend (cần Ollama đang chạy qwen2.5:7b / qwen2.5-tdtu)
  uvicorn src.api.main:app --host 127.0.0.1 --port 8000 --reload

  # Terminal 2 — React Frontend (http://localhost:3000)
  cd frontend && npm install && npm run dev
  ```
- **Chạy Backend trên Google Colab GPU (miễn phí VRAM 15 GB T4/L4):** Mở [`notebooks/13_demo_backend_colab.ipynb`](notebooks/13_demo_backend_colab.ipynb), lấy URL Cloudflare Tunnel và dán vào mục **Backend → Colab** trên giao diện web.

---

## 5. Cấu trúc thư mục

```text
tdtu-student-assistant/
├── configs/                    # Cấu hình hệ thống & kho luật học vụ (academic_rules.yaml)
├── data/
│   ├── raw/                    # 32 văn bản quy chế TDTU gốc (.pdf)
│   ├── processed/              # 953 đoạn quy chế đã phân đoạn (chunks.json) & kết quả OCR
│   └── eval/                   # Bộ 40 câu hỏi tính toán học vụ (test_v2_calc.jsonl)
├── docs/
│   ├── evaluation/test_v3/     # Toàn bộ bảng kết quả, CSV và phân tích lỗi bản cuối (v3)
│   └── luan_van/               # Toàn văn luận văn Markdown & hình vẽ vector (SVG/PNG)
├── frontend/                   # Ứng dụng web React 19 + TypeScript + Vite (SSE streaming)
├── notebooks/                  # Colab notebooks: OCR, QLoRA RAFT, Ablation v3, Demo GPU
├── scripts/                    # Pipeline đánh giá, LLM-as-a-Judge, tạo bảng, kiểm định κ
├── src/
│   ├── api/                    # FastAPI server (/api/ask, /api/ask/stream, /api/health, /api/pdf)
│   ├── core/                   # Lõi RAG: retrieval, CRAG grader, self-verification, generation
│   ├── data_pipeline/          # Parser PDF theo Điều/Khoản và Embedder ChromaDB
│   └── rules/                  # Rule Engine tất định (8 nhóm bài toán) & Rule Guard
├── tests/                      # 245 unit tests (pytest)
├── LICENSE                     # MIT License
└── requirements.txt            # Thư viện Python
```

---

## 6. Data & Code Availability Statement

Toàn bộ mã nguồn hệ thống, 32 văn bản quy chế gốc, 953 đoạn quy chế đã phân đoạn (`data/processed/chunks.json`), bộ 40 câu hỏi tính toán học vụ (`data/eval/test_v2_calc.jsonl`), cấu hình luật (`configs/academic_rules.yaml`), kịch bản thực nghiệm và bảng số liệu tổng hợp (`docs/evaluation/test_v3/`) được công bố công khai theo giấy phép MIT tại kho lưu trữ này. Trọng số tinh chỉnh QLoRA (`Qwen2.5-7B-TDTU-RAFT`) được công bố công khai tại [Hugging Face Hub (`decoyy/qwen2.5-7b-tdtu-lora`)](https://huggingface.co/decoyy/qwen2.5-7b-tdtu-lora).

Riêng nội dung nguyên văn của các câu hỏi thật thu thập từ diễn đàn sinh viên không được đưa lên kho công khai nhằm bảo vệ quyền riêng tư của sinh viên; tính toàn vẹn của tập kiểm thử độc lập 115 câu được xác thực bằng mã băm SHA-256 (`b8c67762feeb403e`).

---

## 7. Trích dẫn (Citation)

```bibtex
@thesis{tran2026tdturag,
  title   = {Hệ thống hỏi đáp tự động về quy định học vụ và quy chế công tác sinh viên Trường Đại học Tôn Đức Thắng dựa trên mô hình ngôn ngữ lớn và kỹ thuật RAG},
  author  = {Trần Nhựt Đông Khởi and Nguyễn Quốc Bảo},
  school  = {Khoa Công nghệ Thông tin, Trường Đại học Tôn Đức Thắng},
  year    = {2026},
  note    = {Giảng viên hướng dẫn: TS. Trần Thanh Phước. Mã nguồn: https://github.com/DongKhoiDev/tdtu-student-assistant}
}
```
