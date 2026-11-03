# BÁO CÁO TIẾN ĐỘ ĐỒ ÁN TỐT NGHIỆP — TUẦN 4
*(Giai đoạn từ 30/08/2026 đến 05/09/2026)*

**Trường Đại học Tôn Đức Thắng — Khoa Công nghệ Thông tin**  
**Đề tài:** HỆ THỐNG HỎI ĐÁP TỰ ĐỘNG VỀ QUY ĐỊNH HỌC VỤ VÀ QUY CHẾ CÔNG TÁC SINH VIÊN TRƯỜNG ĐẠI HỌC TÔN ĐỨC THẮNG DỰA TRÊN MÔ HÌNH NGÔN NGỮ LỚN VÀ KỸ THUẬT RAG  
**Nhóm thực hiện:** Kẹo Con  
**Ngày báo cáo:** 05/09/2026  

---

## 1. Công việc đã thực hiện trong tuần

Tiếp nối kết quả Tuần 3 (đã hoàn thiện Data Pipeline xử lý 32 file PDF quy chế thành 621 chunks lưu trữ trong ChromaDB và chạy thử nghiệm RAG với bộ trích xuất câu tạm thời), trong Tuần 4 nhóm đã tập trung thực hiện các công việc kỹ thuật sau:

### 1.1 Tích hợp mô hình ngôn ngữ lớn cục bộ (Qwen2.5-7B qua Ollama)
- **Lựa chọn mô hình:** Thay vì sử dụng bộ trích xuất câu đơn giản hay các mô hình nhỏ (1.5B/3B) thường có khả năng hiểu ngữ cảnh hạn chế, nhóm quyết định tích hợp mô hình **Qwen2.5-7B-Instruct**. Đây là mô hình mã nguồn mở có năng lực suy luận và khả năng xử lý tiếng Việt rất tốt, đáp ứng được yêu cầu diễn đạt chuẩn xác văn bản quy chế.
- **Cài đặt chạy cục bộ (Local Inference):** Nhóm cấu hình mô hình chạy trực tiếp trên máy thông qua **Ollama** với phiên bản lượng tử hóa 4-bit (`Q4_K_M`, dung lượng khoảng 4,7 GB). Mô hình được phân bổ chạy trên card đồ họa (NVIDIA GTX 1650 4GB) và chia sẻ bộ nhớ RAM hệ thống, vận hành ổn định không bị tràn VRAM, đạt tốc độ sinh văn bản từ 15 đến 25 tokens/giây và không phụ thuộc vào API trả phí bên ngoài.
- **Thiết kế Prompt chống ảo giác (Anti-hallucination):** Nhóm đã thiết kế cấu trúc prompt ràng buộc chặt chẽ: yêu cầu mô hình chỉ trả lời dựa trên các đoạn văn bản được truy xuất từ cơ sở tri thức, bắt buộc trích dẫn rõ tên văn bản và Điều/Khoản căn cứ. Nếu tài liệu không có thông tin thì mô hình phải trả lời là không tìm thấy, tuyệt đối không được tự suy đoán.

### 1.2 Hoàn thiện hệ thống API Backend (FastAPI)
Nhóm xây dựng và hoàn chỉnh các endpoint của máy chủ FastAPI phục vụ việc tích hợp:
- `POST /api/ask`: Tiếp nhận câu hỏi và các tham số thực nghiệm: loại cấu hình (`config_type` A/B/C/D), số lượng đoạn trích (`top_k`), ngưỡng tương đồng (`similarity_threshold`) và nhiệt độ sinh (`temperature`). Trả về câu trả lời kèm danh sách nguồn trích dẫn chi tiết.
- `GET /api/documents`: Trả về danh mục toàn bộ 32 văn bản quy chế, quy định đang lưu trong hệ thống.
- `GET /api/health`: Kiểm tra trạng thái kết nối của API, cơ sở dữ liệu ChromaDB và dịch vụ Ollama.
- `POST /api/feedback`: Tiếp nhận đánh giá (hài lòng / không hài lòng kèm nhận xét) của người dùng để lưu vào file `feedback.jsonl`, phục vụ việc phân tích lỗi và cải thiện dữ liệu.

### 1.3 Xây dựng bộ dữ liệu thực nghiệm 1.500 mẫu QA (TDTU-Student-QA)
Để chuẩn bị cho việc fine-tune mô hình và đánh giá định lượng chất lượng câu trả lời, nhóm đã phát triển script tự động kết hợp lọc và kiểm tra nội dung để tạo ra bộ dữ liệu gồm **1.500 cặp câu hỏi — câu trả lời** bám sát 621 chunks quy chế:

