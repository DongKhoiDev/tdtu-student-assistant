# CHƯƠNG 2. CƠ SỞ LÝ THUYẾT VÀ CÔNG TRÌNH LIÊN QUAN

> Bản nháp 2 (15/11/2026). Các công trình ở mục 2.6.3 và 2.6.4 được mô tả theo toàn văn bài gốc. Trích dẫn ghi dạng (Tác giả, năm), sẽ đổi sang số thứ tự khi chốt danh mục tài liệu tham khảo.

## 2.1 Giới thiệu chương

Chương này trình bày các kiến thức nền mà các chương sau sử dụng và các công trình gần với đồ án. Mục 2.2 trình bày mô hình ngôn ngữ lớn và hiện tượng ảo giác. Mục 2.3 trình bày sinh tăng cường truy xuất (RAG) và các kỹ thuật truy xuất. Mục 2.4 trình bày tinh chỉnh mô hình. Mục 2.5 trình bày các phương pháp đánh giá được dùng ở Chương 5. Mục 2.6 điểm qua các công trình liên quan và mục 2.7 nêu vị trí của đồ án so với các công trình đó.

Các công trình chỉ liên quan đến một thành phần cụ thể (CRAG cho bộ đánh giá truy xuất, PAL cho mô-đun suy luận dựa trên luật, RAFT cho cách dựng dữ liệu tinh chỉnh) được giới thiệu ngắn ở đây và trình bày kỹ hơn, cùng điểm khác biệt, ở mục tương ứng của Chương 4.

## 2.2 Mô hình ngôn ngữ lớn

### 2.2.1 Mô hình ngôn ngữ dựa trên Transformer

Mô hình ngôn ngữ lớn (large language model, LLM) hiện nay dựa trên kiến trúc Transformer (Vaswani và cs., 2017), dùng cơ chế attention để mỗi token trong chuỗi tổng hợp thông tin từ các token khác. Mô hình sinh văn bản theo kiểu tự hồi quy: với chuỗi đầu vào $x$, xác suất của chuỗi đầu ra $y = (y_1, \dots, y_T)$ được phân tích thành

$$P_\theta(y \mid x) = \prod_{t=1}^{T} P_\theta(y_t \mid x, y_{<t}),$$

và mô hình sinh từng token một, mỗi token dựa trên đầu vào và các token đã sinh trước đó. Mô hình được tiền huấn luyện trên lượng văn bản lớn để dự đoán token tiếp theo, rồi được huấn luyện tiếp (hậu huấn luyện) để làm theo chỉ dẫn.

Đồ án dùng Qwen2.5-7B-Instruct (Qwen Team, 2024) làm mô hình nền chính. Họ Qwen2.5 gồm các mô hình từ 0,5 đến 72 tỉ tham số, tiền huấn luyện trên 18 nghìn tỉ token và hậu huấn luyện bằng tinh chỉnh có giám sát và học tăng cường. Chương 5 so sánh thêm với Qwen2.5-3B và Llama-3.1-8B (Grattafiori và cs., 2024).

Mô hình được chạy cục bộ bằng Ollama ở dạng lượng tử hóa 4-bit (định dạng GGUF, kiểu Q4_K_M): trọng số được lưu bằng khoảng 4 bit mỗi tham số thay vì 16 bit, nên mô hình 7B chỉ cần khoảng 4,5–5 GB bộ nhớ, đổi lại độ chính xác giảm nhẹ.

### 2.2.2 Ảo giác

Ảo giác (hallucination) là hiện tượng mô hình sinh nội dung nghe hợp lý nhưng không đúng, hoặc không có căn cứ trong nguồn được cung cấp (Ji và cs., 2023). Trong hỏi đáp quy chế, ảo giác có ba dạng thường gặp: nêu sai con số (ngưỡng điểm, số tín chỉ, thời hạn); nêu một Điều, Khoản không tồn tại hoặc không liên quan; và kết luận sai cho trường hợp cụ thể của sinh viên dù đã đọc đúng quy định, ví dụ tính sai tỉ lệ tín chỉ học lại.

