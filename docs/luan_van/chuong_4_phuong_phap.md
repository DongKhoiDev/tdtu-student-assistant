# CHƯƠNG 4. PHƯƠNG PHÁP ĐỀ XUẤT

> Bản nháp 1 (14/11/2026). Mô tả theo mã nguồn ở commit `17b5db7` (lần thực nghiệm cuối). Chỗ đánh dấu **[CẦN ...]** phải bổ sung trước khi nộp; **[HÌNH ...]** là hình cần vẽ. Trích dẫn ghi dạng (Tác giả, năm), sẽ đổi sang số thứ tự khi chốt danh mục tài liệu tham khảo.

## 4.1 Giới thiệu chương

Chương 1 (mục 1.2) đã chỉ ra ba vấn đề khi dùng RAG cho văn bản quy chế. Thứ nhất, câu hỏi của sinh viên dùng từ ngữ đời thường, khác thuật ngữ trong văn bản, nên truy xuất dễ trượt. Thứ hai, nhiều câu hỏi cần tính toán hoặc đối chiếu ngưỡng (điểm trung bình, tỉ lệ tín chỉ học lại), là việc mô hình ngôn ngữ hay làm sai. Thứ ba, mô hình có thể thêm chi tiết không có trong tài liệu dù đã được đưa đúng đoạn văn bản.

Chương này trình bày kiến trúc hệ thống để xử lý ba vấn đề đó. Mỗi thành phần được mô tả theo cùng một khung: vấn đề cần giải quyết, công trình đã có, cách đồ án làm, và điểm khác với công trình gốc. Mục 4.2 trình bày kiến trúc tổng quát. Mục 4.3 đến 4.8 mô tả từng khối. Mục 4.9 trình bày cách tinh chỉnh mô hình. <!-- CHỜ DEMO: Mục 4.10 đưa một câu hỏi đi qua toàn bộ luồng xử lý. -->

Cách xây dựng kho văn bản và các tập câu hỏi được trình bày ở Chương 3. Kết quả đo từng thành phần được trình bày ở Chương 5.

## 4.2 Kiến trúc tổng quát

![Hình 4.1: Lưu đồ kiến trúc hệ thống](figures/hinh_4_1.png)
*Hình 4.1: Lưu đồ kiến trúc hệ thống.*

Trong Hình 4.1, khối nền xanh là bước có gọi mô hình ngôn ngữ; nhãn L1–L7 ở góc mỗi khối cho biết khối đó bắt đầu có từ cấu hình nào của ablation study (Chương 5).

Hệ thống nhận một câu hỏi tiếng Việt và trả về câu trả lời kèm danh sách đoạn văn bản làm căn cứ. Luồng xử lý gồm bảy bước:

1. **Mô-đun suy luận dựa trên luật** nhận diện câu hỏi cần tính toán, trích tham số và tính kết quả theo quy chế (mục 4.3).
2. **Truy xuất lai** lấy các đoạn văn bản bằng BM25 và dense vector, hợp nhất bằng RRF, rồi **xếp hạng lại** bằng cross-encoder (mục 4.4).
3. **Bộ đánh giá truy xuất** gán nhãn mức liên quan cho từng đoạn ứng viên, quyết định có đủ căn cứ không và chọn tối đa 5 đoạn. Nếu không đủ căn cứ, hệ thống **viết lại truy vấn** và truy xuất lại một lần (mục 4.5).
4. **Dựng chỉ dẫn** gồm chỉ dẫn chung, **chỉ dẫn theo chủ đề** và kết quả tính của mô-đun luật nếu có (mục 4.6).
5. **Mô hình ngôn ngữ** Qwen2.5-7B đã tinh chỉnh sinh câu trả lời (mục 4.9).
6. **Kiểm chứng**: câu tính toán được **kiểm chứng kết luận bằng luật**; câu tra cứu được **tự kiểm chứng**, sai thì sinh lại một lần (mục 4.7).
7. **Hậu xử lý** câu trả lời (mục 4.8).

Kiến trúc dựa trên ý tưởng của CRAG (Yan và cs., 2024): đánh giá chất lượng tài liệu truy xuất trước khi sinh, và xử lý khác nhau tùy kết quả đánh giá. Đồ án khác CRAG ở bốn điểm. Bộ đánh giá là mô hình ngôn ngữ được nhắc (prompting), không phải mô hình T5 tinh chỉnh riêng. Khi không đủ căn cứ, hệ thống viết lại truy vấn và tìm lại trong kho quy chế, không tìm kiếm web, vì câu trả lời chỉ được dựa trên văn bản của trường. Hệ thống không có bước phân rã và tái hợp tri thức. Ngoài ra, đồ án thêm hai thành phần CRAG không có: mô-đun luật cho câu tính toán và bước kiểm chứng sau khi sinh.

