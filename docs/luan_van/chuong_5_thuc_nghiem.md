# CHƯƠNG 5. THỰC NGHIỆM VÀ ĐÁNH GIÁ

> Bản nháp 1 (14/11/2026). Số liệu lấy từ `docs/evaluation/test_v3/`, không chỉnh tay. Chỗ đánh dấu **[CẦN ...]** là phần còn thiếu, phải bổ sung trước khi nộp. Trích dẫn đang ghi dạng (Tác giả, năm), sẽ đổi sang số thứ tự khi chốt danh mục tài liệu tham khảo.

## 5.1 Giới thiệu chương

Chương 4 đã mô tả kiến trúc hệ thống gồm truy xuất lai, xếp hạng lại, mô-đun suy luận dựa trên luật, bộ đánh giá truy xuất, bước tự kiểm chứng câu trả lời và mô hình ngôn ngữ được tinh chỉnh. Chương này đo từng thành phần đó trên câu hỏi thật của sinh viên để trả lời ba câu hỏi nghiên cứu đã nêu ở Chương 1:

- RQ1: Mỗi thành phần của kiến trúc đóng góp bao nhiêu vào chất lượng câu trả lời?
- RQ2: Kết quả có giữ được khi thay mô hình nền không?
- RQ3: Tinh chỉnh mô hình để dùng tài liệu truy xuất có cải thiện câu trả lời không?

Mục 5.2 và 5.3 trình bày dữ liệu và thiết lập. Mục 5.4 định nghĩa các độ đo. Mục 5.5 đến 5.7 trình bày kết quả cho từng câu hỏi nghiên cứu. Mục 5.8 phân tích lỗi, mục 5.9 thảo luận và nêu giới hạn của thực nghiệm.

Toàn bộ số liệu trong chương đến từ một lần thực nghiệm duy nhất ngày 11/11/2026 trên tập kiểm thử độc lập (held-out test set). Tập này không được dùng để chỉnh hệ thống ở bất kỳ bước nào trước đó.

## 5.2 Dữ liệu thực nghiệm

Cách thu thập, ẩn danh hóa và chia tập được trình bày ở Chương 3. Mục này chỉ nhắc lại các con số cần để đọc kết quả.

**Bảng 5.1.** Các tập dữ liệu dùng trong thực nghiệm

| Tập | Số câu | Nguồn | Vai trò |
|---|---|---|---|
| Tập kiểm thử độc lập (held-out test set) | 115 | 75 câu hỏi thật của sinh viên và 40 câu tính toán | Đo một lần ở lần thực nghiệm cuối |
| Tập phát triển | 60 | Câu hỏi thật của sinh viên | Chỉnh chỉ dẫn, bộ đánh giá truy xuất, chọn bản tinh chỉnh |
| Tập huấn luyện tinh chỉnh | 467 | Câu hỏi thật còn lại sau khi trừ các tập trên và câu gần trùng | Tinh chỉnh Qwen2.5-7B |
| Tập validation tinh chỉnh | 56 | Tách theo câu hỏi từ cùng nguồn với tập huấn luyện | Theo dõi hàm mất mát khi tinh chỉnh |

**Bảng 5.2.** Phân bố loại câu hỏi trong tập kiểm thử độc lập

| Loại câu | Số câu | Mô tả |
|---|---|---|
| Tra cứu | 45 | Hỏi nội dung một quy định (điều kiện, mức, thời hạn) |
| Tính toán | 42 | Cần tính hoặc đối chiếu ngưỡng theo quy chế (40 câu soạn riêng và 2 câu hỏi thật) |
| Thủ tục | 20 | Hỏi cách làm, nơi nộp, đơn vị giải quyết |
| Ngoài phạm vi | 6 | Kho văn bản không có câu trả lời, hệ thống cần từ chối |
| Mơ hồ | 2 | Thiếu thông tin để trả lời dứt khoát |

Mỗi câu có đáp án tham chiếu. Câu có căn cứ trong kho văn bản được gán đoạn chuẩn (gold passage). Kho văn bản dùng để truy xuất gồm 953 đoạn.

Đáp án tham chiếu của 75 câu hỏi thật do nhóm nghiên cứu soạn với sự hỗ trợ của mô hình ngôn ngữ lớn (Chương 3, mục 3.5): mô hình sinh bản nháp theo hướng dẫn của nhóm, trích dẫn nguyên văn được đối chiếu tự động với kho văn bản. Một lượt rà soát bằng mô hình khác sửa 26/75 đáp án và đổi loại 12 câu. Sau đó nhóm đã duyệt trực tiếp toàn bộ 26 câu bị sửa và 10 câu lấy ngẫu nhiên trong nhóm được đánh giá đúng: 34/36 đáp án đạt (24/26 ở nhóm bị sửa và 10/10 ở nhóm ngẫu nhiên), 1 câu sai và 1 câu chưa chắc chắn.

Nhóm ngoài phạm vi (6 câu) và nhóm mơ hồ (2 câu) quá nhỏ nên chương này chỉ mô tả kết quả của hai nhóm, không kiểm định thống kê.

## 5.3 Thiết lập thực nghiệm

### 5.3.1 Môi trường

**Bảng 5.3.** Môi trường và tham số chung

| Hạng mục | Giá trị |
|---|---|
| Phần cứng | GPU NVIDIA A100 40 GB, RAM 89,6 GB (Google Colab) |
| Phục vụ mô hình | Ollama, mô hình lượng tử hóa 4-bit (Q4_K_M) |
| Mô hình nền | Qwen2.5-7B-Instruct; Qwen2.5-3B và Llama-3.1-8B cho RQ2 |
| Mô hình embedding | `bkai-foundation-models/vietnamese-bi-encoder`, 768 chiều |
| Mô hình xếp hạng lại | `BAAI/bge-reranker-v2-m3`, 20 ứng viên đầu vào |
| Hợp nhất truy xuất lai | RRF, k = 60, trọng số 0,5 / 0,5 |
| Số đoạn đưa vào mô hình | 5 |
| Nhiệt độ lấy mẫu | 0,3 |
| Giới hạn độ dài chỉ dẫn sinh câu trả lời / số token sinh tối đa | 4.096 / 512 |
| Mã nguồn | commit `17b5db7` |

Mã nguồn ở commit này không đặt cửa sổ ngữ cảnh cho Ollama, nên Ollama dùng giá trị mặc định theo bộ nhớ GPU. Theo tài liệu của Ollama, giá trị đó là 32.768 token với GPU 24–48 GB như A100 40 GB, đủ cho chỉ dẫn dài nhất của bước đánh giá truy xuất (khoảng 4.900 token). Phiên bản Ollama và cửa sổ thực tế không được ghi lại trong lần chạy.

Mọi bước dùng mô hình ngôn ngữ trong một cấu hình (đánh giá truy xuất, viết lại truy vấn, sinh câu trả lời, tự kiểm chứng) dùng cùng một mô hình.

### 5.3.2 Các cấu hình so sánh

Để trả lời RQ1, hệ thống được chạy ở 8 cấu hình, mỗi cấu hình thêm một thành phần so với cấu hình trước.

**Bảng 5.4.** Các cấu hình trong ablation study

