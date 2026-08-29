# Báo Cáo Tuần — Tuần 4 (30/08/2026)

**Đề tài:** Xây dựng Trợ lý Sinh viên TDTU bằng mô hình RAG  
**Nhóm:** Kẹo Con  

---

## 1. Công việc đã thực hiện

### Xây dựng module Truy xuất – Sinh câu trả lời (RAG Core)

Trên nền tảng Data Pipeline đã hoàn thành ở tuần trước (34 file PDF quy chế → 621 chunks → ChromaDB vector store), tuần này nhóm tiến hành xây dựng **module RAG Core** — thành phần trung tâm kết nối giữa kho tri thức (vector database) và mô hình ngôn ngữ.

**Tổng quan luồng xử lý RAG Core:**

```mermaid
flowchart LR
    A["👤 Câu hỏi\nngười dùng"] --> B["🔤 Mã hóa\nvietnamese-bi-encoder"]
    B --> C["🔍 Tìm kiếm ngữ nghĩa\nChromaDB (cosine)"]
    C --> D{"Điểm similarity\n≥ ngưỡng?"}
    D -- Có --> E["📄 Top-k chunks\nđạt ngưỡng"]
    D -- Không --> F["⚠️ Fallback\ntext-query / string match"]
    F --> E
    E --> G["📝 Ghép Prompt\n(vai trò + ngữ cảnh + câu hỏi)"]
    G --> H["🤖 Sinh câu trả lời\n(extractive stub)"]
    H --> I["✅ Trả lời + Nguồn\ntham chiếu"]
```

#### a) Cơ chế truy xuất ngữ cảnh (Context Retrieval)

Khi người dùng đặt câu hỏi, hệ thống thực hiện:

1. **Mã hóa câu hỏi** thành vector embedding bằng mô hình `vietnamese-bi-encoder` (BKAI).
2. **Tìm kiếm ngữ nghĩa** trong ChromaDB, trả về top-k đoạn văn bản quy chế có độ tương đồng cosine cao nhất.
3. **Lọc theo ngưỡng** — chỉ giữ lại các đoạn có điểm similarity vượt ngưỡng tối thiểu để đảm bảo chất lượng ngữ cảnh đưa vào prompt.

**Cơ chế fallback 3 lớp:**

```mermaid
flowchart TD
    Q["Câu hỏi đầu vào"] --> L1["Lớp 1: Embedding Search\nvietnamese-bi-encoder + ChromaDB"]
    L1 -- "Model khả dụng" --> R1["✅ Kết quả ngữ nghĩa"]
    L1 -- "Model lỗi" --> L2["Lớp 2: Text Query\nChromaDB built-in search"]
    L2 -- "Có kết quả" --> R2["✅ Kết quả text-query"]
    L2 -- "Không kết quả" --> L3["Lớp 3: String Similarity\nSo khớp chuỗi ký tự"]
    L3 --> R3["✅ Kết quả string match"]
```

#### b) Xây dựng Prompt và sinh câu trả lời

Các đoạn ngữ cảnh truy xuất được ghép thành prompt có cấu trúc, bao gồm:
- Vai trò của trợ lý (trả lời dựa trên tài liệu, dẫn nguồn khi cần).
- Danh sách các đoạn trích kèm thông tin nguồn (tên văn bản, Điều/Khoản).
- Câu hỏi của người dùng.

Hiện tại, phần sinh câu trả lời đang sử dụng **bộ trích xuất tạm** (extractive stub) — lấy câu đầu tiên từ các đoạn ngữ cảnh liên quan nhất. Thiết kế này cho phép nhóm kiểm thử toàn bộ luồng hoạt động trước khi tích hợp mô hình ngôn ngữ lớn (LLM) ở bước tiếp theo.

#### c) API Server

Nhóm triển khai server API (FastAPI) cung cấp endpoint `/query` để nhận câu hỏi và trả về câu trả lời kèm danh sách nguồn tham chiếu. Đây là giao diện để frontend (Streamlit) hoặc các ứng dụng khác kết nối vào hệ thống RAG.

#### d) Kiểm thử

- Viết notebook kiểm thử end-to-end: đặt câu hỏi → truy xuất ngữ cảnh → sinh câu trả lời → kiểm tra kết quả.
- Viết script kiểm thử nhanh để xác nhận hệ thống hoạt động đúng trên các câu hỏi mẫu thực tế (ví dụ: "Sinh viên bị buộc thôi học trong những trường hợp nào?").

**Kết quả kiểm thử RAG trên terminal:**

<!-- TODO: Dán ảnh chụp terminal kết quả chạy test_rag_call.py vào đây -->
<!-- ![Kết quả test RAG](./images/test_rag_output.png) -->

---

## 2. Kết quả đạt được

- Hoàn thành luồng RAG end-to-end: **Câu hỏi → Truy xuất → Prompt → Câu trả lời + Nguồn**.
- Hệ thống truy xuất chính xác các điều khoản liên quan từ kho 621 chunks.
- API server hoạt động, sẵn sàng kết nối với frontend và LLM.

**Minh họa API server đang hoạt động:**

<!-- TODO: Dán ảnh chụp terminal FastAPI/uvicorn đang chạy vào đây -->
<!-- ![API Server running](./images/api_server_running.png) -->

---

## 3. Kế hoạch tuần tới

- Tích hợp mô hình ngôn ngữ (Qwen2.5-1.5B-Instruct) để sinh câu trả lời tự nhiên thay vì trích xuất.
- Thiết kế prompt templates chuyên biệt cho miền quy chế đào tạo.
- Bắt đầu xây dựng giao diện người dùng (Streamlit).
- Đánh giá chất lượng truy xuất và câu trả lời trên bộ test mở rộng.
