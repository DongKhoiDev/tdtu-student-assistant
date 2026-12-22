# CHƯƠNG 6. ỨNG DỤNG MINH HỌA

> Bản nháp 1 (14/11/2026). Mô tả theo mã nguồn sau PR #11 (`src/api/`, `frontend/`, `notebooks/13_demo_backend_colab.ipynb`). Chỗ đánh dấu **[HÌNH ...]** cần chụp màn hình; **[CẦN ...]** là phần còn thiếu.

## 6.1 Giới thiệu chương

Đề tài yêu cầu một ứng dụng web cho sinh viên hỏi về quy chế và xem câu trả lời kèm nguồn trích dẫn. Chương này mô tả ứng dụng đó: cách triển khai (mục 6.2), giao diện lập trình (mục 6.3), các chức năng của giao diện web (mục 6.4), một số lượt hỏi đáp minh họa trên giao diện (mục 6.5) và các giới hạn của bản hiện tại (mục 6.6).

Ứng dụng dùng đúng quy trình xử lý ở Chương 4 và đúng các cấu hình đã đo ở Chương 5, không phải một bản rút gọn riêng cho demo. Khác biệt duy nhất so với lần thực nghiệm là cửa sổ ngữ cảnh của Ollama được đặt cố định (mục 6.2.1).

## 6.2 Kiến trúc triển khai

Ứng dụng gồm ba phần:

- **Máy chủ ứng dụng** viết bằng FastAPI, gọi quy trình xử lý ở Chương 4. Khi khởi động, máy chủ nạp mô hình embedding, cơ sở dữ liệu vector ChromaDB và chỉ mục BM25 (tùy chọn nạp sẵn cross-encoder xếp hạng lại qua biến môi trường `PRELOAD_RERANKER=1`), để lượt hỏi đầu tiên không phải chờ nạp.
- **Máy chủ mô hình** Ollama, chạy hai mô hình lượng tử hóa 4-bit (Q4_K_M): Qwen2.5-7B-Instruct gốc và bản tinh chỉnh RAFT (Chương 4, mục 4.9). Trên Colab GPU, hai mô hình được giữ đồng thời trong VRAM (`OLLAMA_MAX_LOADED_MODELS=2`, `OLLAMA_FLASH_ATTENTION=1`) để chuyển đổi cấu hình không tốn thời gian nạp lại.
- **Giao diện web** viết bằng React 19, TypeScript và Vite, chạy trên trình duyệt của người dùng và gọi máy chủ ứng dụng qua HTTP. Toàn bộ mã nguồn ứng dụng và notebook triển khai công bố tại `https://github.com/DongKhoiDev/tdtu-student-assistant`.

![Hình 6.1: Sơ đồ triển khai ứng dụng](figures/hinh_6_1.png)
*Hình 6.1: Sơ đồ triển khai ứng dụng với hai chế độ chạy máy chủ (máy cục bộ và Google Colab qua đường hầm).*

### 6.2.1 Hai nơi chạy máy chủ

Mô hình 7B lượng tử 4-bit cần khoảng 4,5–5 GB bộ nhớ GPU, vượt card GTX 1650 (4 GB) của máy phát triển. Vì vậy máy chủ ứng dụng chạy được ở hai nơi, chọn ngay trên giao diện (Bảng 6.1).

**Bảng 6.1.** Hai nơi chạy máy chủ ứng dụng

| Nơi chạy | Cách dùng | Khi nào dùng |
|---|---|---|
| Máy cục bộ | `start_all.bat` chạy máy chủ ứng dụng (cổng 8000) và giao diện web (cổng 3000) | Phát triển giao diện; chạy mô hình nhỏ hoặc chia một phần mô hình sang CPU (chậm) |
| Google Colab có GPU | Notebook `13_demo_backend_colab.ipynb` cài thư viện, nạp kho vector, nạp hai mô hình vào Ollama, chạy máy chủ ứng dụng rồi mở đường hầm cloudflared ra một địa chỉ HTTPS công khai | Demo với mô hình 7B và bản tinh chỉnh |

Với cách thứ hai, giao diện web vẫn chạy trên máy cục bộ. Người dùng dán địa chỉ đường hầm vào mục "Backend" ở thanh bên và bấm "Dùng"; lựa chọn được lưu trong trình duyệt. Máy chủ và đường hầm chạy nền trong phiên Colab, nên có thể chạy lại máy chủ (ví dụ sau khi sửa mã) mà địa chỉ không đổi. GPU A100 cho tốc độ tốt nhất; T4 hoặc L4 cũng chạy được nhưng chậm hơn.

