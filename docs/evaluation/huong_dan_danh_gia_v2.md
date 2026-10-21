# Hướng dẫn chạy đánh giá v2

Tất cả số trong chương đánh giá phải sinh ra từ `scripts/make_tables.py`, không gõ tay.

## 1. Chuẩn bị bộ test
```bash
python scripts/build_test_v2.py          # -> data/eval/test_v2.jsonl (76 câu thật, không commit)
```

## 2. Chạy 4 cấu hình (A/B/C/D)
Trên máy có Ollama và vector store (chậm: ≈1,5–2,5 phút/câu trên GTX 1650):
```bash
python scripts/run_eval.py --configs A B C D --out data/eval/raw_results_v2_gtx1650.jsonl --label gtx1650-q4
```
Trên A100 (Colab): chạy backend bằng `notebooks/colab_gpu_server.ipynb`, rồi từ máy bất kỳ:
```bash
python scripts/run_eval.py --base-url https://<địa-chỉ-backend> --configs A B C D \
    --out data/eval/raw_results_v2_a100.jsonl --label a100
```
- Có thể ngắt rồi chạy lại cùng lệnh: câu đã xong được bỏ qua, câu lỗi được chạy lại.
- Dòng đầu file là `_meta` (commit, phần cứng, hash bộ test, model, tham số).
- Đo độ trễ riêng trên GTX 1650: `--types "tính toán" --limit 20 --label gtx1650-latency` (mặc định có 1 câu khởi động).

## 3. Chấm bằng LLM-as-judge (A100)
```bash
# phục vụ Qwen2.5-32B-Instruct-AWQ bằng vLLM (cổng 8001), sau đó:
python scripts/run_judge.py --raw data/eval/raw_results_v2_a100.jsonl --out data/eval/judged_v2_a100.jsonl \
    --backend openai --base-url http://localhost:8001 --model Qwen/Qwen2.5-32B-Instruct-AWQ
# xuất 50 dòng để người chấm tay (điền 3 cột điểm 1–5), rồi tính κ có trọng số:
python scripts/run_judge.py --raw data/eval/raw_results_v2_a100.jsonl --export-human data/eval/human_sheet.csv --n-human 50
python scripts/run_judge.py --raw data/eval/raw_results_v2_a100.jsonl --out data/eval/judged_v2_a100.jsonl --kappa data/eval/human_sheet.csv
```

## 4. Sinh bảng
```bash
python scripts/make_tables.py --raw data/eval/raw_results_v2_*.jsonl --judged data/eval/judged_v2_a100.jsonl --out docs/evaluation/v2
```

## Thước đo (xác định, `src/evaluation/metrics.py`)
Đúng số liệu (theo `key_numbers`), nêu đúng Điều, bịa Điều, trúng chunk chuẩn, từ chối đúng/nhầm, LaTeX hợp lệ,
hành động Rule Guard, độ trễ p50/p90. LaTeX được bỏ trước khi so khớp nên `$$...$$` không làm lệch điểm.
BLEU/ROUGE/BERTScore chỉ là thước đo phụ.

## Giới hạn cần nêu trong báo cáo
- Đáp án chuẩn do AI soạn từ chunk, người duyệt mới xem 10 câu (cột `reviewed_by_user`).
- Câu hỏi thật chưa ẩn danh hoàn toàn nên bộ test không công khai.
- Bộ test có ít câu tính toán; độ đúng tính toán xem thêm ở `scripts/eval_rule_engine.py` (64 ca).
