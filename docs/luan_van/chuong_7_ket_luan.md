# CHƯƠNG 7. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 7.1 Kết quả đạt được

Đồ án đã xây dựng hệ thống hỏi đáp về quy định học vụ và quy chế công tác sinh viên của Trường Đại học Tôn Đức Thắng. Bảng 7.1 đối chiếu kết quả với các yêu cầu của đề tài được duyệt.

**Bảng 7.1.** Đối chiếu kết quả với yêu cầu của đề tài

| Yêu cầu | Kết quả | Chương |
|---|---|---|
| Thu thập văn bản quy chế, trích xuất, làm sạch, phân đoạn, lưu vào cơ sở dữ liệu vector | 32 văn bản, 345 trang, nhận dạng ký tự cho 16 văn bản có trang scan; 953 đoạn phân đoạn theo Điều, lưu trong ChromaDB và chỉ mục BM25 | 3 |
| Mô hình ngôn ngữ hỗ trợ tiếng Việt | Qwen2.5-7B-Instruct chạy cục bộ ở dạng 4-bit; so sánh thêm Qwen2.5-3B và Llama-3.1-8B | 4, 5 |
| Tinh chỉnh bằng LoRA/QLoRA | Tinh chỉnh QLoRA Qwen2.5-7B trên 467 mẫu dựng theo cách của RAFT từ câu hỏi thật; được giám khảo chấm đúng hơn mô hình nền (p = 0,013) | 4, 5 |
| Tích hợp RAG, câu trả lời kèm tham chiếu | Truy xuất lai, xếp hạng lại, mô-đun suy luận dựa trên luật, bộ đánh giá truy xuất, bước kiểm chứng; câu trả lời nêu Điều, Khoản và văn bản | 4 |
| Đánh giá bằng độ đo truy xuất, độ đo sinh, đánh giá thủ công | Tập kiểm thử độc lập 115 câu; độ đo tự động, LLM-as-a-Judge chấm mù, kiểm định thống kê. Nhóm duyệt 36/75 đáp án tham chiếu câu hỏi thật (34/36 đạt); hai người chấm mù độc lập 40/115 lượt L7/L7-ft (Spearman ρ = 0,79 / 0,67 / 0,72 với giám khảo; κ giữa hai người = 0,52 / 0,50 / 0,44) | 3, 5 |
| Ứng dụng web hiển thị câu trả lời kèm nguồn | Ứng dụng React và FastAPI, chạy trên máy cục bộ hoặc Colab; hiện nguồn và mở văn bản gốc tại đúng trang | 6 |

## 7.2 Trả lời các câu hỏi nghiên cứu

### 7.2.1 RQ1: Mỗi thành phần đóng góp bao nhiêu

Trên Qwen2.5-7B, độ chính xác dữ kiện then chốt tăng từ 34,9% (L0, chỉ mô hình ngôn ngữ) lên 60,8% (L7, kiến trúc đầy đủ). Các bước còn có ý nghĩa thống kê sau hiệu chỉnh Holm gồm:

- truy xuất bằng dense vector (recall theo đoạn chuẩn +49,6 điểm %, trích dẫn đúng +37,6 điểm %);
- truy xuất lai (recall theo đoạn chuẩn +14,8 điểm %, trích dẫn đúng +13,9 điểm %);
- mô-đun suy luận dựa trên luật (+15,5 điểm % dữ kiện then chốt, p = 0,002).

Xếp hạng lại tăng recall thêm 10,4 điểm % (p = 0,014) nhưng không còn ý nghĩa sau hiệu chỉnh. Bộ đánh giá truy xuất tăng recall 7,0 điểm % (p = 0,056) và giảm tỉ lệ từ chối nhầm từ 16,2% xuống 8,1%, nhưng chưa đạt ý nghĩa thống kê. Bước tự kiểm chứng không làm đổi kết quả, trong khi tăng độ trễ p90 từ 6,4 lên 8,8 giây.

