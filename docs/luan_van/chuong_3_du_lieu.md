# CHƯƠNG 3. DỮ LIỆU

> Bản nháp 1 (14/11/2026). Số liệu đếm lại từ `data/processed/chunks.json`, `data/processed/ocr/`, `data/raw_question*.json`, `data/eval/` và `data/finetune/raft/` ngày 14/11/2026. Chỗ đánh dấu **[CẦN ...]** là phần còn thiếu.

## 3.1 Giới thiệu chương

Đồ án dùng hai loại dữ liệu. Loại thứ nhất là kho văn bản quy chế: các văn bản quy chế, quy định, hướng dẫn của Trường Đại học Tôn Đức Thắng, được trích xuất, làm sạch, phân đoạn và lưu vào cơ sở dữ liệu vector để hệ thống truy xuất. Loại thứ hai là kho câu hỏi thật của sinh viên, thu từ Diễn đàn sinh viên TDTU, dùng để dựng tập kiểm tra, tập phát triển và dữ liệu tinh chỉnh.

Chưa có bộ dữ liệu hỏi–đáp công khai nào về quy chế của trường, nên cả hai loại dữ liệu đều do đồ án tự xây dựng. Chương này trình bày cách làm từng bước và các con số ở mỗi bước, để người đọc kiểm tra được kết quả ở Chương 5 dựa trên dữ liệu nào.

Mục 3.2 trình bày kho văn bản. Mục 3.3 trình bày kho câu hỏi và cách ẩn danh hóa. Mục 3.4 trình bày cách chia tập và cách tránh rò rỉ giữa các tập. Mục 3.5 trình bày đáp án tham chiếu và đoạn chuẩn. Mục 3.6 trình bày bộ câu tính toán. Mục 3.7 thống kê dữ liệu tinh chỉnh. Mục 3.8 nêu lý do không dùng bộ dữ liệu sinh tự động ở giai đoạn đầu. Mục 3.9 nêu các giới hạn của dữ liệu.

## 3.2 Kho văn bản quy chế

### 3.2.1 Thu thập

Kho gồm 32 văn bản PDF lấy từ Cổng thông tin sinh viên của trường, tổng cộng 345 trang. Bảng 3.1 nhóm các văn bản theo chủ đề; danh mục đầy đủ 32 văn bản kèm số trang, số trang scan và số đoạn được liệt kê ở Bảng 3.4 cuối mục này.

**Bảng 3.1.** Văn bản trong kho theo nhóm chủ đề

| Nhóm | Văn bản tiêu biểu | Số văn bản |
|---|---|---|
| Đào tạo và học vụ | Quy chế tổ chức và quản lý đào tạo (2021); công nhận kết quả học tập và chuyển đổi tín chỉ; phương án hạ bậc tốt nghiệp; tập sự nghề nghiệp; ứng dụng công nghệ trong quản lý giáo dục | 5 |
| Công tác sinh viên và rèn luyện | Quy chế công tác sinh viên; quy chế đánh giá kết quả rèn luyện; nội dung và thang điểm rèn luyện | 3 |
| Học bổng, khen thưởng | Hai hướng dẫn học bổng, khen thưởng, hỗ trợ người học; điều kiện cấp thư khen; hai quy định về kỹ sư, cử nhân ưu tú | 5 |
| Ứng xử và kỷ luật | Bộ quy tắc ứng xử; hướng dẫn giao tiếp, ứng xử; 5 đặc điểm nhận diện sinh viên; 3 nội dung đạo đức; hai phụ lục nội dung vi phạm và hình thức xử lý | 6 |
| Thi và liêm chính học thuật | Nội quy phòng thi; nội quy thi trực tuyến; quy định kiểm soát và xử lý đạo văn | 3 |
| Chuẩn đầu ra ngoại ngữ, tin học | Ba quyết định đào tạo tiếng Anh theo chương trình; quyết định sửa đổi quy định tiếng Anh; bổ sung chứng chỉ Aptis ESOL; quyết định đào tạo Cơ sở tin học | 6 |
| Học phí | Quy định hoàn học phí; quyết định sửa đổi chế độ học phí | 2 |
| Sau đại học | Quy chế quản lý người học trình độ thạc sĩ, tiến sĩ | 1 |
| Thông tin đơn vị | Thông tin chức năng, đầu mối liên hệ các phòng ban | 1 |
| **Tổng** | | **32** |

### 3.2.2 Trích xuất văn bản và nhận dạng ký tự

Văn bản được trích xuất theo từng trang bằng thư viện PyMuPDF. Trang có dưới 10 ký tự trong lớp chữ và có ảnh nhúng được coi là trang scan. 16/32 văn bản có trang scan, phần lớn là quyết định có dấu mộc đỏ.

Trang scan được nhận dạng ký tự bằng Tesseract 5.4 với dữ liệu ngôn ngữ tiếng Việt, độ phân giải 300 dpi. Mỗi trang có kèm độ tin cậy trung bình (thang 0–100) do Tesseract trả về. Trang có độ tin cậy dưới 80 không được đưa vào kho. Lý do: một bảng học phí hay mức phí bị đọc sai số còn nguy hiểm hơn là không có thông tin, vì mô hình sẽ trích con số sai một cách tự tin. Trang bị loại được ghi vào báo cáo để người đọc đối chiếu tay; trang đã sửa tay được đánh dấu `verified` và được dùng bất kể độ tin cậy.

**Bảng 3.2.** Kết quả nhận dạng ký tự trên các trang scan