Mọi bước dùng mô hình ngôn ngữ trong một cấu hình dùng cùng một mô hình nền. Hệ thống chạy hoàn toàn cục bộ qua Ollama, không gọi dịch vụ bên ngoài, nên câu hỏi của sinh viên không rời khỏi máy chủ.

## 4.3 Mô-đun suy luận dựa trên luật

### 4.3.1 Vấn đề

Nhiều câu hỏi của sinh viên là bài toán có đáp án xác định: "em có 7 tín chỉ học lại trên 140 tín chỉ thì có bị hạ bậc tốt nghiệp không", "điểm trung bình học kỳ 1,8 có bị cảnh báo học tập không". Mô hình ngôn ngữ có thể đọc đúng ngưỡng trong tài liệu nhưng tính sai phép chia, so sánh sai chiều, hoặc quên một điều kiện phụ.

### 4.3.2 Công trình liên quan

Ý tưởng giao phần tính toán cho một bộ thực thi tất định đã có trong PAL (Gao và cs., 2023b): mô hình ngôn ngữ sinh chương trình, trình thông dịch Python chạy chương trình để ra kết quả. Đồ án đi theo cùng hướng nhưng không để mô hình sinh chương trình. Các luật được viết sẵn từ quy chế, mô hình chỉ diễn giải kết quả.

### 4.3.3 Cách làm

Mô-đun gồm ba phần.

**Kho luật.** Các ngưỡng, bảng quy đổi và mức xếp loại được ghi trong một tệp cấu hình riêng (`configs/academic_rules.yaml`), mỗi luật kèm Điều, Khoản của văn bản gốc. Khi quy chế thay đổi, chỉ cần sửa tệp này.

**Nhận diện và trích tham số.** Từ câu hỏi, mô-đun xác định loại bài toán bằng từ khóa và mẫu biểu thức chính quy, rồi trích các con số đi kèm (điểm trung bình tích lũy, điểm rèn luyện, số tín chỉ học lại, tổng số tín chỉ, mức kỷ luật). Bảng 4.1 liệt kê 8 loại bài toán.

**Bảng 4.1.** Các loại bài toán của mô-đun luật

| Loại | Ví dụ câu hỏi | Căn cứ |
|---|---|---|
| Hạ mức xếp loại tốt nghiệp | Học lại 7/140 tín chỉ, bị khiển trách, có bị hạ bậc không | Điều 31 (Bảng 4), Quy chế đào tạo |
| Cảnh báo học vụ | Điểm trung bình học kỳ thấp có bị cảnh báo không | Điều 17, Quy chế đào tạo |
| Xét học bổng khuyến khích học tập | Với điểm học tập và điểm rèn luyện này, có được học bổng loại nào | Hướng dẫn học bổng, khen thưởng, hỗ trợ người học |
| Quy đổi thang điểm | 7,5 điểm là điểm chữ gì | Điều 24 (Bảng 1), Quy chế đào tạo |
| Xếp loại rèn luyện | 78 điểm rèn luyện xếp loại gì | Quy chế đánh giá kết quả rèn luyện |
| Tính điểm trung bình và xếp loại học lực | Ba môn A, B+, C với số tín chỉ 3, 3, 2 | Điều 24, Khoản 4 Điều 27, Điều 26 (Bảng 3), Quy chế đào tạo |
| Công thức điểm trung bình | Điểm trung bình tích lũy được tính thế nào | Điều 24, Quy chế đào tạo |
| Dự báo điểm trung bình | Kỳ sau cần bao nhiêu điểm để đạt mức mong muốn | Điều 24, Quy chế đào tạo |

**Tính kết quả.** Mỗi loại có một hàm Python tính kết quả từ tham số và kho luật. Ví dụ với hạ mức xếp loại tốt nghiệp:

$$\text{Tỉ lệ học lại} = \frac{\text{Số tín chỉ học lại}}{\text{Tổng số tín chỉ chương trình}} \times 100\%$$

rồi so với ngưỡng 5% và đối chiếu mức kỷ luật. Kết quả gồm kết luận, các con số trung gian và căn cứ.

### 4.3.4 Kết hợp với mô hình ngôn ngữ