### 7.2.2 RQ2: Kết quả có giữ được khi thay mô hình nền

Đóng góp của truy xuất và mô-đun luật lặp lại trên cả ba mô hình: dữ kiện then chốt ở L5 đạt 60–64% với cả ba, dù ở L0 chênh nhau nhiều (9,5% đến 34,9%). Đóng góp của bộ đánh giá truy xuất thì phụ thuộc mô hình. Với Qwen2.5-3B, bước này trả đầu ra không đúng định dạng ở 110/115 câu nên trên thực tế không chạy. Theo giám khảo, Qwen2.5-7B cho câu trả lời đúng hơn Qwen2.5-3B (p = 0,0013); chênh lệch với Llama-3.1-8B chưa đạt ý nghĩa thống kê (p = 0,076).

### 7.2.3 RQ3: Tinh chỉnh để dùng tài liệu có cải thiện câu trả lời

Có, khi đặt trong kiến trúc đầy đủ:

- Bản tinh chỉnh (L7-ft) được chấm 3,51 so với 3,25 của mô hình nền (hơn 36, bằng 62, kém 17 câu; p = 0,013, sau hiệu chỉnh Holm 0,025).
- Tỉ lệ câu có nội dung bịa giảm từ 43% xuống 25%, tỉ lệ trích dẫn ảo giảm từ 12,2% xuống 4,3%.
- Cái giá là tỉ lệ từ chối nhầm tăng từ 9,1% lên 22,2%, chủ yếu ở câu thủ tục.
- Khi không có truy xuất, bản tinh chỉnh chỉ đạt 12,9% dữ kiện then chốt, thấp hơn mô hình nền (34,9%). Mô hình học cách dựa vào tài liệu được đưa vào, không học thuộc quy chế.

Đề tài được duyệt đặt mục tiêu khắc phục ảo giác. Kết quả đo được là mức giảm, không phải loại bỏ: với hệ thống tốt nhất, giám khảo vẫn đánh dấu nội dung bịa ở 25% câu trả lời trên toàn tập và 32% trên câu hỏi thật.

## 7.3 Bài học rút ra

- Dữ liệu đánh giá quyết định độ tin cậy của kết luận. Bộ 1.500 cặp hỏi–đáp sinh tự động ở giai đoạn đầu cho điểm BLEU cao vì tập kiểm tra trùng tập huấn luyện. Chỉ khi chuyển sang câu hỏi thật, tách tập có kiểm tra gần trùng và khóa tập kiểm tra, các kết quả mới phân biệt được thành phần nào thực sự có ích.
- Cách dựng dữ liệu tinh chỉnh quan trọng hơn bản thân việc có tinh chỉnh hay không. Tinh chỉnh bằng cặp hỏi–đáp không kèm tài liệu làm mô hình kém hơn mô hình nền khi có RAG (−12,4 điểm % dữ kiện then chốt), trong khi tinh chỉnh trên mẫu có ngữ cảnh truy xuất cải thiện chất lượng câu trả lời. Tỉ lệ mẫu từ chối trong dữ liệu cũng ảnh hưởng mạnh: giới hạn 30% làm mô hình từ chối nhầm 45,9% trên tập phát triển; với giới hạn 15%, tỉ lệ từ chối nhầm trên tập kiểm tra vẫn gấp hơn hai lần mô hình nền (22,2% so với 9,1%).
- Phần tính toán nên giao cho mô-đun luật thay vì để mô hình ngôn ngữ tự suy luận. Ở 40 câu tính toán, cả bốn hệ thống L7 được giám khảo chấm (ba mô hình nền và bản tinh chỉnh) đều đạt điểm độ chính xác 4,45–4,80/5; khác biệt giữa các hệ thống chủ yếu nằm ở câu tra cứu và thủ tục.
- Phần lớn lỗi còn lại nằm ở bước sinh câu trả lời. Mô hình nền truy xuất trúng đoạn chuẩn ở 54/65 câu tra cứu và thủ tục nhưng chỉ 12 câu đạt điểm độ chính xác từ 4 trở lên.
- Lỗi trích xuất bảng rất khó phát hiện bằng độ đo tự động. Ba bảng bị trích sai chỉ được phát hiện khi đối chiếu đáp án với PDF gốc, bởi đánh giá tự động không nhận ra sai sót nằm ngay trong kho văn bản.