| Hạng mục | Số trang |
|---|---|
| Trang scan được nhận dạng | 171 |
| Đạt ngưỡng 80 hoặc đã sửa tay, đưa vào kho | 111 (2 trang sửa tay) |
| Dưới ngưỡng, bị loại | 60 |
| trong đó thuộc Quy định hoàn học phí | 54 |

Phần lớn trang bị loại nằm trong Quy định hoàn học phí (54/76 trang của văn bản này). Bản scan của văn bản này mờ và có nhiều bảng, nên độ tin cậy nhiều trang chỉ ở mức 50–70. Kho vì vậy chỉ có 24 đoạn từ văn bản này, và câu hỏi về hoàn học phí là nhóm hệ thống dễ thiếu căn cứ nhất. Đây là một giới hạn đã biết của kho (mục 3.9).

### 3.2.3 Sửa bảng bị trích sai

Bảng là chỗ trích xuất dễ sai nhất. Trong lượt rà soát đáp án tham chiếu của tập kiểm tra (mục 3.5), việc đối chiếu với PDF gốc đã phát hiện ba bảng không vào được kho hoặc vào sai:

1. Bảng quy đổi điểm Aptis nằm trên trang scan có độ tin cậy 77,7, dưới ngưỡng nên bị loại.
2. Bảng số tín chỉ các học phần Cơ sở tin học bị nhận dạng sai số.
3. Bảng hình thức xử lý vi phạm trong phụ lục kỷ luật sinh viên có lớp chữ, nhưng lớp chữ mất vị trí cột nên không biết lần vi phạm nào ứng với mức kỷ luật nào.

Ba bảng được sửa trước lần thực nghiệm cuối. Mỗi dòng của bảng được viết lại thành một câu đầy đủ theo chú giải cột (ví dụ: "vi phạm lần 1: khiển trách; vi phạm lần 2: cảnh cáo"), rồi đối chiếu với ảnh trang. Với trang có lớp chữ nhưng trích sai, nội dung sửa được ghi vào file đi kèm với cờ `override` (9 trang) và thay cho lớp chữ khi dựng kho.

Ba bảng này được phát hiện nhờ câu hỏi của tập kiểm tra, không phải nhờ rà soát có hệ thống. Các bảng khác trong kho chưa được rà soát; Chương 5 (mục 5.8.5) ghi nhận một trường hợp bảng xét học bổng bị trích thành chuỗi chữ liền khi chạy thử.

### 3.2.4 Làm sạch

Văn bản sau trích xuất được làm sạch theo bốn bước:

- Chuẩn hóa Unicode về dạng NFC, để cùng một chữ có dấu tiếng Việt chỉ có một cách biểu diễn. Nếu không, BM25 sẽ coi "khóa" gõ theo hai cách là hai từ khác nhau.
- Nối từ bị ngắt dòng do căn lề (ví dụ "sinh vi-" ở cuối dòng và "ên" ở đầu dòng sau thành "sinh viên").
- Bỏ ký tự điều khiển, số trang đứng riêng và khoảng trắng thừa.
- Loại đoạn trùng lặp bằng mã băm SHA-1 trên văn bản đã chuẩn hóa, vì một số nội dung lặp lại ở đầu trang hoặc giữa các phụ lục.

### 3.2.5 Phân đoạn

Văn bản quy chế có cấu trúc phân cấp Chương → Mục → Điều → Khoản. Câu hỏi của sinh viên thường được trả lời bởi một Điều hoặc một Khoản, và câu trả lời cần trích được Điều, Khoản đó. Vì vậy cách phân đoạn bám theo cấu trúc này:

- **Theo Điều.** Nhận diện tiêu đề Chương, Mục, Điều, Khoản bằng biểu thức chính quy. Điều có độ dài không quá 1.200 ký tự được giữ nguyên thành một đoạn.
- **Tách Điều dài theo ranh giới câu.** Điều dài hơn 1.200 ký tự được tách theo Khoản, rồi theo ranh giới câu, với phần chồng lấp 150 ký tự giữa hai đoạn liền kề. Tiêu đề Điều được gắn vào đầu mỗi đoạn con, để đoạn con vẫn mang tên Điều khi đứng riêng.
- **Theo kích thước.** Văn bản không có cấu trúc Điều (hướng dẫn, thông báo, phụ lục, thông tin phòng ban) được tách theo câu với cùng ngưỡng 1.200 ký tự và chồng lấp 150 ký tự.
- Đoạn ngắn hơn 30 ký tự bị bỏ.

Mỗi đoạn có mã định danh và siêu dữ liệu gồm văn bản nguồn, trang, Chương, Mục, Điều, Khoản và loại đoạn. Mã định danh của đoạn theo Điều chứa số Điều và số Khoản (ví dụ `..._dieu17_khoan1`), nhờ đó đoạn chuẩn và trích dẫn Điều trong câu trả lời có thể so khớp tự động khi đánh giá (Chương 5).

**Bảng 3.3.** Thống kê kho văn bản sau phân đoạn

| Hạng mục | Giá trị |
|---|---|
| Số văn bản | 32 |
| Số đoạn | 953 |
| Đoạn theo Điều | 526 (55,2%) |
| Đoạn tách từ Điều dài | 140 (14,7%) |
| Đoạn theo kích thước | 287 (30,1%) |
| Độ dài đoạn (ký tự): trung bình / trung vị | 636 / 573 |
| Độ dài đoạn (ký tự): ngắn nhất / dài nhất | 30 / 1.234 |
| Văn bản nhiều đoạn nhất | Quy chế tổ chức và quản lý đào tạo (137 đoạn), Quy chế công tác sinh viên (126 đoạn) |

