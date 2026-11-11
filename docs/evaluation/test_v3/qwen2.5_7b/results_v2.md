# Kết quả đánh giá v2 (sinh tự động bởi `scripts/make_tables.py`)

- **Lần chạy** 2026-11-11T11:47:26 · nhãn `a100-test-v3` · chế độ `http:http://127.0.0.1:8000` · commit `17b5db7` (có thay đổi chưa commit)
  - Tập kiểm tra `test_v3.jsonl + test_v2_calc.jsonl` (sha256 `94a274efd4109443+57db4c11578cc8dc`) · top_k=5 · temperature=0.3
  - Mô hình: `qwen2.5:7b` / tinh chỉnh `qwen2.5-tdtu` · num_ctx=4096 · max_new_tokens=512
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
| L0 · Chỉ LLM | 115 | 100.0% | 34.9% | 0.0% | 0.0% | 0.0% | 50.0% | 5.1% | 100.0% | 1766 | 3575 |
| L1 · + Truy xuất dày | 115 | 100.0% | 49.5% | 37.6% | 7.8% | 49.6% | 66.7% | 22.2% | 100.0% | 2660 | 4212 |
| L2 · + Truy xuất lai (BM25) | 115 | 100.0% | 46.7% | 51.4% | 4.3% | 64.3% | 83.3% | 21.2% | 100.0% | 2668 | 4255 |
| L3 · + Xếp hạng lại | 115 | 100.0% | 45.3% | 59.6% | 7.0% | 74.8% | 83.3% | 14.1% | 97.4% | 3064 | 4679 |
| L4 · + Mô-đun luật | 115 | 100.0% | 60.8% | 61.9% | 10.4% | 73.9% | 66.7% | 15.2% | 100.0% | 3354 | 4529 |
| L5 · + Kiểm chứng bằng luật | 115 | 100.0% | 61.6% | 63.5% | 10.4% | 73.9% | 66.7% | 16.2% | 100.0% | 3248 | 4792 |
| L6 · + Đánh giá truy xuất | 115 | 100.0% | 61.8% | 67.2% | 12.2% | 80.9% | 66.7% | 8.1% | 100.0% | 4464 | 6412 |
| L7 · + Tự kiểm chứng (đề xuất) | 115 | 100.0% | 60.8% | 66.7% | 12.2% | 80.0% | 50.0% | 9.1% | 100.0% | 5097 | 8801 |
| L0 · Chỉ LLM · tinh chỉnh | 115 | 100.0% | 12.9% | 0.0% | 0.0% | 0.0% | 16.7% | 12.1% | 100.0% | 1032 | 1538 |
| L5 · + Kiểm chứng bằng luật · tinh chỉnh | 115 | 100.0% | 59.8% | 58.2% | 4.3% | 73.9% | 66.7% | 22.2% | 100.0% | 2460 | 3498 |
| L7 · + Tự kiểm chứng (đề xuất) · tinh chỉnh | 115 | 100.0% | 64.7% | 63.6% | 4.3% | 80.0% | 50.0% | 22.2% | 100.0% | 4331 | 6437 |

### Bộ đánh giá truy xuất và tự kiểm chứng

| Cấu hình | Đủ căn cứ | Chưa chắc chắn | Không đủ căn cứ | Lỗi đầu ra | Viết lại truy vấn | Precision (đoạn giữ) | Recall (đoạn chuẩn) | Tự kiểm chứng sinh lại |
|---|---|---|---|---|---|---|---|---|
| L6 · + Đánh giá truy xuất | 9 | 103 | 2 | 1 | 5.2% | 31.3% | 81.9% | – |
| L7 · + Tự kiểm chứng (đề xuất) | 9 | 102 | 2 | 2 | 5.2% | 31.2% | 80.9% | 35.7% |
| L7 · + Tự kiểm chứng (đề xuất) · tinh chỉnh | 12 | 99 | 1 | 3 | 4.3% | 30.9% | 80.5% | 29.5% |

> Precision / recall so với đoạn chuẩn, chỉ tính trên các ứng viên đã đưa vào bộ đánh giá truy xuất (không tính lỗi của bước truy xuất). Lỗi đầu ra = LLM trả JSON không hợp lệ, giữ đoạn theo thứ hạng xếp hạng lại.

## 6. Khoảng tin cậy 95% (bootstrap theo câu, 5000 lần)

