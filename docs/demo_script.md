# Kịch bản demo buổi bảo vệ

> Bản 15/11/2026, khớp với Chương 6 của luận văn. Thời lượng khoảng 5 phút.
> Mục tiêu: cho hội đồng thấy ba điều mà Chương 5 đã đo: (1) câu trả lời có trích dẫn, mở được văn bản gốc; (2) câu có số liệu được tính bằng mô-đun suy luận dựa trên luật; (3) khác biệt giữa có và không có truy xuất, và giữa mô hình nền với bản tinh chỉnh.
> Không nói "hệ thống hết ảo giác". Số liệu đúng là: tỉ lệ câu có nội dung bịa giảm từ 43% xuống 25% trên tập kiểm thử độc lập.

## 1. Chuẩn bị (trước buổi bảo vệ ít nhất 30 phút)

**Máy chủ trên Colab** (mô hình 7B không chạy được trên GTX 1650 4 GB):

1. Mở `notebooks/13_demo_backend_colab.ipynb`, chọn GPU (A100 nếu có, nếu không thì L4 hoặc T4), chạy lần lượt các ô.
2. Ô làm nóng nạp sẵn hai mô hình (`qwen2.5:7b` và `qwen2.5-tdtu`) với `num_ctx` lấy từ `configs/config.yaml` (8.192). Không chạy ô này thì câu hỏi đầu tiên phải chờ nạp mô hình.
3. Ghi lại địa chỉ đường hầm cloudflared (dạng `https://...trycloudflare.com`).
4. Gọi thử `/api/health`: phải trả `status` sẵn sàng.

**Giao diện trên máy cục bộ:**

1. Chạy `start_all.bat` (máy chủ ứng dụng cổng 8000, giao diện cổng 3000), mở `http://localhost:3000`.
2. Ở mục "Backend" trên thanh bên, dán địa chỉ đường hầm, bấm "Dùng". Đèn trạng thái phải chuyển xanh.
3. Chọn cấu hình **Đầy đủ · Qwen2.5-TDTU** (L7-ft), số đoạn truy xuất 5.
4. Hỏi thử một câu để chắc mô hình đã nạp, rồi xóa hội thoại.
5. Phóng to trình duyệt (F11), tắt thông báo của máy.

**Dự phòng:** quay sẵn video ba tình huống dưới đây trên cùng hệ thống (che tên và MSSV nếu có). Nếu mạng hoặc Colab lỗi, chuyển sang video ngay, không sửa lỗi trước hội đồng.

## 2. Ba tình huống

### Tình huống 1. Câu tính toán (khoảng 2 phút)

**Lời dẫn:** "Nhiều câu hỏi của sinh viên cần so với ngưỡng trong quy chế. Mô hình ngôn ngữ dễ tính sai ở loại câu này, nên hệ thống giao phần tính cho mô-đun suy luận dựa trên luật."

**Câu hỏi:** `Em học lại 8 tín chỉ trên tổng 140 tín chỉ của chương trình, điểm trung bình tích lũy 8,2, từng bị khiển trách một lần. Em có bị hạ mức xếp loại tốt nghiệp không?`

**Chỉ cho hội đồng:**
1. Khung các bước xử lý: mô-đun luật nhận diện phép tính và cho kết quả (tỉ lệ học lại 8/140 = 5,71%, so với ngưỡng 5%).
2. Bước kiểm chứng kết luận bằng luật: giữ nguyên, bổ sung số liệu hay thay kết luận của mô hình.
3. Khung nguồn: bấm vào nguồn để mở PDF quy chế đào tạo tại đúng trang của Điều được trích.

**Câu nói kèm:** "Trên 40 câu tính toán của tập kiểm thử, điểm độ chính xác khoảng 4,8/5, vì kết quả do mô-đun luật tính."

> Trước buổi bảo vệ, chạy câu này một lần và ghi lại kết luận thực tế của hệ thống. Chỉ nói kết luận đó, không nói theo trí nhớ.

### Tình huống 2. Câu tra cứu, so sánh L0 và L7-ft (khoảng 2 phút)