Hai dạng đầu là vấn đề về kiến thức: mô hình không biết quy chế của một trường cụ thể, hoặc nhớ không chính xác. Dạng thứ ba là vấn đề về tính toán và suy luận. Đồ án xử lý hai loại vấn đề bằng hai cơ chế khác nhau: RAG cho kiến thức (mục 2.3), mô-đun suy luận dựa trên luật cho tính toán (Chương 4).

## 2.3 Sinh tăng cường truy xuất

### 2.3.1 Kiến trúc RAG

Sinh tăng cường truy xuất (retrieval-augmented generation, RAG) kết hợp một bộ truy xuất với một mô hình sinh (Lewis và cs., 2020). Với câu hỏi $q$, bộ truy xuất tìm $k$ đoạn văn bản liên quan nhất trong kho $\mathcal{Z}$, rồi mô hình sinh câu trả lời dựa trên câu hỏi và các đoạn đó. Trong công thức gốc của Lewis và cs., xác suất câu trả lời được lấy tổng theo các đoạn truy xuất:

$$P(y \mid q) \approx \sum_{d \in \text{top-}k(\mathcal{Z}, q)} P_\eta(d \mid q) \prod_{t=1}^{T} P_\theta(y_t \mid q, d, y_{<t}),$$

trong đó $P_\eta(d \mid q)$ là bộ truy xuất và $P_\theta$ là mô hình sinh. Trong các hệ thống dùng mô hình ngôn ngữ lớn có sẵn như đồ án này, bộ truy xuất và mô hình sinh không được huấn luyện chung: các đoạn truy xuất được ghép vào chỉ dẫn (prompt) và mô hình sinh một lần dựa trên toàn bộ ngữ cảnh đó.

So với chỉ dùng mô hình ngôn ngữ, RAG có hai lợi thế cho bài toán quy chế. Kiến thức nằm trong kho văn bản nên cập nhật được khi quy chế thay đổi mà không phải huấn luyện lại. Và câu trả lời có thể trích dẫn đoạn văn bản đã dùng, nên người hỏi kiểm tra lại được. Gao và cs. (2023a) tổng quan các biến thể của RAG và các thành phần thường gặp: truy xuất, xếp hạng lại, viết lại truy vấn, đánh giá tài liệu truy xuất.

### 2.3.2 Phân đoạn văn bản

Mô hình embedding và cửa sổ ngữ cảnh của mô hình ngôn ngữ đều có giới hạn độ dài, nên văn bản dài được chia thành các đoạn (passage, chunk) trước khi lập chỉ mục. Có ba cách phân đoạn phổ biến: theo kích thước cố định (số ký tự hoặc số từ), theo ranh giới câu, và theo cấu trúc của văn bản. Đoạn quá ngắn mất ngữ cảnh; đoạn quá dài chứa nhiều ý, làm giảm độ chính xác của truy xuất và tốn chỗ trong cửa sổ ngữ cảnh. Với văn bản quy phạm có cấu trúc Chương, Điều, Khoản, phân đoạn theo cấu trúc giữ được mỗi quy định trong một đoạn và cho biết đoạn thuộc Điều nào. Cách phân đoạn của đồ án được trình bày ở Chương 3.

### 2.3.3 Truy xuất bằng dense vector

Truy xuất bằng dense vector dùng một mô hình mã hóa (bi-encoder) biến câu hỏi và đoạn văn thành hai vector $\mathbf{u}, \mathbf{v} \in \mathbb{R}^D$ một cách độc lập, rồi đo độ liên quan bằng độ tương đồng cosine:

$$\text{sim}(\mathbf{u}, \mathbf{v}) = \frac{\mathbf{u} \cdot \mathbf{v}}{\|\mathbf{u}\|_2 \, \|\mathbf{v}\|_2}.$$

Vì đoạn văn được mã hóa độc lập với câu hỏi, vector của toàn bộ kho được tính trước và lưu trong cơ sở dữ liệu vector; khi có câu hỏi chỉ cần mã hóa câu hỏi và tìm các vector gần nhất. Karpukhin và cs. (2020) cho thấy bộ truy xuất hai tháp học từ dữ liệu hỏi đáp hơn BM25 từ 9 đến 19 điểm về độ chính xác top-20 trên các bộ hỏi đáp miền mở.

