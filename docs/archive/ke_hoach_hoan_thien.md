# Kế hoạch hoàn thiện hệ thống TDTU Student Assistant

> Lập ngày 2026-10-20, dựa trên buổi đánh giá phản biện cùng ngày.
> Tài nguyên: máy local (GTX 1650 4 GB) để dev và demo, **Colab Pro A100** để train và đo.
> Kế hoạch chi tiết riêng cho fine-tune: [`finetune_todo.md`](finetune_todo.md).
> **Cập nhật 2026-11-03:** P0–P3 đã xong (đo v2 trên A100, judge, κ, phân tích lỗi). P4–P6 được thay bằng [`ke_hoach_v3.md`](ke_hoach_v3.md).

---

## 0. Hiện trạng: các vấn đề đã kiểm chứng

| # | Vấn đề | Bằng chứng | Mức độ |
|---|---|---|---|
| V1 | **Tập test trùng tập train** | 225/225 câu trả lời của `test_manual.jsonl` có **nguyên văn** trong `train.jsonl`. Cả 3 tập đều được `scripts/build_qa_1500.py` sinh từ cùng một bộ khuôn rồi chia ngẫu nhiên | Nghiêm trọng |
| V2 | **Nhãn sai so với quy chế** | Dữ liệu ghi ngưỡng cảnh báo 1,00/1,20 (khung Bộ GD&ĐT, thang 4); PDF TDTU Điều 17 ghi **2,00 / 2,50 / 3,00** (thang 10). Hạ bậc ghi "Điều 28" thay vì Khoản 6 Điều 31 | Nghiêm trọng |
| V3 | **Thước đo không đo độ đúng** | Chỉ có BLEU/ROUGE/BERTScore so với đáp án mẫu theo khuôn; không đo kết luận, trích dẫn hay độ trung thành với nguồn | Nghiêm trọng |
| V4 | **Bảng số không tái tạo được** | `evaluation_summary.json` trộn hai lần chạy (A và thời gian xử lý: chạy local; B/C/D: chạy Colab). Tính lại từ `raw_results_colab.jsonl` lệch nhẹ so với bảng (BLEU-4 của B: 0.0875 so với 0.0862; độ trễ 1847 so với 1864.6 ms) | Cao |
| V5 | **Rule Engine trích sai tham số** | 3/8 câu thử sai kết luận ("4 môn mỗi môn 3 tín" → 3 tín; "học kỳ thứ 3" → hiểu thành điểm 3.0; "bạn em 8.65 còn em 7.2" → lấy điểm của bạn); 2/8 không nhận diện được ("rớt 4 tín", "hạ bằng"). Khi Rule Engine sai, Guard ép LLM theo cái sai | Cao |
| V6 | **Retrieval yếu** | Hit rate 0.685, Recall@4 0.347 | Trung bình |
| V7 | **Config D không theo prompt** | Train không có ngữ cảnh, câu trả lời toàn đoạn văn (xem `finetune_todo.md`) | Trung bình |
| V8 | **Kiến trúc khó bảo trì** | `rag_core.py` khoảng 1.900 dòng; `rag_pipeline` và `rag_pipeline_stream` lặp logic; khi lỗi thì tự chuyển sang model khác (`qwen2.5:1.5b`…) mà log vẫn ghi model cũ | Trung bình |
| V10 | **16/32 PDF chưa được index** | Các file trong `data/raw` là bản scan, không có lớp chữ, nên parser bỏ qua mà không báo lỗi. Trong số đó có **QĐ1276** (sửa khoản 2 Điều 31: GDTC chỉ cần "hoàn thành các môn học"), `quydinhhoanphi.pdf` (76 trang), QĐ Cơ sở tin học (MOS 750 điểm), Nội quy phòng thi, Quy định chuyển đổi tín chỉ… | Cao |
| V11 | **Thang quy đổi điểm chữ của Rule Engine lệch quy chế** | `academic_rules.yaml` → `grade_conversion` (A 8.5–8.9, B+ 8.0–8.4, D+ 5.0–5.4…) khác **Bảng 1 Điều 24** (A+ ≥ 9; A 8–cận 9; B 7–cận 8; C+ 6–cận 7; C 5–cận 6; D+ 4–cận 5 và D 3–cận 4 là *không đạt*; F < 3) | Cao |
| V9 | **Độ trễ báo cáo khác demo** | Bảng ghi 18–31 s; A100 khoảng 1–2 s; GTX 1650 37–123 s | Thấp (chỉ cần ghi rõ) |