**Lời dẫn:** "Để thấy vai trò của truy xuất, em hỏi cùng một câu ở hai cấu hình: chỉ dùng mô hình ngôn ngữ, và kiến trúc đầy đủ với mô hình tinh chỉnh."

**Câu hỏi:** một câu về điều kiện xét học bổng khuyến khích học tập (chọn trước, không lấy từ tập kiểm tra).

**Thao tác:**
1. Chọn **LLM thuần (No-RAG)** (L0), gửi câu hỏi. Câu trả lời không có khung nguồn.
2. Chọn **Đầy đủ · Qwen2.5-TDTU** (L7-ft), gửi lại. Chỉ khung nguồn, các bước truy xuất và quyết định của bộ đánh giá truy xuất.

**Câu nói kèm:** "Từ L0 đến L7, độ chính xác dữ kiện then chốt tăng từ 34,9% lên 60,8%."

### Tình huống 3. Câu ngoài phạm vi (khoảng 1 phút)

**Lời dẫn:** "Khi kho văn bản không có thông tin, hệ thống cần nói là không có thay vì tự trả lời."

**Câu hỏi:** `Trường có chính sách hỗ trợ tiền mua xe máy cho sinh viên không?`

**Chỉ cho hội đồng:** câu từ chối và đơn vị được gợi ý liên hệ.

**Câu nói kèm (nói thẳng điểm yếu):** "Tinh chỉnh làm mô hình thận trọng hơn: tỉ lệ từ chối nhầm tăng từ 9,1% lên 22,2%, nhiều nhất ở câu hỏi thủ tục. Đây là giới hạn em ghi ở Chương 5 và 7."

## 3. Kết thúc

"Phần demo của em đến đây là hết. Hệ thống hiện phù hợp làm công cụ tra cứu có trích dẫn để sinh viên kiểm tra lại, chưa thay được cán bộ tư vấn. Em xin nghe câu hỏi của thầy cô."

## 4. Câu hỏi hội đồng có thể hỏi

| Câu hỏi | Ý trả lời | Chỗ trong luận văn |
|---|---|---|
| Lấy gì đảm bảo LLM-as-a-Judge chấm đúng? | Độ đồng thuận người–giám khảo trên 50 câu tập thăm dò v2 đạt κ = 0,96 / 0,86 / 0,97; độ ổn định chấm lặp (test-retest) trên tập kiểm thử v3 đạt κ = 0,96 / 0,92 / 0,94; ngoài ra 34/36 đáp án tham chiếu duyệt tay đạt 94,4% (và mọi kết luận đều đối chiếu song song với độ đo tự động) | Chương 3, 5 |
| Vì sao tinh chỉnh làm từ chối nhầm tăng? | Dữ liệu RAFT có 14,9% mẫu từ chối; mô hình học thận trọng hơn, nhất là ở câu thủ tục | Chương 3, 5 |
| Vì sao Qwen2.5-3B không dùng được bộ đánh giá truy xuất? | Mô hình 3B trả đầu ra sai định dạng ở 110/115 câu, nên bước này coi như không chạy | Chương 5, 7 |
| Tập kiểm tra có bị dùng để chỉnh hệ thống không? | Không. Mọi lựa chọn chốt trên tập phát triển; tập kiểm tra chạy một lần ngày 11/11/2026 | Chương 3, 5 |
| Câu hỏi thật lấy ở đâu, có lộ thông tin sinh viên không? | Diễn đàn sinh viên TDTU; đã ẩn danh hóa liên kết, email, số điện thoại, MSSV, tên | Chương 3 |
| Khác gì REBot, URAG, MARAUS? | Mô-đun luật tính tất định và kiểm chứng kết luận; tinh chỉnh RAFT; ablation study trên tập kiểm thử độc lập | Bảng 2.2 |
| Chạy trên máy yếu được không? | L5-ft nhanh hơn (độ trễ trung vị 2,5 giây trên A100); mô hình 7B vẫn cần GPU khoảng 5 GB | Chương 6 |
