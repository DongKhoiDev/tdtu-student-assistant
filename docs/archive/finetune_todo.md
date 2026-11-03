# Ghi chú: Fine-tune lại model `qwen2.5-tdtu` (Config C/D)

> Ghi ngày 2026-10-20. Cập nhật 2026-10-25: **dữ liệu v2 và notebook đã sẵn sàng** (`scripts/build_finetune_data.py`, `notebooks/06_qlora_finetuning_v2_rag.ipynb`); còn chạy train trên Colab A100 rồi đo lại. Các ô đã đánh dấu ✅ bên dưới.

## 1. Triệu chứng quan sát được

Câu test: *"Em tích lũy 140 tín chỉ, GPA 8.65, bị khiển trách, học lại 4 tín chỉ. Em có bị hạ bậc tốt nghiệp không?"*

| | Config B (qwen2.5:7b + RAG) | Config D (qwen2.5-tdtu + RAG) |
|---|---|---|
| Kết luận | Đúng | Đúng |
| Trình bày | Theo khung Kết luận → Số liệu → Căn cứ, có gạch đầu dòng, công thức | Lần 1: một đoạn văn dài. Lần 2: **chỉ 1 câu** (chép nguyên dòng `KẾT LUẬN CUỐI CÙNG`), phần số liệu do Rule Guard nối thêm |
| Theo khung trong system prompt | Có | **Không** |
| Xưng hô | "em" | Lẫn "em" và "Sinh viên" |
| Trích dẫn | Khoản 6 Điều 31 | "Điều 31 (Bảng 4)" |

Kết luận: model fine-tune **bỏ qua yêu cầu định dạng trong system prompt** và không biết dùng khối kết quả tính sẵn của Rule Engine. Sửa prompt không đủ, phải sửa dữ liệu và cách train.

## 2. Nguyên nhân gốc (đã kiểm tra trong repo)

1. **Toàn bộ câu trả lời trong dữ liệu là một đoạn văn.**
   `data/processed/qa/train.jsonl`: 1050 mẫu, **0 mẫu có xuống dòng**, 0 mẫu có gạch đầu dòng, độ dài trung vị 372 ký tự (tối đa 477).
   → Model học đúng văn phong đó: một đoạn ngắn, không cấu trúc.

2. **Train không có ngữ cảnh, nhưng chạy thật thì có ngữ cảnh RAG.**
   `notebooks/03_qlora_finetuning.ipynb` (`format_chatml`): chỉ có `system` + `question` → `answer`, với một `SYSTEM_PROMPT` khác hẳn `RAG_SYSTEM_PROMPT` trong `src/core/prompts.py`.
   Khi chạy thật (Config D), model nhận về khoảng 3000 token gồm NGỮ CẢNH, khối `[KẾT QUẢ ĐÃ TÍNH TOÁN …]` và quy tắc trình bày. Lúc train model chưa từng thấy dạng này, nên nó chép dòng kết luận rồi dừng.

3. **`max_seq_length = 1024` quá ngắn** cho prompt RAG thật (đo bằng Ollama: khoảng 3064 token). Nếu train với ngữ cảnh thì phải tăng lên.

4. **Nhãn có thể sai Điều.** Ví dụ `qa_1304` (hạ bậc tốt nghiệp) ghi "Theo Điều 28", trong khi Rule Engine và quy chế dùng **Khoản 6 Điều 31**. Cần rà lại cột `article` và nội dung `answer`.

5. **Tập test trùng hoàn toàn với tập train (rò rỉ dữ liệu).** Cả 225/225 câu trả lời trong `test_manual.jsonl` đều xuất hiện **nguyên văn** trong `train.jsonl`. Vì vậy điểm của Config C (BLEU-4 0.81, BERTScore 0.95) chỉ đo khả năng học thuộc, không đo khả năng tổng quát hoá. Phải tách lại tập test bằng câu hỏi và đáp án viết mới, không sinh từ cùng khuôn mẫu.

6. **Nhãn sai ngưỡng cảnh báo học vụ.** Dữ liệu QA ghi ĐTBHK "dưới 1,00 (học kỳ đầu) / dưới 1,20" kèm các ngưỡng tích lũy theo năm (khung của Bộ GD&ĐT, thang 4). Nguyên văn **Khoản 1 Điều 17 quy chế TDTU 2021** (chunk `..._dieu17_khoan1_1`, trang 11) là: dưới **2,00** học kỳ đầu, dưới **2,50** các học kỳ tiếp theo, hoặc dưới **3,00** đối với 2 học kỳ liên tiếp (thang 10). Rule Engine (`configs/academic_rules.yaml`) đã đúng. Model fine-tune và tập test thì đang học và chấm theo số sai. Cần rà toàn bộ nhãn, đối chiếu với `chunks.json`.

7. **Câu kết lặp khuôn và ngôi thứ ba.** Nhiều câu trả lời kết bằng "Sinh viên cần liên hệ Phòng … để thực hiện đúng thủ tục." Model học cách gọi "Sinh viên" thay vì "em", và thêm câu thừa.

## 3. Việc cần làm

### Dữ liệu
- [x] ✅ Viết lại `answer` theo đúng khung mà `RAG_SYSTEM_PROMPT` yêu cầu:
  ```
  **Kết luận:** <một câu trả lời thẳng>

  **Số liệu:** (nếu câu hỏi có số)
  - ...

  **Căn cứ:**
  - <điều kiện> (Khoản X Điều Y, <tên văn bản>)
  ```
