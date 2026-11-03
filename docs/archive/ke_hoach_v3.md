# Kế hoạch v3: dữ liệu fine-tune từ câu hỏi thật, prompt mới, đo lại với judge độc lập

Lập ngày 03/11/2026, sau lượt đo v2 trên A100 và phân tích lỗi ([`evaluation/v2/error_analysis_v2.md`](../evaluation/v2/error_analysis_v2.md)). Thay cho P4–P6 trong [`ke_hoach_hoan_thien.md`](ke_hoach_hoan_thien.md).

## 1. Xuất phát điểm

| Phát hiện v2 | Hệ quả cho kế hoạch |
|---|---|
| Lỗi chủ yếu ở bước sinh: B trúng đoạn chuẩn ở 45 câu tra cứu/thủ tục nhưng chỉ 8 câu được chấm đúng hẳn | Sửa prompt trước (rẻ nhất), rồi mới fine-tune |
| Fine-tuned v2 kém base ở câu tra cứu (B hơn D 19 câu, D hơn B 5) do dữ liệu train là câu tổng quát, 30/1.062 mẫu có Số liệu | Làm lại phần tra cứu của dữ liệu fine-tune từ câu hỏi thật |
| Câu tính toán ổn nhờ Rule Engine (89–95% đúng số liệu) | Giữ nguyên 260 mẫu tính toán |
| Truy xuất trượt 32/111, nhiều nhất "đúng văn bản, sai Điều" (17) | Sửa nhẹ retrieval trước khi dựng ngữ cảnh train, để train và đo dùng cùng một retriever |
| Judge Qwen2.5-32B cùng họ với model trả lời, chấm dễ hơn người 0,3–0,5 điểm | Thêm judge Claude Opus 5.5 (khác họ), giữ Qwen làm judge phụ |
| 989 câu hỏi thật thu từ diễn đàn, bộ test mới dùng 76 | Còn khoảng 913 câu (khoảng 744 tra cứu) làm nguồn dữ liệu v3 |

## 2. Nguyên tắc

1. **Bộ test đóng băng.** `test_v2` (76) + `test_v2_calc` (40) chỉ dùng cho lần đo cuối. Mọi điều chỉnh (prompt, retrieval, chọn checkpoint) đo trên **bộ dev** tách riêng. Đã nhìn vào test khi phân tích lỗi v2 nên từ nay phải giữ kỷ luật này và ghi rõ trong luận văn.
2. **Không rò rỉ:** câu train/dev không trùng và không gần trùng câu test (lọc bằng độ tương đồng embedding).
3. **Teacher và judge khác nhau, có người làm trọng tài:** đáp án train do Claude Opus 5.5 soạn; judge chính là Claude Opus 5.5 và judge phụ Qwen2.5-32B; kết luận cuối dựa trên thước đo xác định (không cần judge) + so sánh cặp mù do người chấm. Xem mục 5.
4. **Mọi con số sinh bằng script** (`make_tables.py`, `analyze_errors.py`), ghi model ID, ngày chạy, commit.
5. **Ẩn danh trước khi gửi ra ngoài:** câu hỏi thật chỉ gửi lên API sau khi đã bỏ tên, MSSV, mã lớp, số điện thoại, link mạng xã hội.

**Gọi Opus không cần API key:** mọi việc cần Claude Opus 5.5 (chấm, soạn đáp án) làm bằng một phiên Claude Code riêng, bắt đầu trống, chỉ đọc một gói dữ liệu do `scripts/blind_judge.py export` tạo (rubric + lượt chấm dưới mã ngẫu nhiên, không có nhãn cấu hình), bảng khóa để trên Drive ngoài repo; ghép lại bằng `scripts/blind_judge.py import`. Chi phí tính vào hạn mức gói Claude, không phải USD; với lượt lớn (464+ lượt) chia thành nhiều phiên khoảng 100 lượt.

**Cổng 1 đã qua (03/11/2026):** trên 50 câu đã chấm tay, κ bậc hai người–Opus 5.5 = 0,95 / 0,92 / 0,97 (đúng / trung thực / đầy đủ), trùng điểm tuyệt đối 80% / 68% / 86%; Qwen2.5-32B chỉ 0,81 / 0,70 / 0,82. Opus lệch người +0,10 / +0,02 / −0,10 điểm, Qwen +0,32 / +0,48 / +0,34. Opus làm judge chính. Kết quả: `evaluation/v2/kappa_opus.json`.

