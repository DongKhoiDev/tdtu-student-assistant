# 📋 Project Plan: Hệ thống Hỏi Đáp Tự Động – TDTU Student Assistant

> **Đề tài:** Hệ thống Hỏi Đáp Tự động về Quy chế Công tác sinh viên Trường Đại học Tôn Đức Thắng dựa trên Mô hình Ngôn ngữ lớn và Kỹ thuật RAG
>
> **Tech Stack:** Python · FastAPI · Streamlit · ChromaDB · LangChain · Qwen2.5-1.5B · Unsloth (QLoRA) · Sentence-Transformers (vietnamese-bi-encoder)
>
> **Ngày tạo:** 14/08/2026 · **Cập nhật lần cuối:** 21/08/2026

---

## 📊 Đánh giá Hiện trạng Dự án

| Thành phần | File | Trạng thái |
|---|---|---|
| Cấu trúc thư mục | Toàn bộ | ✅ Đã setup hoàn chỉnh |
| Config | [`config.yaml`](file:///d:/source/HK7/DATN/repo/tdtu-student-assistant/configs/config.yaml) | ✅ Đã khai báo model, RAG params |
| PDF Parser | [`parser.py`](file:///d:/source/HK7/DATN/repo/tdtu-student-assistant/src/data_pipeline/parser.py) | ❌ Chỉ có skeleton (pass) |
| Embedder | [`embedder.py`](file:///d:/source/HK7/DATN/repo/tdtu-student-assistant/src/data_pipeline/embedder.py) | ❌ Chỉ có skeleton (pass) |
| RAG Core | [`rag_core.py`](file:///d:/source/HK7/DATN/repo/tdtu-student-assistant/src/backend/rag_core.py) | ❌ Chỉ có skeleton (pass) |
| Backend API | [`main.py`](file:///d:/source/HK7/DATN/repo/tdtu-student-assistant/src/backend/main.py) | ⚠️ Có FastAPI app, chưa có endpoint hỏi đáp |
| API Schemas | [`schemas.py`](file:///d:/source/HK7/DATN/repo/tdtu-student-assistant/src/backend/schemas.py) | ✅ Đã có QueryRequest/QueryResponse |
| Frontend | [`app.py`](file:///d:/source/HK7/DATN/repo/tdtu-student-assistant/src/frontend/app.py) | ⚠️ Có Streamlit page, chưa có chat UI |
| Prompt Templates | *Chưa có file* | ❌ Cần tạo `prompts.py` |
| Utility Functions | *Chưa có file* | ❌ Cần tạo `utils.py` (text norm, I/O helpers) |
| Evaluation System | *Chưa có thư mục* | ❌ Cần tạo `scripts/evaluation/` |
| Notebooks | `notebooks/` | ⚠️ Có 3 files, nội dung trống |
| Dữ liệu PDF | `data/raw/` | ❌ Chưa có file nào |
| Vector Store | `data/vector_store/` | ❌ Chưa tạo |
| Fine-tuned Model | `models/llm_finetuned/` | ❌ Chưa train |

> [!IMPORTANT]
> **Kết luận:** Dự án đang ở giai đoạn **scaffolding** – cấu trúc thư mục và config đã sẵn sàng, nhưng **100% logic nghiệp vụ chưa được implement**. Cần thực hiện từ đầu tất cả các module.

---

## 🏗️ Kiến trúc Tổng thể Hệ thống

```mermaid
graph TB
    subgraph "📄 Data Pipeline"
        A["PDF Quy chế TDTU"] --> B["parser.py<br/>Trích xuất & Cắt Điều/Khoản"]
        B --> C["Chunks JSON/CSV"]
        C --> D["embedder.py<br/>vietnamese-bi-encoder"]
        D --> E["ChromaDB<br/>Vector Store"]
    end

    subgraph "🧠 RAG Engine"
        F["Câu hỏi SV"] --> G["Query Embedding"]
        G --> H["Similarity Search<br/>top-k = 4"]
        E --> H
        H --> I["Retrieved Context"]
        I --> J["Prompt Builder<br/>(prompts.py)"]
        F --> J
        J --> K["Qwen2.5-1.5B<br/>(Base hoặc Fine-tuned QLoRA)"]
        K --> L["Câu trả lời"]
    end

    subgraph "🖥️ Application Layer"
        M["Streamlit Chat UI"] -->|HTTP POST| N["FastAPI Server"]
        N --> G
        L --> N
        N -->|JSON Response| M
    end

    subgraph "📊 Evaluation Layer"
        L --> O["Metrics Engine<br/>BLEU, ROUGE-L, BERTScore"]
        H --> P["Recall@K"]
        O --> Q["A/B/C/D Experiment Results"]
        P --> Q
    end

    style A fill:#FF6B6B,color:#fff
    style E fill:#4ECDC4,color:#fff
    style K fill:#45B7D1,color:#fff
    style M fill:#96CEB4,color:#fff
    style Q fill:#DDA0DD,color:#fff
```

### Kiến trúc so với Reference (Chưng Cất RAG QA)

> [!NOTE]
> Dự án này sử dụng **Client-Server Architecture** (FastAPI + Streamlit), khác với kiến trúc monolith scripts của reference. Đây là lựa chọn **tốt hơn cho production** vì tách biệt frontend/backend, cho phép deploy độc lập và scale.

| Quyết định | Lựa chọn của dự án | Lý do giữ nguyên |
|---|---|---|
| Vector DB | **ChromaDB** (thay vì FAISS) | Persistent, metadata filtering, dễ quản lý |
| Framework | **LangChain** (thay vì raw code) | Abstraction tốt, dễ swap components |
| Fine-tuning | **Unsloth** (thay vì `peft`+`trl` thủ công) | 2x nhanh hơn, tối ưu memory |
| Embedding | **`vietnamese-bi-encoder`** (thay vì MiniLM multilingual) | Chuyên biệt tiếng Việt |
| UI | **Streamlit** (thay vì Gradio) | Linh hoạt hơn, tách biệt backend |
| Config | **YAML file** (thay vì hardcode) | Centralized, dễ thay đổi |

---

## 📁 Cấu trúc Thư mục (Cập nhật)

```text
tdtu-student-assistant/
│
├── data/                          # Nơi lưu trữ toàn bộ dữ liệu (KHÔNG đưa lên GitHub)
│   ├── raw/                       # File PDF quy chế gốc tải từ web trường
│   │   └── metadata.json          # Thông tin về mỗi tài liệu
│   ├── processed/                 # File JSON chứa các chunk đã được cắt
│   │   ├── chunks.json            # ⭐ Dữ liệu chunk chuẩn hóa
│   │   └── qa/                    # Dữ liệu QA cho fine-tuning & evaluation
│   │       ├── train.jsonl        # Training data cho QLoRA
│   │       ├── valid.jsonl        # Validation data
│   │       └── test_manual.jsonl  # Test set (có gold answer + gold chunk ids)
│   └── vector_store/              # ChromaDB persistent store
│
├── models/                        # Chứa trọng số mô hình (KHÔNG đưa lên GitHub)
│   ├── llm_finetuned/             # Trọng số LoRA sau khi Fine-tune
│   └── embeddings/                # Mô hình nhúng tải về máy (nếu có)
│
├── notebooks/                     # Các file Jupyter Notebook để thử nghiệm
│   ├── 01_test_pdf_chunking.ipynb
│   ├── 02_test_rag_pipeline.ipynb
│   └── 03_qlora_finetuning.ipynb
│
├── src/                           # THƯ MỤC CHỨA MÃ NGUỒN CHÍNH
│   ├── data_pipeline/             # Các luồng xử lý dữ liệu tự động
│   │   ├── __init__.py
│   │   ├── parser.py              # Logic đọc và cắt file PDF
│   │   └── embedder.py            # Logic biến text thành vector và đẩy vào DB
│   │
│   ├── backend/                   # API Server xử lý logic lõi
│   │   ├── __init__.py
│   │   ├── main.py                # File chạy FastAPI server
│   │   ├── rag_core.py            # Logic kết nối VectorDB và LLM
│   │   ├── prompts.py             # ⭐ [MỚI] Prompt templates (RAG / No-RAG)
│   │   └── schemas.py             # Định nghĩa cấu trúc dữ liệu API (Pydantic)
│   │
│   ├── frontend/                  # Giao diện người dùng
│   │   ├── __init__.py
│   │   ├── app.py                 # File chạy giao diện Streamlit
│   │   └── utils.py               # Các hàm phụ trợ cho UI
│   │
│   └── common/                    # ⭐ [MỚI] Utility functions dùng chung
│       ├── __init__.py
│       ├── text_utils.py          # normalize_space, stable_text_hash, dedup
│       └── io_utils.py            # read_jsonl, write_jsonl, load_chunks
│
├── scripts/                       # ⭐ [MỚI] Scripts chạy pipeline & evaluation
│   ├── run_pipeline.py            # Chạy toàn bộ data pipeline
│   ├── run_experiments.py         # Chạy 4 config A/B/C/D
│   ├── run_metrics.py             # Tính BLEU/ROUGE/BERTScore
│   └── evaluate_retrieval.py      # Tính Recall@K
│
├── configs/
│   └── config.yaml                # Cấu hình tập trung
│
├── .env
├── .gitignore
├── requirements.txt
└── README.md
```

> [!IMPORTANT]
> **Các thành phần mới (so với plan cũ):**
> - `src/backend/prompts.py` — Tách prompt templates ra file riêng để dễ quản lý
> - `src/common/` — Utility functions dùng chung (text normalization, I/O helpers)
> - `scripts/` — Scripts evaluation A/B/C/D và metrics
> - `data/processed/qa/` — Data format chuẩn cho train/valid/test

---

## 📅 Kế hoạch Triển khai Chi tiết

### PHASE 0: Thu thập & Chuẩn bị Dữ liệu 📄
**⏱️ Thời gian ước tính: 5–7 ngày**

#### Mục tiêu
Thu thập đầy đủ các văn bản quy chế sinh viên TDTU, làm sạch và chuẩn hóa, sẵn sàng cho pipeline xử lý.

#### Danh sách Tài liệu cần Thu thập

| # | Tên văn bản | Nguồn | Ưu tiên |
|---|---|---|---|
| 1 | Quy chế Công tác sinh viên (mới nhất) | Website phòng CTSV | 🔴 Cao |
| 2 | Quy định Đánh giá kết quả rèn luyện SV | Website phòng CTSV | 🔴 Cao |
| 3 | Quy chế Đào tạo theo hệ thống tín chỉ | Website phòng Đào tạo | 🔴 Cao |
| 4 | Quy định về Học phí, Học bổng, Miễn giảm | Website phòng Tài chính | 🟡 Trung bình |
| 5 | Nội quy Ký túc xá | Website phòng CTSV | 🟡 Trung bình |
| 6 | Quy định về Thực tập, Khóa luận TN | Website Khoa/Phòng Đào tạo | 🟡 Trung bình |
| 7 | Hướng dẫn đăng ký môn học, Rút môn | Website phòng Đào tạo | 🟢 Thấp |
| 8 | Quy định Khen thưởng – Kỷ luật SV | Website phòng CTSV | 🟢 Thấp |

#### Công việc cụ thể

- `[ ]` **0.1** Tải file PDF quy chế từ website TDTU → lưu vào `data/raw/`
- `[ ]` **0.2** Kiểm tra chất lượng PDF (scan vs. text-based, có bảng biểu/hình ảnh không)
  - Nếu PDF dạng scan → cần OCR bằng `pytesseract` hoặc `PaddleOCR`
  - Nếu PDF text-based → dùng `pypdf` trực tiếp
- `[ ]` **0.3** Đặt tên file chuẩn: `quyche_congtacsinhvien_2024.pdf`, `quydinh_renluyen_2024.pdf`, ...
- `[ ]` **0.4** Tạo file `data/raw/metadata.json` để lưu thông tin về mỗi tài liệu:
  ```json
  {
    "quyche_congtacsinhvien_2024.pdf": {
      "title": "Quy chế Công tác sinh viên",
      "source_url": "https://tdtu.edu.vn/...",
      "download_date": "2026-08-14",
      "num_pages": 45,
      "type": "text-based"
    }
  }
  ```
- `[ ]` **0.5** Đọc qua nội dung → hiểu cấu trúc Chương/Điều/Khoản để thiết kế strategy chunking

> [!TIP]
> **Mẹo:** Quy chế TDTU thường có cấu trúc rõ ràng theo **Chương → Điều → Khoản → Điểm**. Tận dụng cấu trúc này để tạo **semantic chunks** thay vì cắt cơ học theo số ký tự.

---

### PHASE 1: Data Pipeline & Common Utilities 🔧
**⏱️ Thời gian ước tính: 7–10 ngày**

#### 1.0 Implement Common Utilities (⭐ MỚI)

**Files:**
- `src/common/text_utils.py`
- `src/common/io_utils.py`

> [!NOTE]
> Các utility functions này được tái sử dụng xuyên suốt dự án (parser, embedder, evaluation). Implement trước để các module khác dùng được ngay.

##### Công việc cụ thể

- `[ ]` **1.0.1** Implement `text_utils.py`:
  ```python
  import unicodedata, re, hashlib

  def normalize_space(text: str) -> str:
      """Chuẩn hóa Unicode NFC + gộp khoảng trắng dư."""
      text = unicodedata.normalize("NFC", text)
      text = re.sub(r"[ \t]+", " ", text)
      text = re.sub(r"\n{3,}", "\n\n", text)
      return text.strip()

  def stable_text_hash(text: str) -> str:
      """Hash ổn định cho deduplication."""
      normalized = re.sub(r"\s+", " ", normalize_space(text).lower())
      return hashlib.sha1(normalized.encode("utf-8")).hexdigest()
  ```
- `[ ]` **1.0.2** Implement `io_utils.py`:
  ```python
  import json
  from pathlib import Path

  def read_jsonl(path: str) -> list[dict]:
      """Đọc file JSONL → list[dict]."""
      with open(path, 'r', encoding='utf-8') as f:
          return [json.loads(line) for line in f if line.strip()]

  def write_jsonl(path: str, rows: list[dict]):
      """Ghi list[dict] → file JSONL."""
      Path(path).parent.mkdir(parents=True, exist_ok=True)
      with open(path, 'w', encoding='utf-8') as f:
          for row in rows:
              f.write(json.dumps(row, ensure_ascii=False) + "\n")

  def load_chunks(path: str, deduplicate: bool = True, min_length: int = 80) -> list[dict]:
      """Load chunks với auto-dedup và filter ngắn."""
      chunks = json.loads(Path(path).read_text(encoding="utf-8"))
      if not deduplicate:
          return chunks
      seen, result = set(), []
      for c in chunks:
          text = normalize_space(str(c.get("text", "")))
          if len(text) < min_length:
              continue
          key = stable_text_hash(text)
          if key in seen:
              continue
          seen.add(key)
          result.append({**c, "text": text})
      return result
  ```

---

#### 1.1 Implement `parser.py` – Trích xuất & Chunking PDF

**File:** [`src/data_pipeline/parser.py`](file:///d:/source/HK7/DATN/repo/tdtu-student-assistant/src/data_pipeline/parser.py)

##### Chiến lược Chunking (quan trọng nhất)

```mermaid
graph LR
    A["PDF Raw Text"] --> B{"Phát hiện Điều/Khoản?"}
    B -->|Có| C["Semantic Chunking<br/>Cắt theo Điều/Khoản"]
    B -->|Không| D["Fixed-size Chunking<br/>512 tokens, overlap 50"]
    C --> E["Chunks + Metadata"]
    D --> E
    E --> F["normalize_space() + dedup"]
```

**Hai chiến lược cần implement:**

| Chiến lược | Khi nào dùng | Ưu điểm |
|---|---|---|
| **Semantic Chunking** | Văn bản có cấu trúc Điều/Khoản rõ ràng | Giữ nguyên ngữ nghĩa pháp lý, truy xuất chính xác |
| **Fixed-size Chunking** | Đoạn text dài không có cấu trúc rõ | Đơn giản, không bỏ sót thông tin |

##### Công việc cụ thể

- `[ ]` **1.1.1** Implement `parse_pdf()`:
  - Dùng `pypdf.PdfReader` đọc từng trang
  - Nối text các trang, gọi `normalize_space()` xử lý khoảng trắng, ký tự đặc biệt
  - Trả về `str` raw text đã clean
- `[ ]` **1.1.2** Implement `chunk_by_article()` (Semantic Chunking):
  - Dùng regex phát hiện pattern: `Điều \d+`, `Khoản \d+`, `Chương [IVX]+`
  - Mỗi chunk = 1 Điều (hoặc 1 Khoản nếu Điều quá dài)
  - Gắn metadata: `{"source_file": "...", "chapter": "...", "article": "Điều 5", "page": 12}`
- `[ ]` **1.1.3** Implement `chunk_by_size()` (Fixed-size Chunking):
  - Dùng `langchain.text_splitter.RecursiveCharacterTextSplitter`
  - `chunk_size=512`, `chunk_overlap=50` (lấy từ config.yaml)
- `[ ]` **1.1.4** Implement `smart_chunk()` – hybrid: ưu tiên semantic, fallback sang fixed-size
- `[ ]` **1.1.5** Export chunks ra JSON chuẩn: `data/processed/chunks.json`

##### Data Format: `chunks.json` (⭐ chuẩn hóa)

```json
[
  {
    "chunk_id": "quyche_ctsv_dieu5_khoan2",
    "text": "Khoản 2. Sinh viên có trách nhiệm...",
    "source": "quyche_congtacsinhvien_2024.pdf",
    "page": 8,
    "metadata": {
      "chapter": "Chương II",
      "article": "Điều 5",
      "clause": "Khoản 2"
    }
  }
]
```

> [!TIP]
> Sau khi export chunks, dùng `load_chunks(path, deduplicate=True)` từ `io_utils.py` để tự động loại bỏ duplicates và chunks quá ngắn.

##### Notebook thử nghiệm
- `[ ]` **1.1.6** Thử nghiệm trong `notebooks/01_test_pdf_chunking.ipynb`:
  - Load 1 file PDF mẫu
  - Chạy cả 2 strategy → so sánh kết quả
  - Đếm số chunks, avg length, kiểm tra chất lượng cắt

---

#### 1.2 Implement `embedder.py` – Tạo Vector Embeddings

**File:** [`src/data_pipeline/embedder.py`](file:///d:/source/HK7/DATN/repo/tdtu-student-assistant/src/data_pipeline/embedder.py)

##### Lựa chọn Embedding Model

| Model | Ngôn ngữ | Dim | Ghi chú |
|---|---|---|---|
| **`bkai-foundation-models/vietnamese-bi-encoder`** | 🇻🇳 Tiếng Việt | 768 | ✅ Đã chọn trong config – tối ưu cho tiếng Việt |
| `sentence-transformers/all-MiniLM-L6-v2` | 🌐 Đa ngôn ngữ | 384 | Backup nếu BKAI không hiệu quả |
| `intfloat/multilingual-e5-base` | 🌐 Đa ngôn ngữ | 768 | Alternative – tốt cho multilingual |

> [!NOTE]
> **Tại sao chọn `vietnamese-bi-encoder` thay vì `paraphrase-multilingual-MiniLM-L12-v2`?**
> Model của BKAI được train riêng trên dữ liệu tiếng Việt, cho kết quả retrieval tốt hơn multilingual model trên text pháp lý Việt Nam. Đây là một trong những điểm **khác biệt có lợi** so với reference architecture.

##### Công việc cụ thể

- `[ ]` **1.2.1** Implement `generate_embeddings()`:
  - Load model `vietnamese-bi-encoder` bằng `sentence_transformers.SentenceTransformer`
  - Encode batch chunks → numpy arrays
  - Xử lý memory: batch_size = 32 (điều chỉnh theo VRAM)
- `[ ]` **1.2.2** Implement `save_to_vector_store()`:
  - Khởi tạo ChromaDB client (persistent mode) tại `data/vector_store/`
  - Tạo collection `tdtu_regulations`
  - Lưu embeddings + metadata cho mỗi chunk
  - Đảm bảo **idempotent** (chạy lại không duplicate)
- `[ ]` **1.2.3** Implement `load_vector_store()` – hàm load lại store đã tạo
- `[ ]` **1.2.4** Tạo script `scripts/run_pipeline.py` để chạy toàn bộ pipeline:
  ```
  PDF files → parse_pdf() → smart_chunk() → normalize + dedup → generate_embeddings() → save_to_vector_store()
  ```

##### Notebook thử nghiệm
- `[ ]` **1.2.5** Thử nghiệm trong `notebooks/02_test_rag_pipeline.ipynb`:
  - Load vector store
  - Thử query: "Sinh viên nghỉ học bao nhiêu ngày thì bị buộc thôi học?"
  - Kiểm tra top-k kết quả trả về có đúng Điều/Khoản liên quan không

---

### PHASE 2: RAG Engine – Xây dựng Logic Hỏi Đáp Lõi 🧠
**⏱️ Thời gian ước tính: 10–14 ngày**

#### 2.0 Implement `prompts.py` – Prompt Templates (⭐ MỚI)

**File:** `src/backend/prompts.py`

> [!IMPORTANT]
> Tách prompt templates ra file riêng thay vì hardcode trong `rag_core.py`. Điều này giúp:
> - Dễ dàng thay đổi prompt khi chuyển domain
> - A/B test các prompt khác nhau
> - Version control prompt iterations

```python
# ===== CÓ RAG (cung cấp context) =====
RAG_SYSTEM_PROMPT = """Bạn là trợ lý thông minh chuyên giải đáp quy chế sinh viên
Trường Đại học Tôn Đức Thắng (TDTU).

QUY TẮC BẮT BUỘC:
1. CHỈ trả lời dựa trên ngữ cảnh được cung cấp bên dưới.
2. Nếu ngữ cảnh KHÔNG chứa thông tin liên quan → trả lời:
   "Xin lỗi, tôi không tìm thấy thông tin này trong quy chế."
3. Luôn trích dẫn nguồn: Điều, Khoản, tên văn bản quy chế.
4. Trả lời bằng tiếng Việt, rõ ràng, dễ hiểu.
5. KHÔNG bịa thông tin không có trong ngữ cảnh."""

RAG_USER_PROMPT = """NGỮ CẢNH:
{context}

CÂU HỎI: {question}

TRẢ LỜI:"""

# ===== KHÔNG RAG (hỏi trực tiếp model) =====
NO_RAG_SYSTEM_PROMPT = """Bạn là trợ lý thông minh chuyên giải đáp quy chế sinh viên
Trường Đại học Tôn Đức Thắng (TDTU).
Trả lời ngắn gọn, rõ ràng, không bịa đặt thông tin."""

NO_RAG_USER_PROMPT = """CÂU HỎI: {question}

TRẢ LỜI:"""

def build_rag_prompt(question: str, contexts: list[dict]) -> str:
    """Xây dựng prompt RAG với context từ retriever."""
    formatted = []
    for ctx in contexts:
        source = ctx.get("source", "N/A")
        article = ctx.get("metadata", {}).get("article", "")
        clause = ctx.get("metadata", {}).get("clause", "")
        chunk_id = ctx.get("chunk_id", "")
        formatted.append(
            f"[Nguồn: {source} | {article} {clause} | ID: {chunk_id}]\n{ctx.get('text', '')}"
        )
    return RAG_USER_PROMPT.format(
        context="\n\n".join(formatted),
        question=question
    )

def build_no_rag_prompt(question: str) -> str:
    """Xây dựng prompt không có context (hỏi trực tiếp model)."""
    return NO_RAG_USER_PROMPT.format(question=question)
```

##### Công việc cụ thể

- `[ ]` **2.0.1** Tạo file `src/backend/prompts.py` với 2 loại prompt: RAG và No-RAG
- `[ ]` **2.0.2** Implement `build_rag_prompt()` — format context kèm trích dẫn nguồn
- `[ ]` **2.0.3** Implement `build_no_rag_prompt()` — cho config A/C (không RAG)
- `[ ]` **2.0.4** Thêm system prompt cho fine-tuning data (dùng trong Phase 2.2)

---

#### 2.1 Implement RAG Pipeline (chưa Fine-tune)

**File:** [`src/backend/rag_core.py`](file:///d:/source/HK7/DATN/repo/tdtu-student-assistant/src/backend/rag_core.py)

##### Kiến trúc RAG Pipeline

```mermaid
sequenceDiagram
    participant User as 👤 Sinh viên
    participant API as 🖥️ FastAPI
    participant Embed as 🔤 Embedder
    participant VDB as 💾 ChromaDB
    participant Prompt as 📝 prompts.py
    participant LLM as 🧠 Qwen2.5-1.5B

    User->>API: "Điều kiện xét học bổng là gì?"
    API->>Embed: Encode query → vector
    Embed->>VDB: Similarity search (top-k=4)
    VDB-->>API: 4 chunks liên quan nhất
    API->>Prompt: build_rag_prompt(query, chunks)
    Prompt-->>API: Formatted prompt string
    API->>LLM: Generate answer
    LLM-->>API: Câu trả lời + trích dẫn
    API-->>User: Response JSON
```

##### Công việc cụ thể

- `[ ]` **2.1.1** Implement `retrieve_context()`:
  - Load ChromaDB collection
  - Encode query bằng `vietnamese-bi-encoder`
  - Thực hiện similarity search, trả về top-k chunks + scores
  - Filter: chỉ lấy chunks có score >= threshold (vd: 0.3)
- `[ ]` **2.1.2** Implement `generate_answer()` (bản base – chưa fine-tune):
  - Load `Qwen2.5-1.5B-Instruct` bằng `transformers.AutoModelForCausalLM`
  - Dùng `build_rag_prompt()` hoặc `build_no_rag_prompt()` từ `prompts.py`
  - Tokenize prompt → Generate → Decode
  - Xử lý generation params: `max_new_tokens=512`, `temperature=0.3`, `top_p=0.9`
- `[ ]` **2.1.3** Implement `rag_pipeline()` – hàm tổng hợp:
  ```python
  def rag_pipeline(question: str, use_rag: bool = True) -> dict:
      contexts = retrieve_context(question) if use_rag else []
      prompt = build_rag_prompt(question, contexts) if use_rag else build_no_rag_prompt(question)
      answer = generate_answer(prompt)
      return {"answer": answer, "contexts": contexts, "use_rag": use_rag}
  ```
- `[ ]` **2.1.4** Test cơ bản trên notebook → đánh giá chất lượng baseline

> [!TIP]
> **Trick tối ưu RAM (từ reference):** Cache retrieval results trước, rồi free embedding model khỏi GPU trước khi load LLM. Pattern này rất hữu ích trên Colab Free.

---

#### 2.2 Fine-tuning LLM với QLoRA (Unsloth)
**⏱️ Thời gian ước tính: 7–10 ngày (bao gồm tạo dataset)**

##### 2.2.1 Tạo Dataset Fine-tuning

> [!IMPORTANT]
> Đây là bước **tốn thời gian nhất** nhưng cũng **quyết định chất lượng** của hệ thống. Cần tạo **ít nhất 200–500 cặp Q&A** chất lượng cao.

##### Data Format Chuẩn (⭐ cập nhật)

**`train.jsonl` / `valid.jsonl`** — Format đơn giản cho QLoRA:
```jsonl
{"question": "Sinh viên bị buộc thôi học khi nào?", "answer": "Theo Điều 10 Quy chế CTSV TDTU, sinh viên bị buộc thôi học trong các trường hợp: ..."}
{"question": "Điều kiện xét học bổng là gì?", "answer": "Theo Điều 15, sinh viên được xét học bổng khi đạt: ..."}
```

**`test_manual.jsonl`** — Test set có gold answer + gold chunk ids (cho evaluation):
```jsonl
{"id": "q_001", "question": "Sinh viên bị buộc thôi học khi nào?", "gold_answer": "Theo Điều 10...", "gold_chunk_ids": ["quyche_ctsv_dieu10_khoan1"]}
{"id": "q_002", "question": "Điều kiện xét học bổng?", "gold_answer": "Theo Điều 15...", "gold_chunk_ids": ["quyche_ctsv_dieu15_khoan2"]}
```

> [!NOTE]
> `gold_chunk_ids` rất quan trọng cho việc tính **Recall@K** — đánh giá retriever có tìm đúng chunk hay không.

**Nguồn tạo Q&A:**

| Phương pháp | Số lượng | Mô tả |
|---|---|---|
| Thủ công – tự đọc quy chế và viết | ~100 | Chất lượng cao nhất, tốn thời gian |
| Bán tự động – dùng GPT-4/Claude sinh Q&A rồi review | ~200–300 | Nhanh, cần review kỹ |
| Augmentation – paraphrase câu hỏi | ~100–200 | Tăng đa dạng ngôn ngữ |

##### Công việc cụ thể

- `[ ]` **2.2.1** Tạo dữ liệu QA (≥200 cặp):
  - Lưu theo format JSONL: `data/processed/qa/train.jsonl`, `valid.jsonl`
  - Tạo `test_manual.jsonl` với gold_answer + gold_chunk_ids
  - Phân bổ đều theo chủ đề: học phí, rèn luyện, kỷ luật, KTX, học bổng...
  - Bao gồm cả câu hỏi **ngoài phạm vi** (để model học cách từ chối)
- `[ ]` **2.2.2** Chia dataset: train (80%) / validation (10%) / test (10%)
- `[ ]` **2.2.3** Implement script fine-tuning trong `notebooks/03_qlora_finetuning.ipynb`:
  ```python
  # Sử dụng Unsloth (nhanh hơn 2x so với peft+trl thủ công)
  from unsloth import FastLanguageModel

  model, tokenizer = FastLanguageModel.from_pretrained(
      model_name="Qwen/Qwen2.5-1.5B-Instruct",
      max_seq_length=2048,
      load_in_4bit=True,
  )

  model = FastLanguageModel.get_peft_model(
      model,
      r=16,            # LoRA rank
      lora_alpha=32,   # Scaling factor (thường = 2*r)
      target_modules=["q_proj", "k_proj", "v_proj", "o_proj",
                       "gate_proj", "up_proj", "down_proj"],
      lora_dropout=0.05,
  )
  ```

  **Build text function** (chuyển QA → format model hiểu):
  ```python
  def build_training_text(example):
      """Chuyển QA pair → chat format cho Qwen."""
      return {"text": tokenizer.apply_chat_template([
          {"role": "system", "content": RAG_SYSTEM_PROMPT},
          {"role": "user", "content": example["question"]},
          {"role": "assistant", "content": example["answer"]},
      ], tokenize=False)}
  ```

  > [!WARNING]
  > **Chat template format** khác nhau tùy model:
  > - **Qwen**: `<|im_start|>system\n...<|im_end|>`
  > - **Llama**: `[INST]...[/INST]`
  > - **Gemma**: `<start_of_turn>user\n...<end_of_turn>`
  >
  > Luôn dùng `tokenizer.apply_chat_template()` thay vì hardcode format.

- `[ ]` **2.2.4** Train trên Google Colab (Free T4 GPU) hoặc Kaggle
  - Hyperparams gợi ý:
    - `epochs`: 2–3
    - `learning_rate`: 2e-4
    - `batch_size`: 1, `gradient_accumulation_steps`: 8 (effective batch = 8)
    - `max_seq_length`: 512
    - `optim`: "adamw_torch"
  - Theo dõi loss curve → early stopping nếu val_loss tăng
- `[ ]` **2.2.5** Lưu adapter weights → `models/llm_finetuned/`
- `[ ]` **2.2.6** Test model fine-tuned vs. base model trên validation set

---

#### 2.3 Tích hợp Fine-tuned Model vào RAG

- `[ ]` **2.3.1** Cập nhật `generate_answer()` để tùy chọn load LoRA adapter:
  ```python
  from peft import PeftModel

  def load_model(use_finetuned: bool = True):
      base_model = AutoModelForCausalLM.from_pretrained("Qwen/Qwen2.5-1.5B-Instruct")
      if use_finetuned:
          model = PeftModel.from_pretrained(base_model, "models/llm_finetuned")
      else:
          model = base_model
      return model
  ```
- `[ ]` **2.3.2** Cập nhật `rag_pipeline()` để hỗ trợ 4 config A/B/C/D:
  ```python
  def rag_pipeline(question: str, use_rag: bool = True, use_finetuned: bool = True) -> dict:
      # Xác định config
      config = {
          (False, False): "A",  # Base, No RAG
          (True, False):  "B",  # Base, RAG
          (False, True):  "C",  # Fine-tuned, No RAG
          (True, True):   "D",  # Fine-tuned, RAG (Full system)
      }[(use_rag, use_finetuned)]
      # ... pipeline logic ...
  ```

---

### PHASE 3: Backend API – FastAPI Server 🖥️
**⏱️ Thời gian ước tính: 3–5 ngày**

**File:** [`src/backend/main.py`](file:///d:/source/HK7/DATN/repo/tdtu-student-assistant/src/backend/main.py)

#### Thiết kế API Endpoints

| Method | Endpoint | Mô tả | Request | Response |
|---|---|---|---|---|
| `POST` | `/api/ask` | Hỏi đáp chính | `{"question": "...", "use_rag": true, "use_finetuned": true}` | `{"answer": "...", "sources": [...], "config": "D"}` |
| `GET` | `/api/health` | Kiểm tra hệ thống | – | `{"status": "ok", "model_loaded": true}` |
| `GET` | `/api/documents` | Danh sách tài liệu | – | `[{"name": "...", "chunks": 45}]` |
| `POST` | `/api/feedback` | Ghi nhận feedback SV | `{"question_id": "...", "rating": 5}` | `{"status": "received"}` |

#### Cấu trúc Schemas mở rộng

```python
class QueryRequest(BaseModel):
    question: str
    use_rag: bool = True           # ⭐ Cho phép toggle RAG on/off
    use_finetuned: bool = True     # ⭐ Cho phép toggle fine-tuned model
    top_k: int = 4                 # Số chunks retrieval
    temperature: float = 0.3

class SourceInfo(BaseModel):
    document: str          # Tên văn bản quy chế
    article: str           # Điều
    clause: str = ""       # Khoản (nếu có)
    chunk_id: str          # ID chunk
    relevance_score: float

class QueryResponse(BaseModel):
    answer: str
    sources: list[SourceInfo]
    config: str                    # ⭐ "A" / "B" / "C" / "D"
    confidence: float              # Điểm tin cậy dựa trên similarity score
    processing_time_ms: int        # Thời gian xử lý (ms)
```

#### Công việc cụ thể

- `[ ]` **3.1** Implement `POST /api/ask`:
  - Validate input bằng Pydantic `QueryRequest`
  - Gọi `rag_pipeline(question, use_rag, use_finetuned)`
  - Trả về `QueryResponse` (answer + sources + config label)
  - Xử lý timeout, lỗi model
- `[ ]` **3.2** Implement `GET /api/health` – health check endpoint
- `[ ]` **3.3** Implement `GET /api/documents` – liệt kê tài liệu đã index
- `[ ]` **3.4** Implement `POST /api/feedback` – thu thập đánh giá từ SV
- `[ ]` **3.5** Thêm middleware: CORS, logging, error handling
- `[ ]` **3.6** Startup event: load model + vector store khi server khởi động
- `[ ]` **3.7** Viết unit tests cho API endpoints (dùng `pytest` + `httpx`)

---

### PHASE 4: Frontend – Giao diện Chat Streamlit 💬
**⏱️ Thời gian ước tính: 5–7 ngày**

**File:** [`src/frontend/app.py`](file:///d:/source/HK7/DATN/repo/tdtu-student-assistant/src/frontend/app.py)

#### Wireframe Giao diện

```
┌─────────────────────────────────────────────────────┐
│  🎓 TDTU Student Assistant                    [ℹ️]  │
│  Trợ lý giải đáp quy chế sinh viên                 │
├──────────┬──────────────────────────────────────────┤
│          │                                          │
│ SIDEBAR  │  🤖 Xin chào! Tôi là trợ lý TDTU.      │
│          │     Hãy hỏi tôi về quy chế sinh viên.   │
│ ⚙️ Cài   │                                          │
│ đặt:     │  👤 Điều kiện được xét học bổng là gì?   │
│          │                                          │
│ 📡 Config│  🤖 Theo Điều 15 Quy chế CTSV:          │
│ ○ A: Base│     1. Điểm trung bình học kỳ ≥ 8.0     │
│ ○ B: RAG │     2. Điểm rèn luyện ≥ 80 (Tốt)       │
│ ● D: Full│     3. Không bị kỷ luật trong học kỳ    │
│          │                                          │
│ 🔢 top_k │     📎 Nguồn: Điều 15, Khoản 2          │
│ [===4==] │     ⭐⭐⭐⭐⭐ Đánh giá câu trả lời    │
│          │                                          │
│ 📚 Tài   ├──────────────────────────────────────────┤
│ liệu:   │  📝 Nhập câu hỏi của bạn...    [Gửi ➤] │
│ • QC CTSV└──────────────────────────────────────────┘
│ • QĐ RL
│ • ...
│
│ ❓ Câu hỏi
│ mẫu:
│ • "Xét HB?"
│ • "Bảo lưu?"
└──────────┘
```

> [!NOTE]
> **Khác biệt so với reference (Gradio):** Streamlit tách biệt hoàn toàn với backend, gọi qua HTTP API. Sidebar chứa config switcher A/B/C/D giúp demo trực quan cho ĐATN.

#### Công việc cụ thể

- `[ ]` **4.1** Implement giao diện chat:
  - `st.chat_message()` cho tin nhắn user/bot
  - `st.chat_input()` cho input box
  - `st.session_state` để lưu lịch sử hội thoại
- `[ ]` **4.2** Kết nối với Backend API:
  - Dùng `requests` hoặc `httpx` gọi `POST /api/ask`
  - Truyền params: `use_rag`, `use_finetuned`, `top_k`, `temperature` từ sidebar
  - Hiển thị loading spinner khi chờ response
- `[ ]` **4.3** Sidebar config (⭐ MỚI):
  - Radio buttons cho 4 configs A/B/C/D
  - Sliders cho `top_k` và `temperature`
  - Hiển thị config label trong response
- `[ ]` **4.4** Hiển thị nguồn trích dẫn:
  - Expandable section hiển thị source documents
  - Highlight Điều/Khoản được trích dẫn
- `[ ]` **4.5** Sidebar thông tin:
  - Logo TDTU
  - Danh sách tài liệu có trong hệ thống
  - Câu hỏi mẫu (click để tự điền)
- `[ ]` **4.6** Hệ thống đánh giá (feedback):
  - Nút 👍👎 hoặc ⭐ rating cho mỗi câu trả lời
  - Gửi feedback về backend
- `[ ]` **4.7** Implement [`utils.py`](file:///d:/source/HK7/DATN/repo/tdtu-student-assistant/src/frontend/utils.py):
  - `format_message()`: format tin nhắn + markdown
  - `display_sources()`: hiển thị nguồn trích dẫn đẹp
  - `show_sample_questions()`: hiển thị câu hỏi gợi ý
- `[ ]` **4.8** CSS/Styling: Custom theme TDTU (màu xanh dương đặc trưng)

---

### PHASE 5: Đánh giá & Hệ thống Thí nghiệm A/B/C/D 📊
**⏱️ Thời gian ước tính: 7–10 ngày**

> [!IMPORTANT]
> Đây là phase **quan trọng nhất cho ĐATN** — chứng minh hiệu quả của hệ thống bằng con số. Hệ thống A/B/C/D giúp tách biệt được ảnh hưởng của RAG và Fine-tuning.

#### 5.1 Ma trận Thí nghiệm A/B/C/D (⭐ MỚI)

> **Design Pattern**: Ma trận 2×2 để so sánh hiệu quả RAG và Fine-tuning.

```
                    Không RAG        Có RAG
                 ┌──────────────┬──────────────┐
  Base LLM       │   Config A   │   Config B   │
                 ├──────────────┼──────────────┤
  Fine-tuned LLM │   Config C   │   Config D   │
                 └──────────────┴──────────────┘
```

| Config | Model | RAG | Ý nghĩa |
|--------|-------|-----|---------|
| **A** | Base Qwen2.5-1.5B | ❌ | Baseline — model "thuần" không biết gì về domain TDTU |
| **B** | Base Qwen2.5-1.5B | ✅ | Đo hiệu quả **RAG đơn thuần** |
| **C** | Fine-tuned | ❌ | Đo hiệu quả **fine-tuning đơn thuần** |
| **D** | Fine-tuned | ✅ | **Full system** — kỳ vọng score cao nhất |

**Kỳ vọng kết quả:** `D > B ≈ C > A`

#### 5.2 Tạo Bộ Test Benchmark

- `[ ]` **5.2.1** Tạo `data/processed/qa/test_manual.jsonl` (≥50 câu hỏi):
  - 30 câu trong phạm vi (có đáp án trong quy chế) + gold_chunk_ids
  - 10 câu ngoài phạm vi (kiểm tra khả năng từ chối)
  - 10 câu phức tạp (cần tổng hợp nhiều Điều/Khoản)

  ```jsonl
  {"id": "q_001", "question": "Sinh viên bị buộc thôi học khi nào?", "gold_answer": "Theo Điều 10...", "gold_chunk_ids": ["quyche_ctsv_dieu10_khoan1"]}
  ```

#### 5.3 Metrics Đánh giá

| Metric | Đo gì | Range | Công cụ |
|--------|-------|-------|---------|
| **BLEU** | N-gram overlap (chính xác từ ngữ) | 0–100 | `sacrebleu` |
| **ROUGE-L** | Longest common subsequence | 0–100 | `rouge-score` |
| **BERTScore-F1** | Semantic similarity (embedding-based) | 0–100 | `bert-score` |
| **Recall@K** | Retriever có tìm đúng chunk không | 0–100% | Custom script |
| **Faithfulness** | Câu trả lời có bịa không | 0–1.0 | RAGAS / Human eval |
| **Response Time** | Thời gian phản hồi | ms | Đo trực tiếp |
| **Human Evaluation** | Đánh giá chủ quan | 1–5 ⭐ | Survey 10–20 SV |

#### 5.4 Scripts Evaluation (⭐ MỚI)

##### `scripts/run_experiments.py` — Chạy 4 config A/B/C/D

```python
"""Chạy toàn bộ test set qua 4 configs, lưu kết quả."""

CONFIGS = {
    "A": {"use_rag": False, "use_finetuned": False},
    "B": {"use_rag": True,  "use_finetuned": False},
    "C": {"use_rag": False, "use_finetuned": True},
    "D": {"use_rag": True,  "use_finetuned": True},
}

for config_name, params in CONFIGS.items():
    results = []
    for item in test_data:
        output = rag_pipeline(item["question"], **params)
        results.append({
            "id": item["id"],
            "question": item["question"],
            "gold_answer": item["gold_answer"],
            "predicted_answer": output["answer"],
            "retrieved_chunk_ids": [c["chunk_id"] for c in output["contexts"]],
            "gold_chunk_ids": item.get("gold_chunk_ids", []),
        })
    # Lưu kết quả
    write_jsonl(f"outputs/experiments/config_{config_name}.jsonl", results)
```

##### `scripts/run_metrics.py` — Tính BLEU/ROUGE/BERTScore

```python
"""Tính metrics cho từng config, output bảng so sánh."""

def calculate_metrics(predictions: list[str], references: list[str]) -> dict:
    import evaluate
    bleu = evaluate.load("sacrebleu").compute(predictions=predictions, references=references)
    rouge = evaluate.load("rouge").compute(predictions=predictions, references=references)
    bert = evaluate.load("bertscore").compute(predictions=predictions, references=references, lang="vi")

    return {
        "bleu": round(bleu["score"], 2),
        "rouge_l": round(rouge["rougeL"] * 100, 2),
        "bertscore_f1": round(sum(bert["f1"]) / len(bert["f1"]) * 100, 2),
    }
```

##### `scripts/evaluate_retrieval.py` — Tính Recall@K

```python
"""Đánh giá retriever: Recall@K — chunk đúng có nằm trong top-K không?"""

def recall_at_k(retrieved_ids: list[str], gold_ids: list[str]) -> float:
    if not gold_ids:
        return 1.0  # Không có gold → mặc định pass
    return len(set(retrieved_ids) & set(gold_ids)) / len(gold_ids)
```

##### Công việc cụ thể

- `[ ]` **5.4.1** Implement `scripts/run_experiments.py` — chạy 4 configs
- `[ ]` **5.4.2** Implement `scripts/run_metrics.py` — tính BLEU/ROUGE-L/BERTScore
- `[ ]` **5.4.3** Implement `scripts/evaluate_retrieval.py` — tính Recall@K
- `[ ]` **5.4.4** Chạy experiments → lưu kết quả vào `outputs/experiments/`

#### 5.5 So sánh & Ablation Study

| Thí nghiệm | Mục đích | Script |
|---|---|---|
| Config A vs B vs C vs D | Tách biệt ảnh hưởng RAG vs Fine-tuning | `run_experiments.py` |
| Semantic vs. Fixed-size Chunking | Đánh giá chiến lược cắt tài liệu | Custom |
| top-k = 2 vs. 4 vs. 8 | Tìm k tối ưu | `run_experiments.py` (thay top_k) |
| `vietnamese-bi-encoder` vs. `multilingual-e5` | So sánh embedding model | Rebuild index + rerun |

##### Bảng kết quả mẫu (để trong báo cáo ĐATN)

| Config | BLEU ↑ | ROUGE-L ↑ | BERTScore ↑ | Recall@4 ↑ | Avg Time (s) ↓ |
|--------|--------|-----------|-------------|------------|-----------------|
| **A** (Base, No RAG) | ? | ? | ? | N/A | ? |
| **B** (Base, RAG) | ? | ? | ? | ? | ? |
| **C** (FT, No RAG) | ? | ? | ? | N/A | ? |
| **D** (FT, RAG) | ? | ? | ? | ? | ? |

##### Công việc cụ thể

- `[ ]` **5.5.1** Chạy từng thí nghiệm → ghi kết quả vào bảng
- `[ ]` **5.5.2** Vẽ biểu đồ so sánh (dùng `matplotlib` / `plotly`)
- `[ ]` **5.5.3** Phân tích lỗi (Error Analysis): liệt kê câu hỏi trả lời sai → phân loại lỗi
- `[ ]` **5.5.4** Tối ưu dựa trên kết quả:
  - Adjust `chunk_size`, `chunk_overlap`, `k_retrieval`
  - Cải thiện prompt template trong `prompts.py`
  - Thêm post-processing cho answer

---

### PHASE 6: Tối ưu & Hoàn thiện 🚀
**⏱️ Thời gian ước tính: 5–7 ngày**

#### Công việc cụ thể

- `[ ]` **6.1** Xử lý edge cases:
  - Câu hỏi quá ngắn / quá dài
  - Câu hỏi không liên quan đến TDTU
  - Câu hỏi chứa từ viết tắt (CTSV, KTX, ĐRL, ...)
  - Câu hỏi tiếng Anh (nếu hỗ trợ)
- `[ ]` **6.2** Thêm conversation history (multi-turn):
  - Cho phép câu hỏi follow-up: "Vậy còn trường hợp đặc biệt thì sao?"
  - Đưa lịch sử chat vào prompt
- `[ ]` **6.3** Caching:
  - Cache embedding queries thường gặp
  - Cache câu trả lời cho câu hỏi phổ biến (FAQ)
- `[ ]` **6.4** Logging & Monitoring:
  - Log mọi câu hỏi/trả lời vào file
  - Thống kê: số câu hỏi/ngày, chủ đề phổ biến, thời gian phản hồi
- `[ ]` **6.5** Cập nhật [`requirements.txt`](file:///d:/source/HK7/DATN/repo/tdtu-student-assistant/requirements.txt):
  ```
  # Core
  fastapi
  uvicorn
  streamlit
  pydantic
  pyyaml
  python-dotenv

  # ML & LLM
  torch>=2.2.0
  transformers>=4.41.0
  accelerate>=0.30.0
  peft>=0.11.0
  unsloth

  # RAG & Embedding
  chromadb
  langchain
  langchain-community
  sentence-transformers

  # Data Processing
  pypdf
  numpy>=1.26.0
  tqdm>=4.66.0

  # Evaluation (⭐ MỚI)
  evaluate>=0.4.0
  sacrebleu>=2.4.0
  rouge-score>=0.1.2
  bert-score>=0.3.13

  # HTTP Client
  httpx
  ```

---

### PHASE 7: Viết Báo cáo Đồ án & Chuẩn bị Bảo vệ 📝
**⏱️ Thời gian ước tính: 14–21 ngày**

#### Cấu trúc Báo cáo Đồ án (Gợi ý)

```
Chương 1: TỔNG QUAN
├── 1.1 Đặt vấn đề
├── 1.2 Mục tiêu đề tài
├── 1.3 Phạm vi nghiên cứu
├── 1.4 Phương pháp nghiên cứu
└── 1.5 Bố cục báo cáo

Chương 2: CƠ SỞ LÝ THUYẾT
├── 2.1 Xử lý Ngôn ngữ Tự nhiên (NLP)
├── 2.2 Mô hình Ngôn ngữ Lớn (LLM)
│   ├── 2.2.1 Kiến trúc Transformer
│   ├── 2.2.2 Qwen2.5 – Kiến trúc & Đặc điểm
│   └── 2.2.3 Fine-tuning: QLoRA & Unsloth
├── 2.3 Retrieval-Augmented Generation (RAG)
│   ├── 2.3.1 Kiến trúc RAG Pipeline
│   ├── 2.3.2 Vector Embedding & Similarity Search
│   └── 2.3.3 ChromaDB – Vector Database
├── 2.4 Các công nghệ sử dụng
│   ├── 2.4.1 LangChain Framework
│   ├── 2.4.2 FastAPI & Streamlit
│   └── 2.4.3 Sentence-Transformers (vietnamese-bi-encoder)
└── 2.5 Các nghiên cứu liên quan

Chương 3: PHÂN TÍCH & THIẾT KẾ HỆ THỐNG
├── 3.1 Yêu cầu hệ thống
│   ├── 3.1.1 Yêu cầu chức năng
│   └── 3.1.2 Yêu cầu phi chức năng
├── 3.2 Kiến trúc hệ thống (Client-Server)
├── 3.3 Thiết kế Data Pipeline
├── 3.4 Thiết kế RAG Engine
├── 3.5 Thiết kế Prompt Templates
├── 3.6 Thiết kế API
├── 3.7 Thiết kế giao diện người dùng
└── 3.8 Thiết kế Hệ thống Đánh giá A/B/C/D (⭐ MỚI)

Chương 4: TRIỂN KHAI HỆ THỐNG
├── 4.1 Cài đặt môi trường
├── 4.2 Xử lý dữ liệu & Chunking
├── 4.3 Xây dựng Vector Store
├── 4.4 Fine-tuning LLM (QLoRA + Unsloth)
├── 4.5 Triển khai RAG Pipeline
├── 4.6 Xây dựng Backend API
└── 4.7 Xây dựng Frontend

Chương 5: THỬ NGHIỆM & ĐÁNH GIÁ
├── 5.1 Môi trường thử nghiệm
├── 5.2 Kết quả Fine-tuning
├── 5.3 Đánh giá Retrieval (Recall@K)
├── 5.4 Thí nghiệm A/B/C/D (⭐ MỚI)
│   ├── 5.4.1 Config A: Base Model, No RAG (Baseline)
│   ├── 5.4.2 Config B: Base Model, RAG
│   ├── 5.4.3 Config C: Fine-tuned, No RAG
│   └── 5.4.4 Config D: Fine-tuned, RAG (Full System)
├── 5.5 So sánh BLEU / ROUGE-L / BERTScore
├── 5.6 Ablation Study (⭐ MỚI)
├── 5.7 Đánh giá người dùng
└── 5.8 Phân tích lỗi & Hạn chế

Chương 6: KẾT LUẬN & HƯỚNG PHÁT TRIỂN
├── 6.1 Kết luận
├── 6.2 Đóng góp của đề tài
└── 6.3 Hướng phát triển tương lai
```

#### Công việc cụ thể

- `[ ]` **7.1** Viết Chương 1–2 (Tổng quan + Lý thuyết): 5–7 ngày
- `[ ]` **7.2** Viết Chương 3 (Phân tích & Thiết kế): 3–4 ngày
- `[ ]` **7.3** Viết Chương 4 (Triển khai): 3–4 ngày
- `[ ]` **7.4** Viết Chương 5 (Thử nghiệm & Đánh giá — bao gồm A/B/C/D): 3–4 ngày
- `[ ]` **7.5** Viết Chương 6 (Kết luận): 1–2 ngày
- `[ ]` **7.6** Chuẩn bị slide bảo vệ (15–20 slides)
- `[ ]` **7.7** Demo hệ thống: quay video hoặc chạy trực tiếp

---

## 📆 Timeline Tổng thể (Gantt Chart)

```mermaid
gantt
    title 📅 TDTU Student Assistant – Project Timeline
    dateFormat  YYYY-MM-DD
    axisFormat  %d/%m

    section Phase 0 - Dữ liệu
    Thu thập PDF quy chế          :p0a, 2026-08-15, 4d
    Kiểm tra & chuẩn hóa          :p0b, after p0a, 3d

    section Phase 1 - Data Pipeline
    Common Utilities (text/io)     :p1x, after p0b, 2d
    Implement parser.py            :p1a, after p1x, 5d
    Implement embedder.py         :p1b, after p1a, 3d
    Tạo Vector Store               :p1c, after p1b, 2d

    section Phase 2 - RAG Engine
    Implement prompts.py           :p2x, after p1c, 1d
    RAG Pipeline (base model)      :p2a, after p2x, 5d
    Tạo Q&A Dataset                :p2b, after p1c, 7d
    Fine-tuning QLoRA              :p2c, after p2b, 5d
    Tích hợp fine-tuned + A/B/C/D  :p2d, after p2c, 2d

    section Phase 3 - Backend API
    Implement FastAPI endpoints    :p3a, after p2a, 5d

    section Phase 4 - Frontend
    Streamlit Chat UI + Config     :p4a, after p3a, 5d
    Styling & UX                   :p4b, after p4a, 2d

    section Phase 5 - Đánh giá
    Tạo test benchmark             :p5a, after p2d, 3d
    Chạy thí nghiệm A/B/C/D       :p5b, after p5a, 4d
    Tính metrics & Ablation        :p5c, after p5b, 3d

    section Phase 6 - Tối ưu
    Edge cases & caching           :p6a, after p5c, 3d
    Logging & hoàn thiện           :p6b, after p6a, 2d

    section Phase 7 - Báo cáo
    Viết báo cáo đồ án             :p7a, after p6b, 14d
    Slide bảo vệ & Demo           :p7b, after p7a, 5d
```

> [!NOTE]
> **Tổng thời gian ước tính: ~12–14 tuần** (bao gồm viết báo cáo). Các phase có thể chạy song song ở một số bước (vd: tạo Q&A dataset song song với implement RAG pipeline).

---

## ⚠️ Rủi ro & Kế hoạch Ứng phó

| # | Rủi ro | Mức độ | Kế hoạch ứng phó |
|---|---|---|---|
| 1 | PDF quy chế dạng scan, không trích xuất được text | 🔴 Cao | Dùng `PaddleOCR` hoặc nhờ SV gõ lại thủ công |
| 2 | Qwen2.5-1.5B quá nhỏ, chất lượng trả lời thấp | 🟡 TB | Thử `Qwen2.5-3B` hoặc dùng API model lớn hơn (backup) |
| 3 | Fine-tuning không cải thiện nhiều | 🟡 TB | Focus vào prompt engineering + RAG quality. **Dùng kết quả A/B/C/D để chứng minh** — ngay cả khi C ≈ A thì B > A vẫn chứng minh giá trị RAG |
| 4 | Không đủ VRAM để chạy model local | 🟡 TB | Dùng `llama.cpp` (GGUF quantization) hoặc cloud GPU |
| 5 | Thời gian response quá lâu (>30s) | 🟢 Thấp | Quantize model (4-bit), cache queries, optimize retrieval |
| 6 | ChromaDB không scale được | 🟢 Thấp | Đối với ĐATN, dữ liệu nhỏ (<1000 chunks) → ChromaDB đủ |
| 7 | Chat template format không tương thích khi đổi model | 🟡 TB | Luôn dùng `tokenizer.apply_chat_template()`, kiểm tra `target_modules` LoRA |

> [!CAUTION]
> **Những thứ cần chú ý khi đổi LLM:**
> - Chat template format khác nhau (ChatML, Llama, Gemma...)
> - `target_modules` trong LoRA config phải match kiến trúc model
> - `bitsandbytes` chỉ hỗ trợ Linux/WSL. Trên Windows pure cần skip 4-bit quantization hoặc dùng Unsloth.

---

## 🛠️ Yêu cầu Phần cứng & Môi trường

| Thành phần | Yêu cầu tối thiểu | Khuyến nghị |
|---|---|---|
| **RAM** | 16 GB | 32 GB |
| **GPU (inference)** | GTX 1660 (6GB VRAM) | RTX 3060+ (12GB VRAM) |
| **GPU (fine-tuning)** | Google Colab T4 (miễn phí) | Kaggle P100 / Colab A100 |
| **Disk** | 20 GB trống | 50 GB+ |
| **Python** | 3.10+ | 3.11 |
| **OS** | Windows 10/11 | Ubuntu 22.04 (production) |

---

## 📎 Tài nguyên Tham khảo

| Tài nguyên | Link |
|---|---|
| Qwen2.5 Model Card | https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct |
| Vietnamese Bi-Encoder | https://huggingface.co/bkai-foundation-models/vietnamese-bi-encoder |
| Unsloth (Fine-tuning) | https://github.com/unslothai/unsloth |
| LangChain RAG Tutorial | https://python.langchain.com/docs/tutorials/rag/ |
| ChromaDB Docs | https://docs.trychroma.com/ |
| RAGAS Evaluation | https://docs.ragas.io/ |
| FastAPI Docs | https://fastapi.tiangolo.com/ |
| Streamlit Docs | https://docs.streamlit.io/ |

---

## 🔄 Changelog

| Ngày | Thay đổi |
|---|---|
| 14/08/2026 | Tạo plan v1 – scaffolding cơ bản |
| 21/08/2026 | **Cập nhật v1.1** — Tích hợp patterns từ reference architecture: Thêm `prompts.py`, `common/` utilities, hệ thống evaluation A/B/C/D, data format chuẩn (JSONL), scripts evaluation, cập nhật cấu trúc thư mục, cải thiện Phase 5 |
