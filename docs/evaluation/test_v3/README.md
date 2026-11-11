# Lần thực nghiệm cuối trên tập kiểm tra giữ kín v3

Chạy một lần duy nhất ngày 11/11/2026 bằng `notebooks/12_test_v3_cuoi_a100.ipynb` trên GPU A100 40 GB, commit `17b5db7`. Tập kiểm tra: 75 câu hỏi thật của sinh viên (`test_v3.jsonl`, sha256 `b8c67762feeb403e`, xem [`../split_v3.md`](../split_v3.md)) và 40 câu tính toán (`test_v2_calc.jsonl`), tổng 115 câu. Nội dung câu hỏi không commit; các file ở đây chỉ chứa số liệu tổng hợp và `question_id`.

Trường `git_dirty: true` trong các bảng là do notebook đổi `ollama_model` trong `configs/config.yaml` để chạy từng mô hình nền; mã nguồn không đổi.

| File | Nội dung |
|---|---|
| [`qwen2.5_7b/results_v2.md`](qwen2.5_7b/results_v2.md) | RQ1 và RQ3: L0–L7, L0-ft, L5-ft, L7-ft; khoảng tin cậy bootstrap, so sánh cặp |
| [`qwen2.5_3b/`](qwen2.5_3b/results_v2.md), [`llama3.1_8b/`](llama3.1_8b/results_v2.md) | RQ2: L0, L5, L7 với mô hình nền khác |
| [`judge_summary.md`](judge_summary.md) | Chấm mù 4 hệ L7 (Opus, rubric v2), so sánh cặp với L7 |
| [`error_analysis_tables.md`](error_analysis_tables.md) | Phân tích lỗi L0/L5/L7 và bản tinh chỉnh |

Sinh lại:

```bash
python scripts/make_tables.py --raw data/eval/raw_results_test_v3_qwen2.5_7b.jsonl --out docs/evaluation/test_v3/qwen2.5_7b
python scripts/judge_summary.py --judged data/eval/judged_test_v3.jsonl --ref L7 --configs L7 L7-ft L7@qwen3b L7@llama8b --out docs/evaluation/test_v3/judge_summary.md
python scripts/analyze_errors.py --raw data/eval/raw_results_test_v3_qwen2.5_7b.jsonl --judged data/eval/judged_test_v3.jsonl \
  --configs L0 L5 L7 L0-ft L5-ft L7-ft --pair L7 L7-ft --title "tập kiểm tra giữ kín v3" \
  --test-files "data/eval/test_v3.jsonl, test_v2_calc.jsonl" --out docs/evaluation/test_v3/error_analysis_tables.md
```

## Kết quả chính

**RQ1 (nghiên cứu cắt bỏ, Qwen2.5-7B).** Các bước có ý nghĩa thống kê (p < 0,05, khoảng tin cậy không chứa 0): truy xuất dày L0→L1 (dữ kiện then chốt +14,7 điểm %), truy xuất lai L1→L2 và xếp hạng lại L2→L3 (recall đoạn chuẩn +14,8 và +10,4 điểm %, độ chính xác trích dẫn +13,9 và +8,2), mô-đun luật L3→L4 (dữ kiện then chốt +15,5 điểm %, p = 0,002). Bộ đánh giá truy xuất L5→L6 tăng recall đoạn chuẩn 7,0 điểm % (p = 0,056) và giảm từ chối nhầm từ 16,2% xuống 8,1%. Tự kiểm chứng L6→L7 không đổi kết quả.

**RQ2 (mô hình nền).** Ở L7, Qwen2.5-7B có điểm đúng 3,25; Qwen2.5-3B 2,90 (kém có ý nghĩa, p = 0,001); Llama-3.1-8B 2,98 (p = 0,076). Với Qwen2.5-3B, bộ đánh giá truy xuất trả JSON không hợp lệ ở 110/115 câu nên trên thực tế không hoạt động: bước này cần mô hình đủ lớn để theo đúng định dạng.