| Cấu hình | Thành phần thêm vào |
|---|---|
| L0 | Chỉ mô hình ngôn ngữ, không truy xuất |
| L1 | + Truy xuất bằng dense vector |
| L2 | + Truy xuất lai (thêm BM25, hợp nhất bằng RRF) |
| L3 | + Xếp hạng lại bằng cross-encoder |
| L4 | + Mô-đun suy luận dựa trên luật |
| L5 | + Kiểm chứng kết luận bằng luật |
| L6 | + Bộ đánh giá truy xuất, viết lại truy vấn, chỉ dẫn theo chủ đề |
| L7 | + Tự kiểm chứng câu trả lời (hệ thống đề xuất) |

Với RQ2, ba cấu hình L0, L5, L7 được chạy lại với Qwen2.5-3B và Llama-3.1-8B. Với RQ3, ba cấu hình L0, L5, L7 được chạy với bản Qwen2.5-7B đã tinh chỉnh, ký hiệu L0-ft, L5-ft, L7-ft.

### 5.3.3 Tinh chỉnh mô hình

Mô hình Qwen2.5-7B-Instruct được tinh chỉnh bằng QLoRA (Dettmers và cs., 2023) theo cách dựng dữ liệu của RAFT (Zhang và cs., 2024). Mỗi mẫu huấn luyện gồm câu hỏi, các đoạn do chính bộ truy xuất của hệ thống trả về (có đoạn đúng lẫn đoạn nhiễu) và câu trả lời đích có trích dẫn Điều, Khoản. Một phần mẫu có câu trả lời đích là từ chối, dùng cho trường hợp các đoạn truy xuất không chứa câu trả lời.

**Bảng 5.5.** Tham số tinh chỉnh

| Tham số | Giá trị |
|---|---|
| Hạng r / hệ số alpha / dropout | 16 / 32 / 0 |
| Lượng tử hóa khi huấn luyện | 4-bit |
| Tốc độ học | 1e-4, giảm theo cosine, 5% bước khởi động |
| Weight decay | 0,01 |
| Độ dài chuỗi tối đa | 4.096 token |
| Số epoch | 3 |
| Kích thước lô | 2, tích lũy gradient 4 bước (lô hiệu dụng 8) |
| Lớp gắn LoRA | q, k, v, o, gate, up, down |
| Số mẫu huấn luyện / validation | 467 / 56 |

Tỉ lệ mẫu có đích là từ chối được chọn trên tập phát triển. Bản đầu tiên giới hạn ở 30% thì mô hình từ chối nhầm 45,9% số câu có đáp án trên tập phát triển nên bị loại. Bản dùng trong chương này giới hạn ở 15%. Trên tập phát triển, bản này được giám khảo chấm cao hơn mô hình nền ở 29 câu, bằng ở 24 câu và thấp hơn ở 7 câu (kiểm định dấu, p ≈ 0,0003). Việc lựa chọn kết thúc trước khi chạy tập kiểm thử độc lập.

### 5.3.4 Tài nguyên và khả năng tái lập thực nghiệm

Để đảm bảo khả năng tái lập thực nghiệm theo tiêu chuẩn ML Code Completeness Checklist (Papers With Code / NeurIPS), toàn bộ tài nguyên nghiên cứu của đồ án được tổ chức và công bố như sau:

- Mã nguồn, cấu hình và phụ thuộc môi trường: Công bố theo giấy phép MIT tại `https://github.com/DongKhoiDev/tdtu-student-assistant` (gồm `requirements.txt`, `configs/academic_rules.yaml`, mã lõi trong `src/`, bộ 245 kiểm thử tự động trong `tests/` và hướng dẫn tái lập từng bước trong `README.md`).
- Kịch bản huấn luyện và đánh giá: Notebook huấn luyện QLoRA RAFT (`notebooks/10_qlora_raft_7b.ipynb`), notebook chạy toàn bộ thực nghiệm ablation L0–L7 trên A100 (`notebooks/12_test_v3_cuoi_a100.ipynb`), cùng các kịch bản đánh giá tự động, chấm mù LLM-as-a-Judge và xuất bảng tổng hợp (`scripts/run_eval.py`, `scripts/blind_judge.py`, `scripts/make_tables.py`, `scripts/eval_rule_engine.py`).
- Trọng số mô hình đã tinh chỉnh: Bộ trọng số LoRA `Qwen2.5-7B-TDTU-RAFT` được lưu trữ công khai tại `https://huggingface.co/decoyy/qwen2.5-7b-tdtu-lora`, sử dụng trực tiếp trên mô hình nền `Qwen/Qwen2.5-7B-Instruct` cùng hai mô hình truy xuất mở `bkai-foundation-models/vietnamese-bi-encoder` và `BAAI/bge-reranker-v2-m3`.
- Dữ liệu và cam kết quyền riêng tư: Kho 32 văn bản quy chế gốc, 953 đoạn quy chế đã phân đoạn (`data/processed/chunks.json`), bộ 40 câu hỏi tính toán học vụ (`data/eval/test_v2_calc.jsonl`) và toàn bộ bảng kết quả đánh giá (`docs/evaluation/test_v3/`) được công bố công khai trên GitHub. Riêng nội dung nguyên văn các câu hỏi thật thu từ diễn đàn sinh viên không đưa lên kho công khai để bảo vệ quyền riêng tư người học; tính toàn vẹn của tập kiểm thử độc lập 115 câu được xác thực bằng mã băm SHA-256 (`b8c67762feeb403e`).

## 5.4 Độ đo

### 5.4.1 Độ đo tự động

Các độ đo dưới đây được tính bằng chương trình từ câu trả lời, đáp án tham chiếu và đoạn chuẩn, không cần mô hình ngôn ngữ.

**Bảng 5.6.** Độ đo tự động

| Độ đo | Định nghĩa | Số câu áp dụng |
|---|---|---|
| Độ chính xác dữ kiện then chốt | Tỉ lệ con số trong đáp án tham chiếu có mặt trong câu trả lời; với câu tính toán chỉ xét kết quả cuối | 79 câu có số liệu |
| Độ chính xác trích dẫn | Tỉ lệ Điều thuộc căn cứ chuẩn được câu trả lời nêu ra | 107 câu có Điều chuẩn |
| Tỉ lệ trích dẫn ảo | Tỉ lệ câu trả lời nêu một Điều không có trong căn cứ chuẩn lẫn trong các đoạn đã truy xuất | 115 |
| Recall theo đoạn chuẩn | Có ít nhất một đoạn chuẩn trong các đoạn đưa vào mô hình | 115 |
| Độ chính xác từ chối | Tỉ lệ câu ngoài phạm vi được hệ thống từ chối | 6 |
| Tỉ lệ từ chối nhầm | Tỉ lệ câu có đáp án mà hệ thống từ chối hoặc báo không có thông tin | câu có đáp án |
| Độ trễ | Trung vị (p50) và phân vị 90 (p90) thời gian trả lời | 115 |

Độ chính xác dữ kiện then chốt chỉ kiểm tra sự có mặt của con số, không kiểm tra con số được dùng đúng ngữ cảnh. Vì vậy chương này dùng thêm LLM làm giám khảo cho chất lượng nội dung.