---

## 1. Nguyên tắc
1. **Đúng trước, đẹp sau.** Sửa dữ liệu và lõi tính toán trước khi đo lại; đo trên hệ thống cũ là phí lượt A100.
2. **Một nguồn sự thật cho số liệu.** Mọi bảng và hình trong báo cáo được **sinh bằng script từ file raw**, không sửa tay.
3. **Tập test viết tay, không lấy từ khuôn mẫu sinh dữ liệu**, có người đối chiếu PDF.
4. **Đo trên code cuối cùng.** Dọn cấu trúc (P2) xong mới chạy đo chính thức (P3).

---

## 2. Các giai đoạn theo mức ưu tiên

Ước lượng tính theo ngày làm việc của 1 người. Cột "Ai": **AI** là phần Claude có thể làm trong repo; **Bạn** là việc cần người thật (viết hoặc duyệt đáp án, chạy Colab, quyết định).

### P0. Sửa dữ liệu gốc (bắt buộc) · khoảng 1–1,5 ngày

| Việc | Ai | Kết quả đầu ra |
|---|---|---|
| P0.1 Script `scripts/audit_qa_labels.py`: quét toàn bộ QA, đánh dấu câu có số liệu hoặc Điều mâu thuẫn với `chunks.json` và `academic_rules.yaml` | AI | Báo cáo CSV các câu nghi sai |
| P0.2 ✅ Sửa nhãn sai (ngưỡng cảnh báo, Điều hạ bậc, …) dựa trên báo cáo. Đã áp dụng 21 nhóm / 439 câu hỏi bằng `scripts/apply_qa_corrections.py`, nhật ký trong `audit/changelog_20261020_091304.jsonl`; audit còn 0 cờ cao/TB. **Lưu ý:** do Claude tự duyệt; nên có người đối chiếu 5 trích dẫn từ bản scan (A049, A052, A054) | AI (xong) | `train/valid/test` đã sửa |
| P0.1b ✅ `scripts/qa_corrections_draft.py` → `audit/corrections_draft.csv`: 21 câu nháp sửa, 36 trích dẫn đã kiểm tra khớp nguyên văn chunk | AI (xong), **Bạn duyệt** | |
| P0.4 ✅ **OCR 16 PDF scan xong** (chạy local bằng Tesseract 5.4 `vie`, `scripts/ocr_scanned_pdfs.py`, 171 trang / 250 s). Parser dùng OCR cho trang scan, nhận diện cả ảnh lồng trong Form XObject (file `25.2020-Noi quy phong thi.pdf` trước đây bị bỏ qua im lặng), bỏ trang OCR có độ tin cậy < 80 (báo trong `data/processed/ocr_skipped_pages.json`; trang sửa tay đặt `"verified": true` để giữ). Kho tri thức **621 → 948 chunk, 32 văn bản**; 621 chunk cũ giữ nguyên id và nội dung. **Còn thiếu:** 57 trang bị bỏ vì OCR kém: 53 trang bảng giá của `quydinhhoanphi.pdf` (là *thông báo mức thu học phí 2025-2026*, số liệu bị đọc sai) và 4 trang văn bản khác (độ tin cậy 70-80): cần gõ tay nếu muốn dùng | AI (xong) | Kho tri thức đủ 32 văn bản |
| P0.5 ✅ Sửa `grade_conversion` theo Bảng 1 Điều 24 (A+/A/B/C+/C đạt; D+/D/F không đạt), khoảng "từ … đến cận …", làm tròn 1 chữ số thập phân; Guard so điểm chữ theo từ riêng ("A" ≠ "A+"). `tests/test_grade_conversion.py` đọc thẳng Bảng 1 từ chunks.json để phát hiện khi yaml lệch | AI (xong) | Rule Engine quy đổi đúng |
| P0.6 ✅ Phần tính GPA: bỏ `LETTER_TO_10` theo thang cũ; xếp loại theo Bảng 3 Điều 26 (thêm `academic_classification` trong yaml, đủ 7 loại); làm tròn 2 chữ số theo Khoản 4 Điều 27; điểm chữ cho ra **khoảng ĐTB** và chỉ kết luận xếp loại khi cả khoảng cùng một loại; V tính 0, H/M/R/P/K không tính; hệ 4 chỉ để tham khảo. `tests/test_gpa_calculation.py` (12 test, đọc Bảng 3 từ chunks.json) | AI (xong) | |
| P0.3 Bỏ `test_manual.jsonl` cũ khỏi vai trò tập test chính (giữ lại làm "in-distribution" để minh hoạ hiện tượng học thuộc) | AI | Cấu trúc thư mục `data/processed/qa/` mới |

