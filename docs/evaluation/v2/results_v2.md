# Kết quả đánh giá v2 (sinh tự động bởi `scripts/make_tables.py`)

- **Lần chạy** 2026-11-03T04:37:31 · nhãn `a100` · chế độ `http:http://127.0.0.1:8000` · commit `9a2b5ae` (có thay đổi chưa commit)
  - Bộ test `test_v2.jsonl + test_v2_calc.jsonl` (sha256 `f0abf755b10c7a00+a8ef3ef7bde32a79`) · top_k=5 · temperature=0.3
  - Model: `qwen2.5:7b` / fine-tuned `qwen2.5-tdtu` · num_ctx=4096 · max_new_tokens=512
  - Phần cứng: GPU ['NVIDIA A100-SXM4-40GB, 40960 MiB'], RAM 89.6 GB, Linux-6.6.159+-x86_64-with-glibc2.39
- **Lần chạy** 2026-10-25T16:39:38 · nhãn `a100-ablation-base` · chế độ `http:http://127.0.0.1:8000` · commit `adfeecf` (có thay đổi chưa commit)
  - Bộ test `test_v2.jsonl + test_v2_calc.jsonl` (sha256 `f0abf755b10c7a00+a8ef3ef7bde32a79`) · top_k=5 · temperature=0.3
  - Model: `qwen2.5:7b` / fine-tuned `qwen2.5-tdtu` · num_ctx=4096 · max_new_tokens=512
  - Phần cứng: GPU ['NVIDIA A100-SXM4-40GB, 40960 MiB'], RAM 89.6 GB, Linux-6.6.122+-x86_64-with-glibc2.39
- **Lần chạy** 2026-11-03T04:58:06 · nhãn `a100-ablation-ft` · chế độ `http:http://127.0.0.1:8000` · commit `9a2b5ae` (có thay đổi chưa commit)
  - Bộ test `test_v2.jsonl + test_v2_calc.jsonl` (sha256 `f0abf755b10c7a00+a8ef3ef7bde32a79`) · top_k=5 · temperature=0.3
  - Model: `qwen2.5:7b` / fine-tuned `qwen2.5-tdtu` · num_ctx=4096 · max_new_tokens=512
  - Phần cứng: GPU ['NVIDIA A100-SXM4-40GB, 40960 MiB'], RAM 89.6 GB, Linux-6.6.159+-x86_64-with-glibc2.39

## 1. Thước đo xác định theo cấu hình A/B/C/D

| Cấu hình | Số câu | Có trả lời | Đúng số liệu | Nêu đúng Điều | Bịa Điều | Trúng chunk chuẩn | Từ chối đúng | Từ chối nhầm | LaTeX hợp lệ | p50 (ms) | p90 (ms) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A · Base, không RAG | 116 | 100.0% | 70.4% | 39.8% | 9.5% | 0.0% | 50.0% | 5.4% | 100.0% | 1997 | 3475 |
| B · Base + RAG | 116 | 100.0% | 73.4% | 66.1% | 10.3% | 71.2% | 50.0% | 10.8% | 100.0% | 3293 | 4825 |
| C · Fine-tuned, không RAG | 116 | 100.0% | 55.9% | 41.2% | 17.2% | 0.0% | 25.0% | 5.4% | 100.0% | 1622 | 2571 |
| D · Fine-tuned + RAG | 116 | 100.0% | 61.1% | 67.7% | 12.9% | 71.2% | 25.0% | 9.7% | 100.0% | 2349 | 3314 |

## 2. Theo loại câu hỏi

### Đúng số liệu (câu tra cứu/tính toán)

| Loại câu | A | B | C | D |
|---|---|---|---|---|
| mơ hồ | – (n=5) | – (n=5) | – (n=5) | – (n=5) |
| ngoài phạm vi | – (n=4) | – (n=4) | – (n=4) | – (n=4) |
| thủ tục | – (n=8) | – (n=8) | – (n=8) | – (n=8) |
| tra cứu | 44.7% (n=53) | 53.9% (n=53) | 19.2% (n=53) | 31.3% (n=53) |
| tính toán | 94.6% (n=46) | 91.9% (n=46) | 90.5% (n=46) | 89.2% (n=46) |

### Trúng chunk chuẩn