Bản ứng dụng đặt cửa sổ ngữ cảnh của Ollama là 8.192 token ở mọi lời gọi mô hình. Lý do: chỉ dẫn của bước đánh giá truy xuất (15 đoạn) dài trung bình khoảng 4.100 token và tối đa khoảng 4.900 token. Trên GPU dưới 24 GB, Ollama mặc định dùng cửa sổ 4.096 token và cắt bỏ phần đầu chỉ dẫn, làm mất cả câu hỏi. Trên máy phát triển, một chỉ dẫn 4.831 token bị cắt còn 2.050 token. Lần thực nghiệm ở Chương 5 chạy trên A100 trước khi có thay đổi này. Trên máy phát triển, sau khi đặt 8.192 token, một chỉ dẫn 4.340 token được nhận đủ, không bị cắt.

Đối với buổi bảo vệ, phần trình diễn chạy giao diện React cục bộ kết nối tới máy chủ FastAPI và Ollama trên Google Colab GPU (A100 hoặc L4/T4) qua đường hầm `cloudflared` (các tiến trình nền tách phiên bằng `start_new_session=True` để không bị ngắt ngoài ý muốn), khởi động và làm nóng hai mô hình trước tối thiểu 30 phút. Nhóm đồng thời chuẩn bị sẵn video quay trước ba tình huống minh họa trên đúng hệ thống này làm phương án dự phòng nếu mạng hoặc phiên Colab gián đoạn.

## 6.3 Giao diện lập trình

**Bảng 6.2.** Các điểm cuối của máy chủ ứng dụng

| Phương thức, đường dẫn | Chức năng |
|---|---|
| `POST /api/ask` | Nhận câu hỏi, trả về câu trả lời và nguồn trong một lần |
| `POST /api/ask/stream` | Như trên nhưng trả về dần dần qua Server-Sent Events: các bước xử lý, từng phần câu trả lời, danh sách nguồn |
| `GET /api/health` | Trạng thái kho vector (số đoạn), mô hình embedding và mô hình ngôn ngữ |
| `GET /api/documents` | Danh sách văn bản trong kho và số đoạn của mỗi văn bản |
| `GET /api/documents/raw/{tên file}` | Trả file PDF gốc để giao diện mở đúng trang được trích |
| `POST /api/feedback` | Ghi đánh giá của người dùng (điểm, nhận xét) vào file JSONL |
| `GET /api/debug/last`, `/api/debug/history` | Xem đầu vào, đầu ra của các lượt gọi mô hình gần nhất, dùng khi phát triển |

Yêu cầu hỏi đáp gồm câu hỏi, lịch sử hội thoại, có dùng truy xuất hay không, dùng mô hình gốc hay bản tinh chỉnh, số đoạn truy xuất, nhiệt độ lấy mẫu, và một bộ công tắc bật tắt từng thành phần: truy xuất lai, xếp hạng lại, mô-đun suy luận dựa trên luật, kiểm chứng kết luận bằng luật, bộ đánh giá truy xuất, chỉ dẫn theo chủ đề, tự kiểm chứng câu trả lời. Đây là cùng bộ công tắc dùng để chạy ablation study ở Chương 5.

Ngoài câu trả lời, phản hồi còn trả về danh sách nguồn (văn bản, Điều, Khoản, trang, đoạn trích, điểm liên quan), thời gian từng bước, loại phép tính nếu mô-đun luật kích hoạt, quyết định của bộ đánh giá truy xuất, hành động của bước kiểm chứng kết luận bằng luật và kết quả tự kiểm chứng. Giao diện dùng các trường này để hiện các bước xử lý (mục 6.4.3).

Ở điểm cuối dạng luồng, mỗi sự kiện là một đối tượng JSON có trường `type`. Sự kiện `step` báo một bước bắt đầu hoặc kết thúc, kèm nhãn, chi tiết và thời gian. Các sự kiện khác mang từng phần câu trả lời, danh sách nguồn và kết quả cuối. Nhờ vậy người dùng thấy hệ thống đang làm gì trong vài giây chờ, thay vì chỉ thấy biểu tượng đang tải.

## 6.4 Chức năng của giao diện web