#### Bảng 1: Phân bổ bộ dữ liệu 1.500 câu hỏi — đáp theo các nhóm chủ đề quy chế
| STT | Chủ đề quy chế | Số lượng | Tỷ lệ | Nội dung chính |
| :---: | :--- | :---: | :---: | :--- |
| 1 | Đào tạo và Học vụ | 350 | 23,3% | Đăng ký môn học, chuẩn đầu ra, điểm số, cảnh báo học vụ |
| 2 | Học bổng và Miễn giảm học phí | 230 | 15,3% | Học bổng khuyến khích, học bổng doanh nghiệp, trợ cấp |
| 3 | Điểm rèn luyện và Công tác sinh viên | 220 | 14,7% | Tiêu chí đánh giá rèn luyện, hoạt động ngoại khóa |
| 4 | Khen thưởng và Xử lý kỷ luật | 180 | 12,0% | Quy chế thi cử, xử lý vi phạm, kỷ luật, thư khen |
| 5 | Nội trú và Ký túc xá | 180 | 12,0% | Nội quy lưu trú, tính điểm ưu tiên phòng ở, thủ tục KTX |
| 6 | Học phí và Thủ tục hành chính | 180 | 12,0% | Thời hạn đóng học phí, gia hạn nợ, xin giấy xác nhận SV |
| 7 | Thực tập và Đồ án tốt nghiệp | 160 | 10,7% | Điều kiện làm ĐATN, điều kiện xét tốt nghiệp ra trường |
| **&Sigma;** | **Tổng cộng** | **1.500** | **100,0\%** | **Bao phủ 32 văn bản quy chế hiện hành của TDTU** |

Nhóm tiến hành phân chia bộ dữ liệu theo tỷ lệ chuẩn 70 / 15 / 15:
- **Tập Train (1.050 mẫu — 70%):** Lưu tại `data/processed/qa/train.jsonl`, dùng để huấn luyện fine-tune mô hình thích nghi với ngữ liệu quy chế TDTU bằng QLoRA.
- **Tập Valid (225 mẫu — 15%):** Lưu tại `data/processed/qa/valid.jsonl`, dùng để theo dõi độ hội tụ trong lúc huấn luyện.
- **Tập Test (225 mẫu — 15%):** Lưu tại `data/processed/qa/test_manual.jsonl`. Toàn bộ 225 mẫu này đều có gắn nhãn đoạn trích dẫn chuẩn (`gold_chunk_ids`) để chấm điểm tự động các chỉ số (Recall@K, BLEU-4, ROUGE-L).
- **Thống kê độ dài:** Chiều dài trung bình mỗi câu hỏi là 102,9 ký tự; chiều dài trung bình câu trả lời là 362,4 ký tự.

### 1.4 Thiết lập ma trận 4 cấu hình thử nghiệm (A/B/C/D)
Để chứng minh rõ vai trò của từng thành phần trong đồ án, nhóm đã thiết lập 4 cấu hình thử nghiệm để đưa vào báo cáo và đánh giá so sánh:

#### Bảng 2: Ma trận 4 cấu hình thử nghiệm để đánh giá hệ thống
| Cấu hình | Mô hình | Có RAG | Mục đích thử nghiệm | Hiện trạng / Kết quả mong đợi |
| :---: | :--- | :---: | :--- | :--- |
| **Config A** | Base Qwen 7B | Không | Đo năng lực tự thân của mô hình khi chưa có dữ liệu trường | Điểm thấp, dễ bị ảo giác thông tin, có thể bị lẫn tiếng Trung |
| **Config B** | Base Qwen 7B | Có | Đánh giá hiệu quả của việc gắn thêm RAG vào mô hình gốc | Trả lời đúng trọng tâm quy chế, dẫn nguồn rõ ràng, hết ảo giác |
| **Config C** | QLoRA Fine-tuned | Không | Đo hiệu quả độc lập của việc fine-tune học ngữ liệu TDTU | Nắm tốt văn phong và thuật ngữ của trường nhưng thiếu trích dẫn |
| **Config D** | QLoRA Fine-tuned | Có | **Hệ thống hoàn chỉnh đề xuất** | **Đạt điểm cao nhất về độ chính xác và văn phong chuyên nghiệp** |

