# Phân tích lỗi đánh giá v2 (P3.6)

Dữ liệu: lượt đo A100 ngày 03/11/2026 (commit `9a2b5ae`), 116 câu (76 câu thật của sinh viên + 40 câu tính toán), judge Qwen2.5-32B-AWQ (κ với người chấm: 0,81 / 0,70 / 0,82). Mọi con số dưới đây lấy từ [`error_analysis_tables.md`](error_analysis_tables.md), sinh bằng:

```bash
python scripts/analyze_errors.py
```

Ví dụ chỉ ghi `question_id` và trích ngắn câu trả lời của model; nội dung câu hỏi nằm trong `data/eval/test_v2*.jsonl` (không commit).

## Tóm tắt

1. **Lỗi chủ yếu nằm ở bước sinh câu trả lời, không phải truy xuất.** Với 45 câu tra cứu/thủ tục mà B đã truy xuất trúng đoạn chuẩn, judge chỉ chấm "đúng" (≥ 4/5) 8 câu; 34 câu ở mức 3 (đúng một phần). Judge gắn cờ "bịa" ở 36/45 câu trúng truy xuất, gần bằng tỉ lệ ở câu trượt (10/16). Nghĩa là có đúng ngữ cảnh rồi model vẫn trả lời lệch hoặc thêm thông tin ngoài ngữ cảnh.
2. **Fine-tuned v2 kém base chủ yếu ở câu tra cứu.** Câu tính toán gần như ngang nhau nhờ Rule Engine (số liệu: B hơn 2, D hơn 1, bằng 34). Câu tra cứu: B đúng số liệu hơn D ở 19 câu, D hơn B 5 câu; judge chấm B hơn 22, D hơn 5. Khi truy xuất trúng, D trả lời sai hẳn (1/5) 14/45 câu, B chỉ 3/45.
3. **Nguyên nhân gốc của D là dữ liệu fine-tune.** 1.062 mẫu tra cứu đều là câu hỏi tổng quát kiểu văn viết ("Quy định … ra sao?"), câu trả lời là bản tóm tắt điều khoản; chỉ 30 mẫu có phần **Số liệu**, 578 mẫu không nêu số Điều. Bộ test là câu hỏi tình huống, văn nói. Model học cách *tóm tắt quy định liên quan* thay vì *trả lời câu được hỏi*.
4. **Truy xuất trượt 32/111 câu**, phần lớn là đúng văn bản nhưng sai Điều (17), sai văn bản (8), đúng Điều sai Khoản (7). 12/17 câu "sai Điều" là câu tính toán, nơi Rule Engine vẫn tính đúng nên ít ảnh hưởng.
5. **Có ba lỗi kỹ thuật sửa được ngay:** Rule Engine kích hoạt ở 16/70 câu không phải tính toán; chữ `None` và nhãn `[THAM SỐ CHƯA CHẮC CHẮN]` lọt ra câu trả lời; model lẫn chữ Trung Quốc ở 3–6 câu mỗi cấu hình.

## 1. Truy xuất hay sinh câu trả lời

| Cấu hình | Chunk chuẩn | Số câu | TB đúng (1–5) | Số câu ≥ 4 | Judge gắn "bịa" |
|---|---|---|---|---|---|
| B | trúng | 45 | 3,09 | 8 | 36 |
| B | trượt | 16 | 2,38 | 0 | 10 |
| D | trúng | 45 | 2,44 | 3 | 40 |
| D | trượt | 16 | 1,75 | 0 | 14 |

Cải thiện truy xuất chỉ chạm tới 16 câu trượt; 37 câu trúng mà vẫn chưa đúng hẳn của B là phần lớn hơn. Ưu tiên vì vậy là bước sinh câu trả lời (prompt, model, dữ liệu fine-tune), sau đó mới tới retrieval (P5).

Người chấm tay cũng thấy câu tra cứu yếu ở mọi cấu hình: trên mẫu 50 câu, điểm "đúng" trung bình của câu tra cứu/thủ tục là A 1,67 · B 2,29 · C 1,50 · D 2,20 (mỗi ô 5–7 câu, chỉ để tham khảo).

## 2. Vì sao D kém B ở câu tra cứu

Đọc 19 câu B đúng số liệu hơn D, có bốn dạng lặp lại:

| Dạng | Biểu hiện ở D | Ví dụ |
|---|---|---|
| Tóm tắt điều khoản thay vì trả lời | "Kết luận" là đoạn quy định liên quan, không trả lời câu hỏi có/không hay con số được hỏi | `rq_R023` hỏi 4,95 có làm tròn lên 5 không: D liệt kê bảng xếp loại học lực; `rq_R311`: D chép công thức tính ĐTB, không nói 7,995 thành bao nhiêu; `rq_R018`, `rq_R284`, `rq_R075` |
| Bịa số hoặc quy định | Đưa ra ngưỡng, tỉ lệ không có trong ngữ cảnh | `rq_R276`: "điểm rèn luyện toàn khóa phải từ 80 đến dưới 90"; `rq_R270`: "tỷ trọng 40%"; `rq_R443`: "loại Khá trở lên được cấp thêm thời gian"; `rq_R042`: "Điểm B (7,0 - 8,0)" |
| Bỏ phần Số liệu | Câu trả lời chỉ có Kết luận + Căn cứ nên mất các con số đáp án chuẩn cần | `rq_R018`, `rq_R075`, `rq_R284`, `rq_R307` |
| Căn cứ mơ hồ | Ghi tên văn bản mà không có số Điều | `rq_R098` "Quy định Chương trình rèn luyện … mục III"; `rq_R955` "Quy định đào tạo Tiếng Anh chương trình chất lượng cao" |

Cả bốn dạng khớp với đặc điểm dữ liệu train (mục 6 của bảng tự động): mẫu tra cứu không có Số liệu (1.032/1.062), câu hỏi tổng quát, căn cứ không nêu Điều ở 578/1.062 mẫu. Câu tính toán không bị ảnh hưởng vì 260 mẫu tính toán có khối KẾT QUẢ ĐÃ TÍNH và Rule Engine đưa sẵn số vào prompt.

B cũng có lỗi, nhưng khác dạng: hiểu sai tình huống khi Rule Engine đưa tham số sai (`rq_R843`: "ĐRL 5 … Kỷ luật: khiển trách" trong khi câu hỏi nói bị trừ 5 điểm), hoặc khẳng định quá chắc (`rq_R955`: "tối đa là 5 năm").

## 3. Lỗi kỹ thuật sửa được ngay

| Lỗi | Số câu (A/B/C/D) | Nguồn | Hướng sửa |
|---|---|---|---|
| Rule Engine kích hoạt ở câu không phải tính toán | 16/70 (giống nhau mọi cấu hình) | Nhận diện ý định: `graduation_downgrade` 10, `scholarship` 3, `academic_warning` 2, `gpa_formula` 1 | Chỉ kích hoạt khi trích được tham số số học bắt buộc (ĐTBTL, số tín chỉ…); câu chỉ nhắc "hạ bằng", "học bổng" thì để RAG trả lời. Trên 16 câu này L3→L4 không giảm số liệu (59% → 70%), Guard đều `keep`, nên tác hại chính là chèn tham số sai như `rq_R843` |
| Lộ chữ `None` | 2/1/0/1 | `src/rules/scholarship.py` định dạng "ĐTB {gpa}" khi chưa có ĐTB | Thiếu ĐTB thì đưa vào danh sách thông tin còn thiếu thay vì in `None` |
| Lộ nhãn `[THAM SỐ CHƯA CHẮC CHẮN]` | 7/9/0/0 | `src/rules/rule_guard.py` chèn nhãn vào ngữ cảnh; model nền chép nguyên văn | Đổi nhãn thành chỉ dẫn trong prompt hoặc lọc nhãn ở bước hậu xử lý |
| Lẫn chữ Trung Quốc | 5/3/6/5 | Qwen2.5 chuyển ngôn ngữ giữa câu (`rq_R207` ở D) | Kiểm tra ký tự CJK sau khi sinh, gặp thì sinh lại với nhiệt độ thấp hơn |