| Cấu hình | Dữ kiện then chốt | Trích dẫn đúng Điều | Recall đoạn chuẩn | Trích dẫn ảo |
|---|---|---|---|---|
| L0 · Chỉ LLM | 34.9% [25.8; 44.2] | 0.0% [0.0; 0.0] | 0.0% [0.0; 0.0] | 0.0% [0.0; 0.0] |
| L1 · + Truy xuất dày | 49.6% [40.4; 58.9] | 37.6% [29.2; 46.2] | 49.6% [40.9; 58.3] | 7.8% [3.5; 13.0] |
| L2 · + Truy xuất lai (BM25) | 46.7% [38.3; 55.4] | 51.4% [43.1; 59.5] | 64.3% [55.7; 73.0] | 4.3% [0.9; 8.7] |
| L3 · + Xếp hạng lại | 45.3% [36.3; 54.3] | 59.6% [51.7; 67.6] | 74.8% [67.0; 82.6] | 7.0% [2.6; 12.2] |
| L4 · + Mô-đun luật | 60.8% [51.7; 69.7] | 61.9% [53.7; 69.9] | 73.9% [66.1; 81.7] | 10.4% [5.2; 16.5] |
| L5 · + Kiểm chứng bằng luật | 61.6% [52.6; 70.4] | 63.5% [55.4; 71.5] | 73.9% [66.1; 81.7] | 10.4% [5.2; 16.5] |
| L6 · + Đánh giá truy xuất | 61.8% [53.1; 70.2] | 67.2% [59.4; 74.6] | 80.9% [73.9; 87.8] | 12.2% [7.0; 18.3] |
| L7 · + Tự kiểm chứng (đề xuất) | 60.8% [52.2; 69.4] | 66.7% [58.8; 74.1] | 80.0% [73.0; 87.0] | 12.2% [7.0; 18.3] |
| L0 · Chỉ LLM · tinh chỉnh | 12.9% [6.6; 20.1] | 0.0% [0.0; 0.0] | 0.0% [0.0; 0.0] | 0.0% [0.0; 0.0] |
| L5 · + Kiểm chứng bằng luật · tinh chỉnh | 59.8% [50.6; 69.1] | 58.2% [49.8; 66.6] | 73.9% [66.1; 81.7] | 4.3% [0.9; 8.7] |
| L7 · + Tự kiểm chứng (đề xuất) · tinh chỉnh | 64.7% [56.1; 73.0] | 63.6% [55.6; 71.6] | 80.0% [73.0; 87.0] | 4.3% [0.9; 7.8] |

> Mỗi ô: trung bình [cận dưới; cận trên]. Tập kiểm tra nhỏ nên khoảng tin cậy rộng; chênh lệch nhỏ hơn bề rộng này không kết luận được.

## 7. So sánh cặp giữa các cấu hình (cùng bộ câu hỏi, hiệu = vế sau − vế trước)

| So sánh | Chỉ số | Số câu chung | Hiệu [KTC 95%] | p |
|---|---|---|---|---|
| L0 → L1 | Dữ kiện then chốt | 79 | +14.7 điểm % [+4.8; +24.5] | 0.006* |
| L0 → L1 | Recall đoạn chuẩn | 115 | +49.6 điểm % [+40.0; +58.3] | 0.000* |
| L0 → L1 | Trích dẫn đúng Điều | 107 | +37.6 điểm % [+29.3; +46.1] | 0.000* |
| L1 → L2 | Dữ kiện then chốt | 79 | -2.9 điểm % [-12.3; +6.2] | 0.555 |
| L1 → L2 | Recall đoạn chuẩn | 115 | +14.8 điểm % [+6.1; +23.5] | 0.001* |
| L1 → L2 | Trích dẫn đúng Điều | 107 | +13.9 điểm % [+4.9; +23.1] | 0.002* |
| L2 → L3 | Dữ kiện then chốt | 79 | -1.4 điểm % [-11.4; +8.8] | 0.759 |
| L2 → L3 | Recall đoạn chuẩn | 115 | +10.4 điểm % [+2.6; +18.3] | 0.014* |
| L2 → L3 | Trích dẫn đúng Điều | 107 | +8.2 điểm % [+1.9; +14.8] | 0.016* |
| L3 → L4 | Dữ kiện then chốt | 79 | +15.5 điểm % [+5.6; +25.9] | 0.002* |
| L3 → L4 | Recall đoạn chuẩn | 115 | -0.9 điểm % [-2.6; +0.0] | 0.728 |
| L3 → L4 | Trích dẫn đúng Điều | 107 | +2.3 điểm % [-3.3; +8.3] | 0.436 |
| L4 → L5 | Dữ kiện then chốt | 79 | +0.8 điểm % [-5.6; +7.3] | 0.810 |
| L4 → L5 | Recall đoạn chuẩn | 115 | +0.0 điểm % [+0.0; +0.0] | 1.000 |
| L4 → L5 | Trích dẫn đúng Điều | 107 | +1.6 điểm % [-2.8; +6.1] | 0.512 |
| L5 → L6 | Dữ kiện then chốt | 79 | +0.1 điểm % [-4.8; +5.1] | 0.943 |
| L5 → L6 | Recall đoạn chuẩn | 115 | +7.0 điểm % [+0.0; +13.9] | 0.056 |
| L5 → L6 | Trích dẫn đúng Điều | 107 | +3.7 điểm % [-1.5; +9.3] | 0.167 |
| L6 → L7 | Dữ kiện then chốt | 79 | -1.0 điểm % [-4.9; +3.0] | 0.628 |
| L6 → L7 | Recall đoạn chuẩn | 115 | -0.9 điểm % [-2.6; +0.0] | 0.747 |
| L6 → L7 | Trích dẫn đúng Điều | 107 | -0.5 điểm % [-5.1; +4.0] | 0.837 |
| L5 → L5-ft | Dữ kiện then chốt | 79 | -1.8 điểm % [-8.4; +4.9] | 0.607 |
| L5 → L5-ft | Recall đoạn chuẩn | 115 | +0.0 điểm % [+0.0; +0.0] | 1.000 |
| L5 → L5-ft | Trích dẫn đúng Điều | 107 | -5.3 điểm % [-12.3; +1.4] | 0.119 |

> `*` = p < 0,05 và khoảng tin cậy không chứa 0. Nhiều so sánh cùng lúc nên p chỉ mang tính tham khảo (chưa hiệu chỉnh đa so sánh).

---
*Số liệu trong file này được tính lại từ kết quả thô bằng `src/evaluation/metrics.py`; không chỉnh tay.*