**Chốt rubric v2 (03/11/2026):** judge được tra toàn văn quy chế (`scripts/blind_judge.py export --rubric v2`). "Đúng" và "đầy đủ" vẫn so với đáp án chuẩn; "trung thực" và "bịa" so với quy chế (định nghĩa chuẩn trong đánh giá RAG: mỗi khẳng định có căn cứ hay không, lạc đề bị trừ ở "đúng"). κ người–v2 = 0,96 / 0,86 / 0,97 (`evaluation/v2/kappa_opus_v2.json`); κ trung thực thấp hơn v1 vì người chấm đã trừ điểm trung thực cho câu lạc đề. v2 phát hiện nhãn sai: `calc_warn_04`, `calc_warn_07` bỏ sót điều kiện "dưới 3,00 ở 2 học kỳ liên tiếp" (điểm a Khoản 1 Điều 17), đã sửa trong `generate_calc_questions.py` và bộ test; `rq_R286` có thể không phải câu ngoài phạm vi (chờ người xem). Việc kèm theo: kiểm tra Rule Engine cảnh báo học vụ có nêu điều kiện 2 học kỳ liên tiếp khi câu hỏi chỉ cho một học kỳ.

## 3. Các giai đoạn

### Giai đoạn 0. Chuẩn bị (0,5 ngày, máy local)

| Việc | Đầu ra |
|---|---|
| Merge PR #2 (sửa Rule Engine kích hoạt nhầm, làm sạch câu trả lời) | `main` mới |
| Script ẩn danh: tên riêng, MSSV, mã lớp, số điện thoại, email, link; bạn duyệt nhanh danh sách thay thế | `scripts/anonymize_questions.py`, câu hỏi đã ẩn danh |
| Chia nguồn câu hỏi: loại 76 câu test và câu có cosine ≥ 0,85 với câu test; tách **dev 60 câu** (phân tầng theo loại: khoảng 40 tra cứu, 8 thủ tục, 6 tính toán, 6 mơ hồ/ngoài phạm vi); phần còn lại là **pool train** | `data/splits/{dev,train_pool}.jsonl`, script kiểm tra không trùng |

### Giai đoạn 1. Judge, prompt và retrieval (1,5–2 ngày, local + API)

| Việc | Chi tiết | Đầu ra |
|---|---|---|
| 1a. Backend Claude cho judge | `judge.py`: thêm `anthropic_generate` (model `claude-opus-5-5`, effort `low`, structured outputs để không lỗi parse, Batch API cho lượt lớn, cache phần rubric) | `run_judge.py --backend anthropic` |
| 1b. Kiểm định judge | Chấm 50 câu đã có điểm tay (khoảng 1 USD); so κ với Qwen (0,81 / 0,70 / 0,82); chấm lặp 2 lần để đo độ ổn định | Bảng κ hai judge. **Cổng 1:** Opus làm judge chính nếu κ ≥ Qwen ở cả ba tiêu chí |
| 1c. Đo riêng retrieval | Thêm `run_eval.py --retrieval-only` (không gọi LLM, chạy được trên CPU) | Hit@5 theo loại trượt |
| 1d. Sửa nhẹ retrieval | Gắn tiêu đề Điều vào nội dung chunk khi nhúng; bảng viết tắt văn nói (đrl, tsnn, shcd, tc, gpa, cvht…) để mở rộng truy vấn; thử tăng top_k trước rerank (10 → 20). Giữ thay đổi nào tăng hit trên **dev** | Retriever v3, bảng so sánh trên dev |
| 1e. Prompt v2 cho câu tra cứu | Câu đầu trả lời thẳng (có/không, con số); chỉ dùng thông tin trong ngữ cảnh, không có thì nói quy chế không quy định; Số liệu bắt buộc khi có số; Căn cứ ghi Điều/Khoản. Chạy B trên dev (60 câu, khoảng 2 giờ trên GTX 1650 hoặc 10 phút trên Colab T4), chấm bằng judge đã chọn ở 1b | `src/core/prompts.py` v2, điểm B-prompt-v2 trên dev |

### Giai đoạn 2. Dữ liệu fine-tune v3 (2–3 ngày, local + API)