Kết quả của mô-đun luật không được trả thẳng cho người dùng. Nó được đóng gói thành một đoạn ngữ cảnh có nhãn "kết quả đã tính", đặt trước các đoạn truy xuất, để mô hình ngôn ngữ diễn giải cùng các điều khoản liên quan. Cách này giữ được phần giải thích tự nhiên của mô hình, đồng thời bước kiểm chứng ở mục 4.7.1 bảo đảm kết luận không bị đổi.

Có hai trường hợp đặc biệt:

- **Thiếu tham số.** Nếu câu hỏi thiếu một tham số quyết định (ví dụ hỏi hạ bậc tốt nghiệp nhưng không nêu tổng số tín chỉ), mô-đun không đưa kết luận cuối. Nó đưa kết luận theo từng trường hợp và đánh dấu tham số chưa chắc chắn, để mô hình trả lời có điều kiện và hỏi lại.
- **Dữ liệu đầu vào phi lý.** Nếu tham số nằm ngoài miền giá trị (điểm trung bình lớn hơn 10, hoặc lớn hơn 4 khi câu hỏi nói rõ thang 4; số tín chỉ học lại lớn hơn tổng số tín chỉ; điểm rèn luyện ngoài 0–100), hệ thống trả lời trực tiếp bằng thông báo của mô-đun luật, không gọi mô hình ngôn ngữ.

## 4.4 Truy xuất lai và xếp hạng lại

### 4.4.1 Vấn đề

Truy xuất bằng dense vector nắm được nghĩa của câu hỏi nhưng dễ bỏ sót các từ khóa chính xác như số hiệu văn bản, "Điều 31", tên chứng chỉ (TOEIC, MOS). BM25 bắt tốt các từ khóa này nhưng không hiểu cách diễn đạt khác nghĩa. Ngoài ra, thứ hạng của cả hai phương pháp đều dựa trên biểu diễn riêng của câu hỏi và đoạn văn, nên đoạn đúng có thể nằm ở hạng thấp.

### 4.4.2 Cách làm

**Mở rộng truy vấn.** Trước khi truy xuất, câu hỏi được thêm các thuật ngữ quy chế tương ứng với từ ngữ đời thường theo một bảng ánh xạ viết tay (ví dụ "bị đuổi học" thêm "buộc thôi học").

**Truy xuất dense vector.** Câu hỏi được mã hóa bằng `bkai-foundation-models/vietnamese-bi-encoder` (768 chiều) và tìm các đoạn gần nhất theo độ tương đồng cosine trong ChromaDB.

**Truy xuất thưa.** BM25Okapi (Robertson và Zaragoza, 2009) chạy song song trên cùng kho đoạn. Bộ tách từ giữ nguyên số hiệu văn bản (như `22/QĐ-TDTU`) và ghép một số từ ghép học vụ. Tên văn bản, Điều, Khoản được ghép vào nội dung lập chỉ mục của mỗi đoạn để BM25 bắt được câu hỏi nêu đích danh điều khoản.

**Hợp nhất bằng RRF.** Hai danh sách được hợp nhất bằng Reciprocal Rank Fusion (Cormack và cs., 2009):

$$\text{RRF}(d) = \frac{w_{\text{dense}}}{k + \text{rank}_{\text{dense}}(d)} + \frac{w_{\text{sparse}}}{k + \text{rank}_{\text{sparse}}(d)}$$

với $k = 60$ và $w_{\text{dense}} = w_{\text{sparse}} = 0{,}5$. RRF chỉ dùng thứ hạng nên không phải chuẩn hóa hai thang điểm khác nhau.

**Xếp hạng lại.** 20 đoạn đầu sau RRF được chấm lại bằng cross-encoder `BAAI/bge-reranker-v2-m3`. Khác bi-encoder, cross-encoder đọc câu hỏi và đoạn văn cùng lúc nên đánh giá mức liên quan chính xác hơn, đổi lại chậm hơn. Vì vậy chỉ dùng cho 20 ứng viên.

**Lọc đoạn khác chủ đề.** Một số văn bản có điều kiện gần giống nhau nhưng dùng cho việc khác: điều kiện "không bị kỷ luật từ khiển trách trở lên" có ở cả quy định thư khen, học bổng và xét tốt nghiệp. Khi câu hỏi thuộc một chủ đề rõ (tốt nghiệp, cảnh báo học vụ, học bổng, nghỉ học tạm thời), hệ thống bỏ các đoạn thuộc văn bản của chủ đề dễ nhầm. Nếu lọc xong không còn đoạn nào, hệ thống giữ danh sách gốc.