Đồ án dùng mô hình `bkai-foundation-models/vietnamese-bi-encoder` [@bkai-bi-encoder] cho tiếng Việt (vector 768 chiều), thuộc nhóm công bố của Nguyen Quang Duc và cs. (2024), và cơ sở dữ liệu vector ChromaDB.

### 2.3.4 Truy xuất thưa bằng BM25

BM25 (Robertson và Zaragoza, 2009) chấm điểm đoạn văn $D$ theo các từ của câu hỏi $Q = (q_1, \dots, q_n)$ xuất hiện trong đoạn:

$$\text{BM25}(D, Q) = \sum_{i=1}^{n} \text{IDF}(q_i) \cdot \frac{f(q_i, D)\,(k_1 + 1)}{f(q_i, D) + k_1 \left(1 - b + b \, \frac{|D|}{\text{avgdl}}\right)},$$

trong đó $f(q_i, D)$ là số lần từ $q_i$ xuất hiện trong $D$, $|D|$ là độ dài đoạn, $\text{avgdl}$ là độ dài trung bình của các đoạn trong kho, $\text{IDF}(q_i)$ cho từ hiếm trọng số cao hơn, $k_1$ và $b$ là tham số (đồ án dùng giá trị mặc định của thư viện `rank_bm25`: $k_1 = 1{,}5$, $b = 0{,}75$).

BM25 khớp chính xác từ khóa nên bắt tốt số hiệu văn bản, "Điều 31", tên chứng chỉ, từ viết tắt; dense vector thường yếu ở những trường hợp này. Ngược lại, BM25 không nhận ra hai cách diễn đạt khác nhau của cùng một ý ("bị đuổi học" và "buộc thôi học").

### 2.3.5 Truy xuất lai và hợp nhất thứ hạng

Truy xuất lai chạy cả hai phương pháp rồi hợp nhất hai danh sách kết quả. Vì điểm cosine và điểm BM25 nằm trên hai thang khác nhau, cách hợp nhất phổ biến là Reciprocal Rank Fusion (RRF) (Cormack và cs., 2009), chỉ dùng thứ hạng:

$$\text{RRF}(d) = \sum_{m \in M} \frac{w_m}{k + \text{rank}_m(d)},$$

với $M$ là tập các bộ truy xuất, $\text{rank}_m(d)$ là hạng của đoạn $d$ trong danh sách của bộ truy xuất $m$, $w_m$ là trọng số và $k$ là hằng số (thường là 60). Đoạn xếp cao ở cả hai danh sách sẽ có điểm cao. Cormack và cs. cho thấy RRF cho kết quả tốt hơn từng hệ riêng lẻ và tốt hơn phương pháp Condorcet Fuse trên các thí nghiệm TREC.

### 2.3.6 Xếp hạng lại bằng cross-encoder

Bi-encoder mã hóa câu hỏi và đoạn văn riêng rẽ nên nhanh nhưng bỏ qua tương tác giữa từng từ của câu hỏi với từng từ của đoạn. Cross-encoder đưa cả câu hỏi và đoạn văn vào cùng một lượt mã hóa và trả về một điểm liên quan, nên đánh giá chính xác hơn nhưng chậm hơn nhiều, vì phải chạy một lượt cho mỗi cặp. Cách dùng thông thường là truy xuất một tập ứng viên bằng phương pháp nhanh, rồi xếp hạng lại tập nhỏ đó bằng cross-encoder; Nogueira và Cho (2019) là một trong những công trình đầu tiên dùng BERT theo cách này cho xếp hạng lại đoạn văn. Đồ án dùng `BAAI/bge-reranker-v2-m3` (BAAI, 2024), mô hình xếp hạng lại xây trên mô hình embedding đa ngôn ngữ BGE M3 (Chen và cs., 2024). Bài của Chen và cs. mô tả BGE M3, không mô tả riêng mô hình xếp hạng lại, nên mô hình này được trích theo thẻ mô hình.

## 2.4 Tinh chỉnh mô hình

### 2.4.1 LoRA và QLoRA

Tinh chỉnh toàn bộ tham số của mô hình 7B cần lưu gradient và trạng thái bộ tối ưu cho hàng tỉ tham số, vượt khả năng của một GPU thông thường. LoRA (Hu và cs., 2022) giữ nguyên ma trận trọng số $W \in \mathbb{R}^{d \times k}$ và chỉ học một số hạng cập nhật có hạng thấp:

