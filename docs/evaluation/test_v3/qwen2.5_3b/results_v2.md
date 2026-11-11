# Kết quả đánh giá v2 (sinh tự động bởi `scripts/make_tables.py`)

- **Lần chạy** 2026-11-11T13:00:31 · nhãn `a100-test-v3` · chế độ `http:http://127.0.0.1:8000` · commit `17b5db7` (có thay đổi chưa commit)
  - Tập kiểm tra `test_v3.jsonl + test_v2_calc.jsonl` (sha256 `94a274efd4109443+57db4c11578cc8dc`) · top_k=5 · temperature=0.3
  - Mô hình: `qwen2.5:3b` / tinh chỉnh `qwen2.5-tdtu` · num_ctx=4096 · max_new_tokens=512
  - Phần cứng: GPU ['NVIDIA A100-SXM4-40GB, 40960 MiB'], RAM 89.6 GB, Linux-6.6.159+-x86_64-with-glibc2.39

## 1. Thước đo xác định theo cấu hình A/B/C/D

| Cấu hình | Số câu | Có trả lời | Dữ kiện then chốt | Trích dẫn đúng Điều | Trích dẫn ảo | Recall đoạn chuẩn | Từ chối đúng | Từ chối nhầm | LaTeX hợp lệ | p50 (ms) | p90 (ms) |
|---|---|---|---|---|---|---|---|---|---|---|---|

## 2. Theo loại câu hỏi

### Độ chính xác dữ kiện then chốt (câu tra cứu/tính toán)

| Loại câu |
|---|

### Recall theo đoạn chuẩn

| Loại câu |
|---|

### Từ chối đúng (câu ngoài phạm vi)

| Loại câu |
|---|

### Từ chối nhầm (câu có đáp án)

| Loại câu |
|---|

## 3. Hành động của bước kiểm chứng bằng luật (chỉ câu mô-đun luật kích hoạt)

| Cấu hình | keep | append | replace | Tỉ lệ can thiệp |
|---|---|---|---|---|

## 5. Nghiên cứu cắt bỏ: thêm dần từng thành phần

| Cấu hình | Số câu | Có trả lời | Dữ kiện then chốt | Trích dẫn đúng Điều | Trích dẫn ảo | Recall đoạn chuẩn | Từ chối đúng | Từ chối nhầm | LaTeX hợp lệ | p50 (ms) | p90 (ms) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| L0 · Chỉ LLM | 115 | 100.0% | 9.5% | 0.0% | 0.0% | 0.0% | 50.0% | 16.2% | 100.0% | 882 | 1326 |
| L5 · + Kiểm chứng bằng luật | 115 | 100.0% | 63.9% | 56.6% | 10.4% | 73.9% | 66.7% | 11.1% | 99.1% | 2690 | 3931 |
| L7 · + Tự kiểm chứng (đề xuất) | 115 | 100.0% | 57.9% | 65.4% | 10.4% | 74.8% | 50.0% | 12.1% | 100.0% | 4380 | 7344 |

### Bộ đánh giá truy xuất và tự kiểm chứng

| Cấu hình | Đủ căn cứ | Chưa chắc chắn | Không đủ căn cứ | Lỗi đầu ra | Viết lại truy vấn | Precision (đoạn giữ) | Recall (đoạn chuẩn) | Tự kiểm chứng sinh lại |
|---|---|---|---|---|---|---|---|---|
| L7 · + Tự kiểm chứng (đề xuất) | 3 | 2 | 0 | 110 | 0.0% | 27.0% | 79.2% | 69.1% |

> Precision / recall so với đoạn chuẩn, chỉ tính trên các ứng viên đã đưa vào bộ đánh giá truy xuất (không tính lỗi của bước truy xuất). Lỗi đầu ra = LLM trả JSON không hợp lệ, giữ đoạn theo thứ hạng xếp hạng lại.

## 6. Khoảng tin cậy 95% (bootstrap theo câu, 5000 lần)

| Cấu hình | Dữ kiện then chốt | Trích dẫn đúng Điều | Recall đoạn chuẩn | Trích dẫn ảo |
|---|---|---|---|---|
| L0 · Chỉ LLM | 9.5% [4.0; 15.9] | 0.0% [0.0; 0.0] | 0.0% [0.0; 0.0] | 0.0% [0.0; 0.0] |
| L5 · + Kiểm chứng bằng luật | 63.9% [54.4; 72.9] | 56.6% [48.3; 64.6] | 73.9% [66.1; 81.7] | 10.4% [5.2; 15.7] |
| L7 · + Tự kiểm chứng (đề xuất) | 57.9% [48.8; 67.1] | 65.4% [57.3; 73.0] | 74.8% [67.0; 82.6] | 10.4% [5.2; 16.5] |

> Mỗi ô: trung bình [cận dưới; cận trên]. Tập kiểm tra nhỏ nên khoảng tin cậy rộng; chênh lệch nhỏ hơn bề rộng này không kết luận được.

---
*Số liệu trong file này được tính lại từ kết quả thô bằng `src/evaluation/metrics.py`; không chỉnh tay.*