| Việc | Chi tiết |
|---|---|
| 2a. Chọn câu | Từ pool train: khoảng 650 câu tra cứu/thủ tục + khoảng 60 câu ngoài phạm vi/không quy định (dạy từ chối đúng). Giữ 260 mẫu tính toán của v2 |
| 2b. Ngữ cảnh thật | Chạy retriever v3 (hệ thống đầy đủ, top-5) cho từng câu, lưu nguyên các đoạn trả về kể cả đoạn nhiễu; có cả trường hợp trượt để model học trả lời thận trọng |
| 2c. Teacher soạn đáp án | Claude Opus 5.5 qua Batch API (khoảng 12–20 USD), nhận câu hỏi + đúng các đoạn sẽ đưa vào lúc train, viết theo khung prompt v2, xưng "em", trích nguyên văn đoạn làm căn cứ |
| 2d. Lọc tự động | Loại mẫu nếu: trích dẫn không có nguyên văn trong ngữ cảnh; nêu Điều không có trong ngữ cảnh; có số không có trong câu hỏi/ngữ cảnh; thiếu câu trả lời thẳng ở đầu; lẫn chữ Trung Quốc. Ghi tỉ lệ loại |
| 2e. Người duyệt | Bạn đọc ngẫu nhiên 10% (khoảng 70 mẫu) + toàn bộ mẫu bị gắn cờ nghi ngờ; ghi tỉ lệ đạt. Dưới 90% đạt thì sửa prompt teacher và sinh lại |
| 2f. Đóng gói | `build_finetune_data.py` v3: 85% có ngữ cảnh RAG, 15% không ngữ cảnh (để còn đo C); chia train/valid **theo câu hỏi** (v2 bị trùng 64% vì chia theo dòng) | 

Đầu ra: `data/finetune/v3/{train,valid}_chat.jsonl`, `docs/data_v3.md` (thống kê, tỉ lệ lọc, tỉ lệ duyệt đạt) dùng cho chương dữ liệu.

### Giai đoạn 3. Phiên A100 #1: huấn luyện (khoảng 3–4 giờ, khoảng 25 compute unit)

| Thứ tự | Việc |
|---|---|
| 1 | QLoRA **Qwen2.5-7B** v3 (seq 4096, chỉ tính loss phần trả lời, 2–3 epoch, lưu checkpoint mỗi epoch) |
| 2 | QLoRA **Qwen2.5-3B** v3 (cùng cấu hình; bản này demo được trên GTX 1650) |
| 3 | (Tùy chọn, nếu còn unit) **Llama-3.1-8B-Instruct** v3 để có so sánh khác họ model theo yêu cầu thầy |
| 4 | Chạy dev (60 câu) cho từng checkpoint ngay trong phiên, chọn checkpoint tốt nhất theo judge + đúng số liệu trên dev |
| 5 | Xuất GGUF Q4_K_M lên Drive |

**Cổng 2:** nếu D-v3 7B thua B-prompt-v2 trên dev rõ rệt (judge "đúng" thấp hơn > 0,3), không làm thêm biến thể; giữ kết quả làm phát hiện, demo bằng B.

### Giai đoạn 4. Phiên A100 #2: đo cuối trên test (khoảng 2–3 giờ, khoảng 18 compute unit)

| Cấu hình | Ghi chú |
|---|---|
| A, B, C-v3, D-v3 (7B) | Bảng chính |
| D-v3 (3B), D-v3 (Llama) nếu có | So sánh kích thước và họ model |
| L0–L5 với prompt v2 + retriever v3 | Ablation phải đo lại vì prompt và retriever đổi |
| L5-ft, L0-ft (7B v3) | Ablation cho model fine-tuned |

Sau khi sinh xong: tắt backend, chấm bằng **Opus 5.5 (Batch, không cần GPU)** và **Qwen2.5-32B** trên A100 ở cuối phiên; ngắt runtime ngay khi xong.

### Giai đoạn 5. Đánh giá của người và tổng hợp (1 ngày)

| Việc | Chi tiết |
|---|---|
| So sánh cặp mù | 60 cặp (B-prompt-v2 vs D-v3), trộn thứ tự, ẩn tên cấu hình; bạn chọn câu tốt hơn hoặc hòa. Đây là bằng chứng mạnh nhất cho câu hỏi "fine-tune có giúp không" |
| Đồng thuận | κ người–Opus, người–Qwen, Opus–Qwen trên 50 câu chấm tay |
| Bảng và phân tích lỗi | `make_tables.py` + `analyze_errors.py` trên lượt đo mới |