**RQ3 (tinh chỉnh RAFT, bản r15).** L7-ft so với L7: điểm đúng 3,51 so với 3,25 (hơn 36 / bằng 62 / kém 17 câu, p = 0,013, hiệu +0,26 [0,08; 0,44]); tỉ lệ câu có nội dung bịa theo giám khảo 25% so với 43%; trích dẫn ảo theo bộ đo tự động 4,3% so với 12,2%. Đổi lại, từ chối nhầm tăng từ 9,1% lên 22,2%. Không có truy xuất (L0-ft), bản tinh chỉnh đạt 12,9% dữ kiện then chốt, thấp hơn mô hình gốc (34,9%): mô hình học cách dùng tài liệu được đưa vào, không ghi nhớ đáp án.

**Câu tính toán.** Cả bốn hệ L7 đạt điểm đúng 4,45–4,80 nhờ mô-đun luật; khác biệt giữa các hệ nằm ở 75 câu hỏi thật.

## Phân tích lỗi

Số liệu lấy từ [`error_analysis_tables.md`](error_analysis_tables.md) và [`judge_summary.md`](judge_summary.md).

1. **Lỗi chủ yếu ở bước sinh câu trả lời.** Với câu tra cứu và thủ tục, L7 truy xuất trúng đoạn chuẩn ở 54 câu nhưng chỉ 12 câu đạt điểm đúng từ 4 trở lên (trung bình 2,63); L7-ft trúng 55 câu, 14 câu đạt từ 4 (trung bình 2,91). Truy xuất trượt chỉ ở 10–11 câu.
2. **Tinh chỉnh giảm bịa ở chính các câu đã truy xuất trúng.** Giám khảo gắn cờ bịa ở 33/54 câu trúng của L7 và 17/55 câu trúng của L7-ft.
3. **Từ chối nhầm của bản tinh chỉnh phần lớn xảy ra khi đã có tài liệu.** Đếm theo bộ nhận diện câu từ chối (`metrics.is_refusal`), L7-ft từ chối hoặc báo thiếu thông tin ở 25/109 câu có đáp án (L7: 11/109), trong đó 17 câu đã truy xuất trúng đoạn chuẩn. Nhiều câu trong số này là trả lời một phần kèm câu "quy chế không nêu": điểm đúng trung bình của 25 câu là 2,48, 14 câu đạt từ 3 trở lên. Bộ đánh giá truy xuất giảm từ chối nhầm với mô hình gốc (L5 19 câu → L7 11 câu) nhưng không giảm với bản tinh chỉnh (L5-ft 24 → L7-ft 25).
4. **Truy xuất trượt (L7): 23/115 câu có đoạn chuẩn**, gồm sai văn bản 10, đúng văn bản sai Điều 9, đúng Điều sai Khoản 4.
5. **Mô-đun luật kích hoạt ở 7/73 câu không phải tính toán**; bước kiểm chứng bằng luật giữ nguyên câu trả lời ở cả 7 câu nên không làm sai kết quả.
6. **Lộ nhãn nội bộ** "THAM SỐ CHƯA CHẮC CHẮN" ở 3/115 câu trả lời của L7, 0 ở L7-ft. Hậu xử lý chỉ bỏ nhãn có ngoặc vuông; giao diện demo ẩn thêm dạng không ngoặc.
7. **Tự kiểm chứng** sinh lại câu trả lời ở 20/56 câu được kiểm tra (L7) và 13/44 (L7-ft). Các câu bị sinh lại có điểm đúng thấp (1,90 và 2,54), nhưng đây là nhóm đã bị đánh giá có vấn đề nên không suy ra được tác dụng của bước này; nghiên cứu cắt bỏ L6→L7 cho thấy kết quả không đổi.

Hai dạng lỗi khác quan sát được khi chạy thử demo (ngoài tập kiểm tra, chỉ để mô tả): bảng trong PDF bị trích thành chuỗi chữ liền (bảng xét học bổng) khiến mô hình đọc sai điều kiện, và bước tự kiểm chứng không sửa được vì dựa trên cùng ngữ cảnh; mô-đun luật đòi đủ điểm trung bình tích lũy rồi mới kết luận về hạ bậc tốt nghiệp, kể cả khi không điều kiện hạ bậc nào thỏa.