Đoạn dài nhất vượt 1.200 ký tự một chút vì phần tiêu đề Điều được gắn thêm sau khi tách.

So với bản kho đầu tiên của đồ án (621 đoạn), kho hiện tại có thêm các văn bản scan đã nhận dạng ký tự và các bảng đã sửa. Kết quả ở Chương 5 dùng kho 953 đoạn.

### 3.2.6 Lưu trữ

Mỗi đoạn được biểu diễn thành vector 768 chiều bằng mô hình `bkai-foundation-models/vietnamese-bi-encoder`, mã hóa theo lô 32 đoạn, và lưu vào ChromaDB cùng siêu dữ liệu ở mục 3.2.5. Cùng tập đoạn được dùng để dựng chỉ mục BM25. Hai chỉ mục này là đầu vào của bước truy xuất lai ở Chương 4.

Bảng 3.4 liệt kê đầy đủ 32 văn bản quy chế trong kho kèm số trang, số trang scan (được đưa qua bước nhận dạng ký tự ở mục 3.2.2) và số đoạn có mặt trong kho 953 đoạn.

**Bảng 3.4.** Danh mục 32 văn bản quy chế trong kho dữ liệu

| STT | Nhóm chủ đề | Tên văn bản | Trang | Scan | Đoạn |
|---|---|---|---|---|---|
| 1 | Đào tạo và học vụ | Quy chế tổ chức và quản lý đào tạo (2021) | 25 | 0 | 137 |
| 2 | Đào tạo và học vụ | Quy định công nhận kết quả học tập và chuyển đổi tín chỉ | 9 | 9 | 38 |
| 3 | Đào tạo và học vụ | Thông báo phương án hạ bậc tốt nghiệp | 1 | 0 | 2 |
| 4 | Đào tạo và học vụ | Quy định về hoạt động tập sự nghề nghiệp (2018) | 2 | 2 | 11 |
| 5 | Đào tạo và học vụ | Quyết định số 2033 về ứng dụng công nghệ trong tổ chức và quản lý các hoạt động giáo dục | 14 | 14 | 59 |
| 6 | Công tác sinh viên và rèn luyện | Quy chế công tác sinh viên | 20 | 0 | 126 |
| 7 | Công tác sinh viên và rèn luyện | Quy chế đánh giá kết quả rèn luyện | 10 | 0 | 38 |
| 8 | Công tác sinh viên và rèn luyện | Nội dung và thang điểm đánh giá rèn luyện trình độ đại học | 6 | 0 | 9 |
| 9 | Học bổng, khen thưởng | Hướng dẫn học bổng, khen thưởng, hỗ trợ người học và hỗ trợ khác | 39 | 0 | 98 |
| 10 | Học bổng, khen thưởng | Hướng dẫn học bổng, khen thưởng, hỗ trợ người học, học bổng hỗ trợ cho cộng đồng và hỗ trợ khác năm học 2025–2026 | 29 | 0 | 79 |
| 11 | Học bổng, khen thưởng | Điều kiện về việc cấp thư khen học tập – rèn luyện cho sinh viên | 2 | 0 | 4 |
| 12 | Học bổng, khen thưởng | Quyết định số 2457 về cấp chứng nhận kỹ sư, cử nhân ưu tú | 3 | 3 | 14 |
| 13 | Học bổng, khen thưởng | Quy định cử nhân ưu tú (áp dụng từ tháng 9/2023) | 5 | 5 | 14 |
| 14 | Ứng xử và kỷ luật | Bộ quy tắc ứng xử của người học | 6 | 0 | 16 |
| 15 | Ứng xử và kỷ luật | Hướng dẫn giao tiếp, ứng xử cho người học | 5 | 0 | 13 |
| 16 | Ứng xử và kỷ luật | Mô tả 5 đặc điểm nhận diện sinh viên TDTU | 2 | 0 | 3 |
| 17 | Ứng xử và kỷ luật | Nhiệm vụ thực hiện 3 nội dung đạo đức | 1 | 0 | 2 |
| 18 | Ứng xử và kỷ luật | Phụ lục những điều sinh viên không được làm, nội dung vi phạm và hình thức xử lý sinh viên | 9 | 0 | 18 |
| 19 | Ứng xử và kỷ luật | Phụ lục một số nội dung vi phạm và hình thức xử lý người học trình độ thạc sĩ, tiến sĩ | 5 | 0 | 9 |
| 20 | Thi và liêm chính học thuật | Nội quy phòng thi (2020) | 5 | 5 | 18 |
| 21 | Thi và liêm chính học thuật | Quyết định số 2793 ban hành Nội quy thi trực tuyến (19/9/2023) | 5 | 5 | 23 |
| 22 | Thi và liêm chính học thuật | Quyết định số 22 ban hành quy định kiểm soát và xử lý hành vi đạo văn các sản phẩm học thuật | 20 | 20 | 42 |
| 23 | Chuẩn đầu ra ngoại ngữ, tin học | Quyết định đào tạo tiếng Anh cho chương trình tiêu chuẩn (tuyển sinh 2022) | 10 | 10 | 26 |
| 24 | Chuẩn đầu ra ngoại ngữ, tin học | Quyết định đào tạo tiếng Anh chương trình chất lượng cao (tuyển sinh 2022) | 6 | 6 | 19 |
| 25 | Chuẩn đầu ra ngoại ngữ, tin học | Quyết định đào tạo tiếng Anh cho chương trình giảng dạy bằng tiếng Anh (tuyển sinh 2022) | 6 | 6 | 16 |
| 26 | Chuẩn đầu ra ngoại ngữ, tin học | Quyết định số 457 (2026) sửa đổi, bổ sung Quy định tiếng Anh cho khóa 2024 trở về trước | 3 | 3 | 4 |
| 27 | Chuẩn đầu ra ngoại ngữ, tin học | Quyết định bổ sung danh mục chứng chỉ tiếng Anh (2023, Aptis ESOL) | 2 | 2 | 6 |
| 28 | Chuẩn đầu ra ngoại ngữ, tin học | Quyết định đào tạo các học phần Cơ sở tin học (tuyển sinh 2022) | 4 | 4 | 14 |
| 29 | Học phí | Quy định hoàn học phí | 76 | 76 | 24 |
| 30 | Học phí | Quyết định số 1276 sửa đổi, bổ sung Quyết định số 1830 | 1 | 1 | 3 |
| 31 | Sau đại học | Quy chế quản lý người học trình độ thạc sĩ, tiến sĩ | 8 | 0 | 58 |
| 32 | Thông tin đơn vị | Thông tin chức năng, đầu mối liên hệ các phòng ban | 6 | 0 | 10 |
| | **Tổng** | **32 văn bản (16 văn bản có trang scan)** | **345** | **171** | **953** |