## 4.5 Bộ đánh giá truy xuất và viết lại truy vấn

### 4.5.1 Vấn đề

Ở cấu hình không có bộ đánh giá, hệ thống đưa thẳng 5 đoạn đầu sau xếp hạng lại cho mô hình. Đoạn đúng có thể nằm ở hạng 6 trở đi. Ngược lại, 5 đoạn đầu có thể chứa đoạn cùng chủ đề nhưng không trả lời câu hỏi, khiến mô hình lấy nhầm điều kiện.

### 4.5.2 Công trình liên quan

CRAG (Yan và cs., 2024) dùng một bộ đánh giá nhẹ (T5-large tinh chỉnh) để chấm mức liên quan của tài liệu truy xuất. Tùy điểm, hệ thống xếp vào ba mức Correct, Incorrect, Ambiguous: Correct thì tinh lọc tài liệu, Incorrect thì bỏ tài liệu và tìm kiếm web, Ambiguous thì kết hợp cả hai. Self-RAG (Asai và cs., 2023) huấn luyện mô hình sinh các token phản tỉnh để tự đánh giá tài liệu và câu trả lời. Viết lại truy vấn trước khi truy xuất được Ma và cs. (2023) nghiên cứu cho RAG.

### 4.5.3 Cách làm

**Gán nhãn.** Hệ thống lấy 15 đoạn ứng viên sau xếp hạng lại. Mỗi đoạn được cắt còn khoảng 700 ký tự: phần đầu đoạn, cộng cửa sổ chứa nhiều từ của câu hỏi nhất. Toàn bộ 15 đoạn được đưa vào một lượt gọi mô hình ngôn ngữ (nhiệt độ 0). Mô hình trả về một đối tượng JSON gồm:

- nhãn cho từng đoạn: *liên quan* (trả lời trực tiếp, toàn bộ hoặc một phần), *liên quan một phần* (cùng chủ đề, dùng làm bối cảnh), *không liên quan*;
- mức bao phủ của cả nhóm đoạn: *đủ*, *một phần*, *không*;
- thông tin còn thiếu, nếu mức bao phủ chưa đủ.

Một lượt gọi cho cả 15 đoạn thay vì 15 lượt riêng giúp giữ độ trễ ở mức chấp nhận được trên phần cứng cục bộ.

**Quyết định bằng quy tắc.** Kết luận ba mức do chương trình quyết định từ nhãn, không do mô hình ngôn ngữ tự kết luận:

**Bảng 4.2.** Quy tắc quyết định của bộ đánh giá truy xuất

| Điều kiện | Kết luận |
|---|---|
| Có ít nhất một đoạn *liên quan* và mức bao phủ *đủ* | Đủ căn cứ |
| Có đoạn *liên quan*; hoặc có đoạn *liên quan một phần* và mức bao phủ khác *không* | Chưa chắc chắn |
| Còn lại | Không đủ căn cứ |
| Đầu ra không phải JSON hợp lệ | Không xác định được |

**Chọn đoạn.** Ba đoạn đầu theo xếp hạng lại luôn được giữ. Bộ đánh giá chỉ được thêm đoạn *liên quan* rồi *liên quan một phần* ở hạng thấp hơn, đến tối đa 5 đoạn và tổng 6.000 ký tự. Luôn giữ ít nhất một đoạn. Khi đầu ra không xác định được, hệ thống giữ 5 đoạn đầu theo xếp hạng lại.

Quy tắc giữ ba đoạn đầu được thêm sau khi đo trên tập phát triển. Ở thiết kế ban đầu, bộ đánh giá được quyền loại cả đoạn hạng cao, và nó đã gán "không liên quan" cho đoạn chuẩn ở hạng 1–3 trong một số câu, làm recall giảm. Như vậy, trong thiết kế cuối, bộ đánh giá chỉ bổ sung đoạn, không loại đoạn.

**Viết lại truy vấn.** Chỉ khi kết luận là *không đủ căn cứ*, mô hình được yêu cầu viết lại câu hỏi thành một truy vấn ngắn (5–15 từ) dùng thuật ngữ của quy chế, giữ nguyên các con số, và ưu tiên phần thông tin còn thiếu. Hệ thống truy xuất và đánh giá lại với truy vấn mới, rồi giữ lượt có kết luận tốt hơn; nếu bằng nhau thì giữ lượt đầu. Việc viết lại chỉ làm một lần. Trên tập phát triển, mức *chưa chắc chắn* chiếm gần hết số câu, nên viết lại cả ở mức này chỉ làm tăng độ trễ.