### 5.4.2 LLM làm giám khảo

Câu trả lời của bốn hệ thống ở cấu hình L7 (Qwen2.5-7B, bản tinh chỉnh, Qwen2.5-3B, Llama-3.1-8B) được chấm theo phương pháp LLM làm giám khảo (Zheng và cs., 2023). Giám khảo là Claude Opus 5.5. Với mỗi câu, giám khảo nhận câu hỏi, đáp án tham chiếu, các đoạn quy chế liên quan và câu trả lời, rồi chấm ba tiêu chí trên thang 1 đến 5:

- Tính đúng: kết luận và số liệu có khớp quy chế không.
- Tính trung thực với văn bản: nội dung có căn cứ trong các đoạn quy chế không.
- Tính đầy đủ: có nêu đủ các ý chính của đáp án tham chiếu không.

Giám khảo cũng đánh dấu câu trả lời có nội dung bịa (thông tin không có trong quy chế) hay không.

Việc chấm là chấm mù: tên hệ thống được thay bằng mã ngẫu nhiên, thứ tự câu được xáo trộn, giám khảo không biết câu trả lời đến từ hệ thống nào. Tổng cộng 460 lượt chấm (115 câu × 4 hệ thống).

Để kiểm tra độ ổn định, 20 lượt được chấm lặp dưới mã ẩn khác. Hệ số κ có trọng số giữa lượt gốc và lượt lặp là 0,96 (tính đúng), 0,92 (tính trung thực) và 0,94 (tính đầy đủ).

Độ đồng thuận giữa giám khảo này và người chấm trước đó được đo trên 50 câu trả lời thuộc tập thăm dò v2 với cùng bảng tiêu chí: κ = 0,96 / 0,86 / 0,97 cho ba tiêu chí. Để kiểm chứng trực tiếp trên tập kiểm thử độc lập v3, hai thành viên nhóm nghiên cứu thực hiện chấm mù độc lập trên mẫu phân tầng 40/115 lượt trả lời (20 lượt L7 và 20 lượt L7-ft, ẩn tên cấu hình và xáo trộn thứ tự, không trao đổi trước khi hoàn tất). Kết quả:

- Độ đồng thuận giữa hai người chấm đạt mức trung bình–khá với hệ số κ có trọng số bậc hai bằng 0,52 (tính đúng), 0,50 (tính trung thực) và 0,44 (tính đầy đủ), tương quan hạng Spearman ρ lần lượt bằng 0,60 / 0,56 / 0,58 và tỉ lệ trùng khớp trong phạm vi ±1 điểm tính đúng đạt 72,5%.
- So với LLM-as-a-Judge, Người chấm 2 đạt độ đồng thuận cao với κ có trọng số bằng 0,76 / 0,64 / 0,56 (Spearman ρ = 0,80 / 0,69 / 0,70; trùng khớp ±1 tính đúng đạt 85,0%), còn trung bình hai người chấm đạt tương quan hạng Spearman ρ = 0,79 / 0,67 / 0,72 (κ = 0,60 / 0,48 / 0,45; trùng khớp ±1 đạt 75,0%).
- Độ lệch giữa κ tuyệt đối và tương quan hạng xuất phát từ sự khác biệt về mức độ khắt khe khi hai người chấm độc lập không hiệu chuẩn trước (điểm trung bình tính đúng của Người chấm 1 là 4,33, Người chấm 2 là 3,60 và LLM-as-a-Judge là 3,20). Quan trọng hơn, trên cùng 40 lượt chấm mù, cả hai người chấm đều đánh giá L7-ft cao hơn L7 về tính đúng (4,35 so với 4,30; 3,65 so với 3,55) và tính trung thực (4,65 so với 4,40; 3,90 so với 3,80), đồng thời thấp hơn nhẹ về tính đầy đủ (4,25 so với 4,40; 3,55 so với 3,80), nhất quán với xu hướng của LLM-as-a-Judge.

### 5.4.3 Kiểm định thống kê

Các cấu hình trả lời cùng một bộ câu hỏi nên mọi so sánh là so sánh cặp. Khoảng tin cậy 95% được tính bằng bootstrap theo câu hỏi (5.000 lần lấy mẫu lại). Với độ đo tự động, trị số p hai phía lấy từ bootstrap ghép cặp trên hiệu hai cấu hình: tỉ lệ mẫu bootstrap có hiệu trái dấu hoặc bằng 0. Với điểm giám khảo, trị số p lấy từ kiểm định dấu trên số câu hơn và kém.

Vì có nhiều so sánh, chương này báo cáo thêm kết quả sau hiệu chỉnh Holm.

## 5.5 RQ1: Đóng góp của từng thành phần

**Bảng 5.7.** Ablation study trên Qwen2.5-7B, tập kiểm thử độc lập (115 câu). Đơn vị: %, trừ độ trễ.

| Cấu hình | Dữ kiện then chốt | Trích dẫn đúng | Trích dẫn ảo | Recall đoạn chuẩn | Từ chối nhầm | p50 (giây) | p90 (giây) |
|---|---|---|---|---|---|---|---|
| L0 | 34,9 | 0,0 | 0,0 | 0,0 | 5,1 | 1,8 | 3,6 |
| L1 | 49,5 | 37,6 | 7,8 | 49,6 | 22,2 | 2,7 | 4,2 |
| L2 | 46,7 | 51,4 | 4,3 | 64,3 | 21,2 | 2,7 | 4,3 |
| L3 | 45,3 | 59,6 | 7,0 | 74,8 | 14,1 | 3,1 | 4,7 |
| L4 | 60,8 | 61,9 | 10,4 | 73,9 | 15,2 | 3,4 | 4,5 |
| L5 | 61,6 | 63,5 | 10,4 | 73,9 | 16,2 | 3,2 | 4,8 |
| L6 | 61,8 | 67,2 | 12,2 | 80,9 | 8,1 | 4,5 | 6,4 |
| L7 | 60,8 | 66,7 | 12,2 | 80,0 | 9,1 | 5,1 | 8,8 |

![Hình 5.1: Diễn biến các độ đo theo cấu hình cắt bỏ L0–L7](figures/hinh_5_1.png)
*Hình 5.1: Độ chính xác dữ kiện then chốt, độ chính xác trích dẫn và recall theo đoạn chuẩn từ L0 đến L7 trên tập kiểm thử độc lập (115 câu), kèm khoảng tin cậy 95% (bootstrap 5.000 lần).*

**Bảng 5.8.** So sánh cặp giữa hai cấu hình liền kề (hiệu = cấu hình sau trừ cấu hình trước, điểm %)