![Hình 6.2: Toàn cảnh giao diện web ứng dụng](figures/hinh_6_2.png)
*Hình 6.2: Toàn cảnh giao diện ứng dụng sau hoàn thiện gồm thanh bên trái (lịch sử hội thoại, chuyển đổi backend cục bộ/Colab), khung hội thoại ở giữa và khung ngữ cảnh truy xuất & trích dẫn đẩy ngang bên phải (cấu hình L5-ft chạy cục bộ).*

### 6.4.1 Hỏi đáp và hội thoại nhiều lượt

Người dùng gõ câu hỏi bằng tiếng Việt tự nhiên. Màn hình đầu có bốn câu hỏi gợi ý theo bốn chủ đề hay được hỏi (học bổng, cảnh báo học vụ và buộc thôi học, nghỉ học tạm thời, hạ mức xếp loại tốt nghiệp). Câu trả lời hiện dần theo luồng, định dạng Markdown, có bảng và công thức toán (hiển thị bằng KaTeX) cho câu tính toán.

Hệ thống hỗ trợ câu hỏi nối tiếp. Khi câu hỏi hiện tại là câu nối tiếp ngắn (ví dụ "có yêu cầu điểm rèn luyện không?" sau câu hỏi về học bổng), truy vấn truy xuất được ghép với câu hỏi gốc gần nhất trong lịch sử, để không mất từ khóa chủ đề. Lịch sử hội thoại cũng được đưa vào chỉ dẫn cho mô hình, và bị cắt bớt trước tiên khi chỉ dẫn vượt cửa sổ ngữ cảnh.

Câu chào hỏi, cảm ơn, hỏi danh tính được trả lời bằng câu cố định, không qua truy xuất và mô hình. Thanh bên lưu các đoạn hội thoại trong phiên để mở lại hoặc xóa.

### 6.4.2 Chọn cấu hình

Ô nhập có một bộ chọn cấu hình nhỏ, với bốn lựa chọn ứng với các cấu hình ở Chương 5:

**Bảng 6.3.** Các cấu hình trên giao diện

| Tên trên giao diện | Cấu hình | Mô tả |
|---|---|---|
| Đầy đủ · Qwen2.5-TDTU | L7-ft | Hybrid Retrieval + Reranking + Rule Engine + CRAG & Self-Verification (RAFT) |
| Đầy đủ · Qwen2.5-7B gốc | L7 | Hybrid Retrieval + Reranking + Rule Engine + CRAG & Self-Verification (Base) |
| RAG + Rule Engine · Qwen2.5-TDTU | L5-ft | Hybrid Retrieval + Reranking + Rule Engine (bỏ CRAG & Self-Verification, nhanh hơn) |
| LLM thuần (No-RAG) | L0 | Chỉ Qwen2.5-7B gốc, không RAG và không Rule Engine |

Cùng bộ chọn có nút tăng giảm số đoạn truy xuất (1–8, mặc định 5). Bộ chọn cho phép so sánh trực tiếp trước hội đồng: hỏi cùng một câu ở L0 và L7-ft để thấy khác biệt khi có và không có truy xuất. Theo Bảng 5.14, độ trễ trung vị của L7-ft là 4,3 giây và của L5-ft là 2,5 giây trên A100; L5-ft hợp khi phần cứng chậm hơn.

### 6.4.3 Hiện các bước xử lý

Trong khi hệ thống trả lời, phía trên câu trả lời hiện danh sách các bước đang chạy và đã xong, mỗi bước kèm thời gian:

- Mô-đun suy luận dựa trên luật: loại phép tính nhận diện được và kết quả tính.
- Truy xuất: số đoạn được giữ và, nếu bật bộ đánh giá truy xuất, quyết định đủ căn cứ, chưa chắc chắn hay không đủ căn cứ, có viết lại truy vấn hay không.
- Sinh câu trả lời: tên mô hình.
- Kiểm chứng kết luận bằng luật: giữ nguyên, bổ sung số liệu hay thay kết luận.
- Tự kiểm chứng câu trả lời: kết quả, hoặc lý do bỏ qua (câu tính toán, câu từ chối).

![Hình 6.3: Khung các bước xử lý của một câu tính toán](figures/hinh_6_3.png)
*Hình 6.3: Khung hiển thị thông tin hệ thống trích xuất được và các bước xử lý kèm thời gian của câu hỏi tính toán hạ mức xếp loại tốt nghiệp (cấu hình L7-ft).*