**Xong khi:** script audit không còn báo câu nào mâu thuẫn với PDF.

### P1. Làm cho lõi tính toán đúng (Rule Engine) · khoảng 2–3 ngày

| Việc | Ai | Kết quả đầu ra |
|---|---|---|
| P1.1 **Bộ test Rule Engine** khoảng 60 câu: nhiều cách diễn đạt (viết tắt, "rớt", "tín", "hạ bằng", có nhiễu "bạn em…"), mỗi câu kèm tham số và kết luận chuẩn | Bạn viết khoảng 30, AI sinh biến thể, Bạn duyệt | `tests/data/rule_engine_cases.jsonl` + test tự động |
| ✅ P1.1 + P1.2 xong: bộ 61 câu + 15 câu kiểm tra độc lập, `scripts/eval_rule_engine.py`, `tests/test_rule_engine_cases.py`. Trước khi sửa 81,7%; bộ độc lập lần đầu 80% (93,3% đúng kết luận); đã sửa 11 lỗi. Chi tiết: `docs/evaluation/rule_engine_eval.md` | AI (xong) | |
| P1.2 Sửa 5 lỗi đã biết: nhân "N môn × M tín"; "học kỳ thứ N" không phải điểm; chọn đúng chủ thể ("em" thay vì "bạn em"); từ đồng nghĩa; cách hỏi về học kỳ đầu | AI | Độ chính xác trích tham số ≥ 95% trên bộ test |
| ✅ P1.3 + P1.4 xong: `describe_understanding()` (rule_engine) trả `understood` gồm tham số, phần còn thiếu, số trong câu chưa được dùng và cờ `confident` (trên 76 câu test chỉ P02 và H14 bị đánh giá chưa chắc chắn, đều đúng là thiếu dữ liệu). Khi chưa chắc chắn: Guard không ép; ngữ cảnh gửi LLM bỏ kết luận và số tính từ giả định, thay bằng kết luận theo từng trường hợp. Frontend hiện khối "Hệ thống hiểu" (màu cảnh báo khi chưa chắc chắn). Thử thật: Config B trả lời có điều kiện và hỏi lại; **Config D vẫn khẳng định chắc chắn** (vấn đề fine-tune, xem finetune_todo.md) | AI (xong) | |
| P1.3 **Hiện "Hệ thống hiểu:"** trên giao diện (ví dụ: *học lại 12/140 tín chỉ, GPA 8.65, khiển trách*) để sinh viên tự phát hiện khi hệ thống hiểu sai | AI | Tham số trả về trong event `meta` và hiển thị trên UI |
| P1.4 **Khi không chắc thì không ép:** tham số mơ hồ hoặc thiếu → Guard không thay câu trả lời, hệ thống hỏi lại sinh viên | AI | Có cờ `confidence` trong `rule_fact` |
| P1.5 *(Tuỳ chọn, có giá trị nghiên cứu)* Trích tham số bằng LLM (JSON schema), so sánh với regex trên bộ P1.1 | AI + Bạn chạy | Thêm 1 bảng so sánh trong báo cáo |

**Xong khi:** bộ test P1.1 đạt ≥ 95% tham số đúng và 100% kết luận đúng với các tham số trích được.

### P2. Dọn cấu trúc hệ thống · khoảng 2 ngày

Làm **sau P1** (đã có test làm lưới an toàn) và **trước P3** (đo trên code cuối).