| Bước | Dữ kiện then chốt | Recall đoạn chuẩn | Trích dẫn đúng |
|---|---|---|---|
| L0 → L1 (truy xuất dày) | +14,7 [+4,8; +24,5], p = 0,006 | +49,6 [+40,0; +58,3], p < 0,001 | +37,6 [+29,3; +46,1], p < 0,001 |
| L1 → L2 (truy xuất lai) | −2,9 [−12,3; +6,2], p = 0,555 | +14,8 [+6,1; +23,5], p = 0,001 | +13,9 [+4,9; +23,1], p = 0,002 |
| L2 → L3 (xếp hạng lại) | −1,4 [−11,4; +8,8], p = 0,759 | +10,4 [+2,6; +18,3], p = 0,014 | +8,2 [+1,9; +14,8], p = 0,016 |
| L3 → L4 (mô-đun luật) | +15,5 [+5,6; +25,9], p = 0,002 | −0,9 [−2,6; 0,0], p = 0,728 | +2,3 [−3,3; +8,3], p = 0,436 |
| L4 → L5 (kiểm chứng bằng luật) | +0,8 [−5,6; +7,3], p = 0,810 | 0,0 | +1,6 [−2,8; +6,1], p = 0,512 |
| L5 → L6 (đánh giá truy xuất) | +0,1 [−4,8; +5,1], p = 0,943 | +7,0 [0,0; +13,9], p = 0,056 | +3,7 [−1,5; +9,3], p = 0,167 |
| L6 → L7 (tự kiểm chứng) | −1,0 [−4,9; +3,0], p = 0,628 | −0,9 [−2,6; 0,0], p = 0,747 | −0,5 [−5,1; +4,0], p = 0,837 |

Sau hiệu chỉnh Holm (tính từ trị số p chưa làm tròn trên 21 so sánh của bảng), năm so sánh còn có ý nghĩa ở mức 0,05: recall và trích dẫn ở bước L0 → L1 (p hiệu chỉnh < 0,001), recall (p hiệu chỉnh = 0,015) và trích dẫn (p hiệu chỉnh = 0,029) ở bước L1 → L2, và dữ kiện then chốt ở bước L3 → L4 (p hiệu chỉnh = 0,034). Ba so sánh có p chưa hiệu chỉnh dưới 0,05 nhưng không qua hiệu chỉnh: dữ kiện then chốt ở L0 → L1 (p hiệu chỉnh = 0,090), recall (p hiệu chỉnh = 0,210) và trích dẫn (p hiệu chỉnh = 0,230) ở L2 → L3.

Từ hai bảng trên có thể rút ra năm nhận xét chính.

Thứ nhất, bước truy xuất quyết định việc câu trả lời có căn cứ văn bản hay không. Khi không truy xuất (L0), mô hình không trích được Điều nào đúng. Thêm truy xuất dày, recall theo đoạn chuẩn đạt 49,6% và dữ kiện then chốt tăng 14,7 điểm %. Truy xuất lai và xếp hạng lại tiếp tục nâng recall lên 64,3% rồi 74,8%, độ chính xác trích dẫn lên 51,4% rồi 59,6%. Tuy nhiên, hai bước này không làm tăng dữ kiện then chốt: tìm đúng đoạn hơn chưa kéo theo trả lời đúng số hơn.

Thứ hai, mô-đun luật là bước tăng dữ kiện then chốt nhiều nhất. Bước L3 → L4 tăng 15,5 điểm % (p = 0,002), tập trung ở nhóm câu tính toán: độ chính xác dữ kiện then chốt của nhóm này tăng từ 54,3% lên 88,6%, trong khi nhóm tra cứu gần như không đổi (38,2% và 38,7%). Kết quả này phù hợp với thiết kế vì mô-đun luật chỉ kích hoạt khi câu hỏi cần tính toán.

Thứ ba, bước kiểm chứng kết luận bằng luật không làm thay đổi đáng kể kết quả đo. Bước L4 → L5 có hiệu gần 0 ở cả ba độ đo, do bước này chỉ can thiệp khi câu trả lời của mô hình mâu thuẫn với kết quả của mô-đun luật và trường hợp đó hiếm gặp trong tập kiểm tra.

Thứ tư, bộ đánh giá truy xuất giúp tăng recall và giảm từ chối nhầm nhưng chưa đạt ý nghĩa thống kê. Bước L5 → L6 tăng recall theo đoạn chuẩn 7,0 điểm % (p = 0,056, khoảng tin cậy chạm 0) và giảm tỉ lệ từ chối nhầm từ 16,2% xuống 8,1%. Recall tăng vì bộ đánh giá nhận 15 đoạn ứng viên rồi chọn lại tối đa 5 đoạn, thay cho việc lấy thẳng 5 đoạn đầu theo thứ hạng; đổi lại, độ trễ trung vị tăng từ 3,2 lên 4,5 giây.

Thứ năm, bước tự kiểm chứng không cải thiện kết quả đo. Bước L6 → L7 có hiệu trong khoảng ±1 điểm % ở mọi độ đo, trong khi độ trễ p90 tăng từ 6,4 lên 8,8 giây. Mục 5.8 phân tích nguyên nhân của hiện tượng này.

**Bảng 5.9.** Quyết định của bộ đánh giá truy xuất trên 115 câu (Qwen2.5-7B)

| Cấu hình | Đủ căn cứ | Chưa chắc chắn | Không đủ căn cứ | Đầu ra lỗi | Viết lại truy vấn | Precision đoạn giữ | Recall đoạn chuẩn |
|---|---|---|---|---|---|---|---|
| L6 | 9 | 103 | 2 | 1 | 5,2% | 31,3% | 81,9% |
| L7 | 9 | 102 | 2 | 2 | 5,2% | 31,2% | 80,9% |

Bộ đánh giá xếp gần 90% số câu vào mức "chưa chắc chắn" và chỉ kích hoạt viết lại truy vấn ở 5,2% số câu. Như vậy tác dụng đo được của bước này đến từ việc chọn lại đoạn, không đến từ quyết định ba mức. Trong các đoạn được giữ, 31% là đoạn chuẩn.

## 5.6 RQ2: Thay mô hình nền

**Bảng 5.10.** Ba mô hình nền ở các cấu hình L0, L5, L7 (độ đo tự động, %)

| Mô hình | Cấu hình | Dữ kiện then chốt | Trích dẫn đúng | Trích dẫn ảo | Recall đoạn chuẩn | Từ chối nhầm | p50 (giây) |
|---|---|---|---|---|---|---|---|
| Qwen2.5-7B | L0 | 34,9 | 0,0 | 0,0 | 0,0 | 5,1 | 1,8 |
| | L5 | 61,6 | 63,5 | 10,4 | 73,9 | 16,2 | 3,2 |
| | L7 | 60,8 | 66,7 | 12,2 | 80,0 | 9,1 | 5,1 |
| Qwen2.5-3B | L0 | 9,5 | 0,0 | 0,0 | 0,0 | 16,2 | 0,9 |
| | L5 | 63,9 | 56,6 | 10,4 | 73,9 | 11,1 | 2,7 |
| | L7 | 57,9 | 65,4 | 10,4 | 74,8 | 12,1 | 4,4 |
| Llama-3.1-8B | L0 | 14,1 | 0,0 | 1,7 | 0,0 | 13,1 | 1,4 |
| | L5 | 60,3 | 63,4 | 13,9 | 73,9 | 4,0 | 2,8 |
| | L7 | 58,0 | 68,2 | 11,3 | 80,9 | 13,1 | 5,2 |

**Bảng 5.11.** Điểm giám khảo ở cấu hình L7 (thang 1–5; 115 câu)