$$h = W x + \frac{\alpha}{r} B A x,$$

với $B \in \mathbb{R}^{d \times r}$, $A \in \mathbb{R}^{r \times k}$, hạng $r \ll \min(d, k)$ và hệ số tỉ lệ $\alpha$. Số tham số cần học giảm từ $dk$ xuống $r(d + k)$.

QLoRA (Dettmers và cs., 2023) lưu $W$ ở dạng lượng tử hóa 4-bit (kiểu NormalFloat 4-bit, NF4), lượng tử hóa cả các hằng số lượng tử hóa (double quantization) và dùng bộ tối ưu phân trang để tránh tràn bộ nhớ. Khi tính, $W$ được giải lượng tử về độ chính xác cao hơn; gradient chỉ chảy qua $A$ và $B$. Nhờ vậy mô hình 7B tinh chỉnh được trên một GPU. Tham số tinh chỉnh của đồ án ở Bảng 5.5.

### 2.4.2 Tinh chỉnh để nạp kiến thức và tinh chỉnh để dùng tài liệu

Có hai cách dùng tinh chỉnh cho một miền cụ thể. Cách thứ nhất nạp kiến thức của miền vào tham số mô hình, bằng các cặp hỏi–đáp không kèm tài liệu. Cách thứ hai dạy mô hình kỹ năng dùng tài liệu được đưa vào: mỗi mẫu huấn luyện gồm câu hỏi, các đoạn truy xuất và câu trả lời dựa trên các đoạn đó. RAFT (Zhang và cs., 2024) theo cách thứ hai: mẫu huấn luyện có cả tài liệu đúng lẫn tài liệu nhiễu, câu trả lời trích dẫn tài liệu đúng, và một phần mẫu chỉ có tài liệu nhiễu để mô hình không học cách luôn tin vào ngữ cảnh.

Đồ án đã thử cả hai cách. Cách thứ nhất làm mô hình kém hơn mô hình nền khi đặt trong hệ thống có RAG; cách thứ hai được chọn (Chương 4, mục 4.9).

## 2.5 Phương pháp đánh giá

### 2.5.1 Đánh giá truy xuất và câu trả lời

Truy xuất được đánh giá bằng recall theo đoạn chuẩn: câu hỏi có ít nhất một đoạn chuẩn (đoạn chứa căn cứ cho đáp án, gán tay) trong $k$ đoạn được đưa vào mô hình hay không. Câu trả lời được đánh giá bằng các độ đo tự động so với đáp án tham chiếu (dữ kiện then chốt, trích dẫn Điều) và bằng LLM làm giám khảo. Định nghĩa cụ thể ở Chương 5, mục 5.4.

Các độ đo trùng lặp n-gram như BLEU (Papineni và cs., 2002) và ROUGE (Lin, 2004) không được dùng ở Chương 5. Một câu trả lời quy chế có thể dùng từ khác đáp án tham chiếu mà vẫn đúng, hoặc trùng gần hết chữ mà sai một con số; các độ đo này không phân biệt được hai trường hợp đó.

Ragas (Es và cs., 2024) đề xuất đánh giá RAG không cần đáp án tham chiếu, gồm chất lượng truy xuất, độ trung thực và chất lượng câu trả lời. Đồ án có đáp án tham chiếu và đoạn chuẩn cho từng câu nên đo trực tiếp độ đúng, thay vì chỉ đo độ trung thực với tài liệu truy xuất.

### 2.5.2 LLM làm giám khảo

LLM làm giám khảo (LLM-as-a-judge) dùng một mô hình ngôn ngữ mạnh để chấm câu trả lời theo một bảng tiêu chí. Zheng và cs. (2023) cho thấy giám khảo mạnh đạt mức đồng thuận với người chấm gần bằng mức đồng thuận giữa hai người chấm, và chỉ ra các thiên lệch: ưu tiên câu trả lời ở vị trí đầu, ưu tiên câu trả lời dài, và ưu ái câu trả lời do chính mình sinh. Vì các thiên lệch này, đồ án chấm mù (giấu tên hệ thống, xáo trộn thứ tự), chấm từng câu trả lời riêng lẻ thay vì đặt cạnh nhau, và kiểm tra độ đồng thuận của giám khảo với người chấm.

