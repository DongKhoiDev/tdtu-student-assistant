# BÁO CÁO TIẾN ĐỘ ĐỒ ÁN TỐT NGHIỆP — TUẦN 5
*(Giai đoạn từ 06/09/2026 đến 12/09/2026)*

**Trường Đại học Tôn Đức Thắng — Khoa Công nghệ Thông tin**  
**Đề tài:** HỆ THỐNG HỎI ĐÁP TỰ ĐỘNG VỀ QUY ĐỊNH HỌC VỤ VÀ QUY CHẾ CÔNG TÁC SINH VIÊN TRƯỜNG ĐẠI HỌC TÔN ĐỨC THẮNG DỰA TRÊN MÔ HÌNH NGÔN NGỮ LỚN VÀ KỸ THUẬT RAG  
**Nhóm thực hiện:** Kẹo Con  
**Ngày báo cáo:** 14/09/2026 *(Cập nhật nghiệm thu thực nghiệm)*  

---

## 1. Công việc đã thực hiện trong tuần

Bám sát kế hoạch đã đề ra ở Tuần 4, trong Tuần 5 nhóm đã tập trung hoàn thành các trọng tâm kỹ thuật cốt lõi: thực hiện huấn luyện thích nghi miền (Domain Adaptation Fine-tuning) bằng kỹ thuật QLoRA, lượng tử hóa mô hình sang định dạng GGUF chạy cục bộ qua Ollama, nâng cấp kiến trúc xử lý RAG Core kết hợp bộ định tuyến ý định hội thoại (Conversational Intent Router), và hoàn thiện giao diện Web Demo Streamlit phục vụ kiểm thử end-to-end.

### 1.1 Huấn luyện thích nghi miền cho mô hình ngôn ngữ lớn (QLoRA Fine-tuning)
- **Thiết lập môi trường huấn luyện:** Nhóm triển khai quá trình fine-tune trên hạ tầng GPU Tesla T4 (16GB VRAM) của Google Colab, ứng dụng framework **Unsloth** để tăng tốc độ huấn luyện gấp 2 lần và giảm thiểu tiêu hao bộ nhớ đồ họa.
- **Tập dữ liệu huấn luyện:** Sử dụng tập dữ liệu đã chuẩn hóa từ Tuần 4 bao gồm **1.050 mẫu Train** (`data/processed/qa/train.jsonl`) và **225 mẫu Validation** (`data/processed/qa/valid.jsonl`).
- **Cấu hình siêu tham số (Hyperparameters):**
  - Mô hình nền: `unsloth/Qwen2.5-7B-Instruct-bnb-4bit`.
  - Tham số LoRA: $r = 16$, $\alpha = 16$, Dropout = 0 (tối ưu hóa cho Unsloth), target modules áp dụng cho toàn bộ các ma trận trọng số Attention và MLP (`q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`, `up_proj`, `down_proj`).
  - Batch size: 2 mẫu/device, Gradient Accumulation = 4 (tổng effective batch size = 8).
  - Tối ưu hóa: AdamW 8-bit, Learning rate $2 \times 10^{-4}$ với Cosine Decay, Warmup steps = 10, Số epoch = 3 (tổng cộng 396 steps cập nhật).
- **Kết quả hội tụ (Loss & Perplexity):** Quá trình huấn luyện diễn ra liên tục trong **57 phút 49 giây**. Mô hình hội tụ rất mượt mà và không hề xảy ra hiện tượng quá khớp (overfitting).

#### Bảng 1: Tiến trình hội tụ hàm mất mát qua 3 epoch huấn luyện
| Epoch | Bước (Step) | Training Loss | Validation Loss | Perplexity (PPL) | Đánh giá hội tụ |
| :---: | :---: | :---: | :---: | :---: | :--- |
| **Epoch 1** | 132 | 0,0450 | 0,0450 | 1,0460 | Mô hình bắt đầu làm quen với văn phong quy chế TDTU |
| **Epoch 2** | 264 | 0,0311 | 0,0314 | 1,0319 | Nắm bắt cấu trúc trích dẫn Điều/Khoản chặt chẽ |
| **Epoch 3** | 396 | **0,0271** | **0,0296** | **1,0300** | **Hội tụ tối ưu, khoảng cách Train/Val cực nhỏ (0,0025)** |

