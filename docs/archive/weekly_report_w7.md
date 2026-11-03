# BÁO CÁO TIẾN ĐỘ ĐỒ ÁN TỐT NGHIỆP — TUẦN 7
*(Giai đoạn từ 21/09/2026 đến 28/09/2026)*

**Trường Đại học Tôn Đức Thắng — Khoa Công nghệ Thông tin**  
**Đề tài:** HỆ THỐNG HỎI ĐÁP TỰ ĐỘNG VỀ QUY ĐỊNH HỌC VỤ VÀ QUY CHẾ CÔNG TÁC SINH VIÊN TRƯỜNG ĐẠI HỌC TÔN ĐỨC THẮNG DỰA TRÊN MÔ HÌNH NGÔN NGỮ LỚN VÀ KỸ THUẬT RAG  
**Nhóm thực hiện:** Kẹo Con  
- Trần Nhựt Đông Khởi — MSSV: 52300121  
- Nguyễn Quốc Bảo — MSSV: 52300094  

**Giảng viên hướng dẫn:** TS. Trần Thanh Phước  
**Ngày báo cáo:** 28/09/2026  

---

## 1. Công việc đã thực hiện trong tuần

Trong Tuần 7, nhóm tập trung giải quyết hai bài toán kỹ thuật quan trọng nhất của hệ thống: cải thiện độ chính xác khi tìm kiếm các điều khoản quy chế bằng kỹ thuật tìm kiếm kết hợp (Hybrid Search), và xử lý dứt điểm các câu hỏi tính toán số học bằng Rule Engine riêng để tránh tình trạng mô hình ngôn ngữ tính nhầm. Đồng thời, nhóm đã hoàn thiện giao diện Web người dùng mới bằng React và chuẩn hóa lại toàn bộ tài liệu báo cáo.

### 1.1 Triển khai tìm kiếm kết hợp (Hybrid Search: Dense Vector + BM25 & RRF)
Trong quá trình thử nghiệm, nhóm nhận thấy bộ truy xuất vector thuần túy (`bkai-foundation-models/vietnamese-bi-encoder`) tìm kiếm theo ngữ nghĩa rất tốt với các câu hỏi dạng diễn đạt chung, nhưng lại hay bỏ sót hoặc xếp sau các đoạn văn bản khi sinh viên hỏi đích danh tên số hiệu:
- Ví dụ khi hỏi *"Bảng 4 Điều 31 quy chế đào tạo"* hay *"chứng chỉ MOS, TOEIC"*, vector search thường trả về các đoạn nói chung chung về quy chế do khoảng cách ngữ nghĩa bị phân tán, khiến đoạn văn bản chứa đúng Điều 31 bị rơi xuống vị trí thứ 3 hoặc 4.
- Để khắc phục, nhóm đã xây dựng thêm module truy xuất từ khóa BM25 (`src/data_pipeline/bm25_retriever.py`) và kết hợp với vector search:
  - **Lập chỉ mục BM25Okapi:** Đánh chỉ mục toàn bộ 621 chunks quy chế của trường.
  - **Bộ tách từ tiếng Việt (`tokenize_vietnamese`):** Giữ nguyên định dạng các số hiệu văn bản có ký tự đặc biệt (như `22/QĐ-TDTU`, `2025-2026`), mã chứng chỉ ngoại ngữ/tin học, đồng thời tự động ghép bigram cho các từ ghép học vụ phổ biến (`học_bổng`, `rèn_luyện`, `tốt_nghiệp`, `cảnh_báo`).
  - **Bổ sung metadata vào nội dung chỉ mục:** Ghép thêm tên văn bản, số hiệu Điều và Khoản trực tiếp vào văn bản của chunk trước khi đánh chỉ mục BM25, giúp hệ thống bắt trúng ngay khi sinh viên hỏi đúng số hiệu.
  - **Hợp nhất thứ hạng bằng RRF (Reciprocal Rank Fusion):** Áp dụng công thức xếp hạng tương hỗ chuẩn để dung hòa điểm giữa Dense (ChromaDB) và Sparse (BM25):
    $$RRF(d) = \frac{0.5}{60 + \text{rank}_{\text{dense}}(d)} + \frac{0.5}{60 + \text{rank}_{\text{sparse}}(d)}$$
  - **Tích hợp vào RAG Core (`src/backend/rag_core.py`):** Bổ sung tùy chọn `use_hybrid=True` trong hàm `retrieve_context()`. Khi người dùng đặt câu hỏi, hệ thống lấy ứng viên từ cả hai phía, hợp nhất điểm rồi mới chọn ra top đoạn văn bản liên quan nhất đưa vào ngữ cảnh cho mô hình.

