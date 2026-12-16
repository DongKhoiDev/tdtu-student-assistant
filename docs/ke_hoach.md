# Kế hoạch đồ án (bản duy nhất)

Chốt ngày 03/11/2026, cập nhật thuật ngữ và phần tinh chỉnh ngày 07/11/2026. Mọi kế hoạch cũ nằm trong [`archive/`](archive/); không cần đọc để làm tiếp. Tên thành phần trong code và tên dùng trong luận văn: xem [mục 8](#8-thuật-ngữ).

## 0. Đề tài được duyệt (cam kết, không cắt)

Mọi thay đổi phạm vi phải đối chiếu danh sách này:

- Thu thập văn bản quy chế (Word/PDF), trích xuất, làm sạch, phân đoạn, lưu vào cơ sở dữ liệu vector.
- LLM hỗ trợ tốt tiếng Việt (đề lấy ví dụ Qwen2.5-1.5B; đồ án dùng Qwen2.5-7B).
- **Tinh chỉnh bằng LoRA/QLoRA** để mô hình nắm thuật ngữ đặc thù của trường.
- Tích hợp RAG: truy xuất ngữ cảnh từ vector DB, sinh câu trả lời kèm tham chiếu cụ thể.
- Đánh giá bằng độ đo truy xuất, độ đo sinh, hoặc đánh giá thủ công của người dùng thử.
- Ứng dụng Web/Chat hiển thị câu trả lời kèm nguồn trích dẫn.
- Đầu ra: vector DB quy chế đã làm sạch; **hệ thống kết hợp LLM đã tinh chỉnh và luồng RAG**; ứng dụng Web hoàn chỉnh.

Đề dùng cụm "khắc phục triệt để ảo giác"; phần kết quả không lặp lại khẳng định này mà nêu mức giảm đo được.

## 1. Luận điểm

> Với câu hỏi về quy chế của sinh viên TDTU, một mô hình ngôn ngữ chạy cục bộ (Qwen2.5-7B), khi đặt trong kiến trúc gồm truy xuất tăng cường (RAG), mô-đun suy luận dựa trên luật, bộ đánh giá truy xuất và bước tự kiểm chứng câu trả lời, và được tinh chỉnh để dùng tài liệu truy xuất, cho câu trả lời chính xác và trung thực với văn bản hơn so với chỉ dùng mô hình ngôn ngữ; phương pháp đánh giá tự động được kiểm định bằng độ đồng thuận với người chấm.

| Câu hỏi nghiên cứu | Thực nghiệm |
|---|---|
| **RQ1.** Mỗi thành phần đóng góp bao nhiêu? | Nghiên cứu cắt bỏ (ablation) với các cấu hình L0 → L7 (mục 3) |
| **RQ2.** Kết quả có ổn định khi thay mô hình nền? | Cùng kiến trúc với Qwen2.5-3B, Qwen2.5-7B, Llama-3.1-8B (thêm một mô hình tiếng Việt nếu kịp) |
| **RQ3.** Tinh chỉnh để dùng tài liệu truy xuất có cải thiện câu trả lời không? | 7B tinh chỉnh so với 7B gốc, cùng kiến trúc đầy đủ (L7 và L7-ft) và không RAG (L0 và L0-ft); mục 3b |

Chỉ các so sánh trên được dùng để kết luận; các so sánh khác được ghi là thăm dò và hiệu chỉnh đa so sánh bằng phương pháp Holm.

## 2. Kiến trúc hệ thống

```
Câu hỏi
 → Mô-đun suy luận dựa trên luật: nhận diện câu hỏi tính toán, trích tham số, tính kết quả theo quy chế
 → Truy xuất lai (BM25 + vector dày, hợp nhất RRF) và xếp hạng lại bằng cross-encoder, lấy 15–20 đoạn ứng viên
 → Bộ đánh giá truy xuất (phỏng theo CRAG): LLM gán nhãn mức liên quan của từng đoạn,
   quy tắc xác định quyết định đủ / chưa chắc / không đủ căn cứ, giữ tối đa 5 đoạn
     không đủ căn cứ → viết lại truy vấn theo thuật ngữ của quy chế, truy xuất lại một lần
 → LLM sinh câu trả lời theo chỉ dẫn chung và chỉ dẫn theo chủ đề
   (trả lời trực tiếp → số liệu → căn cứ Điều/Khoản)
 → Câu hỏi tính toán: kiểm chứng kết luận bằng luật (đối chiếu với kết quả của mô-đun luật)
   Câu hỏi tra cứu: tự kiểm chứng (LLM đối chiếu bản nháp với văn bản truy xuất, sai thì sinh lại)
 → Hậu xử lý → câu trả lời
```

Mọi bước dùng LLM đều dùng cùng mô hình Qwen2.5-7B. Hệ thống không dùng tìm kiếm web hay công cụ tính toán của LLM vì mô-đun luật đã tính theo đúng quy chế.

Khác biệt so với CRAG gốc (Yan và cs., 2024): bộ đánh giá là LLM được nhắc (prompting) thay cho T5 tinh chỉnh; khi không đủ căn cứ thì viết lại truy vấn và truy xuất lại trong kho quy chế thay cho tìm kiếm web; không có bước phân rã và tái hợp tri thức (decompose-then-recompose).

## 3. Nghiên cứu cắt bỏ (RQ1)

| Cấu hình | Thành phần thêm vào |
|---|---|
| L0 | Chỉ LLM, không truy xuất |
| L1 | + Truy xuất vector dày |
| L2 | + Truy xuất lai (thêm BM25) |
| L3 | + Xếp hạng lại (cross-encoder) |
| L4 | + Mô-đun suy luận dựa trên luật |
| L5 | + Kiểm chứng kết luận bằng luật (hệ thống cơ sở) |
| **L6** | + Bộ đánh giá truy xuất, viết lại truy vấn, chỉ dẫn theo chủ đề |
| **L7** | + Tự kiểm chứng câu trả lời (chỉ câu hỏi tra cứu) = hệ thống đề xuất |

Báo cáo kèm độ trễ của từng cấu hình. Bộ đánh giá truy xuất được đo riêng bằng precision và recall của các đoạn được giữ so với đoạn chuẩn (gold passage) đã gán sẵn.

## 3b. Tinh chỉnh (RQ3)

**Mục đích:** tinh chỉnh dạy **kỹ năng**, không nạp kiến thức. Kiến thức quy chế do RAG cung cấp (cập nhật được khi quy chế đổi, trích được nguồn). Tinh chỉnh dạy mô hình: đọc các đoạn truy xuất và bỏ qua đoạn nhiễu, trích đúng Điều/Khoản, trả lời đúng định dạng (trả lời trực tiếp → số liệu → căn cứ), từ chối khi tài liệu không có. Thuật ngữ đặc thù (ĐTBTL, điểm H/M/R, hạ bậc tốt nghiệp...) được học qua chính các đoạn quy chế trong mẫu huấn luyện; đây là cách đồ án hiện thực mục tiêu "nắm thuật ngữ đặc thù" của đề.

**Vì sao v1/v2 thất bại** (mục 7): mẫu huấn luyện là cặp hỏi–đáp không kèm đoạn quy chế, sinh từ khuôn câu, nên mô hình học thuộc mẫu câu trả lời và khi có RAG vẫn trả lời theo trí nhớ thay vì đọc tài liệu.

**Cách làm mới** (theo ý tưởng RAFT, Zhang và cs., 2024; cần tra lại trước khi trích dẫn):

- Mô hình: chỉ **Qwen2.5-7B**, QLoRA, một phiên A100 (khoảng 1–2 giờ).
- Câu hỏi: khoảng 700 câu hỏi thật chưa dùng (kho 871 câu trừ tập kiểm tra v3 và tập phát triển), cộng vài chục câu tính toán sinh từ mô-đun luật. Không dùng bộ QA 1.500.
- Ngữ cảnh mỗi mẫu: các đoạn do chính bộ truy xuất của hệ thống trả về (có đoạn đúng và đoạn nhiễu), để mô hình học trong điều kiện giống khi chạy thật.
- Đáp án: AI soạn theo định dạng hệ thống, trích dẫn được đối chiếu nguyên văn tự động; người duyệt một mẫu ngẫu nhiên khoảng 50 câu. Luận văn nêu rõ đây là chưng cất (distillation) từ mô hình lớn.
- Chia train/validation theo câu hỏi (khoảng 620/80), không câu nào xuất hiện ở cả hai.
- Đo điểm xuất phát của 7B gốc trên tập phát triển trước khi train; train xong đo lại trên tập phát triển trước khi đưa vào lần thực nghiệm cuối.

**Demo:** 7B lượng tử 4-bit cần khoảng 4,5–5 GB VRAM, vượt GTX 1650 (4 GB). Chọn một: demo bản tinh chỉnh trên Colab/A100, hoặc chạy cục bộ có chia sang CPU (chậm). Cần chốt trước khi bảo vệ.

## 4. Dữ liệu

| Tập | Nguồn | Mục đích |
|---|---|---|
| **Tập kiểm tra v3** (giữ kín) | `data/eval/test_v3.jsonl`: 75 câu hỏi thật (45 tra cứu, 20 thủ tục, 6 ngoài phạm vi, 2 tính toán, 2 mơ hồ) + 40 câu `test_v2_calc` | Chỉ chạy một lần ở lần thực nghiệm cuối |
| **Tập phát triển** | `data/eval/dev.jsonl`: 60 câu hỏi thật (32 tra cứu, 15 thủ tục, 8 ngoài phạm vi, 3 mơ hồ, 2 tính toán) | Chỉnh prompt, bộ đánh giá truy xuất, truy xuất, chọn bản tinh chỉnh |
| **Tập thăm dò v2** | `test_v2` (76 câu) | Đã dùng để phân tích lỗi và sửa hệ thống nên không dùng để kết luận |
| **Tập huấn luyện tinh chỉnh** | Khoảng 700 câu hỏi thật còn lại + câu tính toán sinh từ mô-đun luật (mục 3b) | Tinh chỉnh 7B; chia train/validation theo câu hỏi |

Cách chia tập và mã băm khóa tập kiểm tra: [`evaluation/split_v3.md`](evaluation/split_v3.md) (`scripts/build_split_v3.py`, seed cố định).

- Ẩn danh hóa trước mọi bước (tên, MSSV, mã lớp, số điện thoại, đường dẫn) bằng quy tắc tự động; câu còn nghi có tên người được đánh dấu để người duyệt đọc lại.
- Loại trùng và gần trùng giữa các tập: bỏ câu gần giống `test_v2` và gộp câu gần trùng theo độ tương đồng Jaccard trên n-gram ký tự; kiểm tra lại bằng embedding, cosine lớn nhất giữa tập kiểm tra v3, tập phát triển và `test_v2` là 0,76 (không cặp nào ≥ 0,85).
- Câu hỏi thật không trùng với dữ liệu tinh chỉnh v1/v2 và bộ QA 1.500. Tập huấn luyện tinh chỉnh mới lấy từ cùng kho câu hỏi thật nên phải loại mọi câu trùng hoặc gần trùng với tập kiểm tra v3, tập phát triển và `test_v2` (cùng cách kiểm như khi chia tập).
- Đáp án tham chiếu của tập kiểm tra: AI soạn nháp, trích dẫn nguyên văn được đối chiếu tự động với kho văn bản; một lượt AI khác duyệt độc lập (tự tra kho và PDF gốc, sửa 26/75 đáp án, đổi loại 12 câu); sau đó người duyệt các câu bị sửa và một mẫu ngẫu nhiên các câu được đánh giá đúng. Luận văn phải nêu rõ cả người soạn và người duyệt lượt đầu đều là AI.
- Một người thứ hai tự giải lại khoảng 15 câu tính toán chỉ từ văn bản quy chế, để kiểm tra đáp án không phụ thuộc vào code của hệ thống.

## 5. Phương pháp đánh giá

| Loại đánh giá | Đo cái gì | Công cụ |
|---|---|---|
| **Tự động (chính)** | Độ chính xác dữ kiện then chốt, độ chính xác kết luận của câu tính toán, độ chính xác trích dẫn Điều, tỷ lệ trích dẫn ảo, recall theo đoạn chuẩn, độ chính xác từ chối, độ trễ | `scripts/make_tables.py`, `scripts/analyze_errors.py` |
| **LLM làm giám khảo** (LLM-as-a-judge) | Chất lượng câu trả lời tra cứu: tính đúng, tính trung thực với văn bản, tính đầy đủ, nội dung bịa | Claude Opus 5.5, rubric v2 có tra quy chế, chấm mù trong phiên riêng: `scripts/blind_judge.py` |
| **Đánh giá của con người** | Kết luận chính: so sánh cặp mù giữa hệ thống đề xuất (L7) và hệ thống cơ sở (L5) trên khoảng 60 cặp; người chấm thứ hai chấm khoảng 30 câu để tính độ đồng thuận giữa người chấm (Cohen's κ) | Bảng chấm xuất từ `blind_judge.py` |

Mỗi cấu hình chính chạy 2–3 lần ở lần thực nghiệm cuối để báo cáo độ dao động. Nhóm có dưới khoảng 20 câu chỉ được mô tả, không kiểm định thống kê.

## 6. Thứ tự công việc

1. **Dọn repo, chốt kế hoạch** (file này).
2. **Dữ liệu:** ẩn danh hóa, chia tập kiểm tra v3 và tập phát triển, soạn và duyệt đáp án tham chiếu.
3. **Bộ đánh giá truy xuất, viết lại truy vấn, tự kiểm chứng, chỉ dẫn theo chủ đề:** code và kiểm thử, chỉnh trên tập phát triển.
4. **Tinh chỉnh 7B (RQ3, bắt buộc):** dựng tập huấn luyện từ câu hỏi thật (mục 3b), train QLoRA trên A100, đo trên tập phát triển. Làm trước bước 5 để cùng một lần thực nghiệm đo cả mô hình gốc và mô hình tinh chỉnh.
5. **Lần thực nghiệm cuối trên GPU A100:** đo L0–L7 (RQ1), các mô hình nền (RQ2) và L0-ft, L7-ft (RQ3) trên tập kiểm tra v3. Đến đây đủ nội dung luận văn.
6. **Chấm và viết:** LLM chấm toàn bộ, người chấm so sánh cặp, sinh bảng, viết luận văn; demo hệ thống có mô hình tinh chỉnh (xem mục 3b về phần cứng demo).

- [x] 1. Dọn repo, chốt kế hoạch
- [ ] 2. Dữ liệu: đã chia tập kiểm tra v3 / tập phát triển, đáp án tham chiếu (AI soạn, AI duyệt) đủ 75/75 câu kiểm tra và 60/60 câu phát triển, sửa 3 bảng lỗi OCR; còn: người duyệt 26 câu bị sửa (`data/eval/split_v3_ai_review.csv`) và một mẫu ngẫu nhiên (trường `reviewed_by_user` hiện là 0/75)
- [x] 3. Bộ đánh giá truy xuất, viết lại truy vấn, tự kiểm chứng: code, kiểm thử, chỉnh trên tập phát triển
- [x] 4. Tinh chỉnh 7B (11/11/2026): RAFT, QLoRA trên A100, hai lần. Lần 1 (≤ 30% mẫu đích từ chối, 567/68 mẫu) từ chối nhầm 45,9% trên tập phát triển nên loại; lần 2 (≤ 15%, 467/56 mẫu, `scripts/build_raft_dataset.py`) được chọn: chấm mù trên tập phát triển hơn L7 gốc (hơn 29 / bằng 24 / kém 7 câu, p ≈ 0,0003)
- [x] 5. Lần thực nghiệm cuối trên A100 (11/11/2026, notebook 12, commit `17b5db7`): L0–L7, L0-ft/L5-ft/L7-ft trên Qwen2.5-7B; L0/L5/L7 trên Qwen2.5-3B và Llama-3.1-8B. Kết quả: [`evaluation/test_v3/`](evaluation/test_v3/)
- [ ] 6. Chấm và viết: đã chấm mù 4 hệ L7 bằng Opus ([`judge_summary.md`](evaluation/test_v3/judge_summary.md)) và phân tích lỗi ([`error_analysis_tables.md`](evaluation/test_v3/error_analysis_tables.md)); còn: người chấm thứ hai (κ), người duyệt mẫu RAFT, viết luận văn

## 7. Quá trình phát triển (viết thành một mục trong luận văn)

| Giai đoạn | Điều đã làm | Bài học |
|---|---|---|
| Bộ QA 1.500 mẫu ban đầu | Sinh từ khuôn câu | Tập kiểm tra trùng tập huấn luyện, chỉ 64 đáp án khác nhau: điểm BLEU cao phản ánh ghi nhớ, không phải khả năng trả lời |
| Tinh chỉnh v1, v2 | Tinh chỉnh Qwen 7B trên câu hỏi tổng hợp, kiểu nạp kiến thức (cặp hỏi–đáp không kèm đoạn quy chế) | Là động lực cho cách tinh chỉnh mới ở mục 3b. Kém mô hình gốc khi có RAG: độ chính xác dữ kiện then chốt −12,4 điểm % (p = 0,003); câu hỏi huấn luyện là câu tổng quát, chỉ 30/1.062 mẫu có phần số liệu. Tập validation của v2 trùng câu hỏi với tập huấn luyện 233/278 dòng (1.322 dòng huấn luyện chỉ có 563 câu hỏi khác nhau) nên loss validation không phản ánh khả năng tổng quát hóa |
| Lần thực nghiệm đầu trên A100 | Cấu hình A/B/C/D | B/D vô tình chạy không có bước xếp hạng lại; đã đo lại sau khi sửa |
| Phân tích lỗi v2 | `docs/evaluation/v2/error_analysis_v2.md` | Lỗi chủ yếu ở bước sinh (45 câu truy xuất trúng đoạn chuẩn nhưng chỉ 8 câu trả lời đúng hoàn toàn); mô-đun luật kích hoạt nhầm 16/70 câu, đã sửa còn 6 |
| LLM làm giám khảo | Qwen2.5-32B rồi Claude Opus 5.5 | Độ đồng thuận với người (κ): Qwen 0,81 / 0,70 / 0,82; Opus với rubric v2 0,96 / 0,86 / 0,97 |
| Nhãn tập kiểm tra | Rubric v2 phát hiện lỗi nhãn | `calc_warn_04`, `calc_warn_07` thiếu điều kiện "dưới 3,00 ở 2 học kỳ liên tiếp", đã sửa |
| Kho văn bản | Lượt duyệt đáp án tập kiểm tra v3 đối chiếu PDF gốc | Ba bảng không vào được kho hoặc vào sai: bảng phiên điểm Aptis (trang scan bị loại vì độ tin cậy OCR 77,7 < 80), bảng tín chỉ Cơ sở tin học (OCR đọc sai số), bảng hình thức xử lý vi phạm (lớp chữ PDF mất vị trí cột nên không biết lần vi phạm nào ứng với mức kỷ luật nào). Đã sửa trước lần thực nghiệm cuối: viết lại bảng thành câu, đối chiếu ảnh trang (`data/processed/ocr/`, cờ `verified` / `override`). Phát hiện qua câu hỏi tập kiểm tra nên ghi rõ trong luận văn; các bảng khác chưa được rà soát |

Kết quả lần thực nghiệm v2: [`evaluation/v2/results_v2.md`](evaluation/v2/results_v2.md).

## 8. Thuật ngữ

Tên trong code giữ nguyên để không phải sửa code và kết quả cũ; luận văn chỉ dùng cột "Tên trong luận văn". Thành phần do đồ án tự đặt ra (cột Nguồn ghi "đồ án") phải được định nghĩa ở chương phương pháp, không trình bày như thuật ngữ có sẵn.

### Thành phần hệ thống

| Tên trong code / tài liệu cũ | Tên trong luận văn | Tiếng Anh | Nguồn |
|---|---|---|---|
| Pipeline | Kiến trúc hệ thống, quy trình xử lý | System architecture | — |
| Rule Engine (`rule_engine`) | Mô-đun suy luận dựa trên luật | Rule-based reasoning module | Đồ án; ý tưởng giao phép tính cho bộ thực thi tất định gần PAL (Gao và cs., 2023) |
| Rule Guard, Guard (`guard`) | Kiểm chứng kết luận bằng luật | Rule-based answer verification | Đồ án |
| Hybrid | Truy xuất lai | Hybrid retrieval | Chuẩn; hợp nhất bằng RRF (Cormack và cs., 2009) |
| Reranker | Xếp hạng lại bằng cross-encoder | Cross-encoder reranking | Chuẩn |
| Doc Grader (`grader`) | Bộ đánh giá truy xuất | Retrieval evaluator | Phỏng theo CRAG (Yan và cs., 2024) |
| CORRECT / AMBIGUOUS / INCORRECT | Đủ căn cứ / chưa chắc chắn / không đủ căn cứ | Correct / Ambiguous / Incorrect | CRAG |
| UNVERIFIED, nhãn `partial`, `coverage` | Không xác định được (đầu ra lỗi), liên quan một phần, mức bao phủ | — | Đồ án (mở rộng CRAG) |
| Viết lại truy vấn (`rewrite_query`) | Viết lại truy vấn | Query rewriting | Ma và cs., 2023 |
| Tự kiểm tra (`reflection`) | Tự kiểm chứng câu trả lời | Self-verification | Gần Self-Refine (Madaan và cs., 2023) và Chain-of-Verification (Dhuliawala và cs., 2023) |
| Quy tắc theo chủ đề (`topic_rules`) | Chỉ dẫn theo chủ đề | Topic-conditioned instructions | Đồ án |
| `clean_answer` | Hậu xử lý câu trả lời | Answer post-processing | — |
| Agentic, agentic RAG | RAG tự hiệu chỉnh (truy xuất có đánh giá và tự kiểm chứng) | Corrective RAG with self-verification | Không dùng từ "agentic" trong luận văn |
| Base model, model gốc | Mô hình nền | Base model | — |
| Fine-tune | Tinh chỉnh | Fine-tuning | — |

### Dữ liệu và đánh giá

| Tên trong code / tài liệu cũ | Tên trong luận văn | Tiếng Anh |
|---|---|---|
| Bộ test v3 (khóa) | Tập kiểm thử độc lập (held-out test set) | Held-out test set |
| Bộ dev | Tập phát triển | Development set |
| test_v2 ("bộ phát triển v2" cũ) | Tập thăm dò v2 | Exploratory set |
| Valid (fine-tune) | Tập validation | Validation set |
| Đáp án, đáp án chuẩn | Đáp án tham chiếu | Reference answer |
| Chunk, đoạn | Đoạn văn bản | Passage / chunk |
| Đoạn chuẩn, chunk chuẩn | Đoạn chuẩn | Gold passage |
| Trúng đoạn chuẩn | Recall theo đoạn chuẩn (recall@k) | Gold-passage recall |
| Đúng số liệu (`key_numbers`) | Độ chính xác dữ kiện then chốt | Key-fact accuracy |
| Nêu đúng Điều | Độ chính xác trích dẫn | Citation accuracy |
| Bịa Điều | Tỷ lệ trích dẫn ảo | Hallucinated citation rate |
| Từ chối đúng | Độ chính xác từ chối (câu ngoài phạm vi) | Refusal accuracy |
| Judge | LLM-as-a-Judge | LLM-as-a-judge (Zheng và cs., 2023) |
| Người chấm, chấm tay | Đánh giá của con người | Human evaluation |
| κ người–người | Độ đồng thuận giữa người chấm | Inter-annotator agreement |
| So sánh cặp mù | So sánh cặp mù | Blind pairwise comparison |
| Ablation L0–L7 | Ablation study, cấu hình L0–L7 | Ablation study |
| Lượt đo, phiên A100 | Lần thực nghiệm | Experimental run |
| Ẩn danh | Ẩn danh hóa | Anonymization |
| Gần trùng | Gần trùng lặp | Near-duplicate |

### Tài liệu tham khảo cho các thuật ngữ mới

Đã mở trang tóm tắt arXiv ngày 07/11/2026 (mức A theo [`cong_trinh_lien_quan.md`](cong_trinh_lien_quan.md)):

- Yan và cs., [*Corrective Retrieval Augmented Generation*](https://arxiv.org/abs/2401.15884), arXiv 2024. Bộ đánh giá là T5-large tinh chỉnh; Correct thì tinh lọc tài liệu, Incorrect thì bỏ tài liệu và tìm kiếm web, Ambiguous thì kết hợp cả hai.
- Asai và cs., [*Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection*](https://arxiv.org/abs/2310.11511), arXiv 2023. Huấn luyện mô hình sinh "reflection token" để tự phê bình; khác đồ án vì đồ án không huấn luyện.
- Madaan và cs., [*Self-Refine: Iterative Refinement with Self-Feedback*](https://arxiv.org/abs/2303.17651), arXiv 2023.
- Dhuliawala và cs., [*Chain-of-Verification Reduces Hallucination in Large Language Models*](https://arxiv.org/abs/2309.11495), arXiv 2023.
- Ma và cs., [*Query Rewriting for Retrieval-Augmented Large Language Models*](https://arxiv.org/abs/2305.14283), EMNLP 2023.
- Zheng và cs., [*Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena*](https://arxiv.org/abs/2306.05685), NeurIPS 2023 Datasets and Benchmarks Track.

Nơi đăng chính thức của CRAG, Self-RAG, Self-Refine, Chain-of-Verification chưa được kiểm tra (trang arXiv không ghi); tra lại trước khi đưa vào danh mục tài liệu tham khảo.
