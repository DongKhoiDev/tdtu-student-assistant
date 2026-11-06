# Kế hoạch đồ án (bản duy nhất)

Chốt ngày 03/11/2026. Mọi kế hoạch cũ nằm trong [`archive/`](archive/); không cần đọc để làm tiếp.

## 1. Luận văn chứng minh điều gì

> Với câu hỏi quy chế của sinh viên TDTU, một model nhỏ chạy local (Qwen2.5-7B) đặt trong pipeline **RAG + Rule Engine + Guard + Doc Grader + tự kiểm tra** cho câu trả lời đúng và đáng tin hơn LLM đơn thuần, và cách đánh giá được kiểm định với người chấm.

| Câu hỏi nghiên cứu | Thí nghiệm |
|---|---|
| **RQ1.** Mỗi thành phần đóng góp bao nhiêu? | Ablation L0 → L7 (mục 3) |
| **RQ2.** Pipeline có đứng vững với nhiều model gốc? | Cùng pipeline với Qwen2.5-3B, Qwen2.5-7B, Llama-3.1-8B (thêm một model tiếng Việt nếu kịp) |
| **RQ3** (tùy chọn). Fine-tune bằng câu hỏi thật có giúp không? | 7B fine-tune so với 7B gốc, chỉ làm nếu còn thời gian |

Chỉ các so sánh trên được dùng để kết luận; so sánh khác ghi là thăm dò (hiệu chỉnh Holm).

## 2. Pipeline hệ thống

```
Câu hỏi
 → Rule Engine: nhận diện câu tính toán, trích tham số, tính sẵn kết quả
 → Truy xuất hybrid (BM25 + vector) + reranker, lấy sâu 15–20 đoạn
 → Doc Grader: LLM gắn nhãn từng đoạn (liên quan / một phần / không), code quyết định đủ căn cứ hay chưa, giữ ≤ 5 đoạn
     thiếu căn cứ → viết lại truy vấn sang thuật ngữ quy chế, truy xuất lại 1 lần
 → LLM sinh câu trả lời theo quy tắc chung + quy tắc theo chủ đề (trả lời thẳng → Số liệu → Căn cứ Điều/Khoản)
 → Câu tính toán: Guard đối chiếu kết luận với Rule Engine (code)
   Câu tra cứu: tự kiểm tra (LLM đối chiếu bản nháp với tài liệu, sai thì viết lại)
 → clean_answer → trả lời
```

Mọi bước LLM dùng cùng Qwen2.5-7B. Không dùng web search hay công cụ tính của LLM: Rule Engine đã tính theo đúng logic quy chế.

## 3. Ablation (RQ1)

| Mức | Thêm gì |
|---|---|
| L0 | LLM thuần |
| L1 | + RAG dense |
| L2 | + Hybrid BM25 |
| L3 | + Reranker |
| L4 | + Rule Engine |
| L5 | + Guard (hệ thống trước khi có agentic) |
| **L6** | + Doc Grader + viết lại truy vấn (kèm quy tắc theo chủ đề) |
| **L7** | + Tự kiểm tra (chỉ câu tra cứu) = hệ thống đề xuất |

Báo cáo kèm độ trễ từng mức. Doc Grader đo riêng độ chính xác và độ bao phủ của các đoạn được giữ, tự động bằng đoạn chuẩn có sẵn.

## 4. Dữ liệu

| Bộ | Nguồn | Dùng để |
|---|---|---|
| **Bộ test v3** (khóa) | `data/eval/test_v3.jsonl`: 75 câu thật (sau khi soạn đáp án: 52 tra cứu, 15 thủ tục, 3 tính toán, 3 ngoài phạm vi, 2 mơ hồ) + 40 câu `test_v2_calc` | Chỉ mở một lần ở lượt đo cuối |
| **Bộ dev** | `data/eval/dev.jsonl`: 60 câu thật | Chỉnh prompt, Doc Grader, retrieval |
| **Bộ phát triển v2** | `test_v2` (76 câu) | Đã dùng để phân tích lỗi và sửa hệ thống nên không dùng để kết luận |

Cách tách và mã băm khóa bộ test: [`evaluation/split_v3.md`](evaluation/split_v3.md) (`scripts/build_split_v3.py`, seed cố định).

- Ẩn danh trước mọi bước (tên, MSSV, mã lớp, số điện thoại, link): quy tắc tự động, câu còn nghi có tên người được đánh dấu để người duyệt đọc lại.
- Không trùng, không gần trùng giữa các bộ: bỏ câu gần giống test_v2 và gộp câu gần trùng theo n-gram ký tự; kiểm tra lại bằng embedding, cosine lớn nhất giữa test v3, dev và test_v2 là 0,76 (không cặp nào ≥ 0,85).
- Câu hỏi thật không trùng câu nào trong dữ liệu fine-tune và bộ QA 1.500.
- Đáp án bộ test: AI soạn, kiểm tra trích dẫn nguyên văn tự động, người duyệt.
- Một người thứ hai tự giải lại khoảng 15 câu tính toán chỉ từ văn bản quy chế (kiểm tra đáp án không phụ thuộc vào code của mình).