### 1.2 Xây dựng Rule Engine cho các bài toán tính toán học vụ (`src/backend/rule_engine.py`)
Qua thực tế thử nghiệm, các bài toán học vụ liên quan đến con số (như xét hạ bậc tốt nghiệp, xét học bổng, tính điểm rèn luyện) nếu để mô hình ngôn ngữ tự tính nhẩm thì rất dễ bị sai số học hoặc bỏ sót điều kiện loại trừ ngầm. Vì vậy, nhóm quyết định tách riêng phần tính toán logic ra khỏi LLM:
- **Tách quy tắc học vụ ra file cấu hình (`configs/academic_rules.yaml`):** Lưu trữ toàn bộ các bảng barem điểm, tỷ lệ phần trăm và ngưỡng cảnh báo dưới dạng file YAML. Cách làm này giúp dễ dàng cập nhật khi nhà trường thay đổi quy chế mà không cần can thiệp vào mã nguồn.
- **Trích xuất thông số từ câu hỏi (`detect_calculation_intent`):** Dùng biểu thức chính quy (Regex) và từ khóa để tự động bóc tách các con số sinh viên cung cấp trong câu hỏi: Điểm trung bình tích lũy (GPA), điểm rèn luyện (ĐRL), tổng số tín chỉ của chương trình đào tạo, số tín chỉ học lại và hình thức kỷ luật.
- **Cài đặt logic cho 5 nghiệp vụ học vụ chính:**
  1. *Xét hạ bậc tốt nghiệp (Điều 31):* Tự tính tỷ lệ phần trăm tín chỉ học lại ($\frac{\text{tín chỉ học lại}}{\text{tổng tín chỉ}} \times 100\%$) so với ngưỡng $5\%$, đồng thời kiểm tra mức kỷ luật (khiển trách cấp khoa thì không bị hạ bậc, từ cảnh cáo cấp trường trở lên thì bị hạ 1 bậc).
  2. *Xét học bổng khuyến khích học tập:* So khớp đồng thời cả ĐTBTL và ĐRL theo bảng tiêu chuẩn, đồng thời kiểm tra 2 điều kiện bắt buộc: số tín chỉ đăng ký $\ge 14$ và không có môn nào bị điểm F trong học kỳ.
  3. *Cảnh báo học vụ:* So sánh ĐTBTL với ngưỡng cảnh báo của từng năm đào tạo.
  4. *Quy đổi điểm:* Chuyển đổi qua lại giữa thang điểm 10, thang điểm 4 và điểm chữ theo đúng quy định của TDTU.
  5. *Xếp loại điểm rèn luyện:* Phân loại mức rèn luyện theo khung điểm 0–100.
- **Ghép kết quả vào Prompt:** Khi phát hiện câu hỏi dạng tính toán, Rule Engine sẽ chạy trước (chỉ mất khoảng 1–2 ms), sau đó đưa kết quả tính toán rõ ràng vào đầu prompt (`[KẾT QUẢ TÍNH TOÁN CHÍNH XÁC TỪ QUY CHẾ]`). Mô hình ngôn ngữ chỉ đóng vai trò đọc kết quả này để viết thành câu trả lời hoàn chỉnh, mạch lạc gửi cho sinh viên.