### 1.2 Đóng gói, Lượng tử hóa 4-bit (GGUF) và Tích hợp Ollama cục bộ
- **Xuất bản trọng số:** Nhóm đã trích xuất LoRA adapter lưu tại `models/llm_finetuned` và sao lưu an toàn trên Google Drive nhóm (`DATN_TDTU_NhomKeoCon`).
- **Chuyển đổi và lượng tử hóa GGUF:** Hợp nhất (Merge) trọng số LoRA với mô hình nền 16-bit và tiến hành lượng tử hóa sang chuẩn 4-bit **`Q4_K_M`** (`Qwen2.5-7B-Instruct.Q4_K_M.gguf`, kích thước tệp **4,68 GB**).
- **Tích hợp vào Ollama:** Nhóm khởi tạo mô hình cục bộ với Modelfile riêng biệt:
  ```dockerfile
  FROM ./Qwen2.5-7B-Instruct.Q4_K_M.gguf
  PARAMETER temperature 0.3
  PARAMETER top_p 0.9
  PARAMETER stop "<|im_end|>"
  ```
  Mô hình được đăng ký thành công trên Ollama với định danh **`qwen2.5-tdtu`**, cho phép chạy ổn định trên máy tính cá nhân (phân bổ 55% CPU / 45% GPU GTX 1650), tốc độ suy luận đạt 15–22 tokens/giây mà không tốn chi phí thuê API đám mây.

### 1.3 Nâng cấp kiến trúc RAG Core và Bộ định tuyến Ý định (Intent Routing)
Để phục vụ việc kiểm thử so sánh thực nghiệm và tăng tính thân thiện khi sinh viên sử dụng thực tế, nhóm đã nâng cấp mô-đun `src/backend/rag_core.py`:
- **Định tuyến động ma trận 4 cấu hình:**
  - Cấu hình A (Base, No RAG) & B (Base, RAG): Tự động gọi mô hình nền `qwen2.5:7b`.
  - Cấu hình C (Fine-tuned, No RAG) & D (Fine-tuned, RAG): Tự động gọi mô hình đã tinh chỉnh `qwen2.5-tdtu`.
- **Bộ định tuyến ý định hội thoại (Conversational Intent Router):**
  - Trong thực tế kiểm thử, khi người dùng gõ các câu chào hỏi xã giao ngắn (`hi`, `hello`, `xin chào`, `cảm ơn`, `bạn là ai`), bộ truy xuất vector (Retriever) thường quét 621 chunks và không tìm thấy tài liệu phù hợp, dẫn đến câu trả lời từ chối máy móc.
  - Nhóm đã bổ sung cơ chế nhận diện ý định mở đầu: Phản hồi ngay tức thì (**0 ms**), chào hỏi lịch sự, giới thiệu vai trò của Trợ lý học vụ TDTU và định hướng sinh viên đặt câu hỏi vào đúng các chuyên đề quy chế (học bổng, cảnh báo học vụ, hoãn thi, rèn luyện). Kỹ thuật này giúp loại bỏ 100% việc truy xuất ngữ cảnh rác, tiết kiệm năng lực tính toán của hệ thống.

### 1.4 Hoàn thiện Giao diện người dùng Web Demo (Streamlit)
Nhóm hoàn thiện ứng dụng web tương tác trực quan (`src/frontend/app.py` chạy tại `http://localhost:8501`), kết nối đồng bộ với máy chủ FastAPI (`http://127.0.0.1:8000`):
- **Khung Chat đa lượt:** Giao diện hội thoại hiện đại, hỗ trợ lưu lịch sử phiên làm việc và hiển thị trạng thái phản hồi.
- **Thanh điều khiển tham số (Sidebar):**
  - Cho phép người dùng chuyển đổi linh hoạt giữa 4 cấu hình thử nghiệm (**A / B / C / D**).
  - Tùy chỉnh tham số truy xuất động: Số lượng đoạn trích (`Top-K`: 1–10) và Nhiệt độ sinh văn bản (`Temperature`: 0.0–1.5).
  - Hiển thị bảng theo dõi sức khỏe hệ thống: Số chunks đã nạp (621 chunks) và trạng thái sẵn sàng của LLM.
- **Minh bạch nguồn trích dẫn:** Mỗi câu trả lời ở cấu hình B và D đều có danh mục nguồn trích dẫn dạng hộp đóng/mở (Collapsible Expander), thể hiện rõ tên tài liệu PDF, số hiệu Điều/Khoản và tỷ lệ điểm tương đồng (% Relevance Score).

### 1.5 Phân tích các Case Study thực nghiệm tiêu biểu
Nhóm đã tiến hành kiểm thử thực tế nhiều kịch bản phức tạp trên giao diện Web Demo:
- **Ca 1 — So sánh Cấu hình C (Fine-tune, No RAG) và Cấu hình D (Fine-tune + RAG) trên câu hỏi nhiều điều kiện:**
  - *Câu hỏi:* "Sinh viên năm 3, ĐTB 8.35 (Giỏi), ĐRL 87 (Tốt), đăng ký 15 tín chỉ, có 1 môn thi lại lần 2 (đã đạt C). Có đủ điều kiện xét học bổng khuyến khích không?"
  - *Kết quả Cấu hình C:* Nắm rất tốt văn phong và tiêu chí phân loại mức học bổng (Xuất sắc/Giỏi/Khá), nhưng do không có ngữ cảnh tra cứu cụ thể, mô hình bỏ sót ngoại lệ "không có môn thi lại lần 2".
  - *Kết quả Cấu hình D:* Hệ thống truy xuất chính xác văn bản *Hướng dẫn học bổng, khen thưởng...* và kết luận đúng quy định: **Sinh viên KHÔNG đủ điều kiện xét học bổng** do vướng điều kiện thi lại lần 2. Đây là minh chứng rõ rệt cho thấy RAG là điều kiện tiên quyết để đảm bảo tính pháp lý chính xác của câu trả lời.