## 5. Đánh giá

| Thước đo | Đo cái gì | Công cụ |
|---|---|---|
| **Tự động (chính)** | Đúng số liệu, kết luận câu tính toán, nêu đúng Điều, bịa Điều, trúng đoạn chuẩn, từ chối đúng, độ trễ | `scripts/make_tables.py`, `scripts/analyze_errors.py` |
| **Judge** | Chất lượng câu tra cứu (đúng, trung thực, đầy đủ, bịa) | Claude Opus 5.5, rubric v2 có tra quy chế, chấm mù qua phiên riêng: `scripts/blind_judge.py` |
| **Người chấm** | Kết luận chính: so sánh cặp mù hệ thống đề xuất và L5 trên khoảng 60 cặp; người thứ hai chấm khoảng 30 câu để có κ người–người | Bảng chấm xuất từ `blind_judge.py` |

Mỗi cấu hình chính chạy 2–3 lần ở lượt cuối để báo cáo độ dao động. Nhóm câu dưới khoảng 20 câu chỉ mô tả, không kiểm định.

## 6. Thứ tự công việc

1. **Dọn repo, chốt kế hoạch** (file này).
2. **Dữ liệu:** ẩn danh, tách bộ test mới và bộ dev, soạn và duyệt đáp án bộ test.
3. **Doc Grader, viết lại truy vấn, tự kiểm tra, quy tắc theo chủ đề:** code + test, chỉnh trên bộ dev.
4. **Một phiên A100:** đo L0–L7 (RQ1) và các model gốc (RQ2) trên bộ test. Đến đây đủ nội dung luận văn.
5. **(Tùy chọn) RQ3:** dữ liệu fine-tune từ câu hỏi thật, train 7B, đo.
6. **Chấm và viết:** judge chấm toàn bộ, người chấm so sánh cặp, sinh bảng, viết luận văn; demo bằng model 3B trên GTX 1650.

- [x] 1. Dọn repo, chốt kế hoạch
- [ ] 2. Dữ liệu — đã tách test v3 / dev, đã soạn nháp đáp án 75 câu test (trích dẫn nguyên văn đã kiểm tra tự động); còn: người duyệt loại câu, ẩn danh và đáp án
- [ ] 3. Doc Grader, viết lại truy vấn, tự kiểm tra — đã có code và test; còn: chỉnh trên bộ dev
- [ ] 4. Phiên A100 đo cuối
- [ ] 5. (Tùy chọn) Fine-tune
- [ ] 6. Chấm và viết

## 7. Quá trình phát triển (viết thành một mục trong luận văn)

| Giai đoạn | Điều đã làm | Bài học |
|---|---|---|
| Bộ QA 1.500 mẫu ban đầu | Sinh từ khuôn câu | Test trùng train, chỉ 64 đáp án khác nhau: điểm BLEU cao là ghi nhớ, không phải hiểu |
| Fine-tune v1, v2 | Train Qwen 7B trên câu hỏi tổng hợp | Kém model gốc khi có RAG: đúng số liệu −12,4 điểm % (p = 0,003); câu hỏi train là câu tổng quát, chỉ 30/1.062 mẫu có phần Số liệu. Tập valid của v2 trùng câu hỏi với train 233/278 dòng (1.322 dòng train chỉ có 563 câu hỏi khác nhau) nên loss trên valid không phản ánh khả năng tổng quát |
| Lượt đo đầu trên A100 | A/B/C/D | B/D vô tình chạy không có reranker; đo lại sau khi sửa |
| Phân tích lỗi v2 | `docs/evaluation/v2/error_analysis_v2.md` | Lỗi chủ yếu ở bước sinh (trúng đoạn chuẩn 45 câu nhưng chỉ 8 câu đúng hẳn); Rule Engine kích hoạt nhầm 16/70 câu, đã sửa còn 6 |
| Judge | Qwen2.5-32B rồi Claude Opus 5.5 | κ với người: Qwen 0,81 / 0,70 / 0,82; Opus rubric v2 0,96 / 0,86 / 0,97 |
| Nhãn bộ test | Rubric v2 phát hiện | `calc_warn_04`, `calc_warn_07` thiếu điều kiện "dưới 3,00 ở 2 học kỳ liên tiếp", đã sửa |

Kết quả lượt đo v2: [`evaluation/v2/results_v2.md`](evaluation/v2/results_v2.md).