### 1.5 Thử nghiệm thực tế và hai trường hợp điển hình (Case Studies)
Trong quá trình kiểm thử hệ thống trên máy, nhóm ghi nhận hai trường hợp thực tế đáng chú ý:
- **Trường hợp 1 (Kiểm thử câu hỏi ngoài quy chế):** Khi hỏi câu không có trong văn bản: *"Trường TDTU có chính sách hỗ trợ mua xe máy cho sinh viên không?"*.
  - Cấu hình B (có RAG) nhận diện không có tài liệu liên quan và trả lời đúng: *"Xin lỗi, tôi không tìm thấy thông tin về chính sách hỗ trợ mua xe máy trong quy chế hiện hành của trường."*
  - Cấu hình A (không RAG) tự suy diễn và bị hiện tượng trôi ngôn ngữ sang tiếng Trung (`"Bạn có thể liên hệ trực tiếp với 校方以获取最新信息..."`). Điều này chứng minh RAG là bắt buộc để ngăn chặn mô hình bịa đặt thông tin.
- **Trường hợp 2 (Câu hỏi tình huống nhiều điều kiện và hiện tượng trôi thông tin):** Khi hỏi: *"Sinh viên năm 2, điểm học tập 8.2 (Giỏi), rèn luyện 85 (Tốt), có 1 môn thi lại lần 2 thì có được xét học bổng khuyến khích không?"*.
  - Theo quy định của trường (Điều 2.2 Khoản h): Sinh viên có môn thi lại lần 2 trong học kỳ xét học bổng là **không đủ điều kiện**.
  - Khi kiểm thử với `top_k = 10`, ngữ cảnh quá dài và nhiều thông tin gây nhiễu (điểm 8.2, rèn luyện 85) khiến mô hình bỏ sót điều kiện thi lại nằm ở giữa ngữ cảnh (*Lost in the Middle*) và kết luận sai. Tuy nhiên, khi hỏi trực tiếp vào điều kiện thi lại thì hệ thống trả lời đúng 100%.
  - **Hướng xử lý:** Nhóm ghi nhận đây là vấn đề thực tế quan trọng để đề xuất áp dụng kỹ thuật *Parent-Document Retrieval* (kéo toàn bộ Điều luật cha) và *Query Decomposition* (phân rã câu hỏi phức) trong giai đoạn tiếp theo.

---

## 2. Kết quả đạt được trong Tuần 4
1. Tích hợp thành công mô hình ngôn ngữ lớn Qwen2.5-7B-Instruct chạy ổn định trên phần cứng cục bộ qua Ollama (15–25 tokens/s), có prompt kiểm soát nguồn trích dẫn chặt chẽ.
2. Hoàn thiện server API FastAPI với đầy đủ các chức năng nhận câu hỏi, điều chỉnh tham số động và lưu trữ feedback người dùng.
3. Hoàn thành bộ dữ liệu 1.500 cặp câu hỏi — trả lời chuẩn (TDTU-Student-QA), chia thành 3 tập Train/Valid/Test (70/15/15) có gán nhãn căn cứ trích dẫn.
4. Xây dựng xong ma trận đánh giá 4 cấu hình và phân tích được 2 case study thực tế phục vụ viết luận văn.

---

## 3. Kế hoạch thực hiện Tuần 5
1. **Thực hiện Fine-tune mô hình (QLoRA):** Sử dụng tập dữ liệu Train 1.050 mẫu để huấn luyện thích nghi miền cho Qwen2.5-7B trên GPU Tesla T4 (Google Colab) với thư viện Unsloth.
2. **Chạy đánh giá định lượng 4 cấu hình:** Chạy kiểm thử tự động trên 225 mẫu Test độc lập để đo lường các chỉ số ROUGE-L, BLEU-4, BERTScore và Recall@K cho ma trận A/B/C/D.
3. **Bắt đầu xây dựng giao diện người dùng:** Phát triển giao diện tương tác trực quan kết nối với API Backend để phục vụ việc demo đồ án.
4. **Nghiên cứu cải tiến bộ truy xuất:** Thử nghiệm kỹ thuật Parent-Document Retrieval để giải quyết hiện tượng đứt gãy ngữ cảnh giữa các Điều/Khoản.

---

<br>

<div align="right">
<em>TP. Hồ Chí Minh, ngày 05 tháng 09 năm 2026</em><br>
<strong>Đại diện nhóm sinh viên thực hiện</strong><br><br><br>
<strong>Nhóm Kẹo Con</strong>
</div>