| Loại câu | A | B | C | D |
|---|---|---|---|---|
| mơ hồ | 0.0% (n=5) | 40.0% (n=5) | 0.0% (n=5) | 40.0% (n=5) |
| ngoài phạm vi | – (n=4) | – (n=4) | – (n=4) | – (n=4) |
| thủ tục | 0.0% (n=8) | 42.9% (n=8) | 0.0% (n=8) | 42.9% (n=8) |
| tra cứu | 0.0% (n=53) | 79.2% (n=53) | 0.0% (n=53) | 79.2% (n=53) |
| tính toán | 0.0% (n=46) | 69.6% (n=46) | 0.0% (n=46) | 69.6% (n=46) |

### Từ chối đúng (câu ngoài phạm vi)

| Loại câu | A | B | C | D |
|---|---|---|---|---|
| mơ hồ | – (n=5) | – (n=5) | – (n=5) | – (n=5) |
| ngoài phạm vi | 50.0% (n=4) | 50.0% (n=4) | 25.0% (n=4) | 25.0% (n=4) |
| thủ tục | – (n=8) | – (n=8) | – (n=8) | – (n=8) |
| tra cứu | – (n=53) | – (n=53) | – (n=53) | – (n=53) |
| tính toán | – (n=46) | – (n=46) | – (n=46) | – (n=46) |

### Từ chối nhầm (câu có đáp án)

| Loại câu | A | B | C | D |
|---|---|---|---|---|
| mơ hồ | 0.0% (n=5) | 0.0% (n=5) | 50.0% (n=5) | 50.0% (n=5) |
| ngoài phạm vi | – (n=4) | – (n=4) | – (n=4) | – (n=4) |
| thủ tục | 42.9% (n=8) | 57.1% (n=8) | 0.0% (n=8) | 14.3% (n=8) |
| tra cứu | 5.1% (n=53) | 12.8% (n=53) | 7.7% (n=53) | 10.3% (n=53) |
| tính toán | 0.0% (n=46) | 2.2% (n=46) | 2.2% (n=46) | 6.7% (n=46) |

## 3. Hành động của Rule Guard (chỉ câu có Rule Engine)

| Cấu hình | keep | append | replace | Tỉ lệ can thiệp |
|---|---|---|---|---|
| A · Base, không RAG | 58 | 1 | 2 | 4.9% |
| B · Base + RAG | 58 | 1 | 2 | 4.9% |
| C · Fine-tuned, không RAG | 60 | 1 | 0 | 1.6% |
| D · Fine-tuned + RAG | 61 | 0 | 0 | 0.0% |

## 4. LLM-as-judge (thang 1–5)

| Cấu hình | Số câu | Đúng | Trung thực | Đầy đủ | Bịa thông tin | Từ chối phù hợp |
|---|---|---|---|---|---|---|
| A · Base, không RAG | 116 | 3.466 | 3.612 | 3.431 | 55.2% | 100.0% |
| B · Base + RAG | 116 | 3.483 | 3.716 | 3.466 | 56.0% | 75.0% |
| C · Fine-tuned, không RAG | 116 | 2.983 | 3.034 | 2.853 | 62.9% | 75.0% |
| D · Fine-tuned + RAG | 116 | 3.164 | 3.328 | 3.086 | 61.2% | 100.0% |

## 5. Ablation: thêm dần từng thành phần

| Mức | Số câu | Có trả lời | Đúng số liệu | Nêu đúng Điều | Bịa Điều | Trúng chunk chuẩn | Từ chối đúng | Từ chối nhầm | LaTeX hợp lệ | p50 (ms) | p90 (ms) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| L0 · LLM thuần | 116 | 100.0% | 42.3% | 0.0% | 0.0% | 0.0% | 0.0% | 3.2% | 100.0% | 1639 | 2929 |
| L1 · + RAG dense | 116 | 100.0% | 54.1% | 44.4% | 14.7% | 54.0% | 25.0% | 14.0% | 100.0% | 2685 | 4249 |
| L2 · + Hybrid BM25 | 116 | 100.0% | 56.5% | 55.9% | 7.8% | 63.1% | 50.0% | 8.6% | 98.3% | 2773 | 4171 |
| L3 · + Reranker | 116 | 100.0% | 57.4% | 56.9% | 4.3% | 72.1% | 25.0% | 5.4% | 100.0% | 3275 | 4985 |
| L4 · + Rule Engine | 116 | 100.0% | 75.7% | 69.9% | 11.2% | 71.2% | 50.0% | 7.5% | 99.1% | 3337 | 4475 |
| L5 · + Rule Guard (đầy đủ) | 116 | 100.0% | 74.4% | 67.1% | 12.1% | 71.2% | 50.0% | 10.8% | 100.0% | 3379 | 4364 |
| L0 · LLM thuần · fine-tuned | 116 | 100.0% | 14.8% | 3.8% | 22.4% | 0.0% | 0.0% | 2.1% | 100.0% | 874 | 1538 |
| L5 · + Rule Guard (đầy đủ) · fine-tuned | 116 | 100.0% | 63.0% | 64.8% | 15.5% | 71.2% | 25.0% | 8.6% | 100.0% | 2300 | 3400 |

