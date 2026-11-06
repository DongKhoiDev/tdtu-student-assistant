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

### Nghiên cứu cắt bỏ (ablation): thêm dần từng thành phần
Các cấu hình `L0`…`L7` (thêm `-ft` để dùng mô hình tinh chỉnh, ví dụ `L5-ft`). Tên thành phần trong luận văn: xem [mục 8 của kế hoạch](../ke_hoach.md#8-thuật-ngữ).

| Cấu hình | Thành phần (tên trong code) |
|---|---|
| L0 | Chỉ LLM (không truy xuất, không mô-đun luật, không kiểm chứng) |
| L1 | + Truy xuất vector dày (embedding) |
| L2 | + Truy xuất lai (dense + BM25, RRF) |
| L3 | + Xếp hạng lại bằng cross-encoder (bge-reranker-v2-m3; lần đầu tải ≈2 GB) |
| L4 | + Mô-đun suy luận dựa trên luật (`rule_engine`; kết quả tính sẵn đưa vào prompt) |
| L5 | + Kiểm chứng kết luận bằng luật (`guard`; hệ thống cơ sở, = A/B/C/D) |
| L6 | + Bộ đánh giá truy xuất (`grader`; chấm 15 đoạn, giữ ≤ 5) + viết lại truy vấn 1 lần khi không đủ căn cứ + chỉ dẫn theo chủ đề (`topic_rules`) |
| L7 | + Tự kiểm chứng câu trả lời tra cứu (`reflection`; sai thì sinh lại 1 lần) = hệ thống đề xuất |

```bash
python scripts/run_eval.py --configs L0 L1 L2 L3 L4 L5 L6 L7 --out data/eval/raw_results_v2_ablation_base.jsonl --label a100-ablation-base
python scripts/run_eval.py --configs L5-ft L0-ft --out data/eval/raw_results_v2_ablation_ft.jsonl --label a100-ablation-ft
```
Cấu hình A/B/C/D vẫn như cũ (lưu ý A và C vẫn có mô-đun luật; L0 mới là chỉ LLM).
Công tắc truyền qua `options` của `rag_pipeline` / `/api/ask`: `hybrid`, `rerank`, `rule_engine`, `guard`, `grader`,
`reflection`, `topic_rules`. Ba công tắc cuối mặc định tắt (giao diện demo không đổi), chỉ bật ở L6/L7.

**Đo bộ đánh giá truy xuất và bước tự kiểm chứng.** Mỗi dòng kết quả của L6/L7 có thêm `grader` (`verdict`, `labels`, `candidates`, `kept`,
`rounds`, `rewritten_query`) và `reflection` (`passed`, `critique`, `rewritten`, `draft`). `make_tables.py` tự thêm bảng
"Doc Grader và tự kiểm tra" ở mục 5: số câu theo từng quyết định, tỉ lệ viết lại truy vấn, precision của các đoạn giữ lại
và recall theo đoạn chuẩn (chỉ tính trên các ứng viên đã đưa vào bộ đánh giá, nên tách được lỗi đánh giá khỏi lỗi truy xuất),
tỉ lệ tự kiểm chứng phải sinh lại. Mục 7 có so sánh cặp L5 → L6 → L7. Độ trễ của các bước nằm trong `timings_ms`
(`retrieval_ms` gồm cả chấm và truy xuất lại; `reflection_ms`).

Chỉnh prompt của bộ đánh giá truy xuất trên **tập phát triển**, không trên tập kiểm tra:
```bash
python scripts/run_eval.py --test data/eval/dev.jsonl --configs L5 L6 L7 --out data/eval/raw_results_dev.jsonl --label dev
python scripts/make_tables.py --raw data/eval/raw_results_dev.jsonl --out docs/evaluation/dev
```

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
Độ chính xác dữ kiện then chốt (theo `key_numbers`), độ chính xác trích dẫn Điều, tỷ lệ trích dẫn ảo, recall theo đoạn chuẩn, độ chính xác từ chối, LaTeX hợp lệ,
hành động của bước kiểm chứng bằng luật, độ trễ p50/p90. LaTeX được bỏ trước khi so khớp nên `$$...$$` không làm lệch điểm.
BLEU/ROUGE/BERTScore chỉ là thước đo phụ.

## Giới hạn cần nêu trong báo cáo
- Đáp án chuẩn do AI soạn từ chunk; người dùng đã duyệt cả 76 câu của `test_v2` và 40 câu của `test_v2_calc` (2026-10-25, cột `reviewed_by_user`). Nên nêu rõ trong báo cáo: duyệt bởi một người, chưa có người thứ hai.
- Câu hỏi thật chưa ẩn danh hoàn toàn nên bộ test không công khai.
- Bộ test có ít câu tính toán; độ đúng tính toán xem thêm ở `scripts/eval_rule_engine.py` (64 ca).
