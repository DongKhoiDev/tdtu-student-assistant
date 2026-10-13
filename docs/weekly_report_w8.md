# BÁO CÁO TIẾN ĐỘ ĐỒ ÁN TỐT NGHIỆP — TUẦN 8
*(Giai đoạn từ 28/09/2026 đến 05/10/2026)*

**Trường Đại học Tôn Đức Thắng — Khoa Công nghệ Thông tin**  
**Đề tài:** HỆ THỐNG HỎI ĐÁP TỰ ĐỘNG VỀ QUY ĐỊNH HỌC VỤ VÀ QUY CHẾ CÔNG TÁC SINH VIÊN TRƯỜNG ĐẠI HỌC TÔN ĐỨC THẮNG DỰA TRÊN MÔ HÌNH NGÔN NGỮ LỚN VÀ KỸ THUẬT RAG  
**Nhóm thực hiện:** Kẹo Con  
- Trần Nhựt Đông Khởi — MSSV: 52300121  
- Nguyễn Quốc Bảo — MSSV: 52300094  

**Giảng viên hướng dẫn:** TS. Trần Thanh Phước  
**Ngày báo cáo:** 05/10/2026  

---

## 1. Công việc đã thực hiện trong tuần

Tiếp nối các kết quả đã đạt được ở Tuần 7, trong Tuần 8 nhóm tập trung triển khai thực nghiệm đối sánh quy mô lớn trên 4 cấu hình hệ thống, nghiên cứu hiện tượng nghịch lý điểm số n-gram trong bài toán RAG tiếng Việt, xây dựng bộ kiểm thử tự động (Unit Tests) và đồng bộ toàn diện nội dung vào bản thảo đồ án tốt nghiệp chính thức.

### 1.1 Đánh giá thực nghiệm toàn diện 4 cấu hình hệ thống (A/B/C/D)
Nhóm đã triển khai khung đánh giá đối sánh độc lập 4 cấu hình trên tập dữ liệu kiểm thử chuẩn hóa gồm 225 câu hỏi (199 câu hỏi nghiệp vụ trong miền và 26 câu hỏi ngoài miền OOD):
- **Config A:** Base Qwen 7B (No RAG) — Baseline tối thiểu.
- **Config B:** Base Qwen 7B + RAG — Kiểm chứng năng lực truy xuất tri thức động.
- **Config C:** Fine-tuned Qwen 7B (No RAG) — Kiểm chứng khả năng học văn phong và ghi nhớ tham số.
- **Config D:** Fine-tuned Qwen 7B + RAG (Hệ thống đề xuất) — Kết hợp toàn diện tinh chỉnh thích nghi miền và RAG.

Đo lường chi tiết 8 chỉ số định lượng bao gồm: BLEU-4, ROUGE-1, ROUGE-2, ROUGE-L, BERTScore F1, Keyword Coverage, Retrieval Hit Rate và Độ trễ phản hồi (Latency).

### 1.2 Nghiên cứu và phân tích hiện tượng dị biệt chỉ số BLEU (`bleu_anomaly_analysis.md`)
Một đóng góp học thuật quan trọng trong tuần là nhóm đã phát hiện và phân tích sâu sắc hiện tượng nghịch lý n-gram:
- **Hiện tượng:** Config C đạt điểm BLEU-4 rất cao (0,8632), trong khi Config D chỉ đạt 0,3521.
- **Bản chất khoa học:** Config C sau quá trình fine-tune bị hiện tượng ghi nhớ cú pháp (memorization), sao chép nguyên văn câu mẫu kể cả khi câu mẫu có lỗi (như dẫn nhầm Điều 20). Ngược lại, Config D có cơ sở trích dẫn từ RAG nên tự động đính chính số hiệu Điều 18 và liệt kê đầy đủ quy định của TDTU. Do từ ngữ chi tiết và khác câu mẫu ngắn, điểm BLEU bị giảm nhưng tính xác thực (Factuality) và trung thực nguồn tin (Faithfulness) lại đạt mức cao nhất.
- Tài liệu phân tích chuyên sâu đã được hoàn thành tại `docs/evaluation/bleu_anomaly_analysis.md`.

### 1.3 Xây dựng bộ Unit Tests tự động hóa (`tests/`)
Nhóm đã thiết lập bộ kiểm thử tự động tại thư mục `tests/` để đảm bảo tính ổn định của toàn bộ pipeline:
- `test_api_schemas.py`: Kiểm thử xác thực schema dữ liệu đầu vào / đầu ra của API FastAPI.
- `test_retrieval.py`: Kiểm thử nạp chỉ mục BM25, khả năng bắt chính xác từ khóa quy chế và số hiệu Điều/Khoản.
- `test_rule_engine.py`: Kiểm thử các trường hợp tính toán học vụ tất định: xét hạ bậc tốt nghiệp (5,71% > 5,0%), trường hợp không bị hạ bậc (2,86% <= 5,0%), xét học bổng KKHT và quy đổi điểm hệ 10 sang hệ 4.