### 4.5.4 Khác với CRAG

Bộ đánh giá của CRAG là mô hình riêng được tinh chỉnh trên dữ liệu gán nhãn. Đồ án không có dữ liệu gán nhãn mức liên quan cho văn bản quy chế, nên dùng chính mô hình nền với chỉ dẫn. Đồ án thêm nhãn *liên quan một phần* và mức bao phủ. Đồ án cũng không cho bộ đánh giá loại đoạn hạng đầu, vì đo trên tập phát triển cho thấy mô hình 7B không đủ tin cậy cho việc đó.

## 4.6 Dựng chỉ dẫn cho mô hình

### 4.6.1 Chỉ dẫn chung

Chỉ dẫn hệ thống (system prompt) yêu cầu mô hình:

- chỉ trả lời dựa trên ngữ cảnh được cung cấp;
- trích dẫn Điều, Khoản, tên văn bản;
- khi ngữ cảnh có kết quả đã tính, chép đúng các con số đó và giữ nguyên kết luận;
- chỉ trả lời "không tìm thấy thông tin trong quy chế" khi ngữ cảnh không có thông tin liên quan và không có kết quả tính;
- xưng "em" với sinh viên;
- trình bày công thức bằng LaTeX.

Câu trả lời có kết quả tính theo khung ba phần: **Kết luận** (một câu trả lời thẳng), **Số liệu** (các con số đã tính), **Căn cứ** (từng điều kiện kèm Điều, Khoản).

### 4.6.2 Chỉ dẫn theo chủ đề

Phân tích lỗi trên tập thăm dò v2 cho thấy một số lỗi lặp lại theo chủ đề: kết luận "chưa đủ điều kiện tốt nghiệp" khi mới xét một điều kiện; nhầm cảnh báo học vụ với buộc thôi học; nhầm thôi học tự nguyện với buộc thôi học. Đồ án thêm chỉ dẫn riêng cho bốn chủ đề: tốt nghiệp, cảnh báo học vụ và buộc thôi học, học bổng, nghỉ học tạm thời và thôi học. Mỗi chỉ dẫn chỉ được chèn khi câu hỏi chứa từ khóa của chủ đề.

Chỉ dẫn theo chủ đề không ghi số Điều hay ngưỡng điểm. Mọi con số phải lấy từ ngữ cảnh truy xuất, để chỉ dẫn không trở thành một nguồn kiến thức thứ hai có thể lỗi thời khi quy chế đổi.

Kèm theo là quy tắc trình bày cho câu tra cứu: câu đầu trả lời thẳng câu hỏi, mục **Số liệu** liệt kê con số đúng như ngữ cảnh, mục **Căn cứ** ghi Điều, Khoản, tên văn bản.

### 4.6.3 Giới hạn độ dài

Chỉ dẫn sinh câu trả lời được giới hạn trong 4.096 token, tính cả 512 token dành cho câu trả lời. Nếu chỉ dẫn, lịch sử hội thoại và các đoạn vượt quá phần còn lại, hệ thống cắt lịch sử cũ trước, rồi đến các đoạn ở cuối.

## 4.7 Kiểm chứng câu trả lời

### 4.7.1 Kiểm chứng kết luận bằng luật (câu tính toán)

Với câu có kết quả của mô-đun luật, chương trình đối chiếu câu trả lời của mô hình với kết quả tính:

- **Kết luận ngược với kết quả tính** (ví dụ mô hình viết "không bị hạ bậc" trong khi tỉ lệ học lại vượt 5%): thay toàn bộ câu trả lời bằng phần giải thích của mô-đun luật.
- **Kết luận đúng nhưng thiếu con số chính** (tỉ lệ phần trăm, điểm trung bình mới): nối thêm một dòng số liệu.
- **Còn lại:** giữ nguyên.

Khi so số, chương trình chấp nhận cả dấu phẩy lẫn dấu chấm thập phân và sai số làm tròn 0,01. Khi tham số chưa chắc chắn (mục 4.3.4), bước này không ép kết luận vì kết quả tính lúc đó dựa trên giả định.

### 4.7.2 Tự kiểm chứng câu trả lời (câu tra cứu)

Câu tra cứu không có kết quả tính để đối chiếu, nên đồ án dùng chính mô hình ngôn ngữ để kiểm tra bản nháp. Cách làm gần với Self-Refine (Madaan và cs., 2023) và Chain-of-Verification (Dhuliawala và cs., 2023), nhưng chỉ làm một vòng.