Trong Bảng 3.4, văn bản số 18 có 9 trang được ghi đè nội dung đã sửa bảng (`override`), văn bản số 27 và 28 có 2 trang scan sửa tay (`verified`, mục 3.2.3), và văn bản số 29 (Quy định hoàn học phí) có 54/76 trang scan bị loại vì dưới ngưỡng độ tin cậy 80 (Bảng 3.2).

## 3.3 Kho câu hỏi thật của sinh viên

### 3.3.1 Vì sao dùng câu hỏi thật

Câu hỏi do người làm đồ án tự đặt thường dùng đúng thuật ngữ của quy chế và hỏi từng ý một, nên dễ truy xuất hơn câu hỏi thực tế. Sinh viên hỏi bằng từ ngữ của mình ("rớt môn", "bị đuổi học", "xét bằng"), kể hoàn cảnh cá nhân, gộp nhiều ý trong một bài và đôi khi hỏi điều quy chế không quy định. Đánh giá trên câu hỏi thật cho số liệu gần với lúc hệ thống được dùng hơn.

### 3.3.2 Thu thập và lọc

Câu hỏi được thu thập vào tháng 10/2026 từ các bài đăng hỏi đáp trên Diễn đàn sinh viên TDTU. Bảng 3.5 cho số câu qua từng bước lọc.

**Bảng 3.5.** Số câu hỏi qua các bước lọc

| Bước | Còn lại | Bị loại |
|---|---|---|
| Bài thu được | 1.750 | |
| Ẩn danh hóa sơ bộ, loại bài trùng (kể cả bản bị cắt cụt hoặc có thêm chữ ở cuối) | 1.276 | 474 |
| Loại bài về lễ tốt nghiệp, vé, chụp ảnh | | 242 |
| Loại quảng cáo, mua bán, chuyện phiếm | | 36 |
| Loại bài không phải câu hỏi | | 6 |
| Loại bài quá ngắn (dưới 25 ký tự) hoặc quá dài (trên 1.500 ký tự) | 989 | 3 |
| Loại 76 câu của tập thăm dò v2, 7 câu gần trùng với tập này và 33 câu bị đánh dấu "bỏ" khi rà soát (có câu thuộc hơn một nhóm) | 877 | 112 |
| Gộp câu gần trùng nhau | 871 | 6 |

Các bước lọc theo chủ đề dùng biểu thức chính quy. Bài về lễ tốt nghiệp bị loại vì hỏi về hậu cần sự kiện (vé mời, áo, chỗ ngồi), không phải quy chế. Kho cuối cùng gồm 871 câu.

### 3.3.3 Ẩn danh hóa

Bài đăng có thể chứa thông tin cá nhân của người hỏi. Ẩn danh hóa được làm trước mọi bước khác, kể cả trước khi gửi câu hỏi cho mô hình ngôn ngữ để soạn đáp án:

- Quy tắc tự động thay đường dẫn (kể cả đường dẫn trang cá nhân), địa chỉ email, số điện thoại, mã số sinh viên (8 chữ số hoặc dạng 3 số, 1 chữ, 4 số) bằng nhãn giữ chỗ (`[link]`, `[email]`, `[sđt]`, `[mssv]`). Tên người được thay bằng `[tên]` khi đứng sau ký hiệu gắn thẻ `@` hoặc sau các cụm tự giới thiệu như "mình là", "em tên là".
- Câu còn nghi có tên người hoặc thông tin định danh sau bước tự động được gắn cờ để người đọc lại: 8 câu ở tập kiểm tra và 7 câu ở tập phát triển. Kết quả rà soát trực tiếp toàn bộ 15 câu gắn cờ cho thấy không có câu nào còn chứa họ tên sinh viên hoặc thông tin định danh cá nhân; cả 15 trường hợp đều là cảnh báo giả do cụm từ viết hoa (tên ngành, tên môn học hoặc tên địa danh).

Câu hỏi thật không được đưa vào kho mã nguồn. Kho mã nguồn chỉ lưu mã định danh câu và mã băm của tập kiểm tra (mục 3.4.2). Ví dụ câu hỏi trong luận văn được chọn từ các câu đã ẩn danh và được diễn đạt lại khi cần.