Phần này giúp người dùng và hội đồng thấy câu trả lời được tạo ra thế nào, và giúp người phát triển tìm lỗi: một câu trả lời sai có thể do truy xuất trượt, do mô-đun luật nhận diện nhầm, hay do bước sinh.

### 6.4.4 Khung nguồn và xem văn bản gốc

Mỗi câu trả lời có khung nguồn bên phải (bố cục đẩy ngang trên màn hình rộng để không che nội dung hội thoại), liệt kê các đoạn đã đưa vào mô hình: tên văn bản, Điều, Khoản, trang, điểm liên quan (`Score: 0.xx`) và đoạn trích. Bấm vào một nguồn sẽ mở file PDF gốc ngay trong giao diện tại đúng trang của đoạn đó, hoặc mở trong tab mới. Sinh viên vì vậy đối chiếu được câu trả lời với văn bản gốc, thay vì phải tin vào câu trả lời của mô hình.

Nhãn nội bộ "THAM SỐ CHƯA CHẮC CHẮN" mà mô-đun luật gắn vào kết quả khi chưa chắc tham số (Chương 5, mục 5.8.5) được ẩn khỏi câu trả lời trên giao diện.

### 6.4.5 Các chức năng khác

- Chế độ sáng, tối.
- Đèn trạng thái kết nối máy chủ, kiểm tra định kỳ qua `/api/health`; khi mất kết nối, khung hội thoại báo lỗi và chỉ chỗ đổi máy chủ.
- Máy chủ có sẵn điểm cuối ghi đánh giá câu trả lời (`/api/feedback`), nhưng giao diện hiện tại chưa có nút đánh giá.

## 6.5 Một số lượt hỏi đáp minh họa trên giao diện

Mục này ghi nhận ba lượt hỏi đáp chạy trực tiếp trên giao diện web kết nối tới máy chủ Colab GPU (cấu hình `L7-ft`, đối chiếu với `L0` ở câu tra cứu). Cả ba câu đều do nhóm đặt mới để minh họa, không lấy từ tập kiểm thử độc lập.

### 6.5.1 Câu hỏi tính toán

Với câu hỏi (dùng chung với mục 4.10.1): *"Em học lại 8 tín chỉ trên tổng 140 tín chỉ của chương trình, điểm trung bình tích lũy 8,2, từng bị khiển trách một lần. Em có bị hạ mức xếp loại tốt nghiệp không?"*, giao diện hiển thị dòng tóm tắt tham số hệ thống trích được (`8/140 (5,71%)`, ĐTB tích lũy `8,2`, kỷ luật `khiển trách`) và 5 bước xử lý: mô-đun luật kích hoạt (`42 ms`), bộ đánh giá truy xuất kết luận chưa chắc chắn và giữ `3/13` đoạn (`27,1 s` ở lượt đầu nạp mô hình), `qwen2.5-tdtu` sinh câu trả lời (`5,8 s`), bước kiểm chứng kết luận bằng luật giữ nguyên (`0 ms`), và bỏ qua tự kiểm chứng (Hình 6.3). Câu trả lời kết luận đúng *"Bị Hạ bậc xuống Khá"* kèm 4 nguồn trích dẫn ở khung bên phải, cho phép mở trực tiếp trang 23 của *Quy chế tổ chức và quản lý đào tạo* tại Điều 31.

### 6.5.2 Câu hỏi tra cứu (đối chiếu L0 và L7-ft)

Với câu hỏi *"Điều kiện xét học bổng khuyến khích học tập của trường là gì?"*, sự khác biệt giữa hai cấu hình thể hiện rõ trên giao diện (Hình 6.4):

- Ở cấu hình L0 (`qwen2.5:7b`, `3,7 s`, 0 nguồn), mô hình trả lời chung chung và tự đưa ra điều kiện *"điểm trung bình năm (GPAX) từ 3,5 trở lên"* — nhầm sang thang điểm 4 trong khi Trường Đại học Tôn Đức Thắng dùng thang điểm 10 — và không có căn cứ văn bản.
- Ở cấu hình L7-ft (`qwen2.5-tdtu`, `18,4 s`, 5 nguồn), bộ đánh giá truy xuất giữ `5/15` đoạn (`3,7 s`), bước tự kiểm chứng xác nhận *đạt, giữ nguyên* (`1,2 s`). Câu trả lời bám đúng *Hướng dẫn học bổng, khen thưởng, hỗ trợ người học* (xét theo năm học gồm học kỳ hè, số tín chỉ tích lũy ngành chính đạt ngưỡng điều kiện, ĐTBTL các môn ngành chính từ loại Khá trở lên) và trích Khoản 2 Mục III kèm 5 đoạn nguồn (trang 12–17).