### 1.3 Lọc nhiễu ngữ cảnh chéo giữa các quy chế
Trong một số câu hỏi, bộ tìm kiếm đôi khi lấy về các đoạn văn bản thuộc các quy chế khác nhau nhưng có từ ngữ tương tự (ví dụ câu hỏi xét tốt nghiệp nhưng lại lấy nhầm đoạn xét khen thưởng học bổng). Nhóm đã bổ sung cơ chế lọc bớt các chunk khác miền nghiệp vụ trong prompt, đồng thời tinh chỉnh System Prompt yêu cầu mô hình bám sát ngữ cảnh được cấp và chỉ rõ tên tài liệu, Điều/Khoản trích dẫn.

### 1.4 Hoàn thiện Giao diện Web mới (React + Vite + TypeScript)
Nhóm đã phát triển giao diện Web hoàn chỉnh tại thư mục `frontend/` để thay thế bản thử nghiệm Streamlit trước đó:
- **Công nghệ sử dụng:** React 19, Vite, TypeScript, Tailwind CSS.
- **Phản hồi dạng Streaming (SSE):** Kết nối trực tiếp vào endpoint `/api/ask/stream`, chữ được sinh ra đến đâu sẽ hiển thị ngay đến đó trên màn hình, giúp người dùng không phải chờ lâu.
- **Hiển thị công thức toán:** Tích hợp thư viện KaTeX để hiển thị rõ ràng các công thức tính tỷ lệ học lại và quy đổi điểm.
- **Xem trước file PDF quy chế thông minh:** Ở phần nguồn trích dẫn, khi sinh viên bấm vào xem văn bản gốc, giao diện sẽ mở popup hiển thị file PDF quy chế và tự động chuyển đến đúng số trang có chứa Điều/Khoản được trích dẫn.

---

## 2. Kết quả Thử nghiệm thực tế

Nhóm đã kiểm tra hệ thống với các trường hợp học vụ cụ thể để đánh giá độ chính xác sau khi tích hợp Hybrid Search và Rule Engine:

### 2.1 Ca 1: Bài toán xét hạ bậc tốt nghiệp (Nhiều điều kiện kết hợp)
- **Câu hỏi:** *"Em là sinh viên TDTU, điểm trung bình tích lũy toàn khóa (GPA) là 8.2 hệ 10, điểm rèn luyện toàn khóa 85 điểm. Tổng chương trình đào tạo của em có 140 tín chỉ, nhưng em có học lại 8 tín chỉ và từng bị kỷ luật mức khiển trách cấp khoa. Cho em hỏi em tốt nghiệp loại gì, có bị hạ bậc tốt nghiệp không?"*
- **Kết quả xử lý:**
  - Rule Engine bóc tách được các thông số: GPA 8.2, ĐRL 85, Tổng tín chỉ 140, Học lại 8, Kỷ luật khiển trách cấp khoa.
  - Phép tính số học: Tỷ lệ học lại là $\frac{8}{140} \times 100\% = 5.71\%$ (vượt ngưỡng $5.0\%$ cho phép).
  - Xét kỷ luật: Khiển trách cấp khoa không vi phạm điều kiện hạ bậc.
  - Kết luận: Sinh viên đủ điểm tốt nghiệp loại Giỏi nhưng **bị hạ một bậc tốt nghiệp xuống loại Khá** do tỷ lệ học lại vượt quá 5%.
  - Trích dẫn: Điều 31 (Bảng 4), Quy chế tổ chức và quản lý đào tạo năm 2021.

### 2.2 Ca 2: Bài toán xét học bổng có môn rớt
- **Câu hỏi:** *"Học kỳ vừa rồi em đạt ĐTB 8.6, ĐRL 88 điểm. Em đăng ký 16 tín chỉ nhưng có 1 môn 3 tín chỉ bị điểm F phải học lại. Em có được xét học bổng khuyến khích học tập không?"*
- **Kết quả xử lý:**
  - Rule Engine nhận thấy điểm 8.6 và ĐRL 88 đủ tiêu chuẩn loại Giỏi, nhưng kiểm tra thấy có môn bị điểm F trong học kỳ.
  - Kết luận: Sinh viên **không đủ điều kiện nhận học bổng** do vi phạm điều kiện có học phần bị điểm F.
  - Trích dẫn: Hướng dẫn học bổng, khen thưởng, hỗ trợ người học và hỗ trợ khác.