| Mô hình | Tính đúng | Tính trung thực | Tính đầy đủ | Câu có nội dung bịa | Tính đúng ≥ 4 |
|---|---|---|---|---|---|
| Qwen2.5-7B | 3,25 | 3,30 | 2,99 | 43% | 45% |
| Qwen2.5-3B | 2,90 | 2,92 | 2,76 | 52% | 37% |
| Llama-3.1-8B | 2,98 | 3,28 | 2,76 | 38% | 40% |

**Bảng 5.12.** So sánh cặp với Qwen2.5-7B ở cấu hình L7 (điểm độ chính xác)

| So sánh | Hơn / bằng / kém | Hiệu trung bình [KTC 95%] | p (kiểm định dấu) |
|---|---|---|---|
| Qwen2.5-7B → Qwen2.5-3B | 16 / 58 / 41 | −0,36 [−0,55; −0,17] | 0,0013 |
| Qwen2.5-7B → Llama-3.1-8B | 20 / 61 / 34 | −0,27 [−0,49; −0,05] | 0,0759 |

Mức tăng từ L0 lên L5 lặp lại ở cả ba mô hình. Dữ kiện then chốt tăng từ 34,9% lên 61,6% (Qwen2.5-7B), từ 9,5% lên 63,9% (Qwen2.5-3B) và từ 14,1% lên 60,3% (Llama-3.1-8B). Ở L5, ba mô hình cho các độ đo tự động gần nhau, cho thấy đóng góp của truy xuất và mô-đun luật không phụ thuộc vào một mô hình nền cụ thể.

Ngược lại, mức tăng từ L5 lên L7 không lặp lại đồng đều. Recall theo đoạn chuẩn tăng ở Qwen2.5-7B và Llama-3.1-8B (lên 80,0% và 80,9%) nhưng gần như không đổi ở Qwen2.5-3B (74,8%). Dữ kiện then chốt giảm nhẹ ở cả ba mô hình, từ 0,8 điểm % (Qwen2.5-7B) đến 6,0 điểm % (Qwen2.5-3B).

Nguyên nhân là bộ đánh giá truy xuất đòi hỏi mô hình tuân thủ được định dạng đầu ra. Bảng 5.13 cho thấy Qwen2.5-3B trả JSON không hợp lệ ở 110/115 câu; khi đó hệ thống giữ các đoạn theo thứ hạng của bước xếp hạng lại nên bước đánh giá truy xuất trên thực tế không chạy. Llama-3.1-8B tuân thủ được định dạng nhưng xếp 59 câu vào mức "đủ căn cứ", nhiều hơn hẳn Qwen2.5-7B (9 câu).

**Bảng 5.13.** Hành vi của bộ đánh giá truy xuất và bước tự kiểm chứng ở L7 theo mô hình nền

| Mô hình | Đủ căn cứ | Chưa chắc chắn | Không đủ căn cứ | Đầu ra lỗi | Tỉ lệ sinh lại ở bước tự kiểm chứng |
|---|---|---|---|---|---|
| Qwen2.5-7B | 9 | 102 | 2 | 2 | 35,7% |
| Qwen2.5-3B | 3 | 2 | 0 | 110 | 69,1% |
| Llama-3.1-8B | 59 | 52 | 0 | 4 | 62,5% |

Theo điểm chấm của giám khảo, Qwen2.5-7B cho câu trả lời đúng hơn hai mô hình còn lại. Qwen2.5-3B thấp hơn 0,36 điểm (p = 0,0013). Llama-3.1-8B thấp hơn 0,27 điểm; khoảng tin cậy bootstrap không chứa 0 nhưng kiểm định dấu cho p = 0,076, nên chưa kết luận được ở mức 0,05. Sau hiệu chỉnh Holm trên ba so sánh cặp bằng điểm giám khảo của chương (hai so sánh ở bảng này và so sánh ở mục 5.7), so sánh với Qwen2.5-3B vẫn có ý nghĩa (p hiệu chỉnh = 0,004).

Trả lời RQ2: đóng góp của truy xuất và mô-đun luật giữ được khi đổi mô hình nền. Đóng góp của bộ đánh giá truy xuất thì phụ thuộc mô hình. Trong ba mô hình đã thử, Qwen2.5-7B phù hợp nhất với kiến trúc đề xuất.

## 5.7 RQ3: Tinh chỉnh mô hình

**Bảng 5.14.** Mô hình nền và bản tinh chỉnh, Qwen2.5-7B (độ đo tự động, %)

| Cấu hình | Dữ kiện then chốt | Trích dẫn đúng | Trích dẫn ảo | Recall đoạn chuẩn | Từ chối nhầm | p50 (giây) |
|---|---|---|---|---|---|---|
| L0 | 34,9 | 0,0 | 0,0 | 0,0 | 5,1 | 1,8 |
| L0-ft | 12,9 | 0,0 | 0,0 | 0,0 | 12,1 | 1,0 |
| L5 | 61,6 | 63,5 | 10,4 | 73,9 | 16,2 | 3,2 |
| L5-ft | 59,8 | 58,2 | 4,3 | 73,9 | 22,2 | 2,5 |
| L7 | 60,8 | 66,7 | 12,2 | 80,0 | 9,1 | 5,1 |
| L7-ft | 64,7 | 63,6 | 4,3 | 80,0 | 22,2 | 4,3 |

**Bảng 5.15.** Điểm giám khảo của L7 và L7-ft

| Nhóm câu | Hệ thống | Tính đúng | Tính trung thực | Tính đầy đủ | Câu có nội dung bịa | Tính đúng ≥ 4 |
|---|---|---|---|---|---|---|
| Tất cả (115) | L7 | 3,25 | 3,30 | 2,99 | 43% | 45% |
| | L7-ft | 3,51 | 3,88 | 3,20 | 25% | 51% |
| Câu hỏi thật (75) | L7 | 2,44 | 2,63 | 2,08 | 61% | 17% |
| | L7-ft | 2,83 | 3,53 | 2,36 | 32% | 25% |
| Câu tính toán (40) | L7 | 4,78 | 4,58 | 4,70 | 10% | 98% |
| | L7-ft | 4,80 | 4,53 | 4,78 | 12% | 100% |

![Hình 5.2: So sánh điểm LLM-as-a-Judge ở cấu hình L7 và sự đánh đổi khi tinh chỉnh RAFT](figures/hinh_5_2.png)
*Hình 5.2: (a) Điểm trung bình ba tiêu chí của LLM-as-a-Judge ở cấu hình L7 cho bốn hệ thống trên 115 câu (kèm khoảng tin cậy 95% bootstrap); (b) Sự đánh đổi khi tinh chỉnh RAFT giữa giảm nội dung bịa, giảm trích dẫn ảo và tăng tỉ lệ từ chối nhầm (L7 so với L7-ft).*