## 7.4 Hạn chế

### 7.4.1 Về kết quả

Điểm độ chính xác trên câu hỏi thật còn thấp (2,83/5 với hệ thống tốt nhất; 25% câu đạt từ 4 trở lên). Bản tinh chỉnh từ chối nhầm nhiều hơn mô hình nền, còn bước tự kiểm chứng không cải thiện kết quả vì dựa trên cùng ngữ cảnh đã truy xuất.

### 7.4.2 Về dữ liệu

- 60 trang scan bị loại vì độ tin cậy nhận dạng thấp, phần lớn thuộc quy định hoàn học phí.
- Các bảng ngoài ba bảng đã sửa chưa được rà soát có hệ thống.
- Câu hỏi chỉ đến từ Diễn đàn sinh viên TDTU, còn câu tính toán chủ yếu là câu soạn riêng.
- Đáp án tham chiếu của câu hỏi thật và dữ liệu tinh chỉnh được soạn nháp bằng mô hình ngôn ngữ. Với tập kiểm thử độc lập, nhóm đã duyệt 36/75 câu (26 câu bị rà soát sửa và 10 câu lấy ngẫu nhiên), ghi nhận 34/36 đạt, 1 sai và 1 chưa chắc chắn; 39 câu còn lại và dữ liệu tinh chỉnh chưa được người duyệt trực tiếp.

### 7.4.3 Về đánh giá

- Tập kiểm tra có 115 câu, nên khoảng tin cậy rộng (khoảng ±9 điểm % với độ đo tự động), và mỗi cấu hình chỉ chạy một lần.
- Trên tập kiểm thử độc lập, việc chấm đầy đủ 460 lượt dựa trên LLM-as-a-Judge (độ ổn định chấm lặp κ = 0,96 / 0,92 / 0,94). Hai thành viên nhóm đã thực hiện chấm mù độc lập trên mẫu phân tầng 40/115 lượt của L7 và L7-ft, cho tương quan hạng cao giữa trung bình hai người với giám khảo (Spearman ρ = 0,79 / 0,67 / 0,72) và xác nhận cùng xu hướng L7-ft trội hơn L7 về tính đúng và tính trung thực; tuy nhiên hệ số κ tuyệt đối giữa hai người mới ở mức trung bình (0,52 / 0,50 / 0,44) do chênh lệch mức độ khắt khe khi không hiệu chuẩn thang điểm trước, và chưa có người chấm độc lập ngoài nhóm.
- Thực nghiệm mới tiến hành trên văn bản quy chế của một trường đại học.

### 7.4.4 Về ứng dụng

- Mô hình 7B cần GPU từ khoảng 5 GB bộ nhớ nên bản demo vẫn phụ thuộc vào Google Colab.
- Ứng dụng chưa có xác thực người dùng, chưa có chức năng quản trị kho văn bản và chưa tổ chức đợt cho sinh viên dùng thử.

## 7.5 Hướng phát triển

Mỗi hướng dưới đây tương ứng trực tiếp với một hạn chế đã nêu ở mục 7.4:

1. Giảm từ chối nhầm của bản tinh chỉnh: dữ liệu tinh chỉnh hiện có 291 mẫu trả lời một phần, mỗi mẫu kết thúc bằng ý "quy chế hiện có không nêu…", khiến mô hình có thể học nêu ý này cả khi tài liệu trả lời đủ. Hướng xử lý là rà soát lại nhóm mẫu một phần, thử nghiệm giảm tỉ lệ mẫu từ chối dưới 15% và chọn ngưỡng phù hợp trên tập phát triển.
2. Kiểm chứng dựa trên nguồn độc lập: thay bước tự kiểm chứng hiện tại bằng kiểm chứng từng khẳng định (tách câu trả lời thành các khẳng định rồi truy xuất lại căn cứ độc lập cho từng khẳng định, theo hướng Chain-of-Verification của Dhuliawala và cs., 2023) để không phụ thuộc vào cùng ngữ cảnh đã dùng lúc sinh.
3. Nâng cao chất lượng xử lý bảng: rà soát có hệ thống các bảng trong kho, áp dụng công cụ nhận dạng bảng hoặc mô hình thị giác cho trang scan, và nhận dạng lại các trang bị loại của quy định hoàn học phí với độ phân giải cao hơn.
4. Mở rộng mô-đun luật: bổ sung loại phép tính cho học bổng (kết hợp điểm học tập, điểm rèn luyện và kỷ luật) và chuẩn đầu ra ngoại ngữ (quy đổi chứng chỉ), đồng thời bỏ yêu cầu bắt buộc nhập điểm trung bình tích lũy khi không điều kiện hạ mức xếp loại nào thỏa.
5. Mở rộng quy mô đánh giá theo ba hướng:
   - Mở rộng đánh giá thủ công có bước hiệu chuẩn thang điểm trước (kèm người chấm độc lập ngoài nhóm) và kiểm chứng chéo bằng một giám khảo LLM thuộc họ mô hình khác.
   - Chạy lặp mỗi cấu hình nhiều lần để đo độ dao động.
   - Đánh giá truy xuất lai trên một bộ dữ liệu pháp luật tiếng Việt công khai (như ALQAC) để kiểm tra khả năng tổng quát hóa ngoài phạm vi văn bản của trường.
6. Chuẩn bị triển khai thử nghiệm thực tế:
   - Thêm đăng nhập bằng tài khoản sinh viên và giới hạn số lượt gọi.
   - Ẩn danh hóa tự động câu hỏi trước khi lưu nhật ký.
   - Tổ chức đợt dùng thử cho một nhóm sinh viên nhằm đo mức độ hài lòng và thu thập câu hỏi mới cho tập kiểm thử kế tiếp.
7. Bổ sung cơ chế cập nhật quy chế: xây dựng chức năng quản trị để thêm, thay văn bản và dựng lại kho chỉ mục, đồng thời gắn ngày hiệu lực vào siêu dữ liệu của từng đoạn để hệ thống ưu tiên văn bản mới và cảnh báo khi trích dẫn văn bản đã sửa đổi.

## 7.6 Kết luận

Đồ án cho thấy một mô hình ngôn ngữ 7 tỉ tham số chạy cục bộ, khi đặt trong kiến trúc có truy xuất lai, mô-đun suy luận dựa trên luật và bộ đánh giá truy xuất, và được tinh chỉnh để dùng tài liệu truy xuất, trả lời câu hỏi về quy chế của trường đúng hơn và ít bịa hơn so với chỉ dùng mô hình ngôn ngữ. Các con số được đo một lần trên tập câu hỏi thật giữ kín, có kiểm định thống kê. Hệ thống ở mức hiện tại phù hợp làm công cụ tra cứu quy chế có trích dẫn, giúp sinh viên tìm đúng Điều, Khoản rồi tự kiểm tra lại trong văn bản gốc. Để trả lời đáng tin cho các câu hỏi phức tạp của sinh viên, cần tiếp tục giảm từ chối nhầm, kiểm chứng bằng nguồn độc lập và đánh giá với người dùng thật. Toàn bộ mã nguồn, kịch bản tái lập thực nghiệm và trọng số tinh chỉnh LoRA được công bố tại `https://github.com/DongKhoiDev/tdtu-student-assistant` và `https://huggingface.co/decoyy/qwen2.5-7b-tdtu-lora` nhằm phục vụ kiểm chứng khoa học và phát triển tiếp theo.
