# BÁO CÁO TIẾN ĐỘ ĐỒ ÁN TỐT NGHIỆP — TUẦN 9
*(Giai đoạn từ 05/10/2026 đến 12/10/2026)*

**Trường Đại học Tôn Đức Thắng — Khoa Công nghệ Thông tin**  
**Đề tài:** HỆ THỐNG HỎI ĐÁP TỰ ĐỘNG VỀ QUY ĐỊNH HỌC VỤ VÀ QUY CHẾ CÔNG TÁC SINH VIÊN TRƯỜNG ĐẠI HỌC TÔN ĐỨC THẮNG DỰA TRÊN MÔ HÌNH NGÔN NGỮ LỚN VÀ KỸ THUẬT RAG  
**Nhóm thực hiện:** Kẹo Con  
- Trần Nhựt Đông Khởi — MSSV: 52300121  
- Nguyễn Quốc Bảo — MSSV: 52300094  

**Giảng viên hướng dẫn:** TS. Trần Thanh Phước  
**Ngày báo cáo:** 12/10/2026  

---

## 1. Công việc đã thực hiện trong tuần

Trong Tuần 9, nhóm tập trung thực hiện 5 nhiệm vụ then chốt: rà soát và xử lý triệt để các điểm sai lệch dữ liệu cũ, nghiên cứu và hiện thực hóa mô-đun Cross-Encoder Reranker, thực nghiệm đánh giá lại hệ thống trên hạ tầng GPU cao cấp NVIDIA A100 (80GB VRAM), xây dựng pipeline tự động hóa vẽ biểu đồ nghiên cứu và đồng bộ hóa toàn diện vào file Word luận văn chính thức của Đồ án tốt nghiệp.

### 1.1 Rà soát và chuẩn hóa tính nhất quán dữ liệu (Data Integrity Audit)
Qua quá trình kiểm tra đối chiếu mã nguồn và các tệp báo cáo, nhóm đã phát hiện và xử lý thành công 2 điểm dị biệt dữ liệu quan trọng:
1. **Lệch pha giữa kết quả 4 cấu hình và pipeline thực tế:** Kết quả đo lường 4 cấu hình trước đây được chạy ở giai đoạn thử nghiệm ban đầu (khi hệ thống chưa tích hợp Hybrid Search BM25 và Rule Engine), dẫn đến chỉ số Retrieval Hit Rate trong bảng cũ chỉ phản ánh mức Dense-only (56,28%).
2. **Mâu thuẫn số liệu giữa các chương:** Số liệu BERTScore và ROUGE-L ở phần Tóm tắt/Chương 5 có sự chênh lệch so với Bảng 4.6 ở Chương 4. Nhóm đã quy hoạch lại cơ chế "Single Source of Truth": toàn bộ số liệu báo cáo, bảng biểu và biểu đồ đều được truy xuất trực tiếp từ các tệp CSV chuẩn hóa trong thư mục `docs/evaluation/`.

### 1.2 Hiện thực hóa Mô-đun Cross-Encoder Reranker (`src/data_pipeline/reranker.py`)
Mặc dù Hybrid Search (BM25 + Dense qua RRF) đã đạt Document Hit Rate vượt trội 95,50%, chỉ số MRR@4 đạt 0,5542 cho thấy việc sắp xếp lại thứ tự tối ưu của các đoạn văn bản trong Top-4 vẫn còn tiềm năng nâng cấp. Nhóm đã phát triển thêm mô-đun Reranker:
- **Nguyên lý hoạt động:** Sau khi bước RRF lấy ra danh sách 20 đoạn văn bản ứng viên tiềm năng (`rerank_candidates = 20`), mô hình Cross-Encoder sẽ chấm điểm mức độ liên quan chéo giữa câu hỏi và từng ứng viên, từ đó tái sắp xếp và chỉ giữ lại Top-4 đoạn trích tinh túy nhất.
- **Cơ chế an toàn (Safe Fallback):** Module được thiết kế với cơ chế nạp lười (lazy-load); nếu môi trường không tải được mô hình reranker, hệ thống tự động quay về thứ tự sắp xếp gốc của RRF mà không làm gián đoạn luồng phản hồi của người dùng.
- **Tích hợp linh hoạt:** Bổ sung cấu hình `rerank: false` và `reranker_name: "BAAI/bge-reranker-v2-m3"` trong file `configs/config.yaml`, đồng thời cho phép bật/tắt động qua tham số `use_rerank` của hàm `retrieve_context()`.
- **Bộ kiểm thử Unit Test:** Xây dựng `tests/test_reranker.py` kiểm chứng thứ tự sắp xếp và cơ chế fallback tự động (100% test pass).