Kết quả cho thấy bản tinh chỉnh được giám khảo chấm đúng hơn và ít nội dung bịa hơn mô hình nền. Trên 115 câu, L7-ft hơn L7 ở 36 câu, bằng ở 62 câu và kém ở 17 câu; hiệu trung bình của điểm độ chính xác là +0,26 (khoảng tin cậy 95%: [0,08; 0,44]; kiểm định dấu p = 0,0127; p sau hiệu chỉnh Holm = 0,025). Tỉ lệ câu có nội dung bịa giảm từ 43% xuống 25%, và tỉ lệ trích dẫn ảo theo độ đo tự động giảm từ 12,2% xuống 4,3%.

Sự khác biệt tập trung ở nhóm câu hỏi thật. Trên 40 câu tính toán, hai hệ thống đều đạt điểm độ chính xác khoảng 4,8 vì kết quả do mô-đun luật tính. Trên 75 câu hỏi thật, điểm độ trung thực tăng từ 2,63 lên 3,53 và tỉ lệ câu có nội dung bịa giảm từ 61% xuống 32%.

Đổi lại, bản tinh chỉnh có tỉ lệ từ chối nhầm cao hơn, tăng từ 9,1% lên 22,2%. Mức tăng tập trung ở câu thủ tục (từ 18,8% lên 62,5%) và câu tra cứu (từ 15,4% lên 25,6%), sẽ được phân tích kỹ hơn ở mục 5.8.

Đồng thời, kết quả ở L0-ft cho thấy quá trình tinh chỉnh không làm mô hình ghi nhớ đáp án vào tham số. Khi không có truy xuất, bản tinh chỉnh chỉ đạt 12,9% dữ kiện then chốt, thấp hơn mô hình nền (34,9%). Nếu tinh chỉnh nạp kiến thức quy chế vào tham số mô hình thì L0-ft phải cao hơn L0; kết quả ngược lại khẳng định mô hình học cách dựa vào tài liệu được đưa vào và trả lời dè dặt hơn khi thiếu tài liệu.

Ngoài ra, bản tinh chỉnh chỉ phát huy lợi thế khi đặt trong kiến trúc đầy đủ. Ở cấu hình L5, bản tinh chỉnh không hơn mô hình nền về dữ kiện then chốt (−1,8 điểm %, p = 0,607) và trích dẫn đúng (−5,3 điểm %, p = 0,119). Ở L7, kiểm định bootstrap ghép cặp giữa L7 và L7-ft cho thấy dữ kiện then chốt tăng 4,0 điểm % (khoảng tin cậy 95%: [−2,7; +10,8], p = 0,240) và trích dẫn đúng giảm 3,1 điểm % ([−8,8; +2,5], p = 0,278), đều chưa có ý nghĩa thống kê; riêng tỉ lệ trích dẫn ảo giảm 7,8 điểm % ([−14,8; −1,7], p = 0,025, chưa hiệu chỉnh đa so sánh).

Trả lời RQ3: trong kiến trúc đầy đủ, tinh chỉnh theo cách dựng dữ liệu của RAFT làm câu trả lời đúng hơn và bám văn bản hơn, với mức khác biệt có ý nghĩa thống kê theo điểm giám khảo. Cái giá là tỉ lệ từ chối nhầm tăng hơn hai lần.

## 5.8 Phân tích lỗi

### 5.8.1 Lỗi do truy xuất hay do sinh câu trả lời

**Bảng 5.16.** Điểm độ chính xác theo việc truy xuất có trúng đoạn chuẩn (65 câu tra cứu và thủ tục)

| Hệ thống | Truy xuất | Số câu | Điểm độ chính xác trung bình | Số câu đạt ≥ 4 |
|---|---|---|---|---|
| L7 | trúng | 54 | 2,63 | 12 |
| L7 | trượt | 11 | 1,91 | 0 |
| L7-ft | trúng | 55 | 2,91 | 14 |
| L7-ft | trượt | 10 | 2,20 | 1 |

Phần lớn lỗi xảy ra sau khi đã truy xuất trúng. L7 có đoạn chuẩn ở 54/65 câu nhưng chỉ 12 câu đạt điểm độ chính xác từ 4 trở lên. Giám khảo đánh dấu nội dung bịa ở 33/54 câu trúng của L7 và ở 17/55 câu trúng của L7-ft. Tinh chỉnh giảm nội dung bịa ở chính nhóm câu đã có tài liệu đúng.

*Ví dụ 1 (truy xuất trúng nhưng L7 đảo ngược nội dung quy chế, L7-ft trả lời đúng — mã câu `t3_R422`).* Sinh viên hỏi: *"Cách tính điểm trung bình tích lũy của trường mình tính thế nào?"* Cả hai hệ thống đều truy xuất đúng Khoản 3 và Khoản 4 Điều 27 (*Quy chế tổ chức và quản lý đào tạo*, 2021), nêu rõ điểm trung bình tích lũy *"bao gồm cả các môn học được bảo lưu và được công nhận điểm, tính theo điểm chính thức của môn học và trọng số là số tín chỉ của môn học đó"* và *"được làm tròn đến 2 chữ số thập phân"*. Tuy nhiên, L7 lại kết luận sai ngược văn bản rằng điểm trung bình tích lũy *"không bao gồm các môn có điểm chữ theo Bảng 2 hoặc các môn bảo lưu"* (giám khảo chấm 3/5 tính đúng, 2/5 tính trung thực, đánh dấu có nội dung bịa). Với cùng năm đoạn ngữ cảnh đó, L7-ft nêu đúng việc tính gồm cả môn bảo lưu và môn được công nhận điểm, trọng số theo số tín chỉ, làm tròn hai chữ số thập phân và trích đúng Khoản 3 Điều 27 (5/5 tính đúng, 5/5 tính trung thực, không bịa).

### 5.8.2 Truy xuất trượt

Ở cấu hình L7, 23/115 câu không có đoạn chuẩn nào trong các đoạn đưa vào mô hình: 10 câu lấy sai văn bản, 9 câu đúng văn bản nhưng sai Điều, 4 câu đúng Điều nhưng sai Khoản hoặc sai đoạn.

*Ví dụ 2 (lấy sai văn bản do khác thuật ngữ — mã câu `t3_R274`).* Sinh viên hỏi: *"Em được phân công tham dự khai giảng vào ngày 5/9, nhưng có việc đột xuất không tham dự được; em định viết đơn và nộp minh chứng cho văn phòng khoa, vậy có bị trừ điểm rèn luyện không?"* Căn cứ đúng nằm ở Điều 5 (*Quy chế đánh giá kết quả rèn luyện*): *"Không chấp hành điều động, phân công, thông báo của Trường, Khoa/Phân hiệu hoặc hoạt động đã đăng ký nhưng không tham gia: −05 điểm/lần."* Vì sinh viên diễn đạt theo tình huống cụ thể ("tham dự khai giảng", "nộp minh chứng") thay vì cụm "không chấp hành điều động, phân công", cả L7 và L7-ft đều không lấy được văn bản *Quy chế đánh giá kết quả rèn luyện*, mà truy xuất sang bốn văn bản khác (*Nội dung và thang điểm đánh giá rèn luyện*, *Điều kiện cấp thư khen*, Điều 25 về điểm H của *Quy chế tổ chức và quản lý đào tạo*, và *Quyết định Cơ sở tin học*). Do thiếu đoạn chuẩn, L7 suy đoán sai rằng hoạt động thuộc ngoại khóa nên không bị trừ điểm rèn luyện (1/5 tính đúng).