### 1.4 Tự động hóa launcher khởi động hệ thống 1-click
- Xây dựng hai kịch bản khởi chạy tự động `start_all.bat` và `start_all.ps1`: Tự động kiểm tra trạng thái dịch vụ Ollama, kích hoạt môi trường ảo Python, khởi động FastAPI backend song song với máy chủ React Vite frontend, giúp đơn giản hóa hoàn toàn quy trình demo trước Hội đồng.

### 1.5 Soạn thảo Cẩm nang Phản biện & Kịch bản Demo
- Biên soạn tài liệu `docs/defense_qa_guide.md`: Tổng hợp các câu hỏi phản biện then chốt của Hội đồng chấm khóa luận (tại sao fine-tune khi đã có RAG, giải thích nghịch lý BLEU, so sánh Qwen với LLaMA/PhoGPT) cùng chiến lược trả lời đạt điểm tối đa.
- Biên soạn kịch bản demo `docs/demo_script.md`: Chuẩn bị chuỗi 8 Test Case trực quan để trình chiếu trong buổi báo cáo.

---

## 2. Kết quả Thử nghiệm thực tế

### Bảng đối sánh tổng hợp 4 cấu hình (Trích xuất từ Báo cáo thực nghiệm)

| Cấu hình | Mô tả | BLEU-4 | ROUGE-L | BERTScore F1 | Keyword Coverage | Độ trễ TB |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| **Config A** | Base Qwen 7B (No RAG) | 0,0770 | 0,3450 | 0,7062 | 42,68% | 31,0s |
| **Config B** | Base Qwen 7B + RAG | 0,0757 | 0,3036 | 0,6964 | 40,81% | 29,2s |
| **Config C** | Fine-tuned 7B (No RAG) | **0,8632** | **0,9215** | **0,9638** | **91,58%** | 23,6s |
| **Config D** | Fine-tuned 7B + RAG *(Đề xuất)* | 0,3521 | 0,5674 | 0,8140 | 58,82% | **17,9s** |

---

## 3. Tổng kết Khối lượng Hoàn thành Tuần 8

| TT | Nội dung công việc | Trạng thái | Ghi chú kết quả |
| :-: | :--- | :---: | :--- |
| 1 | Thực nghiệm Benchmark 4 cấu hình trên 225 câu test | Hoàn thành | Đo lường chi tiết 8 chỉ số học thuật, lưu file CSV/JSON |
| 2 | Phân tích hiện tượng dị biệt chỉ số BLEU | Hoàn thành | Soạn thảo hoàn chỉnh tài liệu chuyên sâu `bleu_anomaly_analysis.md` |
| 3 | Xây dựng bộ Unit Tests tự động hóa | Hoàn thành | 100% test cases pass trên cả API, Retrieval và Rule Engine |
| 4 | Xây dựng launcher 1-click (`start_all.bat/ps1`) | Hoàn thành | Tự động hóa khởi chạy trọn gói Backend, Frontend và Ollama |
| 5 | Soạn thảo Cẩm nang Phản biện & Kịch bản Demo | Hoàn thành | Hoàn thành `defense_qa_guide.md` và `demo_script.md` |
| 6 | Cập nhật cấu trúc báo cáo đồ án Markdown (`baocao.md`) | Hoàn thành | Bổ sung phân tích 8 Test Case định tính và bảng số liệu thực nghiệm |

---

## 4. Kế hoạch Thực hiện Tuần 9

1. **Rà soát và chuẩn hóa tính nhất quán dữ liệu báo cáo:** Kiểm tra và làm mới các biểu đồ đánh giá, đồng bộ số liệu giữa Chương 4 và Chương 5.
2. **Nghiên cứu và tích hợp mô-đun Cross-Encoder Reranker:** Bổ sung tầng reranking sau bước RRF để tối ưu hóa thứ hạng trích xuất top-4.
3. **Thực nghiệm lại trên phần cứng GPU hiệu năng cao (A100):** Đánh giá lại Config B và Config D khi tích hợp đầy đủ Hybrid Search và Rule Engine trên hạ tầng GPU đám mây.
4. **Cập nhật toàn diện bản thảo Word chính thức của Đồ án tốt nghiệp:** Đồng bộ toàn bộ số liệu thực nghiệm mới nhất vào file DOCX hoàn chỉnh nộp Nhà trường.

---

<br>

<div align="right">
<em>TP. Hồ Chí Minh, ngày 05 tháng 10 năm 2026</em><br>
<strong>Đại diện nhóm thực hiện</strong><br><br><br>
<strong>Trần Nhựt Đông Khởi — Nguyễn Quốc Bảo</strong>
</div>