Mô hình nhận câu hỏi, các đoạn đã dùng và bản nháp, rồi tìm ba loại lỗi sai sự thật:

1. con số, tỉ lệ, mốc thời gian, Điều, Khoản không khớp tài liệu;
2. khẳng định không có trong tài liệu;
3. lấy quy định của chủ đề khác làm căn cứ.

Mô hình được dặn không yêu cầu bổ sung ý và không bắt lỗi diễn đạt, vì các yêu cầu đó làm câu trả lời dài thêm mà không đúng hơn. Đầu ra là JSON gồm "đạt hay không" và nhận xét. Nếu không đạt và nhận xét chỉ ra lỗi cụ thể, hệ thống gửi lại chỉ dẫn sinh ban đầu kèm bản nháp và nhận xét, yêu cầu viết lại một lần.

Bước này bị bỏ qua trong ba trường hợp:

- câu tính toán, vì đã có kiểm chứng bằng luật;
- bản nháp là câu từ chối, vì trên tập phát triển, sửa câu từ chối làm câu ngoài phạm vi thành câu trả lời bịa;
- đầu ra của bước kiểm tra không đọc được, hoặc nhận xét chỉ chép lại câu mẫu.

## 4.8 Hậu xử lý

Câu trả lời cuối được làm sạch: bỏ phần suy nghĩ nội bộ nếu mô hình sinh ra, bỏ nhãn nội bộ của ngữ cảnh (ví dụ nhãn đánh dấu tham số chưa chắc chắn), chuẩn hóa ký hiệu công thức về `$...$` và `$$...$$`. Danh sách nguồn trả về cho giao diện gồm tên văn bản, Điều, Khoản và số trang của từng đoạn đã dùng.

## 4.9 Tinh chỉnh mô hình

### 4.9.1 Mục đích

Đề tài yêu cầu tinh chỉnh mô hình để nắm thuật ngữ đặc thù của trường. Có hai cách hiểu việc này: nạp kiến thức quy chế vào tham số mô hình, hoặc dạy mô hình kỹ năng dùng tài liệu quy chế được đưa vào. Đồ án chọn cách thứ hai, vì ba lý do. Kiến thức trong tham số không cập nhật được khi quy chế đổi. Mô hình không trích được nguồn cho thứ nó nhớ. Và RAG đã đảm nhận phần kiến thức.

Kỹ năng cần dạy gồm: đọc các đoạn truy xuất và bỏ qua đoạn nhiễu; trích đúng Điều, Khoản; trả lời theo khung của hệ thống; từ chối khi tài liệu không có thông tin. Thuật ngữ đặc thù (điểm trung bình tích lũy, hạ mức xếp loại tốt nghiệp, buộc thôi học) được học qua chính các đoạn quy chế trong mẫu huấn luyện.

### 4.9.2 Bài học từ hai lần tinh chỉnh đầu

Hai lần tinh chỉnh đầu dùng cặp hỏi–đáp không kèm đoạn quy chế, sinh từ khuôn câu. Trên tập thăm dò v2, khi đặt trong hệ thống có RAG, bản tinh chỉnh này kém mô hình nền 12,4 điểm % về độ chính xác dữ kiện then chốt (p = 0,003). Mô hình đã học thuộc mẫu câu trả lời và vẫn trả lời theo trí nhớ khi có tài liệu. Kết quả này là lý do đồ án chuyển sang cách dựng dữ liệu có ngữ cảnh.

### 4.9.3 Dựng dữ liệu theo RAFT

RAFT (Zhang và cs., 2024) huấn luyện mô hình trên mẫu gồm câu hỏi, một tập tài liệu có cả tài liệu đúng lẫn tài liệu nhiễu, và câu trả lời trích dẫn từ tài liệu đúng. Một phần mẫu chỉ có tài liệu nhiễu, để mô hình không học cách luôn tin vào ngữ cảnh.

![Hình 4.2: Lưu đồ dựng dữ liệu tinh chỉnh](figures/hinh_4_2.png)
*Hình 4.2: Lưu đồ dựng dữ liệu tinh chỉnh theo cách của RAFT.*

Dữ liệu được dựng theo các bước sau.

