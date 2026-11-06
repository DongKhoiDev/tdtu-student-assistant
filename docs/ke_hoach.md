# Kế hoạch đồ án (bản duy nhất)

Chốt ngày 03/11/2026, cập nhật thuật ngữ ngày 07/11/2026. Mọi kế hoạch cũ nằm trong [`archive/`](archive/); không cần đọc để làm tiếp. Tên thành phần trong code và tên dùng trong luận văn: xem [mục 8](#8-thuật-ngữ).

## 1. Luận điểm

> Với câu hỏi về quy chế của sinh viên TDTU, một mô hình ngôn ngữ cỡ nhỏ chạy cục bộ (Qwen2.5-7B), khi đặt trong kiến trúc gồm truy xuất tăng cường (RAG), mô-đun suy luận dựa trên luật, bộ đánh giá truy xuất và bước tự kiểm chứng câu trả lời, cho câu trả lời chính xác và trung thực với văn bản hơn so với chỉ dùng mô hình ngôn ngữ; phương pháp đánh giá tự động được kiểm định bằng độ đồng thuận với người chấm.

| Câu hỏi nghiên cứu | Thực nghiệm |
|---|---|
| **RQ1.** Mỗi thành phần đóng góp bao nhiêu? | Nghiên cứu cắt bỏ (ablation) với các cấu hình L0 → L7 (mục 3) |
| **RQ2.** Kết quả có ổn định khi thay mô hình nền? | Cùng kiến trúc với Qwen2.5-3B, Qwen2.5-7B, Llama-3.1-8B (thêm một mô hình tiếng Việt nếu kịp) |
| **RQ3** (tùy chọn). Tinh chỉnh (fine-tuning) bằng câu hỏi thật có cải thiện không? | So sánh 7B tinh chỉnh với 7B gốc, chỉ làm nếu còn thời gian |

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

## 4. Dữ liệu

| Tập | Nguồn | Mục đích |
|---|---|---|
| **Tập kiểm tra v3** (giữ kín) | `data/eval/test_v3.jsonl`: 75 câu hỏi thật (52 tra cứu, 15 thủ tục, 3 tính toán, 3 ngoài phạm vi, 2 mơ hồ) + 40 câu `test_v2_calc` | Chỉ chạy một lần ở lần thực nghiệm cuối |
| **Tập phát triển** | `data/eval/dev.jsonl`: 60 câu hỏi thật | Chỉnh prompt, bộ đánh giá truy xuất, truy xuất |
| **Tập thăm dò v2** | `test_v2` (76 câu) | Đã dùng để phân tích lỗi và sửa hệ thống nên không dùng để kết luận |

Cách chia tập và mã băm khóa tập kiểm tra: [`evaluation/split_v3.md`](evaluation/split_v3.md) (`scripts/build_split_v3.py`, seed cố định).

- Ẩn danh hóa trước mọi bước (tên, MSSV, mã lớp, số điện thoại, đường dẫn) bằng quy tắc tự động; câu còn nghi có tên người được đánh dấu để người duyệt đọc lại.
- Loại trùng và gần trùng giữa các tập: bỏ câu gần giống `test_v2` và gộp câu gần trùng theo độ tương đồng Jaccard trên n-gram ký tự; kiểm tra lại bằng embedding, cosine lớn nhất giữa tập kiểm tra v3, tập phát triển và `test_v2` là 0,76 (không cặp nào ≥ 0,85).
- Câu hỏi thật không trùng với dữ liệu tinh chỉnh và bộ QA 1.500.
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
4. **Lần thực nghiệm cuối trên GPU A100:** đo L0–L7 (RQ1) và các mô hình nền (RQ2) trên tập kiểm tra v3. Đến đây đủ nội dung luận văn.
5. **(Tùy chọn) RQ3:** dữ liệu tinh chỉnh từ câu hỏi thật, tinh chỉnh 7B, đo.
6. **Chấm và viết:** LLM chấm toàn bộ, người chấm so sánh cặp, sinh bảng, viết luận văn; demo bằng mô hình 3B trên GTX 1650.

- [x] 1. Dọn repo, chốt kế hoạch
- [ ] 2. Dữ liệu: đã chia tập kiểm tra v3 / tập phát triển, đã soạn và AI duyệt đáp án tham chiếu cho 75 câu kiểm tra, đã sửa 3 bảng lỗi OCR trong kho văn bản; còn: người duyệt 26 câu bị sửa (`data/eval/split_v3_ai_review.csv`), đáp án tập phát triển (26/60)
- [ ] 3. Bộ đánh giá truy xuất, viết lại truy vấn, tự kiểm chứng: đã có code và kiểm thử; còn: chỉnh trên tập phát triển
- [ ] 4. Lần thực nghiệm cuối trên A100
- [ ] 5. (Tùy chọn) Tinh chỉnh
- [ ] 6. Chấm và viết

## 7. Quá trình phát triển (viết thành một mục trong luận văn)

| Giai đoạn | Điều đã làm | Bài học |
|---|---|---|
| Bộ QA 1.500 mẫu ban đầu | Sinh từ khuôn câu | Tập kiểm tra trùng tập huấn luyện, chỉ 64 đáp án khác nhau: điểm BLEU cao phản ánh ghi nhớ, không phải khả năng trả lời |
| Tinh chỉnh v1, v2 | Tinh chỉnh Qwen 7B trên câu hỏi tổng hợp | Kém mô hình gốc khi có RAG: độ chính xác dữ kiện then chốt −12,4 điểm % (p = 0,003); câu hỏi huấn luyện là câu tổng quát, chỉ 30/1.062 mẫu có phần số liệu. Tập validation của v2 trùng câu hỏi với tập huấn luyện 233/278 dòng (1.322 dòng huấn luyện chỉ có 563 câu hỏi khác nhau) nên loss validation không phản ánh khả năng tổng quát hóa |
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
| Bộ test v3 (khóa) | Tập kiểm tra giữ kín | Held-out test set |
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
| Judge | LLM làm giám khảo | LLM-as-a-judge (Zheng và cs., 2023) |
| Người chấm, chấm tay | Đánh giá của con người | Human evaluation |
| κ người–người | Độ đồng thuận giữa người chấm | Inter-annotator agreement |
| So sánh cặp mù | So sánh cặp mù | Blind pairwise comparison |
| Ablation L0–L7 | Nghiên cứu cắt bỏ, cấu hình L0–L7 | Ablation study |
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