### 3.3.4 Phân loại câu hỏi

Mỗi câu được gán một trong năm loại. Loại quyết định cách hệ thống được đánh giá ở câu đó, ví dụ câu ngoài phạm vi được chấm theo việc có từ chối đúng không.

**Bảng 3.6.** Năm loại câu hỏi

| Loại | Định nghĩa |
|---|---|
| Tra cứu | Hỏi nội dung một quy định: điều kiện, mức, thời hạn, hình thức xử lý |
| Tính toán | Cần tính hoặc đối chiếu ngưỡng theo quy chế (điểm trung bình, cảnh báo học vụ, hạ mức xếp loại tốt nghiệp) |
| Thủ tục | Hỏi cách làm, nơi nộp, đơn vị giải quyết |
| Ngoài phạm vi | Kho văn bản không có câu trả lời; hệ thống cần từ chối và chỉ nơi hỏi |
| Mơ hồ | Thiếu thông tin để trả lời dứt khoát; hệ thống cần nêu các trường hợp hoặc hỏi lại |

Loại ban đầu do chương trình gợi ý dựa trên từ khóa và việc mô-đun suy luận dựa trên luật có nhận diện được câu tính toán hay không. Gợi ý này chỉ là điểm xuất phát; loại cuối cùng được chốt khi soạn và duyệt đáp án tham chiếu (mục 3.5).

## 3.4 Chia tập

### 3.4.1 Các tập

**Bảng 3.7.** Các tập dữ liệu và vai trò

| Tập | Số câu | Thành phần | Vai trò |
|---|---|---|---|
| Tập kiểm thử độc lập (held-out test set) | 115 | 75 câu hỏi thật và 40 câu tính toán (mục 3.6) | Chạy một lần duy nhất ở lần thực nghiệm cuối |
| Tập phát triển | 60 | Câu hỏi thật | Chỉnh chỉ dẫn, bộ đánh giá truy xuất, truy xuất; chọn bản tinh chỉnh |
| Tập thăm dò v2 | 76 | Câu hỏi thật | Đã dùng để phân tích lỗi và sửa hệ thống, không dùng để kết luận |
| Dữ liệu tinh chỉnh | 732 câu → 523 mẫu | Câu hỏi thật còn lại | Tinh chỉnh Qwen2.5-7B (mục 3.7) |

75 câu kiểm tra và 60 câu phát triển được lấy ngẫu nhiên từ kho 871 câu với hạt giống cố định (20261103). Bảng 3.8 cho phân bố loại câu.

**Bảng 3.8.** Phân bố loại câu ở tập kiểm tra và tập phát triển

| Loại | Tập kiểm tra (câu hỏi thật) | Câu tính toán soạn riêng | Tập phát triển |
|---|---|---|---|
| Tra cứu | 45 | | 32 |
| Thủ tục | 20 | | 15 |
| Tính toán | 2 | 40 | 2 |
| Ngoài phạm vi | 6 | | 8 |
| Mơ hồ | 2 | | 3 |
| **Tổng** | **75** | **40** | **60** |

Câu hỏi thật hiếm khi là câu tính toán đủ tham số (chỉ 2/75 câu ở tập kiểm tra). Nếu chỉ dùng câu hỏi thật, tập kiểm tra không đủ câu để đo mô-đun suy luận dựa trên luật. 40 câu tính toán ở mục 3.6 bù phần này. Nhóm ngoài phạm vi (6 câu) và mơ hồ (2 câu) phản ánh đúng tỉ lệ tự nhiên khi lấy mẫu ngẫu nhiên từ câu hỏi thật; do cỡ mẫu nhỏ, Chương 5 chỉ mô tả kết quả của hai nhóm này, không kiểm định thống kê. Chương 5 báo cáo riêng kết quả của hai phần khi cần.

### 3.4.2 Tránh rò rỉ giữa các tập

Câu hỏi trên diễn đàn hay bị đăng lại với lời lẽ gần giống nhau. Nếu một câu ở tập kiểm tra có bản gần giống trong dữ liệu tinh chỉnh hay trong tập dùng để chỉnh hệ thống, kết quả đo sẽ cao hơn thực tế. Đồ án dùng ba lớp kiểm tra:

1. **Gần trùng theo ký tự.** Hai câu được coi là gần trùng khi độ tương đồng Jaccard trên tập 3-gram ký tự đạt từ 0,7 trở lên; mỗi cụm gần trùng chỉ giữ một câu. Với tập thăm dò v2 và với dữ liệu tinh chỉnh, ngưỡng chặt hơn (0,5): câu nào gần giống bất kỳ câu nào của tập kiểm tra, tập phát triển hay tập thăm dò v2 đều bị loại.
2. **Kiểm tra lại bằng embedding.** Độ tương đồng cosine lớn nhất giữa một câu của tập kiểm tra, tập phát triển và tập thăm dò v2 là 0,76; không cặp nào đạt 0,85.
3. **Khóa tập kiểm tra.** Mã băm SHA-256 tính trên mã định danh và nội dung câu hỏi của tập kiểm tra được ghi lại khi chia tập (`b8c67762feeb403e`, 16 ký tự đầu). Mã băm được kiểm tra lại trước lần thực nghiệm cuối để bảo đảm tập không bị đổi sau khi khóa.