### 2.3 Thử nghiệm hiệu quả của Hybrid Search (BM25 + Vector)
Thử nghiệm với câu hỏi: *"Bảng 4 Điều 31 quy định thế nào?"*
- Khi chỉ dùng vector search: Đoạn văn bản Điều 31 chỉ xếp ở vị trí thứ 4 trong danh sách kết quả, do mô hình nhúng bị phân tán vào các câu từ chung chung về tốt nghiệp.
- Khi bật Hybrid Search (kết hợp BM25 qua RRF): BM25 nhận diện ngay từ khóa `"Điều 31"` và `"Bảng 4"`, đẩy đoạn trích Điều 31 lên vị trí **Top-1** ngay lập tức, giúp mô hình trả lời chính xác và đúng trọng tâm.

---

## 3. Tổng kết Khối lượng Hoàn thành Tuần 7

| TT | Nội dung công việc | Trạng thái | Ghi chú kết quả |
| :-: | :--- | :---: | :--- |
| 1 | Cài đặt tìm kiếm kết hợp (BM25 + Vector qua RRF) | Hoàn thành | Bắt chính xác số hiệu Điều/Khoản và từ viết tắt, giải quyết điểm yếu của vector search |
| 2 | Xây dựng Rule Engine tính toán học vụ | Hoàn thành | Tính đúng 100% các bài toán học lại, hạ bậc, học bổng, quy đổi điểm và ĐRL |
| 3 | Lọc nhiễu ngữ cảnh chéo giữa các quy chế | Hoàn thành | Ngăn chặn việc trích nhầm điều kiện giữa quy chế đào tạo và quy chế học bổng |
| 4 | Phát triển giao diện Web mới (React + Vite) | Hoàn thành | Hỗ trợ streaming SSE câu trả lời mượt mà, hiển thị công thức LaTeX KaTeX |
| 5 | Tích hợp xem trước PDF theo số trang trích dẫn | Hoàn thành | Tự động cuộn đến đúng trang tài liệu quy chế được viện dẫn |
| 6 | Đồng bộ hóa văn bản Báo cáo Đồ án (`baocao.md`) | Hoàn thành | Cập nhật đầy đủ cấu trúc đề mục, bảng biểu, hình vẽ khớp với bản thảo đồ án 50 trang |

---

## 4. Kế hoạch Thực hiện Tuần 8

1. **Mở rộng thêm quy tắc cho Rule Engine:** Bổ sung tính năng tính điểm trung bình học kỳ dự kiến khi sinh viên nhập danh sách các môn học và số điểm thành phần.
2. **Thử nghiệm mô hình Reranker (Cross-Encoder):** Đánh giá việc áp dụng một mô hình rerank gọn nhẹ để sắp xếp lại top 10 đoạn trích sau bước RRF xem có giúp tăng thêm độ chính xác không.
3. **Xây dựng bộ kịch bản kiểm thử tự động:** Soạn tập 50 câu hỏi test bao quát các tình huống học vụ thực tế để đo lường tự động độ chính xác của hệ thống.
4. **Chuẩn bị Slide và Video demo:** Thiết kế slide báo cáo tiến độ và quay video demo các tính năng chính của hệ thống để báo cáo với Thầy hướng dẫn.

---

<br>

<div align="right">
<em>TP. Hồ Chí Minh, ngày 28 tháng 09 năm 2026</em><br>
<strong>Đại diện nhóm thực hiện</strong><br><br><br>
<strong>Trần Nhựt Đông Khởi — Nguyễn Quốc Bảo</strong>
</div>
