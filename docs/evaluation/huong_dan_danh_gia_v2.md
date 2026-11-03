# Hướng dẫn chạy đánh giá v2

Tất cả số trong chương đánh giá phải sinh ra từ `scripts/make_tables.py`, không gõ tay.

## 1. Chuẩn bị bộ test
```bash
python scripts/build_test_v2.py          # -> data/eval/test_v2.jsonl (76 câu thật, không commit)
```

## 2. Chạy 4 cấu hình (A/B/C/D)
> Bộ test đầy đủ = `test_v2.jsonl` (76 câu thật) + `test_v2_calc.jsonl` (40 câu tính toán): truyền `--test data/eval/test_v2.jsonl data/eval/test_v2_calc.jsonl`. Trên Colab dùng sẵn `notebooks/07_danh_gia_v2_a100.ipynb`.

Trên máy có Ollama và vector store (chậm: ≈1,5–2,5 phút/câu trên GTX 1650):
```bash
python scripts/run_eval.py --configs A B C D --out data/eval/raw_results_v2_gtx1650.jsonl --label gtx1650-q4
```
Trên A100 (Colab): dùng `notebooks/07_danh_gia_v2_a100.ipynb` (chạy backend và đo trong cùng phiên), hoặc chạy backend ở đó rồi từ máy bất kỳ:
```bash
python scripts/run_eval.py --base-url https://<địa-chỉ-backend> --configs A B C D \
    --out data/eval/raw_results_v2_a100.jsonl --label a100
```
- Có thể ngắt rồi chạy lại cùng lệnh: câu đã xong được bỏ qua, câu lỗi được chạy lại.
- Dòng đầu file là `_meta` (commit, phần cứng, hash bộ test, model, tham số).
- Đo độ trễ riêng trên GTX 1650: `--types "tính toán" --limit 20 --label gtx1650-latency` (mặc định có 1 câu khởi động).

### Ablation study (bóc dần từng thành phần)
Các mức `L0`…`L5` (thêm `-ft` để dùng model fine-tuned, ví dụ `L5-ft`):

| Mức | Thành phần |
|---|---|
| L0 | LLM thuần (không RAG, không Rule Engine, không Guard) |
| L1 | + RAG dense (embedding) |
| L2 | + Hybrid (dense + BM25, RRF) |
| L3 | + Reranker (bge-reranker-v2-m3; lần đầu tải ≈2 GB) |
| L4 | + Rule Engine (số liệu tính sẵn trong prompt) |
| L5 | + Rule Guard = hệ thống đầy đủ |

```bash
python scripts/run_eval.py --configs L0 L1 L2 L3 L4 L5 --out data/eval/raw_results_v2_ablation_base.jsonl --label a100-ablation-base
python scripts/run_eval.py --configs L5-ft L0-ft --out data/eval/raw_results_v2_ablation_ft.jsonl --label a100-ablation-ft
```
Cấu hình A/B/C/D vẫn như cũ (lưu ý A và C vẫn có Rule Engine; L0 mới là LLM thuần).
Công tắc truyền qua `options` của `rag_pipeline` / `/api/ask`: `hybrid`, `rerank`, `rule_engine`, `guard`.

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

## Thống kê trong bảng (`src/evaluation/stats.py`)
Mục 6 của `results_v2.md`: khoảng tin cậy 95% bootstrap theo câu. Mục 7: so sánh cặp (cùng bộ câu hỏi) giữa A→B, C→D, A→C, B→D
và giữa hai mức ablation liền kề, kèm p-value (chưa hiệu chỉnh đa so sánh). Có thêm `stats.mcnemar_exact` cho chỉ số đúng/sai.

## Thước đo (xác định, `src/evaluation/metrics.py`)
Đúng số liệu (theo `key_numbers`), nêu đúng Điều, bịa Điều, trúng chunk chuẩn, từ chối đúng/nhầm, LaTeX hợp lệ,
hành động Rule Guard, độ trễ p50/p90. LaTeX được bỏ trước khi so khớp nên `$$...$$` không làm lệch điểm.
BLEU/ROUGE/BERTScore chỉ là thước đo phụ.

## Giới hạn cần nêu trong báo cáo
- Đáp án chuẩn do AI soạn từ chunk; người dùng đã duyệt cả 76 câu của `test_v2` và 40 câu của `test_v2_calc` (2026-10-25, cột `reviewed_by_user`). Nên nêu rõ trong báo cáo: duyệt bởi một người, chưa có người thứ hai.
- Câu hỏi thật chưa ẩn danh hoàn toàn nên bộ test không công khai.
- Bộ test có ít câu tính toán; độ đúng tính toán xem thêm ở `scripts/eval_rule_engine.py` (64 ca).
