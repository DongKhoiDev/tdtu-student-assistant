# CHƯƠNG 1. GIỚI THIỆU

> Bản nháp 1 (14/11/2026). Số liệu tóm tắt lấy từ Chương 5. Chỗ đánh dấu **[CẦN ...]** là phần còn thiếu.

## 1.1 Bối cảnh

Trường Đại học Tôn Đức Thắng ban hành nhiều văn bản quy định trực tiếp quyền lợi và nghĩa vụ của sinh viên: quy chế tổ chức và quản lý đào tạo, quy chế công tác sinh viên, quy chế đánh giá kết quả rèn luyện, các hướng dẫn học bổng, quy định chuẩn đầu ra ngoại ngữ và tin học, quy định học phí. Các văn bản này được đăng trên Cổng thông tin sinh viên dưới dạng danh mục file PDF, tìm được theo đơn vị ban hành và theo tiêu đề (Hình 1.1).

![Hình 1.1: Mục Quy chế – Quy định trên Cổng thông tin sinh viên](figures/hinh_1_1.png)
*Hình 1.1: Mục Quy chế – Quy định trên Cổng thông tin sinh viên.*

Cách tra cứu này khó dùng với sinh viên vì bốn lý do:

- Văn bản dài, chia nhiều Chương, Điều, Khoản, viết bằng ngôn ngữ hành chính. Quy chế đào tạo riêng đã có hơn 30 Điều.
- Một câu hỏi có thể cần thông tin từ nhiều văn bản. Ví dụ điều kiện xét học bổng liên quan cả hướng dẫn học bổng, quy chế đánh giá rèn luyện và quy định kỷ luật.
- Nhiều câu hỏi cần áp quy định vào trường hợp cụ thể: "em học lại 8 tín chỉ trên 140 thì có bị hạ mức xếp loại tốt nghiệp không". Sinh viên phải tự tìm ngưỡng, tự tính và tự đối chiếu các điều kiện phụ.
- Một phần văn bản là bản scan, không tìm được bằng chữ.

Thực tế, sinh viên thường đăng câu hỏi lên diễn đàn trao đổi của sinh viên và chờ người khác trả lời. Trong kho câu hỏi đồ án thu được từ Diễn đàn sinh viên TDTU (Chương 3), sau khi lọc còn 871 câu hỏi về quy chế. Nhiều câu lặp lại cùng một chủ đề (cảnh báo học vụ, học bổng, tốt nghiệp, chuẩn tiếng Anh), và câu trả lời trên diễn đàn không phải lúc nào cũng có căn cứ.

Mô hình ngôn ngữ lớn trả lời được câu hỏi bằng tiếng Việt tự nhiên, nhưng không biết quy chế riêng của một trường và có thể bịa số liệu hoặc Điều, Khoản (ảo giác). Sinh tăng cường truy xuất (RAG) khắc phục một phần bằng cách tìm các đoạn quy chế liên quan rồi đưa cho mô hình làm căn cứ. Đồ án xây dựng một hệ thống như vậy cho quy chế của trường và đo xem từng thành phần của nó giúp được bao nhiêu.

## 1.2 Vấn đề

Áp RAG vào quy chế của trường gặp ba khó khăn mà một hệ thống RAG cơ bản (truy xuất vài đoạn rồi sinh câu trả lời) chưa giải quyết:

- Về câu hỏi cần tính toán, mô hình ngôn ngữ có thể đọc đúng ngưỡng trong văn bản nhưng tính sai tỉ lệ, so sánh sai chiều hoặc quên một điều kiện phụ. Với câu hỏi về cảnh báo học vụ hay hạ mức xếp loại tốt nghiệp, một phép tính sai dẫn đến kết luận sai cho chính sinh viên hỏi.
- Về truy xuất trên văn bản quy chế, sinh viên thường hỏi bằng từ ngữ đời thường ("bị đuổi học", "rớt môn"), còn văn bản dùng thuật ngữ ("buộc thôi học", "học lại"). Nhiều văn bản có điều kiện gần giống nhau nhưng áp dụng cho việc khác: điều kiện về kỷ luật có ở cả quy định thư khen, học bổng và xét tốt nghiệp. Đoạn đúng có thể không nằm trong vài đoạn đầu, và đoạn cùng chủ đề nhưng sai việc có thể làm mô hình lấy nhầm điều kiện.
- Về độ trung thành với tài liệu, ngay cả khi tài liệu đúng đã được đưa vào, mô hình vẫn có thể thêm chi tiết từ hiểu biết chung hoặc nêu một Điều không có trong tài liệu. Ở thực nghiệm của đồ án, với mô hình chưa tinh chỉnh, giám khảo đánh dấu nội dung bịa ở 33/54 câu tra cứu đã truy xuất trúng đoạn chuẩn (Chương 5, mục 5.8.1).