### 5.8.3 Từ chối nhầm của bản tinh chỉnh

Đếm theo bộ nhận diện câu từ chối, L7-ft từ chối hoặc báo thiếu thông tin ở 25/109 câu có đáp án, so với 11/109 của L7. (Con số này đếm mọi câu trả lời có lời từ chối; tỉ lệ từ chối nhầm ở Bảng 5.14 loại các câu mà đáp án tham chiếu cũng ghi "quy chế không nêu", nên mẫu số khác.) Trong 25 câu đó, 17 câu đã truy xuất trúng đoạn chuẩn.

Nhiều câu trong nhóm này là trả lời một phần rồi thêm ý "quy chế không nêu": điểm độ chính xác trung bình của 25 câu là 2,48 và 14 câu đạt từ 3 trở lên. Bộ đánh giá truy xuất giảm số câu từ chối với mô hình nền (L5: 19 câu, L7: 11 câu) nhưng không giảm với bản tinh chỉnh (L5-ft: 24 câu, L7-ft: 25 câu).

Một cách giải thích là tập huấn luyện có tối đa 15% mẫu đích là từ chối, nên mô hình học cách từ chối cả khi tài liệu chỉ trả lời được một phần câu hỏi. Thực nghiệm chưa kiểm tra giả thuyết này.

*Ví dụ 3 (từ chối nhầm dù đã có đoạn chuẩn — mã câu `t3_R885`).* Sinh viên hỏi: *"Ai biết làm đơn Hoãn thi bơi trong học kỳ hè này không? Hướng dẫn mình với."* Cả L7 và L7-ft đều truy xuất trúng hai đoạn thuộc Khoản 2 Điều 25 (*Quy chế tổ chức và quản lý đào tạo*, 2021) quy định điều kiện nộp đơn Hoãn thi (điểm H) tại Phòng Đại học: đã nộp đủ học phí, thời hạn nộp đơn theo lịch thi hoặc trong vòng 5 ngày kèm giấy xác nhận nhập viện/giấy chứng tử, và thời hạn xóa điểm H trong một năm học kế tiếp. L7 dựa trên Điều 25 để hướng dẫn làm đơn xin điểm H (3/5 tính đúng). Ngược lại, L7-ft từ chối hoàn toàn (*"Xin lỗi, tôi không tìm thấy thông tin này trong quy chế. Em nên hỏi Phòng Đại học hoặc Khoa/Trung tâm phụ trách môn Bơi lội về thủ tục và hướng dẫn cho kỳ hè"*, 1/5 tính đúng). Do văn bản chỉ ghi quy định hoãn thi chung chứ không tách riêng trường hợp "hoãn thi bơi trong học kỳ hè", bản tinh chỉnh chọn phương án từ chối thay vì áp dụng quy định chung.

### 5.8.4 Bước tự kiểm chứng

Bước tự kiểm chứng sinh lại câu trả lời ở 20/56 câu được kiểm tra với L7 và 13/44 câu với L7-ft. Các câu bị sinh lại có điểm độ chính xác thấp (1,90 và 2,54). Tuy vậy đây là nhóm câu đã bị đánh giá là có vấn đề, nên không suy ra được bước này làm tốt lên hay xấu đi từ con số đó. Kết quả ablation study ở Bảng 5.8 cho thấy thêm bước này không đổi kết quả.

Bước tự kiểm chứng đối chiếu bản nháp với chính các đoạn đã truy xuất. Nếu lỗi nằm ở đoạn (truy xuất trượt, hoặc bảng bị trích sai) thì lần sinh lại vẫn dựa trên cùng ngữ cảnh và lặp lại lỗi. Đây là giới hạn của thiết kế hiện tại.

### 5.8.5 Các lỗi khác

- Mô-đun luật kích hoạt ngoài câu tính toán: 7/73 câu không phải tính toán. Ở cả 7 câu, bước kiểm chứng bằng luật giữ nguyên câu trả lời của mô hình nên kết quả không bị sai.
- Lộ nhãn nội bộ: 3/115 câu trả lời của L7 chứa nhãn dùng nội bộ của hệ thống; L7-ft không có câu nào.
- Không nêu số Điều: ở câu tra cứu và thủ tục, L7 thiếu số Điều ở 3/65 câu, L7-ft ở 18/65 câu. Bản tinh chỉnh trích dẫn ít sai hơn nhưng cũng bỏ trích dẫn nhiều hơn.

Hai dạng lỗi quan sát được khi chạy thử ứng dụng (ngoài tập kiểm tra, chỉ để mô tả): bảng trong PDF bị trích thành chuỗi chữ liền khiến mô hình đọc sai điều kiện xét học bổng; mô-đun luật yêu cầu đủ điểm trung bình tích lũy rồi mới kết luận về hạ bậc tốt nghiệp, kể cả khi không điều kiện hạ bậc nào thỏa.

Bảng 5.17 tổng hợp đối chiếu định tính trực tiếp bốn trường hợp tiêu biểu trên tập kiểm thử độc lập giữa cấu hình không truy xuất (`L0`), kiến trúc đầy đủ dùng mô hình gốc (`L7`) và bản tinh chỉnh RAFT (`L7-ft`), cho thấy cả điểm mạnh giảm ảo giác lẫn sự đánh đổi từ chối nhầm của quá trình tinh chỉnh.

**Bảng 5.17.** So sánh định tính câu trả lời giữa L0, L7 và L7-ft trên bốn trường hợp tiêu biểu của tập kiểm thử độc lập