- [x] ✅ Xưng "em" xuyên suốt; bỏ câu kết khuôn mẫu "Sinh viên cần liên hệ…" (chỉ giữ khi thật sự cần hướng dẫn thủ tục).
- [x] ✅ (260 mẫu train + 39 valid, kèm 30 mẫu thiếu dữ kiện để hỏi lại) Thêm khoảng 150–300 mẫu **có số liệu** (hạ bậc tốt nghiệp, cảnh báo học vụ, học bổng, quy đổi điểm, ĐRL). Trong prompt có khối `[KẾT QUẢ ĐÃ TÍNH TOÁN …]` sinh từ `build_rule_context()` (`src/rules/rule_guard.py`); câu trả lời dùng đúng các số đó và diễn đạt lại kết luận, không chép nguyên dòng.
  - Có thể sinh tự động: lấy câu hỏi mẫu → `detect_calculation_intent` + `evaluate` (`src/rules/rule_engine.py`) → `build_rule_context` → viết câu trả lời theo khung, rồi rà lại bằng tay.
  - Cân bằng hai nhánh: BỊ và KHÔNG BỊ (hạ bậc / cảnh báo / đạt học bổng).
- [x] ✅ (làm ở P0) Rà và sửa cột `article` cùng nội dung trích dẫn (ví dụ hạ bậc → Khoản 6 Điều 31, không phải Điều 28).
- [x] ✅ Giữ nguyên các mẫu "ngoài phạm vi quy chế → từ chối".

### Cách train (`notebooks/03_qlora_finetuning.ipynb`)
- [x] ✅ Train **có ngữ cảnh RAG**: dựng `messages` bằng chính `build_chat_messages()` của `src/core/prompts.py` (cùng `RAG_SYSTEM_PROMPT`, cùng định dạng NGỮ CẢNH), lấy context từ `gold_chunk_ids` trong `chunks.json` cộng thêm 1–2 chunk gây nhiễu.
- [x] ✅ (25% mẫu lookup có bản không ngữ cảnh) Trộn khoảng 20–30% mẫu không có ngữ cảnh để giữ khả năng cho Config C.
- [x] ✅ Tăng `max_seq_length` lên **4096** (bằng `ollama_num_ctx`); kiểm tra VRAM trên Colab (A100 thì dư).
- [x] ✅ Chỉ tính loss trên phần trả lời của assistant (`train_on_responses_only` của Unsloth), để model không học thuộc ngữ cảnh.
- [ ] Sau khi train: xuất GGUF → cập nhật Modelfile/Ollama `qwen2.5-tdtu` → chạy lại bộ đánh giá (`docs/evaluation`).

### Tiêu chí chấp nhận
- [ ] Câu test ở mục 1 trên Config D: trả lời theo khung 3 phần, xưng "em", trích đúng Khoản 6 Điều 31, Rule Guard ra `keep` (không phải `append`/`replace`). Xem `llm_guard.action` trong `logs/llm_interactions.jsonl`.
- [ ] Tỷ lệ `keep` của Rule Guard trên bộ câu hỏi có số liệu ≥ tỷ lệ của Config B.
- [ ] Các chỉ số đánh giá cũ (Recall@k, điểm trả lời) không giảm so với bản hiện tại.

## 3b. Dữ liệu v2 đã dựng (2026-10-25)
`python scripts/build_finetune_data.py` → `data/finetune/train_chat.jsonl` (1.322 mẫu), `valid_chat.jsonl` (278 mẫu), không commit (thư mục `data/` bị ẩn). Gồm: tra cứu có ngữ cảnh 752, không ngữ cảnh 213, từ chối ngoài phạm vi 67, tính toán 260, thiếu dữ kiện 30; prompt trung bình ~1.950 token, tối đa ~3.600 (dưới `max_seq_length` 4096). Kiểm tra bằng `tests/test_build_finetune_data.py`; 0 câu trùng với `data/eval/test_v2*.jsonl`.

**Hạn chế cần nói trong báo cáo / cần người duyệt:** phần tra cứu được tách tự động từ câu trả lời cũ (nội dung do khuôn sinh), nên đôi chỗ "Kết luận" bắt đầu bằng mệnh đề; khoảng 230/1.050 mẫu cũ bị loại vì không tách được trích dẫn. Phần tính toán thì chắc chắn đúng vì đáp án viết từ kết quả Rule Engine. Nên đọc lướt 30-50 mẫu ngẫu nhiên (`train_chat.jsonl`) trước khi train.

**Cách chạy:** upload `data/finetune/` lên Drive, mở `notebooks/06_qlora_finetuning_v2_rag.ipynb`, đặt `MODEL_SIZE` = "7B" rồi "3B". Sau đó cập nhật Modelfile/Ollama và đo lại C/D bằng `run_eval.py --configs C D`.

## 4. Gợi ý cho báo cáo
Đây là một phát hiện đáng nêu trong phần đánh giá: fine-tune bằng dữ liệu hỏi–đáp ngắn, không có ngữ cảnh, giúp model nắm văn phong quy chế, nhưng làm **giảm khả năng tuân theo hướng dẫn định dạng** và **không khai thác được ngữ cảnh RAG hay kết quả tính sẵn**, so với model gốc + RAG (Config B). Hướng khắc phục là train có ngữ cảnh (RAFT-style) với câu trả lời có cấu trúc.