Quy tắc dùng tập: mọi điều chỉnh hệ thống (chỉ dẫn, bộ đánh giá truy xuất, tham số truy xuất, chọn bản tinh chỉnh) chỉ dựa trên tập phát triển. Trước lần thực nghiệm cuối, tập kiểm tra chỉ được dùng để soạn và duyệt đáp án tham chiếu. Ba bảng bị trích sai ở mục 3.2.3 được phát hiện trong lúc duyệt đáp án này; việc sửa kho văn bản theo phát hiện đó là một tác động của tập kiểm tra lên hệ thống, và được ghi lại ở đây để người đọc cân nhắc.

## 3.5 Đáp án tham chiếu và đoạn chuẩn

Mỗi câu của tập kiểm tra và tập phát triển có một đáp án tham chiếu và danh sách đoạn chuẩn. Đoạn chuẩn là các đoạn trong kho chứa căn cứ cho đáp án, kèm câu trích nguyên văn. Đoạn chuẩn dùng để đo recall theo đoạn chuẩn của bước truy xuất; đáp án tham chiếu dùng cho độ chính xác dữ kiện then chốt và cho LLM làm giám khảo.

Nhóm nghiên cứu soạn đáp án tham chiếu với sự hỗ trợ của mô hình ngôn ngữ lớn. Nhóm thiết kế quy trình soạn, gồm hướng dẫn soạn, khung đáp án (trả lời trực tiếp, số liệu, căn cứ) và các bước kiểm tra; mô hình ngôn ngữ lớn sinh bản nháp theo hướng dẫn đó. Quy trình gồm bốn lượt:

1. **Soạn nháp.** Mô hình ngôn ngữ lớn thương mại (Claude Opus) đọc câu hỏi đã ẩn danh cùng các đoạn truy xuất được, soạn đáp án nháp theo hướng dẫn của nhóm và chỉ ra đoạn chuẩn kèm câu trích.
2. **Kiểm tra trích dẫn tự động.** Chương trình kiểm tra từng câu trích có xuất hiện nguyên văn trong đoạn được nêu (cho phép khác khoảng trắng). Đáp án có câu trích không khớp bị trả lại soạn tiếp.
3. **Rà soát độc lập bằng mô hình khác.** Nhóm dùng một mô hình khác rà soát lại từng đáp án nháp, tự tra kho văn bản và PDF gốc. Lượt này sửa 26/75 đáp án của tập kiểm tra và đổi loại 12 câu; ba bảng bị trích sai ở mục 3.2.3 được phát hiện ở lượt này.
4. **Nhóm duyệt.** Nhóm nghiên cứu đọc toàn bộ 26 đáp án bị sửa và 10 đáp án lấy ngẫu nhiên (hạt giống cố định) trong số được đánh giá đúng, đối chiếu với văn bản gốc. Kết quả: 34/36 đáp án đạt (94,4%), gồm 10/10 đáp án ở nhóm mẫu ngẫu nhiên và 24/26 đáp án ở nhóm bị sửa. Hai trường hợp không đạt thuộc nhóm bị sửa: một đáp án tham chiếu sai (`t3_R463`, liên quan việc công nhận chứng chỉ Aptis ESOL cho khóa 2024 khi kho văn bản chỉ có quyết định năm 2023 ghi đến khóa 2022 trở về trước) và một câu ở mức chưa chắc chắn (`t3_R439`, văn bản không nêu rõ môn học lại nhiều lần có cộng dồn số tín chỉ hay không). Vì tập kiểm tra đã được khóa trước lần thực nghiệm cuối, đáp án tham chiếu giữ nguyên theo lần chạy đã công bố; sai số nhỏ này (1–2/115 câu) được ghi nhận ở mục giới hạn và không làm thay đổi các kết luận thống kê ở Chương 5.

Vì bản nháp và lượt rà soát đầu do mô hình ngôn ngữ thực hiện, quy trình này có rủi ro: lỗi chung của hai mô hình có thể lọt qua, và giám khảo ở Chương 5 có thể ưu ái câu trả lời giống văn phong đáp án tham chiếu. Lượt duyệt của nhóm và việc chấm mù ở Chương 5 nhằm giảm rủi ro này, không loại bỏ được hoàn toàn.

**Bảng 3.9.** Đoạn chuẩn ở các tập

| Tập | Số câu có đoạn chuẩn | Số đoạn chuẩn trung bình mỗi câu |
|---|---|---|
| Tập kiểm tra, câu hỏi thật | 75/75 | 2,7 |
| Tập kiểm tra, câu tính toán | 40/40 | 1,7 |
| Tập phát triển | 52/60 | 2,0 |

Ở tập kiểm tra, cả câu ngoài phạm vi cũng có đoạn chuẩn: đó là đoạn gần nhất mà đáp án tham chiếu dựa vào để chỉ nơi cần hỏi, thường là đoạn thông tin phòng ban. Ở tập phát triển, 8 câu không có đoạn chuẩn đều là câu ngoài phạm vi.

## 3.6 Bộ câu tính toán

40 câu tính toán được soạn từ khuôn câu hỏi với nhiều cách diễn đạt, kết hợp bộ tham số chọn tay sao cho số câu có kết luận "có" và "không" gần cân bằng (ví dụ 4 câu bị cảnh báo học vụ và 4 câu không bị).

Điểm quan trọng là đáp án được tính độc lập với mô-đun suy luận dựa trên luật: chương trình soạn câu tự cài lại phép tính từ điều khoản quy chế, không gọi mô-đun luật để lấy đáp án. Sau đó hai kết quả được đối chiếu; câu nào mô-đun luật trích sai tham số hoặc ra kết luận khác vẫn được giữ trong tập, và được tính là lỗi của mô-đun luật. Câu trích căn cứ của mỗi câu được kiểm tra là đoạn nguyên văn trong kho. Cả 40 câu đã được người duyệt.