### 1.3 Thực nghiệm đánh giá lại hệ thống trên GPU NVIDIA A100 (80GB VRAM)
Để phản ánh chính xác 100% sức mạnh của kiến trúc hệ thống hiện tại (gồm cả Hybrid Search, Rule Engine và Anomaly Guard), nhóm đã triển khai thực nghiệm lại toàn diện trên hạ tầng GPU đám mây **NVIDIA A100-SXM4-80GB**:
- Thực nghiệm trên toàn bộ 225 câu hỏi của tập kiểm thử chuẩn hóa cho cả **Config B (Base + RAG)** và **Config D (Fine-tuned + RAG - Hệ thống đề xuất)**.
- **Tốc độ suy luận bứt phá:** Nhờ băng thông bộ nhớ và năng lực tính toán của card A100, thời gian phản hồi trung bình của Config D giảm ngoạn mục xuống còn **1.348 ms (~1,35 giây/câu)**, và Config B đạt **2.350 ms (~2,35 giây/câu)**, loại bỏ hoàn toàn độ trễ kéo dài.

### 1.4 Tự động hóa Pipeline vẽ biểu đồ nghiên cứu (`scripts/plot_evaluation_figures.py`)
Thay vì vẽ biểu đồ thủ công trong Jupyter Notebook, nhóm đã xây dựng một script tự động hóa bằng Python/Matplotlib:
- Đọc trực tiếp dữ liệu từ `metrics_by_config.csv` và `retrieval_comparison_summary.json`.
- Tự động sinh ra 8 biểu đồ đối sánh trực quan, đồng bộ màu sắc và gán nhãn giá trị rõ ràng tại `docs/evaluation/figures/`: BLEU-4, ROUGE-L, BERTScore F1, Keyword Coverage, Recall@4, Latency, Metrics Tổng hợp và So sánh Retrieval 3 phương pháp.

### 1.5 Đồng bộ hóa toàn diện vào Bản thảo Word chính thức của Đồ án tốt nghiệp
Nhóm đã nâng cấp script tự động hóa `scripts/build_full_updated_docx.py`:
- Cập nhật Bảng 4.6 trong file Word với toàn bộ các chỉ số thực nghiệm mới nhất của Config B và Config D.
- Sửa lại header cột từ "Retrieval Hit Rate" chung chung thành "Chunk Hit Rate (69,00%)".
- Cập nhật đoạn văn bản biện luận định lượng và phần Tóm tắt/Chương 5 trong file Word khớp chuẩn 100% với báo cáo Markdown.
- Kết xuất thành công file Word hoàn chỉnh: `ĐỒ ÁN TỐT NGHIỆP FILE CHÍNH.docx` và bản sao lưu `ĐỒ ÁN TỐT NGHIỆP FILE CHÍNH_CAPNHAT.docx`.

---

## 2. Kết quả Thực nghiệm Mới nhất trên GPU A100

### Bảng đối sánh 4 cấu hình sau khi tích hợp Hybrid Search & Rule Engine (N = 225)