## 6. Khoảng tin cậy 95% (bootstrap theo câu, 5000 lần)

| Cấu hình | Đúng số liệu | Nêu đúng Điều | Trúng chunk chuẩn | Bịa Điều |
|---|---|---|---|---|
| A · Base, không RAG | 70.4% [61.1; 79.0] | 39.8% [31.0; 49.0] | 0.0% [0.0; 0.0] | 9.5% [4.3; 15.5] |
| B · Base + RAG | 73.4% [64.3; 81.8] | 66.1% [57.8; 74.3] | 71.2% [63.1; 79.3] | 10.3% [5.2; 16.4] |
| C · Fine-tuned, không RAG | 55.9% [45.4; 66.0] | 41.2% [32.1; 50.2] | 0.0% [0.0; 0.0] | 17.2% [10.3; 24.1] |
| D · Fine-tuned + RAG | 61.0% [50.6; 71.0] | 67.7% [59.5; 76.0] | 71.2% [63.1; 79.3] | 12.9% [6.9; 19.8] |
| L0 · LLM thuần | 42.3% [32.1; 52.3] | 0.0% [0.0; 0.0] | 0.0% [0.0; 0.0] | 0.0% [0.0; 0.0] |
| L1 · + RAG dense | 54.1% [44.9; 63.6] | 44.4% [35.7; 53.2] | 54.1% [44.1; 63.1] | 14.7% [8.6; 21.6] |
| L2 · + Hybrid BM25 | 56.6% [46.8; 65.8] | 55.9% [47.3; 64.6] | 63.1% [54.1; 72.1] | 7.8% [3.4; 12.9] |
| L3 · + Reranker | 57.4% [47.2; 67.4] | 56.9% [48.6; 65.4] | 72.1% [64.0; 80.2] | 4.3% [0.9; 8.6] |
| L4 · + Rule Engine | 75.7% [67.1; 84.1] | 69.9% [61.8; 77.6] | 71.2% [63.1; 79.3] | 11.2% [6.0; 17.2] |
| L5 · + Rule Guard (đầy đủ) | 74.4% [65.7; 82.8] | 67.1% [59.0; 75.2] | 71.2% [63.1; 79.3] | 12.1% [6.9; 18.1] |
| L0 · LLM thuần · fine-tuned | 14.8% [7.7; 23.2] | 3.8% [1.0; 7.6] | 0.0% [0.0; 0.0] | 22.4% [14.7; 30.2] |
| L5 · + Rule Guard (đầy đủ) · fine-tuned | 63.0% [52.6; 73.1] | 64.8% [56.2; 73.2] | 71.2% [63.1; 79.3] | 15.5% [9.5; 22.4] |

> Mỗi ô: trung bình [cận dưới; cận trên]. Bộ test nhỏ nên khoảng tin cậy rộng; chênh lệch nhỏ hơn bề rộng này không kết luận được.

## 7. So sánh cặp giữa các cấu hình (cùng bộ câu hỏi, hiệu = vế sau − vế trước)