**Bảng 3.10.** Phân bố câu tính toán theo dạng

| Dạng | Căn cứ | Số câu |
|---|---|---|
| Hạ mức xếp loại tốt nghiệp | Điều 31 | 12 |
| Cảnh báo học vụ | Điều 17 | 8 |
| Điểm trung bình học kỳ và xếp loại học lực | Khoản 4 Điều 27; Bảng 3 Điều 26 | 8 |
| Dự báo điểm trung bình tích lũy so với mục tiêu | Khoản 3 Điều 27 | 6 |
| Quy đổi điểm số sang điểm chữ | Bảng 1 Điều 24 | 4 |
| Xếp loại điểm rèn luyện | Điều 11, Quy chế đánh giá kết quả rèn luyện | 2 |
| **Tổng** | | **40** |

Các điều trên thuộc Quy chế tổ chức và quản lý đào tạo (2021), trừ dòng cuối. Trong quá trình làm, giám khảo phát hiện hai câu cảnh báo học vụ thiếu điều kiện "dưới 3,00 ở 2 học kỳ liên tiếp" trong đáp án; hai câu này đã được sửa trước lần thực nghiệm cuối.

Bộ câu này đo khả năng của hệ thống với câu tính toán đủ tham số. Nó không đo được khả năng xử lý câu tính toán theo cách sinh viên thật hỏi (thiếu tham số, kể lẫn với hoàn cảnh), vì câu hỏi thật loại này quá ít. Ngoài ra, cả 40 câu mới được nhóm tự đối chiếu theo văn bản quy chế, chưa có người thẩm định độc lập thứ hai giải lại chỉ từ văn bản gốc; đây là một giới hạn của bộ câu tính toán.

## 3.7 Dữ liệu tinh chỉnh

Cách dựng dữ liệu tinh chỉnh theo RAFT được trình bày ở mục 4.9.3. Mục này thống kê các thành phần dữ liệu:

- **Câu hỏi.** Từ kho 871 câu, bỏ câu của tập kiểm tra, tập phát triển, tập thăm dò v2, các câu gần trùng với ba tập này và các câu mô-đun luật từ chối tất định (không qua mô hình ngôn ngữ nên không có gì để học), còn 732 câu. Tất cả là câu hỏi thật; 24 câu có mô-đun luật kích hoạt nên ngữ cảnh có kèm kết quả tính.
- **Đáp án.** Đáp án được soạn theo cùng cách với đáp án tham chiếu: nhóm xây dựng bộ hướng dẫn soạn, mô hình ngôn ngữ lớn sinh bản nháp theo hướng dẫn đó. Mỗi câu được gán một trong ba mức theo mức tài liệu truy xuất trả lời được: đủ 118 câu, một phần 334 câu, không 280 câu (trong 452 câu đủ hoặc một phần, 7 câu có câu trích không khớp nguyên văn với đoạn nguồn và bị loại). Tỉ lệ câu "một phần" và "không" cao phản ánh đặc điểm của câu hỏi thật: nhiều câu hỏi về việc cụ thể (lịch, kết quả, trường hợp cá nhân) mà quy chế không nêu, hoặc bộ truy xuất lấy chưa đúng đoạn.
- **Mẫu huấn luyện.** Sau khi thêm mẫu chỉ có đoạn nhiễu và giới hạn tổng số mẫu có đích là từ chối ở mức tối đa 15%, dữ liệu gồm 523 mẫu, chia theo câu hỏi thành 467 mẫu huấn luyện và 56 mẫu validation.

**Bảng 3.11.** Thành phần dữ liệu tinh chỉnh

| Loại mẫu | Huấn luyện | Validation |
|---|---|---|
| Có đoạn đúng, đáp án đầy đủ | 106 | 11 |
| Có đoạn đúng, đáp án một phần | 291 | 37 |
| Tài liệu không trả lời được, đích là từ chối | 51 | 7 |
| Chỉ có đoạn nhiễu, đích là từ chối | 19 | 1 |
| **Tổng** | **467** | **56** |

Mẫu có đích là từ chối chiếm 78/523 mẫu (14,9%). Phần lớn câu "không" (280 câu) bị bỏ do giới hạn này. Lần dựng đầu với giới hạn 30% (567 mẫu huấn luyện, 68 mẫu validation) làm mô hình từ chối nhầm 45,9% số câu có đáp án trên tập phát triển, nên bị loại.

Do giới hạn thời gian, 523 đáp án tinh chỉnh chưa được người duyệt trực tiếp từng mẫu mà chỉ qua bước kiểm tra trích dẫn nguyên văn tự động; giới hạn này được ghi nhận ở mục 3.9 và Chương 7.

![Hình 3.1: Phân bố loại câu hỏi đánh giá và thành phần dữ liệu tinh chỉnh RAFT](figures/hinh_3_1.png)
*Hình 3.1: (a) Phân bố năm loại câu hỏi trên tập kiểm thử độc lập (115 câu) và tập phát triển (60 câu); (b) Thành phần bốn nhóm mẫu trong tập dữ liệu tinh chỉnh RAFT (523 mẫu, tỉ lệ mẫu từ chối được giới hạn ở 14,9%).*

Để minh họa trực quan chuỗi tiền xử lý từ bài đăng diễn đàn đến mẫu đánh giá và mẫu huấn luyện RAFT, Bảng 3.12 trình bày các ví dụ tiêu biểu (mọi thông tin định danh minh họa đều ở dạng giữ chỗ, không chứa dữ liệu cá nhân thật).