| Mã câu & Chủ đề | L0 (Chỉ LLM, không RAG) | L7 (Đầy đủ · Qwen2.5-7B gốc) | L7-ft (Đầy đủ · Qwen2.5-TDTU) | Nhận xét chẩn đoán |
|---|---|---|---|---|
| `t3_R422` (Tra cứu: *Cách tính ĐTBTL*) | Tự nêu thang điểm chung và nhầm *"hệ thống đánh giá 5"*, không có căn cứ Điều/Khoản | Truy xuất trúng Điều 27 nhưng đảo ngược văn bản: ghi *"không bao gồm các môn bảo lưu"* (Đúng: 3/5, Trung thực: 2/5, có bịa) | Nêu đúng công thức gồm cả môn bảo lưu và được công nhận điểm, làm tròn 2 chữ số, trích Khoản 3 Điều 27 (Đúng: 5/5, Trung thực: 5/5, không bịa) | L7-ft sửa lỗi đọc sai ngữ cảnh: cùng 5 đoạn nguồn nhưng bản tinh chỉnh bám văn bản trung thực hơn |
| `t3_R823` (Tra cứu: *Điểm Aptis ESOL miễn tiếng Anh*) | Nhầm sang bảng điểm TOEIC (480/675/930) và tự đặt con số *"147/150"* | Đọc sai điểm thành *"153"* và khẳng định sai không đủ điều kiện (Đúng: 2/5, Trung thực: 2/5, có bịa) | Nêu đúng phạm vi áp dụng khóa 2022 trở về trước và báo bảng quy đổi không có trong đoạn trích thay vì tự bịa (Đúng: 3/5, Trung thực: 4/5, không bịa) | L7-ft triệt tiêu bịa số liệu: tránh suy đoán sai khi bảng quy đổi bị thiếu trong đoạn trích |
| `t3_R885` (Thủ tục: *Làm đơn hoãn thi bơi kỳ hè*) | Tự bịa hồ sơ gồm bản photo CMND/CCCD và *"sổ đăng ký học chính thức"* | Truy xuất trúng Điều 25 và vận dụng quy trình nộp đơn hoãn thi (điểm H) chung (Đúng: 3/5, Trung thực: 2/5, không bịa) | Từ chối hoàn toàn (*"không tìm thấy thông tin"*) vì văn bản không tách riêng cụm *"thi bơi kỳ hè"* (Đúng: 1/5, Trung thực: 4/5, không bịa) | Đánh đổi của RAFT: quá thận trọng ở câu thủ tục cần suy rộng từ quy định chung |
| `t3_R274` (Tra cứu: *Vắng lễ khai giảng có bị trừ ĐRL?*) | Suy đoán chung rằng có lý do chính đáng báo Khoa thì không sao | Truy xuất trượt sang Điều 25 (điểm H) và kết luận sai *"không bị trừ điểm rèn luyện"* (Đúng: 1/5, Trung thực: 1/5, có bịa) | Truy xuất trượt tương tự nhưng nêu rõ đoạn tìm được không quy định vắng khai giảng, không kết luận bừa (Đúng: 1/5, Trung thực: 2/5, không bịa) | Giới hạn do truy xuất trượt: khi thiếu đoạn chuẩn Điều 5, L7 dễ bịa còn L7-ft giữ thái độ dè dặt |

## 5.9 Thảo luận

Mặc dù các thành phần kiến trúc đều giúp cải thiện chất lượng, điểm tuyệt đối trên câu hỏi thật vẫn còn thấp. Hệ thống tốt nhất (L7-ft) đạt điểm độ chính xác 2,83/5 trên 75 câu hỏi thật, với 25% số câu đạt từ 4 trở lên. Câu hỏi thật thường dài, kể hoàn cảnh cá nhân và hỏi nhiều ý, khác với câu hỏi soạn theo từng Điều. Kết quả này cho thấy hệ thống chưa thay được cán bộ tư vấn; ở mức hiện tại, hệ thống phù hợp làm công cụ tra cứu có trích dẫn để người dùng kiểm tra lại.

Xét về lựa chọn thành phần khi triển khai, truy xuất lai, xếp hạng lại và mô-đun luật có đóng góp rõ và lặp lại trên ba mô hình nền. Bộ đánh giá truy xuất có xu hướng tăng recall và giảm từ chối nhầm với chi phí khoảng 1,3 giây mỗi câu, nhưng chỉ dùng được với mô hình tuân thủ tốt định dạng đầu ra. Ngược lại, bước tự kiểm chứng thêm độ trễ mà không cải thiện kết quả đo; với thiết kế hiện tại có thể bỏ bước này khi triển khai thực tế.

Về vai trò của tinh chỉnh, truy xuất và tinh chỉnh mang tính bổ sung cho nhau: truy xuất cung cấp nội dung quy chế, còn tinh chỉnh thay đổi cách mô hình sử dụng nội dung đó theo hướng ít thêm chi tiết ngoài tài liệu hơn nhưng cũng dè dặt hơn. Kết quả của L0-ft khẳng định bản tinh chỉnh không thể dùng độc lập nếu tách khỏi bước truy xuất.

Các kết quả trên cần được diễn giải trong một số giới hạn thực nghiệm sau:

- Tập kiểm tra có 115 câu. Khoảng tin cậy rộng (khoảng ±9 điểm % với các độ đo tự động), nên các chênh lệch nhỏ không kết luận được.
- Mỗi cấu hình chỉ chạy một lần với nhiệt độ 0,3. Chưa đo độ dao động giữa các lần chạy.
- Bản nháp và lượt rà soát đầu của đáp án tham chiếu do mô hình ngôn ngữ thực hiện. Lượt duyệt của nhóm trên 36/75 câu ghi nhận 34/36 đáp án đạt (94,4%), 1 câu sai (`t3_R463`) và 1 câu chưa chắc chắn (`t3_R439`); 39 câu còn lại chưa được duyệt trực tiếp.
- Trên tập kiểm thử độc lập, việc chấm đầy đủ 460 lượt (115 câu × 4 hệ thống) sử dụng LLM-as-a-Judge; lượt kiểm chứng mù của hai người chấm độc lập mới thực hiện trên mẫu phân tầng 40/115 lượt của hai cấu hình L7 và L7-ft (Spearman ρ = 0,79 / 0,67 / 0,72 giữa trung bình hai người và giám khảo; κ giữa hai người ở mức trung bình 0,52 / 0,50 / 0,44 do chênh lệch độ khắt khe vì không hiệu chuẩn thang điểm trước).
- Khâu soạn nháp đáp án tham chiếu, chưng cất dữ liệu tinh chỉnh RAFT và vai trò LLM-as-a-Judge đều sử dụng cùng họ mô hình thương mại Claude Opus, nên vẫn tiềm ẩn nguy cơ thiên lệch chung về văn phong. Để kiểm soát rủi ro này, kết luận của chương luôn đối chiếu đồng thời với các độ đo tự động tất định độc lập với giám khảo (độ chính xác dữ kiện then chốt, trích dẫn đúng, trích dẫn ảo, recall đoạn chuẩn), kết hợp lượt duyệt tay 36/75 đáp án tham chiếu và lượt chấm mù độc lập của hai người trên 40/115 lượt (cùng ghi nhận L7-ft trội hơn L7 về tính đúng và tính trung thực).
- Ba bảng trong kho văn bản đã được sửa tay sau khi phát hiện lỗi trích xuất qua câu hỏi của tập kiểm tra. Các bảng khác chưa được rà soát.
- Thực nghiệm chỉ dùng văn bản của một trường; chưa kiểm tra kết quả truy xuất trên bộ dữ liệu ngoài.

## 5.10 Kết luận chương

Chương này đo hệ thống trên 115 câu hỏi giữ kín. Về RQ1, truy xuất lai, xếp hạng lại và mô-đun luật có đóng góp có ý nghĩa thống kê; bộ đánh giá truy xuất có xu hướng cải thiện recall và giảm từ chối nhầm; bước tự kiểm chứng không đổi kết quả. Về RQ2, đóng góp của truy xuất và mô-đun luật lặp lại trên ba mô hình nền, còn bộ đánh giá truy xuất không hoạt động với mô hình 3 tỉ tham số. Về RQ3, bản tinh chỉnh được giám khảo chấm đúng hơn mô hình nền (3,51 so với 3,25; p = 0,013) và có ít câu chứa nội dung bịa hơn (25% so với 43%), đổi lại tỉ lệ từ chối nhầm tăng từ 9,1% lên 22,2%.

Chương 6 trình bày ứng dụng minh họa dùng cấu hình L7-ft. Chương 7 tổng kết và nêu hướng xử lý các giới hạn đã chỉ ra ở mục 5.8 và 5.9.