**Cấu trúc đề xuất**
```
src/
  api/                 # FastAPI: main.py, schemas.py (từ src/backend)
  core/
    pipeline.py        # MỘT pipeline dạng generator; bản không-stream = gom các event lại
    retrieval.py       # retrieve_context, filter_irrelevant_contexts, contextualize_query
    generation.py      # Ollama/transformers client; trả về TÊN MODEL THỰC SỰ đã dùng
    prompts.py
    sources.py         # dựng danh sách trích dẫn, tìm trang PDF
  rules/
    extraction.py      # detect_calculation_intent (tách khỏi phần tính)
    evaluators.py      # các hàm _evaluate_*
    guard.py           # rule_guard.py hiện tại
  data_pipeline/       # giữ nguyên
  evaluation/          # MỚI: metrics.py, judge.py, run_eval.py, make_tables.py
scripts/               # chỉ giữ CLI mỏng gọi vào src/
archive/               # đổi tên từ bin/; thêm src/frontend (Streamlit cũ) nếu không còn dùng
```

| Việc | Ai |
|---|---|
| P2.1 ✅ Gộp `rag_pipeline` và `rag_pipeline_stream` thành MỘT generator `_run()` (`src/core/pipeline.py`); so sánh hành vi 18 kịch bản trước/sau: chỉ khác trường `model_used` mới thêm vào sự kiện `done` | AI (xong) |
| P2.2 ✅ `rag_core.py` (1.942 dòng) đã xoá, tách thành `src/core/` {pipeline 375, generation 448, local_llm 194, query 279, retrieval 272, sources 224, conversation 86, config 14}; test cũ vẫn qua. **Xong nốt:** `src/backend/` đã xoá: `rule_engine` (tách thành 8 module < 360 dòng) và `rule_guard` → `src/rules/`; `prompts`, `debug_logger` → `src/core/`; `main`, `schemas` → `src/api/` (chạy bằng `uvicorn src.api.main:app`). Hành vi pipeline không đổi (0/144 trường khác biệt) | AI (xong) |
| P2.3 ✅ Giữ cơ chế model dự phòng nhưng **ghi model thực tế**: `model_used` (và `model_fallback_from`) trong kết quả, sự kiện `done` và debug log, kèm cảnh báo. Sửa thêm: stream từ model dự phòng bị đứt giữa chừng không còn thử tiếp model khác (tránh lặp đôi); đường sinh một lần của stream dùng `max_new_tokens` theo config (trước đây mặc định 1024) | AI (xong) |
| P2.4 ✅ 4 script dùng một lần (`build_qa_1500`, `update_benchmark_labels`, `build_full_updated_docx`, `test_retrieval`) và Streamlit cũ chuyển vào `archive/` (có README giải thích); hết đường dẫn cứng | AI (xong) |
| P2.5 ✅ `pytest.ini` + `requirements-dev.txt` (128 test qua bằng `python -m pytest`), `requirements-ocr.txt`, thêm `vite-env.d.ts` (hết lỗi `tsc`), bỏ `streamlit` khỏi `requirements.txt` | AI (xong) |
| P2.6 ✅ README: sơ đồ thư mục mới | AI (xong, còn mục "cách đo" sau P3) |

**Xong khi:** mọi test qua; `rag_core.py` không còn; mỗi file dưới khoảng 500 dòng; demo chạy y như cũ.

### P3. Đánh giá lại cho đúng (trên A100) · khoảng 3–4 ngày