![Hình 6.4: Đối chiếu câu trả lời ở cấu hình L0 và L7-ft cho cùng câu hỏi tra cứu](figures/hinh_6_5.png)
*Hình 6.4: So sánh câu trả lời trên giao diện cho cùng câu hỏi về học bổng khuyến khích học tập giữa cấu hình L0 (trái, không truy xuất, bịa ngưỡng GPAX 3,5) và L7-ft (phải, bám văn bản và có nguồn trích dẫn).*

### 6.5.3 Câu hỏi ngoài phạm vi

Với câu hỏi *"Trường có chính sách hỗ trợ tiền mua xe máy cho sinh viên không?"* ở cấu hình `L7-ft` (`8,4 s`), mô-đun luật không kích hoạt (`0 ms`), bộ đánh giá truy xuất giữ `3/15` đoạn có độ tương đồng rất thấp (`4%–6%`), mô hình sinh câu từ chối (*"Xin lỗi, tôi không tìm thấy thông tin này trong quy chế. Em nên hỏi Phòng Tài vụ hoặc Khoa của mình..."*, `1,3 s`) và bước tự kiểm chứng tự động bỏ qua vì bản nháp là câu từ chối (Hình 6.5). Chi tiết nhỏ cần cải thiện là mô hình gợi ý theo tên gọi thông dụng "Phòng Tài vụ" thay vì đúng tên đơn vị trong văn bản ("Phòng Tài chính" hoặc "Phòng Công tác học sinh – sinh viên").

![Hình 6.5: Câu trả lời từ chối đối với câu hỏi ngoài phạm vi quy chế](figures/hinh_6_6.png)
*Hình 6.5: Xử lý câu hỏi ngoài phạm vi ở cấu hình L7-ft: mô hình từ chối đúng phạm vi, gợi ý đơn vị liên hệ và tự động bỏ qua bước tự kiểm chứng.*

## 6.6 Giới hạn của bản hiện tại

- **Phần cứng.** Mô hình 7B cần GPU từ khoảng 5 GB bộ nhớ trở lên. Bản demo dựa vào Colab; phiên Colab có giới hạn thời gian và có thể bị ngắt.
- **Bảo mật.** Máy chủ cho phép mọi nguồn gọi đến (CORS mở) và đường hầm cloudflared tạo địa chỉ công khai không có xác thực. Cách này chỉ phù hợp cho demo trong thời gian ngắn; triển khai thật cần đăng nhập bằng tài khoản sinh viên và giới hạn số lượt gọi.
- **Dữ liệu người dùng.** Điểm cuối ghi đánh giá lưu kèm nguyên văn câu hỏi, chưa ẩn danh hóa; nhật ký gỡ lỗi cũng lưu đầu vào của mô hình. Nếu triển khai cho sinh viên dùng, cần ẩn danh hóa theo cách ở Chương 3 trước khi lưu.
- **Cập nhật quy chế.** Khi trường ban hành văn bản mới, người quản trị phải chạy lại quy trình dựng kho (trích xuất, nhận dạng ký tự, phân đoạn, embedding). Giao diện chưa có chức năng quản trị kho văn bản.
- **Chưa đánh giá với người dùng thật.** Chất lượng câu trả lời đã được đo ở Chương 5, nhưng đồ án không tổ chức đợt cho sinh viên dùng thử, nên chưa có số liệu về mức hài lòng và tính dễ dùng. Đây là một hướng phát triển ở Chương 7.

## 6.7 Kết luận chương

Chương này đã mô tả ứng dụng web của đồ án: máy chủ FastAPI gọi đúng quy trình xử lý ở Chương 4, chạy trên máy cục bộ hoặc trên Colab qua đường hầm; giao diện React cho hỏi đáp nhiều lượt, chọn cấu hình theo các mức của ablation study, hiện các bước xử lý và mở văn bản gốc tại đúng trang được trích. Ứng dụng đáp ứng yêu cầu của đề tài về một ứng dụng web hiển thị câu trả lời kèm nguồn, ở mức demo; các giới hạn về phần cứng, bảo mật và việc chưa có đánh giá với người dùng thật được nêu ở mục 6.6 và là hướng phát triển ở Chương 7.