1. **Câu hỏi.** Lấy câu hỏi thật của sinh viên còn lại sau khi trừ tập kiểm thử độc lập, tập phát triển, tập thăm dò v2 và các câu gần trùng với ba tập đó, được 732 câu (mục 3.7). Không dùng câu tính toán sinh tự động; 24 câu có mô-đun luật kích hoạt được kèm kết quả tính trong ngữ cảnh.
2. **Ngữ cảnh.** Với mỗi câu, chạy chính bộ truy xuất của hệ thống và lấy 5 đoạn, kèm kết quả của mô-đun luật nếu có. Ngữ cảnh vì vậy giống hệt lúc chạy thật, gồm cả đoạn đúng lẫn đoạn nhiễu.
3. **Đáp án.** Nhóm viết hướng dẫn soạn theo khung của hệ thống; mô hình ngôn ngữ lớn sinh đáp án theo hướng dẫn đó. Mỗi đáp án ghi mức tài liệu trả lời được (đủ, một phần, không), các đoạn đã dùng và các câu trích nguyên văn. Chương trình kiểm tra từng câu trích có thật trong đoạn được trích; mẫu không qua kiểm tra bị loại. Đây là chưng cất kiến thức (distillation) từ mô hình lớn sang mô hình 7B. <!-- CẦN: ghi tên mô hình. -->
4. **Mẫu chỉ có đoạn nhiễu.** Với khoảng 20% câu trả lời được, ngữ cảnh được thay bằng 5 đoạn truy xuất cho một câu hỏi khác không chung văn bản nguồn nào; đích là câu từ chối chuẩn.
5. **Giới hạn tỉ lệ từ chối.** Tổng số mẫu có đích là từ chối được giới hạn ở 15%. Lần dựng đầu với giới hạn 30% làm mô hình từ chối nhầm 45,9% số câu có đáp án trên tập phát triển.
6. **Định dạng.** Mẫu được dựng bằng chính hàm dựng chỉ dẫn của hệ thống (có chỉ dẫn theo chủ đề, cùng giới hạn token), nên khớp với cấu hình L7.
7. **Chia tập.** Chia train/validation theo câu hỏi, không câu nào có mặt ở cả hai: 467 mẫu huấn luyện, 56 mẫu validation.

### 4.9.4 Huấn luyện

Mô hình Qwen2.5-7B-Instruct được tinh chỉnh bằng QLoRA (Dettmers và cs., 2023): trọng số gốc được giữ cố định ở dạng lượng tử hóa 4-bit, chỉ huấn luyện các ma trận hạng thấp của LoRA (Hu và cs., 2022) gắn vào bảy lớp chiếu của mỗi khối Transformer (q, k, v, o của attention; gate, up, down của MLP). Tham số huấn luyện ở Bảng 5.5. Huấn luyện chạy trên một GPU A100 bằng thư viện Unsloth. Mô hình sau huấn luyện được gộp trọng số, lượng tử hóa Q4_K_M và xuất sang GGUF để chạy bằng Ollama.

<!-- CHỜ DEMO: bỏ ghi chú quanh mục này sau khi có kết quả chạy demo, rồi trả số mục ở phần mở đầu chương về như cũ -->
## 4.10 Ví dụ đi qua luồng xử lý

Mục này trình bày hai lượt chạy thật trên hệ thống ở cấu hình đầy đủ có bản tinh chỉnh (`L7-ft`): một câu hỏi tính toán (đi qua mô-đun luật và bước kiểm chứng kết luận bằng luật) và một câu hỏi tra cứu (đi qua bộ đánh giá truy xuất và bước tự kiểm chứng câu trả lời).

### 4.10.1 Câu hỏi tính toán

> **Câu hỏi:** "Em học lại 8 tín chỉ trên tổng 140 tín chỉ của chương trình, điểm trung bình tích lũy 8,2, từng bị khiển trách một lần. Em có bị hạ mức xếp loại tốt nghiệp không?"