**Đã sửa (nhánh `fix/rule-engine-false-triggers`, chưa đo lại bằng LLM):**
- `src/rules/extraction.py`: bỏ qua số đi kèm ngưỡng (">", "phải đạt", "từ … trở lên"), số bị trừ ("-5 đrl", "trừ 5drl"), mức kỷ luật bị phủ định ("không từ khiển trách trở lên"); luật hạ bậc chỉ chạy khi có tín chỉ học lại, ĐRL, hỏi rõ hạ bậc hoặc hỏi xếp loại kèm ĐTBTL. Trên 116 câu test, kích hoạt ở câu không phải tính toán giảm 16 → 6 (6 câu còn lại có dữ kiện liên quan thật, ví dụ "đrl 100, gpa 8.2 có được học bổng không"); 40 câu tính toán sinh tự động không đổi; bộ phát triển (64 câu) và bộ độc lập (15 câu) của Rule Engine vẫn 100%. `rq_R413`, `rq_R452` (câu tính toán dạng dự báo ĐTBTL) không còn bị gán nhầm luật hạ bậc.
- `src/rules/scholarship.py`: thiếu ĐTB/ĐRL thì ghi "chưa biết" và kết luận "chưa đủ dữ kiện", không in `None`.
- `src/core/text_utils.py` (`clean_answer`, gọi trong `src/core/pipeline.py`): bỏ nhãn `[THAM SỐ CHƯA CHẮC CHẮN]` khỏi câu trả lời, lọc chữ Trung Quốc; `src/core/generation.py` sinh lại một lần ở nhiệt độ 0 khi câu trả lời lẫn tiếng Trung.

## 4. Truy xuất trượt (B, 32/111 câu có chunk chuẩn)

| Loại | Số câu | Tra cứu / thủ tục / mơ hồ | Tính toán |
|---|---|---|---|
| Đúng văn bản, sai Điều | 17 | 5 | 12 |
| Sai văn bản | 8 | 8 | 0 |
| Đúng Điều, sai Khoản/đoạn | 7 | 5 | 2 |

- **Đúng văn bản, sai Điều** là nhóm lớn nhất: các Điều trong Quy chế đào tạo 2021 dùng chung nhiều từ ("điểm", "tín chỉ", "học kỳ"), reranker chưa phân biệt được. Hướng thử ở P5: thêm tiêu đề Điều vào nội dung chunk khi nhúng, mở rộng truy vấn bằng thuật ngữ chuẩn (ví dụ "bảo lưu" → "nghỉ học tạm thời"), tăng top_k trước rerank.
- **Sai văn bản** (8 câu: 3 thủ tục, 3 mơ hồ, 2 tra cứu): phần lớn hỏi thông tin vận hành (đợt đăng ký bổ sung, bao lâu được duyệt chứng chỉ) vốn ít có trong văn bản quy định, hoặc dùng viết tắt văn nói ("TSNN", "đrl", "TC") khớp kém với văn bản.
- Câu tính toán trượt truy xuất ít ảnh hưởng vì Rule Engine vẫn tính đúng (đúng số liệu 89–95% ở mọi cấu hình).

## 5. Đề xuất theo thứ tự

1. **Sửa lỗi kỹ thuật ở mục 3** (một buổi, không cần GPU): siết điều kiện kích hoạt Rule Engine, bỏ `None`, xử lý nhãn tham số, lọc chữ Trung Quốc. Đo lại B bằng `run_eval.py` trên GTX 1650 với 20–30 câu bị ảnh hưởng, hoặc gộp vào phiên A100 kế tiếp.
2. **Prompt cho câu tra cứu:** buộc câu đầu tiên trả lời thẳng câu hỏi (có/không, con số), chỉ dùng thông tin trong ngữ cảnh, nêu số Điều/Khoản. Đây là cách rẻ nhất để kéo nhóm 34 câu "đúng một phần" của B lên.
3. **Fine-tune (P4): chỉ train lại nếu sửa được dữ liệu tra cứu.** Cần câu hỏi tình huống kiểu văn nói, câu trả lời trả lời thẳng rồi mới dẫn quy định, có Số liệu khi đáp án có số, căn cứ ghi số Điều. Câu hỏi train phải khác hẳn bộ test (kiểm tra trùng như P3.1). Nếu không kịp, báo cáo kết quả hiện tại như một phát hiện: fine-tune trên câu hỏi tổng hợp làm giảm khả năng dùng ngữ cảnh RAG.
4. **Retrieval (P5)** theo mục 4, đo bằng `run_eval.py --retrieval-only`.

## 6. Hạn chế của phân tích này

- Phân loại dạng lỗi ở mục 2 dựa trên đọc 19 câu B hơn D, chưa gắn nhãn toàn bộ 116 câu.
- "Số không có trong ngữ cảnh" chỉ xét câu tra cứu không qua Rule Engine (42 câu) và bỏ qua năm 2000–2030; số viết bằng chữ không được bắt.
- Judge chấm cao hơn người khoảng 0,3–0,5 điểm, nên số câu "≥ 4" có thể còn thấp hơn nếu chấm tay.