**Bảng 3.12.** Ví dụ minh họa quá trình tiền xử lý câu hỏi và cấu trúc mẫu tinh chỉnh RAFT

| Giai đoạn / Loại mẫu | Dữ liệu đầu vào (hoặc ngữ cảnh) | Đầu ra sau xử lý / Đáp án đích |
|---|---|---|
| Ẩn danh hóa bài đăng | Bài đăng có kèm đường dẫn trang cá nhân, MSSV (8 chữ số) và tên sau cụm tự giới thiệu | Thay tự động bằng nhãn giữ chỗ `[link]`, `[mssv]`, `[tên]`, `[sđt]`, `[email]`; câu còn cụm viết hoa nghi vấn được gắn cờ duyệt tay |
| Phân loại & gán đoạn chuẩn (tập kiểm thử, `t3_R422`) | *"Cách tính điểm trung bình tích lũy của trường mình tính thế nào?"* | Loại: `tra cứu`; Đoạn chuẩn: Khoản 3 và Khoản 4 Điều 27 (*Quy chế tổ chức và quản lý đào tạo*, 2021) kèm câu trích nguyên văn đã kiểm tự động |
| Mẫu RAFT có đoạn đúng + đoạn nhiễu (`raft_R576`) | Câu hỏi thật về *"rớt kỹ năng mấy lần có bị hạ bằng không"* + 5 đoạn truy xuất (2 đoạn đúng về Điều 31 & Thông báo hạ bậc; 3 đoạn nhiễu về TSNN, rèn luyện, tiếng Anh) | Đáp án đích bám đúng Điều 31 (chỉ hạ một mức cho bằng Giỏi/Xuất sắc khi học lại vượt 5% tổng tín chỉ) và nêu rõ phần quy chế hiện có chưa tách riêng môn kỹ năng |
| Mẫu RAFT chỉ có đoạn nhiễu (nhóm từ chối) | Câu hỏi thật + 5 đoạn truy xuất lấy từ câu hỏi khác không chung văn bản nguồn nào | Đáp án đích từ chối chuẩn (*"Xin lỗi, tôi không tìm thấy thông tin này trong quy chế..."*) kèm gợi ý phòng ban liên hệ |

## 3.8 Bộ dữ liệu sinh tự động ở giai đoạn đầu

Giai đoạn đầu, đồ án dùng một bộ 1.500 cặp hỏi–đáp sinh từ khuôn câu, chia 1.050/225/225 cho huấn luyện, validation và kiểm tra. Bộ này không được dùng cho bất kỳ kết quả nào ở Chương 5, vì hai lỗi:

- Tập kiểm tra trùng nội dung với tập huấn luyện, và cả bộ chỉ có 64 đáp án khác nhau. Điểm BLEU, ROUGE cao trên bộ này phản ánh việc mô hình nhớ mẫu câu trả lời, không phản ánh khả năng trả lời câu hỏi mới.
- Tập validation của lần tinh chỉnh thứ hai trùng câu hỏi với tập huấn luyện ở 233/278 dòng (1.322 dòng huấn luyện chỉ có 563 câu hỏi khác nhau), nên hàm mất mát trên tập validation không cho biết mô hình tổng quát hóa thế nào.

Hai lỗi này là lý do đồ án chuyển sang câu hỏi thật, chia tập có kiểm tra gần trùng và khóa tập kiểm tra như ở mục 3.4.

## 3.9 Giới hạn của dữ liệu

- **Kho văn bản chưa đầy đủ.** 60 trang scan bị loại vì độ tin cậy nhận dạng thấp, trong đó 54 trang của Quy định hoàn học phí. Bảng trong kho chưa được rà soát có hệ thống; ba bảng đã sửa được phát hiện nhờ tập kiểm tra.
- **Quy chế thay đổi theo thời gian.** Kho dữ liệu phản ánh hiện trạng văn bản tại thời điểm thu thập. Khi trường ban hành văn bản sửa đổi, kho cần dựng lại; hệ thống không tự biết văn bản nào hết hiệu lực.
- **Tập kiểm tra nhỏ ở một số nhóm.** Nhóm ngoài phạm vi (6 câu) và mơ hồ (2 câu) quá nhỏ để kiểm định thống kê. Câu tính toán chủ yếu là câu soạn riêng.
- **Đáp án tham chiếu soạn với sự hỗ trợ của mô hình ngôn ngữ.** Lượt duyệt của nhóm mới làm một phần (mục 3.5).
- **Một nguồn câu hỏi.** Câu hỏi chỉ đến từ Diễn đàn sinh viên TDTU, nên phân bố chủ đề phản ánh những gì sinh viên trên diễn đàn đó quan tâm, không nhất thiết đại diện cho mọi sinh viên.

## 3.10 Kết luận chương

Chương này đã trình bày hai nguồn dữ liệu của đồ án. Kho văn bản gồm 32 văn bản quy chế, 953 đoạn, phân đoạn theo Điều để câu trả lời trích được Điều, Khoản. Kho câu hỏi gồm 871 câu hỏi thật đã ẩn danh hóa, từ đó dựng tập kiểm thử độc lập 115 câu (75 câu thật và 40 câu tính toán), tập phát triển 60 câu và 523 mẫu tinh chỉnh, với kiểm tra gần trùng giữa các tập và mã băm khóa tập kiểm thử. Chương 4 trình bày kiến trúc hệ thống dùng kho văn bản này; Chương 5 đo hệ thống trên các tập vừa mô tả.