| Việc | Ai | Kết quả đầu ra |
|---|---|---|
| P3.1 ✅ (điều chỉnh) **`data/eval/test_v2.jsonl` = 76 câu hỏi THẬT của sinh viên** (thu từ diễn đàn, ẩn danh cơ bản, đã có đáp án kèm trích dẫn nguyên văn do AI soạn, người duyệt 10 câu đầu; không commit vì chưa ẩn danh hoàn toàn): 53 tra cứu, 6 tính toán, 5 mơ hồ, 8 thủ tục, 4 ngoài phạm vi. **Bổ sung 2026-10-24:** `data/eval/test_v2_calc.jsonl` = 40 câu tính toán sinh bằng `scripts/generate_calc_questions.py` (hạ bậc 12, cảnh báo 8, ĐTBHK 8, dự báo ĐTBTL 6, quy đổi 4, rèn luyện 2; đáp án tính độc lập, 79 trích dẫn kiểm tra nguyên văn; Rule Engine ban đầu khớp 28/40; 12 lỗi nhận diện/trích tham số đã sửa trong `src/rules/extraction.py` → 40/40, có test hồi quy). Chạy gộp: `run_eval.py --test data/eval/test_v2.jsonl data/eval/test_v2_calc.jsonl`. Còn thiếu: ~25 câu tra cứu viết tay. Gốc kế hoạch: **Tập test mới khoảng 150 câu, viết tay, độc lập**: 80 câu tra cứu quy chế, 50 câu tính toán (diễn đạt đa dạng, cân bằng kết luận BỊ/KHÔNG BỊ), 20 câu ngoài phạm vi hoặc câu bẫy. Mỗi câu có: kết luận chuẩn, Điều/Khoản, `gold_chunk_ids` | **Bạn** viết và đối chiếu PDF (AI gợi ý khung và kiểm tra trùng lặp) | `data/eval/test_v2.jsonl` + script `assert` không trùng train |
| P3.2 ✅ **Thước đo mới** (`src/evaluation/metrics.py`, 13 test) (thước đo chính): độ đúng kết luận; độ chính xác trích dẫn Điều/Khoản; faithfulness (mọi khẳng định có trong ngữ cảnh); tỷ lệ từ chối đúng câu ngoài phạm vi; hành động của Guard (keep/append/replace). BLEU/ROUGE/BERTScore giữ lại làm thước đo phụ | AI | `src/evaluation/metrics.py` |
| P3.3 ✅ code (`judge.py`, `scripts/run_judge.py`, xuất mẫu chấm tay + κ có trọng số); ⏳ chưa chạy trên A100. **LLM-as-judge** chạy trên A100: Qwen2.5-32B-Instruct (bản AWQ/GPTQ vừa 40 GB) chấm theo rubric. Chấm tay 50 câu để đo độ đồng thuận giữa người và judge (Cohen's κ) | AI viết, Bạn chạy và chấm tay | `judge.py`, bảng κ |
| P3.4 ✅ (`scripts/make_tables.py`, đã test) **Một script sinh mọi bảng và hình từ raw** (`make_tables.py`): ghi kèm phần cứng, tên/hash model, seed, commit | AI | Bảng trong báo cáo khớp 100% với raw |
| P3.5 ⏳ **Ablation study** (theo yêu cầu thầy): mức L0…L5 + bản `-ft` đã có trong `run_eval.py`, bảng ablation, khoảng tin cậy và so sánh cặp trong `make_tables.py` (xem `docs/evaluation/huong_dan_danh_gia_v2.md`). Đã có `scripts/run_eval.py` (chạy được trong tiến trình hoặc qua HTTP tới backend Colab, có resume); đã chạy thử 2 câu trên GTX 1650 (≈2 phút/câu). Chạy 4 config A/B/C/D trên test_v2 bằng A100. Đo **độ trễ riêng** trên A100 và trên GTX 1650 (khoảng 20 câu) | Bạn chạy (AI viết notebook) | `raw_results_v2_*.jsonl` |
| P3.6 Phân tích lỗi retrieval: phân loại các câu trượt (sai văn bản / đúng văn bản sai Điều / chunk quá dài…) | AI | Mục phân tích lỗi trong báo cáo |

**Xong khi:** mọi số trong chương đánh giá được sinh ra từ `make_tables.py`.

### P4. Fine-tune lại (trên A100) · khoảng 2–3 ngày

> **Cập nhật 2026-10-25:** dữ liệu v2 (`scripts/build_finetune_data.py`) và notebook (`notebooks/06_qlora_finetuning_v2_rag.ipynb`) đã xong; còn chạy train 7B và 3B trên A100. Khi dựng dữ liệu đã tìm và sửa thêm một lỗi Rule Guard: ĐTB/ĐRL chưa chạm ngưỡng học bổng nào bị ghi "ĐẠT HỌC BỔNG LOẠI None".

Làm theo [`finetune_todo.md`](finetune_todo.md). Tóm tắt:
- Câu trả lời có cấu trúc (Kết luận / Số liệu / Căn cứ), xưng "em", nhãn đúng sau P0.
- **Train có ngữ cảnh RAG** (dựng bằng `build_chat_messages`), trộn 20–30% mẫu không ngữ cảnh, `max_seq_length = 4096`, chỉ tính loss phần trả lời.
- Thêm 150–300 mẫu tính toán sinh từ Rule Engine (đã sửa ở P1).
- **Train thêm bản 3B** để demo được trên GTX 1650 (vừa VRAM, nhanh hơn 7B nhiều). So sánh 7B và 3B là thêm một trục thí nghiệm có giá trị.
- Đo lại C/D trên test_v2 bằng pipeline P3.

**Xong khi:** Config D theo đúng khung trình bày; Guard ra `keep` với tỷ lệ ≥ Config B; kết luận đúng ≥ Config B.

### P5. Cải thiện retrieval (nếu còn thời gian) · khoảng 1–2 ngày
Dựa trên phân tích lỗi P3.6: thử top_k, ngưỡng reranker, chunk theo Khoản, mở rộng truy vấn. Mỗi thay đổi đo bằng `run_eval.py --retrieval-only` (nhanh, không cần LLM).

### P6. Báo cáo và chuẩn bị bảo vệ · khoảng 2 ngày

| Việc | Ai |
|---|---|
| Viết lại chương đánh giá: thước đo mới, bảng từ `make_tables.py`, ghi rõ phần cứng | AI nháp, Bạn duyệt |
| Mục **"Hạn chế và mối đe doạ tính hợp lệ"**: nêu thẳng rò rỉ dữ liệu ở phiên bản trước và cách đã khắc phục (hội đồng đánh giá cao sự trung thực) | AI nháp |
| Thảo luận: fine-tune giúp văn phong nhưng giảm khả năng tuân theo định dạng; vai trò của Rule Engine và Guard (kèm ví dụ Guard bắt lỗi) | AI nháp |
| Kịch bản demo cố định + làm nóng model trước khi demo + quay video dự phòng | Bạn |
| Chuẩn bị câu trả lời cho các câu hỏi phản biện (cập nhật `defense_qa_guide.md`) | AI nháp |

---

## 3. Thứ tự thực hiện và lịch đề xuất

Thứ tự **thực hiện** khác thứ tự **ưu tiên** để tránh làm lại: P0 → P1 → P2 → (P3.1–P3.4 song song với P4 chuẩn bị dữ liệu) → P3.5 + P4 chạy A100 → P5 → P6.

| Tuần | Việc | Dùng A100? |
|---|---|---|
| 1 | P0, P1, bắt đầu viết test_v2 (P3.1) | Không |
| 2 | P2 dọn cấu trúc; P3.2–P3.4 viết code đo; chuẩn bị dữ liệu fine-tune (P4) | Không |
| 3 | **Phiên A100 #1:** fine-tune 7B + 3B (khoảng 2–4 giờ). **Phiên #2:** chạy đo 4 config + judge (khoảng 2–3 giờ) | Có |
| 4 | P5 (nếu kịp), P6 báo cáo, tập demo | Có thể (đo lại nếu P5 đổi) |

**Nếu thiếu thời gian, phải làm tối thiểu:** P0 + P1.1–P1.2 + P3.1 + P3.2 + P3.4 + P3.5 + mục "Hạn chế" ở P6. Fine-tune lại (P4) và dọn cấu trúc (P2) là điểm cộng, nhưng **không sửa V1–V3 thì kết quả thực nghiệm không đứng vững trước hội đồng.**

---

## 4. Ghi chú sử dụng Colab Pro A100
- A100 trên Colab Pro thường là bản **40 GB**: đủ cho QLoRA 7B (seq 4096, batch 2–4), suy luận 7B bằng vLLM, judge Qwen2.5-32B bản lượng tử AWQ.
- Gom việc vào **2 phiên dài** (train / đo) để tiết kiệm compute units; lưu checkpoint và raw results lên Drive sau mỗi bước.
- Pin phiên bản thư viện (unsloth, transformers, vllm) trong notebook; ghi `nvidia-smi` và commit hash vào file raw.
- Đo độ trễ "demo thật" trên máy local, không lấy số của A100 để báo cáo trải nghiệm người dùng.

---

## 5. Theo dõi tiến độ
- [x] P0 Sửa dữ liệu gốc
- [x] P1 Rule Engine đúng (bộ test ≥ 95%)
- [x] P2 Dọn cấu trúc
- [x] P3 Đánh giá lại trên test_v2 (kết quả: `evaluation/v2/results_v2.md`, phân tích lỗi: `evaluation/v2/error_analysis_v2.md`)
- [ ] P4–P6: xem [`ke_hoach_v3.md`](ke_hoach_v3.md)