### 2.5.3 Độ đồng thuận giữa người chấm

Độ đồng thuận giữa hai người chấm (hoặc giữa giám khảo và người chấm) được đo bằng hệ số κ của Cohen (Cohen, 1960):

$$\kappa = \frac{p_o - p_e}{1 - p_e},$$

với $p_o$ là tỉ lệ đồng ý quan sát được và $p_e$ là tỉ lệ đồng ý kỳ vọng nếu hai bên chấm ngẫu nhiên theo phân bố điểm của mỗi bên. $\kappa = 1$ là đồng ý hoàn toàn, $\kappa = 0$ là không hơn ngẫu nhiên. Với thang điểm có thứ tự (1–5), dùng κ có trọng số (Cohen, 1968) để một lệch 1 điểm bị phạt nhẹ hơn lệch 3 điểm.

### 2.5.4 Kiểm định thống kê

Mọi cấu hình được chạy trên cùng một bộ câu hỏi, nên so sánh hai cấu hình là so sánh cặp theo từng câu. Đồ án dùng ba công cụ:

- **Bootstrap** (Efron và Tibshirani, 1993). Lấy mẫu lại có hoàn lại các câu hỏi nhiều lần (5.000 lần), tính độ đo trên mỗi mẫu, lấy phân vị 2,5% và 97,5% làm khoảng tin cậy 95%. Bootstrap ghép cặp lấy cùng một mẫu câu hỏi cho hai cấu hình và tính hiệu, nên phản ánh đúng việc hai cấu hình trả lời cùng câu.
- **Kiểm định dấu.** Với điểm giám khảo (thang 1–5), đếm số câu cấu hình A hơn B và số câu kém B, bỏ các câu bằng nhau; nếu hai cấu hình như nhau thì số câu hơn tuân theo phân phối nhị thức với xác suất 0,5.
- **Hiệu chỉnh Holm** (Holm, 1979). Khi làm $m$ so sánh, xác suất có ít nhất một kết luận sai tăng theo $m$. Phương pháp Holm sắp các trị số p tăng dần $p_{(1)} \le \dots \le p_{(m)}$ và so $p_{(i)}$ với $\alpha / (m - i + 1)$, dừng ở so sánh đầu tiên không đạt.

## 2.6 Công trình liên quan

### 2.6.1 RAG tự hiệu chỉnh và tự kiểm chứng

Một nhóm công trình bổ sung bước đánh giá vào RAG. CRAG (Yan và cs., 2024) dùng một bộ đánh giá nhẹ chấm tài liệu truy xuất và chọn một trong ba hành động theo độ tin cậy: tinh lọc tài liệu, bỏ tài liệu và tìm kiếm web, hoặc kết hợp cả hai. Self-RAG (Asai và cs., 2023) huấn luyện một mô hình vừa quyết định khi nào cần truy xuất vừa sinh các token phản tỉnh để tự phê bình đoạn truy xuất và câu trả lời. Ma và cs. (2023) viết lại truy vấn trước khi truy xuất, ban đầu bằng mô hình ngôn ngữ lớn rồi bằng một bộ viết lại nhỏ học từ phản hồi của mô hình đọc.

Ở phía sau bước sinh, Self-Refine (Madaan và cs., 2023) cho cùng một mô hình sinh bản nháp, tự nhận xét rồi sửa, không cần huấn luyện thêm. Chain-of-Verification (Dhuliawala và cs., 2023) sinh bản nháp, lập các câu hỏi kiểm chứng, trả lời chúng độc lập với bản nháp rồi viết lại câu trả lời cuối.

Bộ đánh giá truy xuất và bước tự kiểm chứng của đồ án (Chương 4, mục 4.5 và 4.7) phỏng theo CRAG và Self-Refine, với các điểm khác được nêu ở từng mục đó. Khác biệt chung là đồ án không huấn luyện thêm bộ đánh giá nào: mọi bước dùng cùng một mô hình 7B được nhắc bằng chỉ dẫn, và khi không đủ căn cứ thì truy xuất lại trong kho quy chế thay vì tìm kiếm web.

### 2.6.2 Giao tính toán cho bộ thực thi tất định