### Giai đoạn 6. Viết và chuẩn bị bảo vệ (song song từ giai đoạn 2)

- Chương dữ liệu: quy trình thu câu hỏi thật, ẩn danh, chia tập, dữ liệu v2 (tổng hợp) so với v3 (câu thật + teacher + lọc + duyệt).
- Chương thực nghiệm: bảng A/B/C/D, ablation, 7B vs 3B, khoảng tin cậy, so sánh cặp, hai judge + người.
- Mục hạn chế: rò rỉ dữ liệu ở bản đầu, lượt đo cũ chưa có reranker, đã nhìn test khi phân tích lỗi v2, teacher và judge chính cùng là Opus (đã kiểm soát bằng judge phụ + người).
- Kịch bản demo cố định trên GTX 1650 với model 3B, video dự phòng.

## 4. Lịch và chi phí

| Giai đoạn | Thời gian | GPU | Chi phí API (ước lượng) |
|---|---|---|---|
| 0 | 0,5 ngày | – | – |
| 1 | 1,5–2 ngày | local / T4 | khoảng 2 USD |
| 2 | 2–3 ngày | – | khoảng 15–25 USD |
| 3 | 0,5 ngày | A100 khoảng 4 giờ | – |
| 4 | 0,5 ngày | A100 khoảng 3 giờ | khoảng 10–15 USD |
| 5 | 1 ngày | – | – |
| **Tổng** | **khoảng 7–8 ngày làm việc** | **khoảng 45 unit (đang có 93)** | **khoảng 30–45 USD** |

## 5. Vì sao teacher và judge chính đều là Opus mà vẫn chấp nhận được

Teacher cần chất lượng tiếng Việt và độ bám ngữ cảnh cao nhất, judge cũng vậy, và Opus mạnh hơn các model mở chạy được trên A100 40 GB ở cả hai việc. Rủi ro là judge thiên vị câu trả lời có văn phong giống nó (tức D-v3). Kiểm soát bằng ba lớp:

1. Thước đo xác định không cần judge: đúng số liệu, nêu đúng Điều, bịa Điều, trúng chunk.
2. Judge phụ Qwen2.5-32B (khác họ cả teacher lẫn model được chấm v3); báo cáo khi hai judge lệch nhau.
3. So sánh cặp mù do người chấm trên 60 cặp B vs D-v3.

Nếu cả ba lớp cùng chiều thì kết luận đứng vững; nếu lệch, báo cáo đúng như vậy.

## 6. Phương án rút gọn (nếu thiếu thời gian)

Theo thứ tự ưu tiên, dừng ở đâu cũng có kết quả dùng được:

1. Giai đoạn 0 + 1b + 1e: judge Opus đã kiểm định, prompt v2. Đo lại B trên test trong một phiên A100 ngắn (hoặc T4).
2. Thêm giai đoạn 2 với khoảng 350 câu tra cứu, chỉ train 7B.
3. Đủ kế hoạch.

## 7. Theo dõi

- [ ] 0. Merge PR #2, ẩn danh, chia dev/pool
- [x] 1a–1b. Judge Opus (phiên chấm mù, không cần API key), kiểm định κ: Cổng 1 qua
- [x] Chốt rubric v2 (có quy chế); sửa nhãn `calc_warn_04`, `calc_warn_07`
- [ ] Rule Engine cảnh báo học vụ: nêu điều kiện 2 học kỳ liên tiếp dưới 3,00 khi chỉ biết một học kỳ
- [ ] Chấm lại 464 câu A/B/C/D v2 bằng Opus rubric v2 (chia khoảng 8 phiên) để có bảng judge chính cho lượt v2
- [ ] 1c–1d. Retrieval-only, retriever v3
- [ ] 1e. Prompt v2, đo B trên dev
- [ ] 2. Dữ liệu v3 (teacher, lọc, duyệt, đóng gói)
- [ ] 3. Phiên A100 #1: 7B, 3B (+ Llama), chọn checkpoint trên dev (Cổng 2)
- [ ] 4. Phiên A100 #2: đo test, hai judge
- [ ] 5. So sánh cặp mù, κ, bảng
- [ ] 6. Viết chương dữ liệu, thực nghiệm, hạn chế; demo