Ngoài ba khó khăn kỹ thuật, còn một khó khăn về đánh giá: chưa có bộ dữ liệu công khai nào về quy chế của trường. Đánh giá trên câu hỏi do người làm đồ án tự đặt dễ cho kết quả cao hơn thực tế, vì câu tự đặt thường dùng đúng thuật ngữ và hỏi từng ý một. Bộ dữ liệu sinh tự động mà đồ án dùng ở giai đoạn đầu cũng có lỗi này (Chương 3, mục 3.8).

## 1.3 Mục tiêu và câu hỏi nghiên cứu

Mục tiêu của đồ án là xây dựng hệ thống hỏi đáp về quy định học vụ và quy chế công tác sinh viên của Trường Đại học Tôn Đức Thắng, dùng mô hình ngôn ngữ chạy cục bộ kết hợp RAG, trả lời kèm trích dẫn Điều, Khoản; và đánh giá hệ thống trên câu hỏi thật của sinh viên.

Theo đề tài được duyệt, đồ án cần:

1. Thu thập văn bản quy chế, trích xuất, làm sạch, phân đoạn và lưu vào cơ sở dữ liệu vector.
2. Dùng mô hình ngôn ngữ hỗ trợ tốt tiếng Việt và tinh chỉnh bằng LoRA/QLoRA để mô hình nắm thuật ngữ đặc thù của trường.
3. Tích hợp RAG để sinh câu trả lời kèm tham chiếu cụ thể.
4. Đánh giá bằng độ đo truy xuất, độ đo sinh và đánh giá thủ công.
5. Xây dựng ứng dụng web hiển thị câu trả lời kèm nguồn trích dẫn.

Luận điểm của đồ án: với câu hỏi về quy chế của sinh viên, một mô hình ngôn ngữ 7 tỉ tham số chạy cục bộ, khi đặt trong kiến trúc gồm truy xuất lai, mô-đun suy luận dựa trên luật, bộ đánh giá truy xuất và bước tự kiểm chứng câu trả lời, và được tinh chỉnh để dùng tài liệu truy xuất, cho câu trả lời đúng hơn và bám văn bản hơn so với chỉ dùng mô hình ngôn ngữ.

Luận điểm được kiểm tra qua ba câu hỏi nghiên cứu:

- **RQ1.** Mỗi thành phần của kiến trúc đóng góp bao nhiêu vào chất lượng câu trả lời?
- **RQ2.** Kết quả có giữ được khi thay mô hình nền không?
- **RQ3.** Tinh chỉnh mô hình để dùng tài liệu truy xuất có cải thiện câu trả lời không?

## 1.4 Phạm vi

- **Văn bản.** 32 văn bản quy chế, quy định, hướng dẫn lấy từ Cổng thông tin sinh viên tại thời điểm thu thập. Không gồm quy định riêng của từng khoa, thông báo theo đợt (lịch thi, lịch đăng ký môn) và văn bản đã hết hiệu lực.
- **Câu hỏi.** Câu hỏi bằng tiếng Việt về nội dung quy chế, gồm câu tra cứu, câu tính toán, câu thủ tục. Hệ thống không truy cập dữ liệu cá nhân của sinh viên (bảng điểm, hồ sơ); câu tính toán chỉ dùng số liệu sinh viên tự nêu.
- **Mô hình.** Mô hình có trọng số mở, chạy cục bộ ở dạng lượng tử hóa 4-bit: Qwen2.5-7B làm mô hình chính, Qwen2.5-3B và Llama-3.1-8B để so sánh. Không dùng dịch vụ mô hình thương mại trong hệ thống. Mô hình thương mại chỉ được dùng ngoài hệ thống: hỗ trợ nhóm soạn nháp đáp án tham chiếu và đáp án cho dữ liệu tinh chỉnh, và làm giám khảo khi đánh giá.
- **Ứng dụng.** Ứng dụng web ở mức demo, chưa triển khai cho toàn trường.

## 1.5 Đóng góp