1. **Mô-đun suy luận dựa trên luật (42 ms).** Nhận diện dạng "xếp loại / hạ bậc tốt nghiệp". Trích ba tham số: tín chỉ học lại 8/140, điểm trung bình tích lũy 8,2 (hạng tốt nghiệp ban đầu: Giỏi), mức kỷ luật khiển trách. Tính tỉ lệ học lại $8/140 = 5{,}71\%$, vượt ngưỡng tối đa 5% (tương đương 7 tín chỉ); đối chiếu mức kỷ luật khiển trách thì chưa tới ngưỡng Cảnh cáo cấp trường trở lên. Kết luận tất định của mô-đun luật: **bị hạ bậc từ Giỏi xuống Khá** do vượt ngưỡng 5% tín chỉ học lại.
2. **Truy xuất và xếp hạng lại.** Câu hỏi được mở rộng bằng thuật ngữ "hạ mức xếp loại tốt nghiệp". Truy xuất lai và xếp hạng lại kèm bộ lọc chủ đề trả về 13 đoạn ứng viên.
3. **Bộ đánh giá truy xuất (27,1 giây cho cả bước truy xuất và đánh giá ở lượt khởi động đầu phiên).** Kết luận **chưa chắc chắn**, giữ 3/13 đoạn liên quan nhất (không kích hoạt viết lại truy vấn).
4. **Dựng chỉ dẫn.** Đoạn "kết quả đã tính toán xác định" được đặt lên đầu ngữ cảnh cùng 3 đoạn quy chế đã chọn; chỉ dẫn theo chủ đề tốt nghiệp được chèn vào chỉ dẫn hệ thống.
5. **Sinh câu trả lời (`qwen2.5-tdtu`, 5,8 giây).** Mô hình sinh câu trả lời theo khung quy định: kết luận *"Bị Hạ bậc xuống Khá"*, liệt kê tỉ lệ học lại $5{,}71\%$ ($8/140$) so với ngưỡng 5%, giải thích mức kỷ luật khiển trách chưa tới ngưỡng Cảnh cáo cấp trường, và trích căn cứ Bảng 4, Khoản 6 Điều 31 (*Quy chế tổ chức và quản lý đào tạo*) cùng Thông báo xét hạ bậc của Phòng Đại học.
6. **Kiểm chứng kết luận bằng luật (0 ms).** Đối chiếu câu trả lời với kết quả tính của mô-đun luật: **kết luận khớp, giữ nguyên**. Bước tự kiểm chứng câu trả lời được bỏ qua vì câu tính toán đã được kiểm chứng bằng luật.
7. **Hậu xử lý và nguồn.** Hiển thị câu trả lời kèm 4 nguồn trích dẫn: đoạn kết quả tính gắn với Điều 31 (Bảng 4 và Khoản 6) *Quy chế tổ chức và quản lý đào tạo*, hai đoạn từ *Thông báo phương án hạ bậc tốt nghiệp*, và Khoản 5 Điều 31 *Quy chế tổ chức và quản lý đào tạo* (trang 23).

### 4.10.2 Câu hỏi tra cứu

> **Câu hỏi:** "Điều kiện xét học bổng khuyến khích học tập của trường là gì?"

1. **Mô-đun suy luận dựa trên luật (3 ms).** Không kích hoạt (nhận diện là câu tra cứu).
2. **Truy xuất và bộ đánh giá truy xuất (3,7 giây).** Truy xuất lai và xếp hạng lại trả về 15 đoạn ứng viên; bộ đánh giá truy xuất kết luận **chưa chắc chắn**, giữ 5/15 đoạn thuộc hai văn bản *Hướng dẫn học bổng, khen thưởng, hỗ trợ người học* (trang 12–17).
3. **Sinh câu trả lời (`qwen2.5-tdtu`, 5,0 giây).** Nêu các điều kiện xét học bổng khuyến khích học tập: sinh viên đại học tại Trường hoặc Phân hiệu, xét theo năm học (bao gồm học kỳ hè), số tín chỉ tích lũy ngành chính đạt ngưỡng điều kiện và điểm trung bình tích lũy các môn ngành chính từ loại Khá trở lên, kèm căn cứ Khoản 2 Mục III (*Hướng dẫn học bổng khuyến khích học tập*).
4. **Tự kiểm chứng câu trả lời (1,2 giây).** Mô hình đối chiếu bản nháp với 5 đoạn ngữ cảnh: kết luận **đạt, giữ nguyên**, không cần sinh lại.

## 4.11 Kết luận chương

Chương này trình bày kiến trúc hỏi đáp quy chế gồm bảy bước. Mô-đun suy luận dựa trên luật tính các câu hỏi có đáp án xác định. Truy xuất lai và xếp hạng lại tìm đoạn văn bản. Bộ đánh giá truy xuất bổ sung đoạn liên quan và kích hoạt viết lại truy vấn khi không đủ căn cứ. Câu trả lời được kiểm chứng bằng luật hoặc tự kiểm chứng. Mô hình sinh được tinh chỉnh theo cách dựng dữ liệu của RAFT để dùng tài liệu truy xuất thay vì ghi nhớ đáp án.

So với CRAG, đồ án dùng mô hình theo kỹ thuật prompting thay cho bộ đánh giá huấn luyện riêng, tìm lại trong kho quy chế thay cho tìm kiếm web, và thêm mô-đun luật cùng bước kiểm chứng sau khi sinh. Chương 5 đo đóng góp của từng thành phần bằng ablation study.