- **Ca 2 — Kiểm thử tính cập nhật thời gian và chống ảo giác (Anti-Hallucination):**
  - *Câu hỏi:* "Khi nào có kết quả học bổng HK2 năm 2025-2026 ạ?"
  - *Kết quả:* Cấu hình D truy xuất chính xác văn bản mới nhất của năm học 2025-2026 (Độ phù hợp 52,2%). Thay vì tự bịa đặt ra một ngày tháng ngẫu nhiên (hiện tượng thường thấy ở ChatGPT/Base model), mô hình giải thích quy trình xét duyệt dựa trên kết quả HK2 và chỉ dẫn chính xác sinh viên liên hệ Phòng Công tác sinh viên (Phòng A0003) để theo dõi thông báo chính thức.

---

## 2. Kết quả đạt được trong Tuần 5

Đối chiếu với các mục tiêu đã đăng ký trong Báo cáo Tuần 4, nhóm đã hoàn thành toàn bộ khối lượng công việc:

1. **Fine-tuning thành công mô hình 7B:** Huấn luyện thành công `Qwen2.5-7B-Instruct` qua QLoRA trên tập 1.050 mẫu TDTU-QA, đạt hàm mất mát cực thấp (Train Loss 0,0271 / Val Loss 0,0296, PPL = 1,03).
2. **Triển khai cục bộ hoàn chỉnh:** Xuất bản và lượng tử hóa thành công mô hình GGUF `qwen2.5-tdtu` (4,68 GB), vận hành mượt mà trên phần cứng cá nhân thông qua Ollama.
3. **Hoàn thiện Web Demo tương tác:** Phát triển giao diện Streamlit kết nối FastAPI backend, hỗ trợ demo trực tiếp 4 cấu hình A/B/C/D với thanh công cụ điều chỉnh tham số linh hoạt.
4. **Cải tiến kiến trúc RAG:** Tích hợp bộ định tuyến ý định hội thoại (Conversational Intent Router) giúp loại bỏ câu trả lời máy móc khi sinh viên chào hỏi và tối ưu hóa tài nguyên tính toán.
5. **Ghi nhận số liệu thực nghiệm:** Thu thập đầy đủ dữ liệu so sánh định tính và case studies phục vụ trực tiếp cho việc viết Chương 4 của luận văn tốt nghiệp.

---

## 3. Kế hoạch thực hiện Tuần 6

1. **Chạy đánh giá định lượng trên toàn bộ tập Test (225 mẫu):**
   - Chạy script đo lường tự động trên 4 cấu hình A/B/C/D với tập `test_manual.jsonl`.
   - Tính toán và lập bảng so sánh các chỉ số học thuật tiêu chuẩn: **BLEU-4**, **ROUGE-1/2/L**, **BERTScore** và **Độ chính xác thông tin (Factuality Accuracy)**.
2. **Hoàn thiện văn bản Báo cáo Đồ án tốt nghiệp (`baocao.md`):**
   - Viết hoàn chỉnh **Chương 3 (Phương pháp đề xuất):** Mô tả chi tiết kiến trúc RAG Core, quy trình QLoRA Fine-tuning, và cơ chế Intent Routing.
   - Viết hoàn chỉnh **Chương 4 (Thực nghiệm và Kết quả):** Đưa toàn bộ bảng biểu suy giảm Loss, bảng chỉ số so sánh định lượng 4 cấu hình và các case study thực tế vào báo cáo.
3. **Tối ưu hóa bộ tiền xử lý câu hỏi (Query Normalization):**
   - Bổ sung bảng từ điển chuẩn hóa các từ viết tắt phổ biến của sinh viên TDTU (ví dụ: `E001` $\rightarrow$ `Phòng E0001 - Văn phòng Tư vấn và Hỗ trợ sinh viên`, `T7` $\rightarrow$ `Thứ bảy`, `ĐRL` $\rightarrow$ `Điểm rèn luyện`) trước khi đưa vào bộ truy xuất vector.

---

<br>

<div align="right">
<em>TP. Hồ Chí Minh, ngày 14 tháng 09 năm 2026</em><br>
<strong>Đại diện nhóm sinh viên thực hiện</strong><br><br><br>
<strong>Nhóm Kẹo Con</strong>
</div>