PAL (Gao và cs., 2023b) cho mô hình ngôn ngữ chuyển bài toán thành chương trình Python và để trình thông dịch tính kết quả, thử trên 13 bài toán suy luận số học, ký hiệu và thuật toán. Ý tưởng chung là mô hình ngôn ngữ giỏi hiểu đề nhưng hay tính sai, nên phần tính nên giao cho một bộ thực thi tất định. Mô-đun suy luận dựa trên luật của đồ án đi theo cùng ý tưởng, nhưng luật được viết sẵn từ quy chế thay vì để mô hình sinh mã, và kết luận của mô hình được đối chiếu lại với kết quả của luật (Chương 4, mục 4.3 và 4.7.1).

### 2.6.3 Hỏi đáp pháp luật và RAG tiếng Việt

Văn bản quy chế của trường có cấu trúc giống văn bản pháp luật (Chương, Điều, Khoản), nên các công trình về hỏi đáp pháp luật tiếng Việt là gần nhất về kỹ thuật. Ba và cs. (2024) xây dựng hệ thống RAG cho văn bản pháp luật tiếng Việt, hợp nhất kết quả truy xuất từ khóa và truy xuất vector bằng RRF đã chuẩn hóa, rồi xếp hạng lại bằng cách cho mô hình ngôn ngữ thử các đoạn xếp thấp hơn khi chưa tìm được đáp án. Nguyen Quang Duc và cs. (2024) công bố bộ dữ liệu và mô hình tiền huấn luyện mở cho RAG và mô hình ngôn ngữ tiếng Việt; mô hình embedding đồ án dùng thuộc nhóm công bố này. Pham Thi Xuan Hien và cs. (2025) xây dựng hệ thống RAG trên 45.000 văn bản pháp luật và 350.000 cặp hỏi–đáp pháp lý, sinh câu trả lời bằng GPT-4; hệ thống đạt context recall 0,847 theo Ragas và điểm hài lòng trung bình 4,23/5 trong khảo sát với người làm luật và sinh viên luật.

### 2.6.4 Trợ lý hỏi đáp cho trường đại học ở Việt Nam

Một số công trình gần đây xây dựng chatbot cho sinh viên hoặc thí sinh của trường đại học Việt Nam:

- **REBot** (Thanh Ma và cs., 2025, Đại học Cần Thơ) tư vấn quy chế học vụ. Hệ thống kết hợp truy xuất dense vector (PhoBERT) với truy xuất trên đồ thị tri thức chia theo chủ đề (CatRAG), dùng bộ phân loại ý định FastText để định tuyến truy vấn, và sinh câu trả lời bằng gpt-4o-mini hoặc Mistral qua API. Bộ dữ liệu gồm 1.313 cặp hỏi–đáp do chuyên viên học vụ của trường soạn; F1 cao nhất là 98,89% cho phần hỏi đáp, còn bộ phân loại ý định đạt F1 95,67%. Đây là công trình gần nhất với đồ án về miền.
- **URAG** (Long Nguyen và Tho Quan, 2025) là chatbot tuyển sinh của Trường Đại học Bách khoa TP.HCM, tổ chức thành hai tầng: tìm câu hỏi gần nhất trong bộ câu hỏi thường gặp, nếu không đủ độ tương đồng thì truy xuất văn bản (khoảng 300 văn bản) theo ngưỡng cosine. Mô hình sinh là mô hình mở ura-llama-7b. Trên 500 câu hỏi thật của học sinh thu tại các buổi tư vấn tuyển sinh, hệ thống đạt độ chính xác 62,8%, cao hơn GPT-4o (54,4%) dùng qua giao diện web có tìm kiếm trực tuyến, nhưng không hơn rõ rệt ở các câu cần suy luận.
- **MARAUS** (Nguyen-Duc và cs., 2025, Trường Đại học Công nghệ Giao thông vận tải) là hệ tư vấn tuyển sinh nhiều tác tử, trong đó có một tác tử tính điểm xét tuyển. Hệ thống truy xuất lai (BM25 và dense vector), xếp hạng lại bằng GPT-4o mini và sinh bằng mô hình của OpenAI qua API; câu trả lời không có trích dẫn sẽ bị loại và sinh lại. Trong hai tuần triển khai với 6.079 lượt hỏi, nhóm tác giả xem lại từng lượt và báo cáo độ chính xác trung bình 92%. Trên một bộ 100 cặp hỏi–đáp do trường cung cấp, tỉ lệ ảo giác giảm từ 15% (chỉ dùng mô hình ngôn ngữ) xuống 1,45% (truy xuất lai).
- **ChatCVHT** (Nguyen Trong Hien và cs., 2026, Trường Đại học Y khoa Phạm Ngọc Thạch) là chatbot cố vấn học tập dựa trên truy xuất ngữ nghĩa: câu hỏi được phân loại vào một trong tám chủ đề, rồi tìm câu gần nhất trong 748 cặp hỏi–đáp lấy từ câu hỏi thật của sinh viên, và trả lời bằng đáp án có sẵn. Một lớp quyết định dựa trên độ tương đồng yêu cầu người hỏi làm rõ khi chưa đủ tin cậy (khoảng 7% số câu). Hệ thống không dùng mô hình ngôn ngữ để sinh câu trả lời.
- **VietEduFrame** (Do Minh Duc và cs., 2025, Trường Đại học Công nghệ, ĐHQG Hà Nội) tinh chỉnh Vistral-7B và BLOOM (tinh chỉnh toàn phần và LoRA) để trả lời câu hỏi về quy chế của Đại học Quốc gia Hà Nội. Bộ dữ liệu khoảng một nghìn bộ ba ngữ cảnh–câu hỏi–đáp án do GPT-3.5 sinh rồi được người gán nhãn chỉnh sửa; đoạn ngữ cảnh được cho sẵn, không có bước truy xuất. Đây là công trình gần nhất với đồ án về tinh chỉnh mô hình cho quy chế trường bằng tiếng Việt.