| So sánh | Chỉ số | Số câu chung | Hiệu [KTC 95%] | p |
|---|---|---|---|---|
| A → B | Đúng số liệu | 72 | +3.1 điểm % [-6.2; +12.0] | 0.494 |
| A → B | Trúng chunk chuẩn | 111 | +71.2 điểm % [+63.1; +79.3] | 0.000* |
| A → B | Nêu đúng Điều | 105 | +26.3 điểm % [+17.5; +35.1] | 0.000* |
| A → B | Judge: đúng (1–5) | 116 | +0.0 [-0.2; +0.2] | 0.912 |
| C → D | Đúng số liệu | 72 | +5.2 điểm % [-2.6; +13.1] | 0.183 |
| C → D | Trúng chunk chuẩn | 111 | +71.2 điểm % [+63.1; +79.3] | 0.000* |
| C → D | Nêu đúng Điều | 105 | +26.5 điểm % [+18.7; +34.6] | 0.000* |
| C → D | Judge: đúng (1–5) | 116 | +0.2 [-0.0; +0.4] | 0.068 |
| A → C | Đúng số liệu | 72 | -14.5 điểm % [-22.8; -6.6] | 0.000* |
| A → C | Trúng chunk chuẩn | 111 | +0.0 điểm % [+0.0; +0.0] | 1.000 |
| A → C | Nêu đúng Điều | 105 | +1.4 điểm % [-2.9; +5.7] | 0.614 |
| A → C | Judge: đúng (1–5) | 116 | -0.5 [-0.7; -0.3] | 0.000* |
| B → D | Đúng số liệu | 72 | -12.4 điểm % [-21.2; -4.3] | 0.003* |
| B → D | Trúng chunk chuẩn | 111 | +0.0 điểm % [+0.0; +0.0] | 1.000 |
| B → D | Nêu đúng Điều | 105 | +1.6 điểm % [-5.9; +9.2] | 0.680 |
| B → D | Judge: đúng (1–5) | 116 | -0.3 [-0.5; -0.1] | 0.003* |
| L0 → L1 | Đúng số liệu | 72 | +11.8 điểm % [-0.3; +23.3] | 0.056 |
| L0 → L1 | Trúng chunk chuẩn | 111 | +54.1 điểm % [+45.0; +63.1] | 0.000* |
| L0 → L1 | Nêu đúng Điều | 105 | +44.4 điểm % [+35.9; +53.0] | 0.000* |
| L1 → L2 | Đúng số liệu | 72 | +2.5 điểm % [-7.6; +12.6] | 0.658 |
| L1 → L2 | Trúng chunk chuẩn | 111 | +9.0 điểm % [+0.9; +17.1] | 0.032* |
| L1 → L2 | Nêu đúng Điều | 105 | +11.4 điểm % [+1.0; +22.9] | 0.042* |
| L2 → L3 | Đúng số liệu | 72 | +0.9 điểm % [-9.6; +11.5] | 0.872 |
| L2 → L3 | Trúng chunk chuẩn | 111 | +9.0 điểm % [+3.6; +15.3] | 0.004* |
| L2 → L3 | Nêu đúng Điều | 105 | +1.0 điểm % [-7.3; +9.2] | 0.824 |
| L3 → L4 | Đúng số liệu | 72 | +18.3 điểm % [+7.5; +29.3] | 0.000* |
| L3 → L4 | Trúng chunk chuẩn | 111 | -0.9 điểm % [-2.7; +0.0] | 0.716 |
| L3 → L4 | Nêu đúng Điều | 105 | +13.0 điểm % [+5.2; +21.0] | 0.001* |
| L4 → L5 | Đúng số liệu | 72 | -1.3 điểm % [-7.1; +4.0] | 0.625 |
| L4 → L5 | Trúng chunk chuẩn | 111 | +0.0 điểm % [+0.0; +0.0] | 1.000 |
| L4 → L5 | Nêu đúng Điều | 105 | -2.8 điểm % [-8.3; +2.2] | 0.298 |
| L5 → L5-ft | Đúng số liệu | 72 | -11.4 điểm % [-19.7; -3.1] | 0.008* |
| L5 → L5-ft | Trúng chunk chuẩn | 111 | +0.0 điểm % [+0.0; +0.0] | 1.000 |
| L5 → L5-ft | Nêu đúng Điều | 105 | -2.3 điểm % [-9.5; +4.8] | 0.546 |

> `*` = p < 0,05 và khoảng tin cậy không chứa 0. Nhiều so sánh cùng lúc nên p chỉ mang tính tham khảo (chưa hiệu chỉnh đa so sánh).

---
*Số liệu trong file này được tính lại từ kết quả thô bằng `src/evaluation/metrics.py`; không chỉnh tay.*