1. **Dữ liệu.** Kho văn bản quy chế 953 đoạn, phân đoạn theo Điều, có nhận dạng ký tự cho trang scan kèm ngưỡng độ tin cậy. Tập kiểm thử độc lập (held-out test set) 115 câu (75 câu hỏi thật của sinh viên đã ẩn danh hóa và 40 câu tính toán có đáp án tính độc lập), tập phát triển 60 câu, có kiểm tra gần trùng giữa các tập và mã băm khóa tập kiểm thử (Chương 3).
2. **Mô-đun suy luận dựa trên luật và kiểm chứng kết luận bằng luật.** 8 loại phép tính viết từ quy chế, cho kết quả tất định; sau khi mô hình sinh câu trả lời, kết luận được đối chiếu lại với kết quả của luật (Chương 4, mục 4.3 và 4.7.1).
3. **Bộ đánh giá truy xuất và tự kiểm chứng trên mô hình 7B chạy cục bộ.** Phỏng theo CRAG và Self-Refine, dùng cùng một mô hình 7B được nhắc bằng chỉ dẫn, không huấn luyện thêm bộ đánh giá (Chương 4, mục 4.5 và 4.7.2).
4. **Tinh chỉnh để dùng tài liệu.** Dựng dữ liệu theo cách của RAFT từ câu hỏi thật, với ngữ cảnh do chính bộ truy xuất của hệ thống trả về và giới hạn tỉ lệ mẫu từ chối (Chương 4, mục 4.9).
5. **Đánh giá.** Ablation study 8 cấu hình trên ba mô hình nền và so sánh bản tinh chỉnh với mô hình nền, chạy một lần trên tập kiểm thử độc lập, có khoảng tin cậy bootstrap, kiểm định cặp và hiệu chỉnh Holm (Chương 5).
6. **Ứng dụng web** hiển thị câu trả lời kèm nguồn, các bước xử lý và mở văn bản gốc tại đúng trang được trích (Chương 6).

Trên tập kiểm thử độc lập, các kết quả chính đạt được gồm:

- Từ chỉ dùng mô hình ngôn ngữ (L0) đến kiến trúc đầy đủ (L7), độ chính xác dữ kiện then chốt tăng từ 34,9% lên 60,8%. Mô-đun suy luận dựa trên luật đóng góp mức tăng lớn nhất (+15,5 điểm %, p = 0,002).
- Truy xuất lai và xếp hạng lại tăng recall theo đoạn chuẩn từ 49,6% lên 74,8%.
- Bản tinh chỉnh được giám khảo chấm đúng hơn mô hình nền (3,51 so với 3,25 trên thang 5; p = 0,013), và tỉ lệ câu có nội dung bịa giảm từ 43% xuống 25%. Đổi lại, tỉ lệ từ chối nhầm tăng từ 9,1% lên 22,2%.
- Trên 75 câu hỏi thật, điểm độ chính xác của hệ thống tốt nhất là 2,83/5. Hệ thống hiện phù hợp làm công cụ tra cứu có trích dẫn để người dùng kiểm tra lại, chưa thay được cán bộ tư vấn.

Về mã nguồn và khả năng tái lập, toàn bộ mã nguồn hệ thống, kho 953 đoạn quy chế đã xử lý, bộ 40 câu tính toán, các kịch bản đánh giá và bảng số liệu tổng hợp được công bố tại `https://github.com/DongKhoiDev/tdtu-student-assistant`; trọng số tinh chỉnh LoRA công bố tại `https://huggingface.co/decoyy/qwen2.5-7b-tdtu-lora`. Riêng nội dung câu hỏi thật thu từ diễn đàn không đưa lên kho công khai để bảo vệ quyền riêng tư sinh viên, nhưng tập kiểm thử độc lập được xác thực tính toàn vẹn bằng mã băm SHA-256 (`b8c67762feeb403e`).

## 1.6 Cấu trúc luận văn

- **Chương 2** trình bày kiến thức nền (mô hình ngôn ngữ lớn, RAG, truy xuất lai, tinh chỉnh, phương pháp đánh giá) và các công trình liên quan.
- **Chương 3** trình bày dữ liệu: kho văn bản quy chế, kho câu hỏi thật, cách ẩn danh hóa, chia tập, soạn đáp án tham chiếu và dữ liệu tinh chỉnh.
- **Chương 4** trình bày phương pháp: kiến trúc hệ thống và từng thành phần, cách dựng dữ liệu và huấn luyện bản tinh chỉnh.
- **Chương 5** trình bày thực nghiệm, kết quả cho ba câu hỏi nghiên cứu, phân tích lỗi và các giới hạn.
- **Chương 6** trình bày ứng dụng web.
- **Chương 7** tổng kết và nêu hướng phát triển.