Các công trình này cho thấy RAG trên văn bản của trường là hướng khả thi và giảm được ảo giác. ChatCVHT tránh ảo giác bằng cách chỉ trả về đáp án có sẵn, đổi lại không trả lời được câu hỏi ngoài bộ hỏi–đáp. VietEduFrame tinh chỉnh mô hình nhưng trên câu hỏi do mô hình sinh và với ngữ cảnh cho sẵn, nên không đo được khả năng dùng tài liệu do bộ truy xuất tìm về. Ba hệ thống REBot, URAG, MARAUS tập trung vào truy xuất và sinh, không tinh chỉnh mô hình sinh, và không kiểm chứng nội dung câu trả lời sau khi sinh. Chỉ MARAUS có bước tính toán riêng, nhưng bài không mô tả phép tính được làm bằng mã hay bằng mô hình. Về đánh giá, cả ba so sánh ở mức cấu hình (REBot: có và không có đồ thị; MARAUS: ba cấu hình; URAG: so với chatbot thương mại), không bỏ lần lượt từng thành phần; và không bài nào nói rõ tập đánh giá được tách khỏi dữ liệu dùng để chọn ngưỡng hoặc xây hệ thống.

### 2.6.5 Bộ dữ liệu tiếng Việt liên quan

**Bảng 2.1.** Bộ dữ liệu tiếng Việt đã xem xét

| Bộ dữ liệu | Nội dung | Có dùng không |
|---|---|---|
| UIT-ViQuAD 2.0 (Nguyen Van Kiet và cs., 2022) | Đọc hiểu kiểu trích đoạn, có hơn 12 nghìn câu không có đáp án trên cùng đoạn văn | Không. Dạng trích đoạn với ngữ cảnh cho sẵn, không đo được truy xuất và không giống bài toán sinh có trích dẫn |
| ALQAC 2023 [@alqac2023] | Hỏi đáp pháp luật tiếng Việt gán nhãn tay: truy xuất điều luật và hỏi đáp | Không. Gần nhất về bản chất và có thể dùng để kiểm tra truy xuất lai trên miền khác, nhưng nằm ngoài phạm vi đồ án; để lại làm hướng phát triển (Chương 7) |
| Zalo AI Challenge 2021, truy xuất văn bản pháp luật | Truy xuất văn bản pháp luật | Không. Theo thẻ mô hình, 80% tập huấn luyện của bộ này đã dùng để huấn luyện `vietnamese-bi-encoder`, nên kết quả truy xuất sẽ bị thổi phồng |