| Cấu hình | Mô tả kỹ thuật | BLEU-4 | ROUGE-1 | ROUGE-L | BERTScore F1 | Keyword Coverage | Chunk Hit Rate | Doc Hit Rate | Độ trễ TB (A100) |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Config A** | Base Qwen 7B (No RAG) | 0,0770 | 0,6174 | 0,3450 | 0,7062 | 42,68% | N/A | N/A | ~31,0s (local) |
| **Config B** | Base Qwen 7B + RAG | 0,0839 | 0,4934 | 0,3168 | 0,7007 | 44,61% | **69,00%** | **95,50%** | **2,35s** ⚡ |
| **Config C** | Fine-tuned 7B (No RAG) | 0,8632 | 0,9430 | 0,9215 | 0,9638 | 91,58% | N/A | N/A | ~23,6s (local) |
| **Config D** | Fine-tuned 7B + RAG *(Đề xuất)* | **0,3675** | **0,7421** | **0,5811** | **0,8190** | **60,74%** | **69,00%** | **95,50%** | **1,35s** ⚡ |

### Nhận xét kết quả:
1. **Config D nâng cao toàn diện chất lượng câu trả lời:** So với kết quả đo lường ban đầu, Config D có sự tăng trưởng ở hầu hết các chỉ số: BLEU-4 đạt **0,3675** (tăng từ 0,3521), ROUGE-L đạt **0,5811** (tăng từ 0,5674), BERTScore F1 đạt **0,8190** (tăng từ 0,8140) và Keyword Coverage đạt **60,74%** (tăng từ 58,82%).
2. **Tính xác thực pháp lý vượt trội:** Nhờ sự kết hợp giữa BM25 và Vector Search qua RRF, Chunk Hit Rate đạt **69,00%** và Document Hit Rate đạt mức gần như tuyệt đối **95,50%**, đảm bảo câu trả lời luôn viện dẫn đúng căn cứ văn bản chính thức của TDTU.

---

## 3. Tổng kết Khối lượng Hoàn thành Tuần 9

| TT | Nội dung công việc | Trạng thái | Ghi chú kết quả |
| :-: | :--- | :---: | :--- |
| 1 | Rà soát và xử lý xung đột số liệu cũ | Hoàn thành | Đồng bộ thống nhất 100% số liệu giữa Chương 4, Chương 5 và các tệp CSV |
| 2 | Hiện thực hóa mô-đun Cross-Encoder Reranker | Hoàn thành | Xây dựng `reranker.py`, tích hợp vào `rag_core.py`, 100% unit tests pass |
| 3 | Chạy đánh giá lại trên GPU NVIDIA A100 | Hoàn thành | Hoàn thành 450 lượt đánh giá cho Config B và D, thời gian chỉ ~1,35s/câu |
| 4 | Tự động hóa vẽ biểu đồ nghiên cứu | Hoàn thành | Xây dựng `plot_evaluation_figures.py`, kết xuất 8 biểu đồ sắc nét |
| 5 | Cập nhật bản thảo Word chính thức của Đồ án | Hoàn thành | Cập nhật Bảng 4.6, số liệu Chương 5 vào `ĐỒ ÁN TỐT NGHIỆP FILE CHÍNH.docx` |

---

## 4. Kế hoạch Thực hiện Tuần 10

1. **Chuẩn bị Slide thuyết trình bảo vệ khóa luận:** Thiết kế bộ slide báo cáo chính thức (PowerPoint) bám sát cấu trúc 5 chương của đồ án.
2. **Quay Video Demo hoàn chỉnh:** Thực hiện video clip demo 8 ca hỏi đáp học vụ thực tế trên giao diện React Web có kết nối Backend.
3. **In ấn và đóng tập hồ sơ:** Rà soát lần cuối toàn bộ hình thức, định dạng, lề trang theo quy định của Khoa CNTT và in tập lưu trữ.

---

<br>

<div align="right">
<em>TP. Hồ Chí Minh, ngày 12 tháng 10 năm 2026</em><br>
<strong>Đại diện nhóm thực hiện</strong><br><br><br>
<strong>Trần Nhựt Đông Khởi — Nguyễn Quốc Bảo</strong>
</div>