Chưa có bộ dữ liệu công khai nào về quy chế của Trường Đại học Tôn Đức Thắng, nên đồ án tự xây dữ liệu đánh giá từ câu hỏi thật của sinh viên (Chương 3).

## 2.7 Vị trí của đồ án

Bảng 2.2 so sánh đồ án với ba công trình gần nhất theo các đặc điểm mà đồ án tập trung vào. Các ô của ba công trình được điền theo nội dung bài gốc trên arXiv; "không mô tả" nghĩa là bài không đề cập.

**Bảng 2.2.** So sánh với các công trình gần nhất

| Đặc điểm | REBot | URAG | MARAUS | Đồ án |
|---|---|---|---|---|
| Miền | Quy chế học vụ | Tuyển sinh | Tuyển sinh | Quy chế học vụ và công tác sinh viên |
| Truy xuất lai | Không (dense vector và đồ thị tri thức, không có BM25 hay xếp hạng lại) | Không (hai tầng: câu hỏi thường gặp rồi văn bản, theo ngưỡng cosine) | Có (BM25 và dense vector, xếp hạng lại bằng GPT-4o mini) | Có (BM25 và dense vector, RRF, xếp hạng lại) |
| Tính toán riêng cho câu có số liệu | Không mô tả | Không mô tả | Có tác tử tính điểm; không mô tả cách tính | Có (mô-đun suy luận dựa trên luật, tính tất định) |
| Kiểm chứng kết luận sau khi sinh | Không | Không (chỉ gắn lời cảnh báo) | Chỉ kiểm tra có trích dẫn | Có (bằng luật cho câu tính toán, tự kiểm chứng cho câu tra cứu) |
| Mô hình sinh mở, chạy được cục bộ | Không (API thương mại) | Có (ura-llama-7b) | Không (API thương mại) | Có (Qwen2.5-7B, 4-bit) |
| Tinh chỉnh mô hình sinh | Không | Không | Không | Có (RAFT, QLoRA) |
| Câu hỏi đánh giá | 1.313 cặp do chuyên viên soạn | 500 câu hỏi thật của học sinh | 6.079 lượt thật (độ chính xác); 100 cặp của trường (ảo giác) | 115 câu giữ kín (75 câu thật, 40 câu tính toán), tách từ kho 871 câu thật (riêng 523 mẫu train/val RAFT và 60 câu dev) |
| Tập đánh giá tách khỏi dữ liệu xây dựng, chọn ngưỡng | Không nói rõ | Không nói rõ | Không nói rõ | Có (giữ kín, chạy một lần) |
| Ablation study | Một phần (có và không có đồ thị) | Không | Một phần (ba cấu hình) | Có (L0–L7, thêm từng thành phần) |

Theo hiểu biết của chúng tôi, trong phạm vi các công trình đã khảo sát (mục 2.6; tra cứu trên arXiv, VJOL, SciTePress và công cụ tìm kiếm web đến ngày 15/11/2026), chưa có công trình nào cho quy chế trường đại học tiếng Việt kết hợp đồng thời ba điểm: tính toán tất định bằng luật viết từ quy chế và đối chiếu kết luận của mô hình với kết quả đó; tinh chỉnh mô hình để dùng tài liệu truy xuất; và đo đóng góp của từng thành phần bằng ablation study trên tập câu hỏi thật độc lập.

## 2.8 Kết luận chương

Chương này đã trình bày các kiến thức nền của đồ án: mô hình ngôn ngữ lớn và ảo giác; RAG với truy xuất dense vector, BM25, truy xuất lai bằng RRF và xếp hạng lại bằng cross-encoder; tinh chỉnh bằng LoRA, QLoRA và cách dựng dữ liệu theo RAFT; và các phương pháp đánh giá, gồm LLM-as-a-Judge, hệ số κ và kiểm định thống kê cho so sánh cặp. Các công trình liên quan cho thấy RAG trên văn bản của trường là hướng đã được thử ở Việt Nam. Đồ án nối tiếp hướng này ở ba điểm: xử lý riêng câu hỏi cần tính toán, tinh chỉnh mô hình để dùng tài liệu, và đánh giá từng thành phần trên câu hỏi thật. Chương 3 trình bày dữ liệu, Chương 4 trình bày phương pháp.
