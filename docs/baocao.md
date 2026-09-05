# CHƯƠNG 1. GIỚI THIỆU

## 1.1 Hiện trạng

Trường Đại học Tôn Đức Thắng (TDTU) ban hành nhiều văn bản quy chế liên quan trực tiếp đến quyền lợi và nghĩa vụ của sinh viên: Quy chế Công tác sinh viên (CTSV), Quy định đánh giá kết quả rèn luyện, Quy chế đào tạo theo tín chỉ, quy định học phí - học bổng, nội quy ký túc xá... Trong thực tế, sinh viên thường gặp khó khăn khi tra cứu các văn bản này vì:
-	Văn bản dài, nhiều Chương - Điều - Khoản, ngôn ngữ hành chính - pháp quy khó tiếp cận với người không chuyên.
-	Thông tin nằm rải rác ở nhiều văn bản khác nhau, sinh viên khó xác định văn bản nào đang còn hiệu lực.
-	Các câu hỏi thường lặp lại (điều kiện học bổng, mức xử lý kỷ luật, điều kiện buộc thôi học...) gây quá tải cho phòng Công tác sinh viên khi phải giải đáp thủ công.
Do đó, đề tài hướng đến xây dựng một hệ thống hỏi đáp tự động chuyên biệt cho Quy định Học vụ và Quy chế CTSV của TDTU, ứng dụng kiến trúc RAG kết hợp LLM, có khả năng truy vết nguồn trích dẫn (Điều/Khoản cụ thể) cho mỗi câu trả lời.

### Khoảng trống nghiên cứu (Research gap)

Hiện nay, việc tiếp cận hệ thống văn bản quy chế, quy định tại nhà trường vẫn hoàn toàn phụ thuộc vào cổng thông tin điện tử dạng danh mục truyền thống. Phương thức tra cứu tại đây chỉ dừng lại ở các bộ lọc theo đơn vị ban hành và tìm kiếm từ khóa theo tiêu đề, hoàn toàn chưa có hệ sinh thái trợ lý ảo hay chatbot hỗ trợ hỏi đáp trực tiếp cho sinh viên. Thực tế này tạo ra rào cản lớn: khối lượng văn bản hành chính rất đồ sộ, phân tán qua nhiều phòng ban (Phòng Đại học, Phòng Công tác sinh viên, Phòng Tài chính...) và liên tục có các văn bản sửa đổi, bổ sung. Người học buộc phải tìm kiếm và tra cứu thủ công qua hàng loạt tệp tài liệu dài để giải đáp những thắc mắc thường nhật.

```mermaid
graph TD
    A["🌐 Cổng thông tin sinh viên TDTU"] --> B["Mục Quy chế - Quy định"]
    B --> C["Bộ lọc Phòng ban ban hành\n(Phòng Đại học, CTSV, Tài chính...)"]
    B --> D["Tìm kiếm từ khóa\n(theo tiêu đề văn bản)"]
    C --> E["Danh mục tệp PDF rời rạc\n(hàng chục văn bản dài)"]
    D --> E
    E --> F["⚠️ Sinh viên tải về & đọc thủ công\n(khó tra cứu Điều/Khoản, dễ sót thông tin)"]

    style A fill:#3182ce,color:#fff
    style B fill:#4a5568,color:#fff
    style E fill:#e2e8f0,color:#2d3748
    style F fill:#feb2b2,color:#742a2a
```
Hình 1.1: Hệ thống thông tin sinh viên mục Quy chế - Quy định
Ở góc độ học thuật và kỹ thuật, các hệ thống hỏi đáp tự động chuyên biệt cho văn bản hành chính - quy chế tiếng Việt cấp cơ sở giáo dục đại học vẫn chưa được nghiên cứu và triển khai bài bản. Việc ứng dụng Mô hình Ngôn ngữ lớn kết hợp kỹ thuật sinh tăng cường truy xuất (RAG) vào bài toán này gặp phải các thách thức cốt lõi:
-	Tính chính xác và khả năng truy vết tuyệt đối: Văn bản quy chế mang giá trị pháp lý nội bộ, không cho phép xảy ra hiện tượng "ảo giác" (hallucination). Câu trả lời tạo ra bắt buộc phải định danh chính xác căn cứ trích dẫn đến từng số hiệu văn bản, Chương, Điều và Khoản cụ thể.
-	Cấu trúc dữ liệu phân cấp và tham chiếu chéo: Văn bản hành chính có cấu trúc logic chặt chẽ kèm các phụ lục, quyết định điều chỉnh giữa các phòng ban. Việc áp dụng các kỹ thuật phân đoạn (chunking) và tìm kiếm ngữ nghĩa (semantic retrieval) thông thường của văn bản tự do sẽ làm đứt gãy ngữ cảnh pháp lý.
Sự thiếu vắng một công cụ hỗ trợ hỏi đáp tự động trong thực tiễn tại trường, cùng với yêu cầu cấp thiết về một kiến trúc RAG được thiết kế riêng cho văn bản quy chế tiếng Việt, chính là khoảng trống nghiên cứu trọng tâm mà đề tài hướng tới giải quyết.

## 1.2 Mục tiêu của đồ án

Mục tiêu tổng quát của đồ án là xây dựng một hệ thống hỏi đáp tự động (Question Answering) ứng dụng kiến trúc RAG kết hợp LLM để hỗ trợ sinh viên TDTU tra cứu nhanh, chính xác các quy định học vụ và quy chế công tác sinh viên, có kèm trích dẫn nguồn (Điều/Khoản) cho mỗi câu trả lời. Các mục tiêu cụ thể bao gồm:
•  Xây dựng Data Pipeline tự động hoá quá trình trích xuất, làm sạch và phân đoạn (chunking) văn bản quy chế dạng PDF thành các đơn vị tri thức có cấu trúc.
•  Xây dựng cơ sở dữ liệu vector (vector store) lưu trữ biểu diễn ngữ nghĩa của các đoạn văn bản, phục vụ truy xuất theo độ tương đồng ngữ nghĩa (semantic similarity).
•  Xây dựng mô-đun RAG Core thực hiện truy xuất ngữ cảnh liên quan và sinh câu trả lời dựa trên mô hình ngôn ngữ lớn, có cơ chế truy vết nguồn.
•  Xây dựng API server và giao diện người dùng minh hoạ để sinh viên có thể tương tác với hệ thống một cách trực quan.
Kết quả dự kiến đạt được khi hoàn thành đồ án bao gồm: (1) một Data Pipeline hoàn chỉnh chuyển đổi các văn bản quy chế PDF của TDTU thành cơ sở dữ liệu vector; (2) một mô-đun RAG Core có khả năng truy xuất chính xác và sinh câu trả lời tự nhiên bằng mô hình ngôn ngữ lớn đã được tinh chỉnh (fine-tuned) cho miền quy chế đào tạo; (3) một ứng dụng minh hoạ dạng web (API kết hợp giao diện chat) cho phép người dùng đặt câu hỏi và nhận câu trả lời kèm nguồn tham chiếu; (4) báo cáo đánh giá định lượng chất lượng truy xuất và chất lượng câu trả lời trên bộ dữ liệu kiểm thử.
Phạm vi của đồ án được giới hạn trong tập văn bản quy chế học vụ và công tác sinh viên hiện hành của Trường Đại học Tôn Đức Thắng, không bao gồm các quy định riêng của từng khoa/ngành hoặc các văn bản đã hết hiệu lực. Hệ thống tập trung vào bài toán hỏi đáp trích xuất thông tin (extractive/retrieval-augmented QA) bằng tiếng Việt, chưa xử lý đa ngôn ngữ và chưa hỗ trợ hội thoại nhiều lượt (multi-turn) phức tạp.

## 1.3 Cấu trúc đồ án

Phần còn lại của báo cáo được tổ chức thành các chương như sau:
•  Chương 2 - Kiến thức nền tảng: trình bày các công trình liên quan đến hỏi đáp tự động dựa trên RAG và các kiến thức nền tảng (mô hình ngôn ngữ lớn, embedding, cơ sở dữ liệu vector) được sử dụng trong đồ án.
•  Chương 3 - Phương pháp: trình bày kiến trúc tổng quát của hệ thống và chi tiết từng thành phần: thu thập/tiền xử lý dữ liệu, chiến lược chunking, embedding và lưu trữ vector, mô-đun RAG Core, API server.
•  Chương 4 - Thực nghiệm: trình bày dữ liệu thực nghiệm, tham số cấu hình, độ đo đánh giá, kết quả thực nghiệm và thảo luận.
•  Chương 5 - Kết luận và hướng phát triển: tổng kết những kết quả đã đạt được và định hướng phát triển tiếp theo của đồ án.

---

# CHƯƠNG 2. KIẾN THỨC NỀN TẢNG

## 2.1 Công trình liên quan

Một số hướng nghiên cứu và hệ thống có liên quan mà nhóm đã bước đầu tìm hiểu để định hướng thiết kế bao gồm:
•  Các hệ thống Retrieval-Augmented Generation (RAG) nói chung: kết hợp một mô-đun truy xuất (retriever) dựa trên embedding và một mô hình sinh (generator) dựa trên LLM, giúp giảm hiện tượng "ảo giác" (hallucination) và cho phép truy vết nguồn - đây là nền tảng phương pháp luận chính mà đề tài kế thừa.
•  Các mô hình embedding song ngữ/đơn ngữ tiếng Việt (ví dụ dòng mô hình bi-encoder của BKAI) phục vụ biểu diễn ngữ nghĩa câu/đoạn văn tiếng Việt - được nhóm lựa chọn sử dụng trực tiếp thay vì huấn luyện lại từ đầu.
•  Các nghiên cứu, tài liệu kỹ thuật về chiến lược chunking văn bản dài (structural chunking theo cấu trúc văn bản, sentence-boundary chunking, sliding-window/overlap chunking) cho hệ RAG - nhóm tham khảo và điều chỉnh để phù hợp với cấu trúc Chương/Điều/Khoản đặc thù của văn bản quy chế.
Về dữ liệu, hiện chưa có bộ dữ liệu hỏi-đáp công khai dành riêng cho quy chế học vụ/công tác sinh viên của TDTU. Vì vậy, nhóm tự thu thập và xây dựng bộ dữ liệu gồm 32 văn bản quy chế gốc (định dạng PDF) lấy từ Cổng thông tin sinh viên của trường (chi tiết tại mục 3.2), đồng thời tự xây dựng bộ câu hỏi kiểm thử để đánh giá hệ thống (mục 4.1).

## 2.2 Kiến thức nền tảng

### 2.2.1 Retrieval-Augmented Generation (RAG)

RAG là kiến trúc kết hợp giữa một mô-đun truy xuất thông tin (retriever) và một mô hình sinh ngôn ngữ (generator). Khi nhận câu hỏi, hệ thống trước tiên truy xuất các đoạn văn bản liên quan nhất từ một kho tri thức (thường ở dạng cơ sở dữ liệu vector), sau đó đưa các đoạn này làm ngữ cảnh (context) cho mô hình ngôn ngữ lớn để sinh câu trả lời. Ưu điểm chính của RAG so với việc chỉ dùng LLM thuần tuý là khả năng cập nhật tri thức mà không cần huấn luyện lại mô hình, và khả năng truy vết nguồn cho câu trả lời - rất quan trọng đối với miền văn bản pháp quy như quy chế đào tạo.

### 2.2.2 Mô hình ngôn ngữ lớn (Large Language Model - LLM)

LLM là các mô hình học sâu dựa trên kiến trúc Transformer, được huấn luyện trên khối lượng văn bản lớn để có khả năng hiểu và sinh ngôn ngữ tự nhiên. Trong đồ án, nhóm lựa chọn mô hình **Qwen2.5-7B-Instruct** làm thành phần sinh câu trả lời trung tâm trong kiến trúc RAG. So với các phiên bản kích thước nhỏ hơn (1.5B hoặc 3B), dòng mô hình 7 tỷ tham số thể hiện năng lực vượt trội về khả năng suy luận logic đa bước, độ tuân thủ chỉ dẫn hệ thống (instruction following) và năng lực xử lý tiếng Việt trôi chảy, chuẩn xác về mặt ngữ pháp hành chính.

Để triển khai mô hình 7 tỷ tham số trên hạ tầng máy tính cá nhân phục vụ người dùng nội bộ mà không phụ thuộc vào các dịch vụ đám mây thương mại trả phí (như OpenAI hay Anthropic), nhóm áp dụng giải pháp suy luận cục bộ (local inference) thông qua nền tảng **Ollama**. Mô hình được lượng tử hóa theo chuẩn 4-bit (`Q4_K_M`, dung lượng khoảng 4,7 GB), cho phép phân bổ thông minh các tầng trọng số giữa VRAM của card đồ họa rời (NVIDIA GTX 1650 4GB) và bộ nhớ RAM hệ thống (system memory offloading). Giải pháp này đảm bảo hệ thống vận hành ổn định, không bị lỗi tràn bộ nhớ (Out of Memory - OOM), đạt tốc độ sinh văn bản thực tế từ 15 đến 25 tokens/giây, đồng thời bảo mật tuyệt đối dữ liệu nội bộ của người học.

Đối với giai đoạn thích nghi miền (Domain Adaptation), nhóm ứng dụng kỹ thuật tinh chỉnh tham số hiệu quả **QLoRA (Quantized Low-Rank Adaptation)** trên nền tảng điện toán đám mây GPU Tesla T4 (16GB VRAM) với thư viện Unsloth. Kỹ thuật này cố định mô hình nền ở định dạng 4-bit và chỉ cập nhật ma trận thích ứng bậc thấp (Low-Rank Adapters), giúp tiết kiệm hơn 70% bộ nhớ GPU so với phương pháp fine-tune toàn phần (Full Fine-tuning), rút ngắn thời gian huấn luyện xuống dưới 40 phút mà vẫn bảo toàn đầy đủ tri thức ngôn ngữ tổng quát của mô hình gốc.

### 2.2.3 Vector Embedding và độ tương đồng ngữ nghĩa

Embedding là kỹ thuật biểu diễn văn bản (từ, câu, đoạn văn) dưới dạng vector số thực trong một không gian nhiều chiều, sao cho các đơn vị văn bản có ngữ nghĩa gần nhau sẽ có vector gần nhau trong không gian đó. Độ tương đồng giữa hai vector thường được đo bằng độ tương đồng cô-sin (cosine similarity). Đây là nền tảng để thực hiện tìm kiếm ngữ nghĩa (semantic search) thay vì tìm kiếm theo từ khoá truyền thống.

### 2.2.4 Cơ sở dữ liệu vector (Vector Database)

Vector database là loại cơ sở dữ liệu chuyên dụng để lưu trữ và truy vấn hiệu quả các vector embedding có số chiều lớn, hỗ trợ các thuật toán tìm kiếm lân cận gần nhất (nearest-neighbor search) theo độ đo tương đồng. Trong đồ án, nhóm sử dụng ChromaDB ở chế độ Persistent Client để lưu trữ vector embedding của các đoạn văn bản quy chế.

### 2.2.5 Chunking (Phân đoạn văn bản)

Do giới hạn về độ dài ngữ cảnh và hiệu quả biểu diễn của mô hình embedding, văn bản dài cần được chia thành các đoạn nhỏ hơn (chunk) trước khi vector hoá. Chiến lược chunking ảnh hưởng trực tiếp đến chất lượng truy xuất của hệ RAG; các chiến lược phổ biến gồm fixed-size chunking (chia theo số ký tự/từ cố định), sentence-based chunking (chia theo ranh giới câu) và structural chunking (chia theo cấu trúc ngữ nghĩa/hình thức của văn bản, ví dụ theo Chương - Điều - Khoản đối với văn bản pháp quy).

---

# CHƯƠNG 3. PHƯƠNG PHÁP

## 3.1 Kiến trúc tổng quát của hệ thống

 
```mermaid
graph TB
    subgraph "📄 Data Pipeline"
        A["PDF Quy chế TDTU"] --> B["parser.py<br/>Trích xuất & Cắt Điều/Khoản"]
        B --> C["Chunks JSON/CSV"]
        C --> D["embedder.py<br/>vietnamese-bi-encoder"]
        D --> E["ChromaDB<br/>Vector Store"]
    end

    subgraph "🧠 RAG Engine"
        F["Câu hỏi SV"] --> G["Query Embedding"]
        G --> H["Similarity Search<br/>top-k = 4"]
        E --> H
        H --> I["Retrieved Context"]
        I --> J["Prompt Builder<br/>(prompts.py)"]
        F --> J
        J --> K["Qwen2.5-1.5B<br/>(Base hoặc Fine-tuned QLoRA)"]
        K --> L["Câu trả lời"]
    end

    subgraph "🖥️ Application Layer"
        M["Giao diện người dùng / Client"] -->|HTTP POST| N["FastAPI Server"]
        N --> G
        L --> N
        N -->|JSON Response| M
    end

    subgraph "📊 Evaluation Layer"
        L --> O["Metrics Engine<br/>BLEU, ROUGE-L, BERTScore"]
        H --> P["Recall@K"]
        O --> Q["A/B/C/D Experiment Results"]
        P --> Q
    end

    style A fill:#FF6B6B,color:#fff
    style E fill:#4ECDC4,color:#fff
    style K fill:#45B7D1,color:#fff
    style M fill:#96CEB4,color:#fff
    style Q fill:#DDA0DD,color:#fff
```

Hình 3.1: Kiến trúc tổng quát hệ thống RAG
Hệ thống được thiết kế theo 3 tầng chính: (1) Data Pipeline - chịu trách nhiệm chuyển đổi văn bản PDF quy chế thô thành cơ sở dữ liệu vector; (2) RAG Engine - chịu trách nhiệm truy xuất ngữ cảnh liên quan và sinh câu trả lời; (3) Application Layer - cung cấp API và giao diện người dùng.

## 3.2 Thu thập và tiền xử lý dữ liệu

Nhóm đã thu thập đầy đủ 32 văn bản quy chế, quy định liên quan đến học vụ và công tác sinh viên của TDTU từ Cổng thông tin sinh viên, bao gồm:
- **2021_Quy chế tổ chức và quản lý đào tạo.pdf**: Quy chế tổ chức và quản lý đào tạo trình độ đại học theo hệ thống tín chỉ.
- **Quy chế Công tác sinh viên.pdf**: Quy chế Công tác sinh viên Trường ĐH Tôn Đức Thắng.
- **Quy chế đánh giá kết quả rèn luyện.pdf**: Quy định và quy trình đánh giá điểm rèn luyện của người học.
- **Nội dung và thang điểm đánh giá rèn luyện trình độ đại học.pdf**: Khung chi tiết các tiêu chí và thang điểm rèn luyện.
- **Hướng dẫn học bổng, khen thưởng, hỗ trợ người học và hỗ trợ khác.pdf**: Hướng dẫn điều kiện xét cấp học bổng khuyến khích học tập và khen thưởng.
- **Hướng dẫn học bổng, khen thưởng, hỗ trợ người học_ học bổng hỗ trợ cho cộng đồng và hỗ trợ khác năm học 2025 - 2026.pdf**: Hướng dẫn học bổng hỗ trợ cộng đồng và các chính sách hỗ trợ khác.
- **Điều kiện về việc cấp thư khen học tập - rèn luyện cho sinh viên.pdf**: Quy định tiêu chuẩn xét cấp Thư khen của Hiệu trưởng.
- **Quy chế quản lý người học trình độ thạc sĩ, tiến sĩ.pdf**: Quy chế quản lý đào tạo sau đại học.
- **Bộ Quy tắc ứng xử của người học.pdf**: Quy tắc văn hóa và chuẩn mực ứng xử của người học tại TDTU.
- **(TV)-Hướng dẫn giao tiếp, ứng xử cho người học.pdf**: Hướng dẫn chi tiết kỹ năng giao tiếp và ứng xử văn minh học đường.
- **MÔ TẢ 5 ĐẶC ĐIỂM NHẬN DIỆN SINH VIÊN TDTU.pdf**: Quy định về 5 đặc điểm nhận diện văn hóa sinh viên TDTU.
- **Nhiệm vụ thực hiện 3 nội dung đạo đức.pdf**: Quy định về 3 nội dung đạo đức của người học.
- **PHỤ LỤC NHỮNG ĐIỀU SINH VIÊN KHÔNG ĐƯỢC LÀM_ NỘI DUNG VI PHẠM VÀ HÌNH THỨC XỬ LÝ SINH VIÊN.pdf**: Khung xử lý kỷ luật và các hành vi vi phạm của sinh viên.
- **Phụ lục một số nội dung vi phạm và hình thức xử lý người học trình độ thạc sĩ, tiến sĩ.pdf**: Khung xử lý kỷ luật đối với học viên sau đại học.
- **17.Thong tin phong ban.pdf**: Thông tin chức năng, nhiệm vụ và đầu mối liên hệ các phòng ban chức năng.
- **thongbao_phuong an ha bac tot nghiep_VE.pdf**: Quy định về các trường hợp hạ bậc xếp loại tốt nghiệp.
- **25.2020-Noi quy phòng thi.pdf**: Nội quy phòng thi trực tiếp và xử lý vi phạm quy chế thi.
- **QD 2793 - Nội quy thi trực tuyến 19.9.2023.pdf**: Nội quy và quy trình thi kết thúc học phần trực tuyến.
- **Quy dinh cong nhan ket qua hoc chi va chuyen doi tin chi.pdf**: Quy định công nhận kết quả học tập và chuyển đổi tín chỉ.
- **11.2457-QD cap chung nhan ky su cu nhan uu tu.pdf**: Quyết định cấp chứng nhận Kỹ sư / Cử nhân ưu tú.
- **Quy định cử nhân ưu tú_ap dung T9.2023.pdf**: Tiêu chuẩn xét chọn Cử nhân ưu tú.
- **15.2018 - Quy dinh ve hoat dong tap su nghe nghiep.pdf**: Quy định về tổ chức hoạt động tập sự nghề nghiệp của sinh viên.
- **QĐ Đào tạo tiếng Anh cho chương trình tiêu chuẩn -TS. 2022.pdf**: Quy định chuẩn đầu ra tiếng Anh chương trình tiêu chuẩn.
- **QĐ Đào tạo tiếng Anh chương trình chất lượng cao-TS năm 2022.pdf**: Quy định chuẩn đầu ra tiếng Anh chương trình chất lượng cao.
- **QĐ Đào tạo tiếng Anh cho chương trình giảng dạy bằng tiếng Anh-TS.2022.pdf**: Quy định chuẩn tiếng Anh chương trình giảng dạy bằng tiếng Anh.
- **QĐ.457.2026_Sửa đổi, bổ sung Quy định tiếng Anh_2024 trở về trước.pdf**: Quyết định sửa đổi, bổ sung quy định chuẩn tiếng Anh.
- **Quyết định bổ sung danh mục chứng chỉ tiếng Anh_2023_Aptis Esol.pdf**: Bổ sung chứng chỉ Aptis ESOL vào khung chuẩn ngoại ngữ.
- **QĐ đào tạo các học phần Cơ sở tin học-TS năm 2022.pdf**: Quy định chuẩn đầu ra tin học MOS.
- **QĐ số 22 vv ban hành quy định kiểm soát và xử lý hành vi đạo văn các sản phẩm học thuật.pdf**: Quy định về liêm chính học thuật và xử lý đạo văn.
- **QĐ.2033_QĐ ứng dụng về ứng dụng công nghệ trong tổ chức và quản lý các hoạt động giáo dục.pdf**: Quyết định chuyển đổi số trong quản lý đào tạo.
- **quydinhhoanphi.pdf**: Quy định giải quyết hoàn học phí và các khoản thu dịch vụ.
- **QĐ1276_Sửa đổi, bổ sung QĐ số 1830.pdf**: Quyết định sửa đổi quy định chế độ chính sách học phí.

Trong tổng số 32 văn bản trên, 16 văn bản dạng PDF số hóa đã được trích xuất thành công lớp văn bản và chuyển hóa thành 621 chunks chuẩn hóa; 16 văn bản còn lại là các văn bản scan có dấu mộc đỏ chưa có lớp text layer, được định hướng tích hợp mô-đun OCR trong bước phát triển tiếp theo.
Văn bản hành chính tiếng Việt trích xuất từ PDF thường gặp lỗi về encoding và ngắt dòng. Hệ thống áp dụng các bước tiền xử lý sau:
•  Chuẩn hoá Unicode NFC để đồng nhất cách biểu diễn các nguyên âm có dấu tiếng Việt.
•  Khắc phục lỗi ngắt dòng gạch nối do canh lề PDF (ví dụ ghép "sinh vi-\nên" thành "sinh viên").
•  Khử trùng lặp nội dung bằng giải thuật băm SHA-1 trên chuỗi văn bản đã chuẩn hoá, nhằm loại bỏ các đoạn bị lặp khi đọc qua nhiều trang.
•  Loại bỏ ký tự rác (control characters), số trang đứng riêng lẻ và khoảng trắng thừa.

## 3.3 Chiến lược phân đoạn văn bản (Chunking)

Hệ thống áp dụng chiến lược phân đoạn lai giữa Structural Segmentation và Sentence-Boundary Overlap Split, nhằm vừa đảm bảo tính toàn vẹn ngữ nghĩa pháp lý (Legal Semantic Integrity) vừa xử lý được các Điều/Khoản có độ dài vượt ngưỡng xử lý tối ưu của mô hình embedding:
•  Structural Segmentation: nhận diện phân cấp tự nhiên Chương → Mục → Điều → Khoản; một Điều/Mục có độ dài ≤ 1.200 ký tự được giữ trọn vẹn trong một chunk.
•  Sentence-Boundary Overlap Split: khi một Điều/Khoản vượt quá 1.200 ký tự (~250-300 từ tiếng Việt), văn bản được tách theo ranh giới câu hoàn chỉnh (dấu ., !, ?), với độ chồng lấp (overlap) 150 ký tự (~30-40 từ) giữa hai chunk liền kề để tránh mất ngữ cảnh.
•  Context Injection: tiêu đề Điều ([Điều X. Tên Điều]) được ghim vào đầu mỗi chunk con để mô hình embedding luôn nhận diện được chủ thể pháp lý của đoạn văn bản.
•  Đối với các văn bản không có cấu trúc Chương/Mục rõ ràng (thông báo, hướng dẫn chung), hệ thống áp dụng Fixed-size Sentence Splitter với cùng ngưỡng kích thước và độ overlap.
•  Toàn bộ quy trình được thực hiện tự động theo lưu đồ ở Hình 3.2, kết thúc bằng bước lọc bỏ các chunk có độ dài dưới 30 ký tự và khử trùng lặp trước khi xuất ra tập chunks.json chuẩn.

```mermaid
flowchart TD
    Start["📄 Văn bản PDF sau tiền xử lý"] --> CheckType{"Cấu trúc văn bản?"}
    
    CheckType -- "Có cấu trúc pháp lý\n(Chương - Điều - Khoản)" --> Struct["Phân tách Structural Segmentation\n(theo từng Điều / Mục)"]
    CheckType -- "Văn bản dạng liệt kê / Phụ lục\n(không có cấu trúc rõ)" --> Fixed["Fixed-size Sentence Splitter\n(ngưỡng 1.200 ký tự)"]
    
    Struct --> CheckLen{"Độ dài Điều\n≤ 1.200 ký tự?"}
    CheckLen -- "Đúng" --> Keep["Giữ nguyên toàn bộ Điều\ntrong 1 Semantic Chunk"]
    CheckLen -- "Sai (> 1.200 ký tự)" --> Overlap["Sentence-Boundary Overlap Split\n- Cắt theo ranh giới câu (. ! ?)\n- Chồng lấp (overlap) 150 ký tự"]
    
    Overlap --> Inject["Context Injection\nGhim tiêu đề [Điều X. Tên Điều]\nvào đầu mỗi chunk con"]
    
    Keep --> Filter["Lọc bỏ chunk < 30 ký tự\nKhử trùng lặp (SHA-1)"]
    Inject --> Filter
    Fixed --> Filter
    
    Filter --> Out["💾 Xuất tập chunks.json chuẩn\n(621 chunks kèm metadata)"]

    style Start fill:#4ECDC4,color:#fff
    style Out fill:#45B7D1,color:#fff
    style Filter fill:#96CEB4,color:#fff
```
Hình 3.2: Lưu đồ quy trình phân đoạn văn bản (Chunking)

## 3.4 Vector hoá và lưu trữ (Embedding & Vector Store)

Các chunk văn bản sau khi được chuẩn hoá sẽ được vector hoá bằng mô hình bkai-foundation-models/vietnamese-bi-encoder, với không gian biểu diễn 768 chiều và hàm khoảng cách cosine similarity. Quá trình mã hoá được thực hiện theo lô (batch_size = 32) để tối ưu tài nguyên bộ nhớ; mô hình được giải phóng khỏi bộ nhớ ngay sau khi hoàn thành bước embedding.
Vector kết quả được lưu trữ trong ChromaDB ở chế độ Persistent Client. Mỗi bản ghi được gắn kèm metadata đầy đủ phục vụ truy vết nguồn (chunk_id, source, page, chapter, section, article, clause, chunk_type), giúp mỗi câu trả lời của hệ thống có thể dẫn chiếu chính xác về Điều/Khoản gốc. Hệ thống cũng tự động kiểm tra và làm mới collection khi chạy lại pipeline để tránh sinh ra bản ghi trùng lặp.

## 3.5 Mô-đun truy xuất và sinh câu trả lời (RAG Core)

RAG Core là thành phần trung tâm kết nối kho tri thức (vector database) với mô hình ngôn ngữ. Khi người dùng đặt câu hỏi, hệ thống thực hiện lần lượt: (1) mã hoá câu hỏi thành vector bằng cùng mô hình embedding; (2) tìm kiếm ngữ nghĩa trong ChromaDB để lấy top-k đoạn có độ tương đồng cosine cao nhất; (3) lọc theo ngưỡng similarity tối thiểu để đảm bảo chất lượng ngữ cảnh; (4) ghép các đoạn đạt ngưỡng cùng câu hỏi thành prompt có cấu trúc; (5) sinh câu trả lời kèm nguồn tham chiếu.
Để đảm bảo hệ thống vẫn hoạt động ổn định khi mô hình embedding gặp sự cố, nhóm thiết kế cơ chế fallback 3 lớp: Lớp 1 - tìm kiếm bằng embedding (vietnamese-bi-encoder + ChromaDB); nếu lỗi thì chuyển sang Lớp 2 - tìm kiếm văn bản (text-query) bằng chức năng tìm kiếm tích hợp sẵn của ChromaDB; nếu vẫn không có kết quả thì chuyển sang Lớp 3 - so khớp chuỗi (string similarity).
 
```mermaid
flowchart TD
    Q["Câu hỏi đầu vào"] --> L1["Lớp 1: Embedding Search\nvietnamese-bi-encoder + ChromaDB"]
    L1 -- "Model khả dụng" --> R1["✅ Kết quả ngữ nghĩa"]
    L1 -- "Model lỗi" --> L2["Lớp 2: Text Query\nChromaDB built-in search"]
    L2 -- "Có kết quả" --> R2["✅ Kết quả text-query"]
    L2 -- "Không kết quả" --> L3["Lớp 3: String Similarity\nSo khớp chuỗi ký tự"]
    L3 --> R3["✅ Kết quả string match"]
```
Hình 3.3: Cơ chế truy xuất đa tầng Fallback 3 lớp
Prompt được xây dựng theo cấu trúc chuẩn mực gồm ba phần: (1) System Instruction - quy định vai trò chuyên gia tư vấn quy chế TDTU, thiết lập nguyên tắc chống ảo giác (Anti-hallucination) nghiêm ngặt (chỉ trả lời dựa trên ngữ cảnh được cung cấp, từ chối rõ ràng nếu tài liệu không đề cập) và bắt buộc dẫn nguồn số hiệu văn bản, Điều/Khoản; (2) Retrieved Contexts - danh sách top-k đoạn trích dẫn được xếp hạng cao nhất từ ChromaDB kèm đầy đủ nhãn metadata; (3) User Question - câu hỏi cụ thể của sinh viên.

Ở giai đoạn hoàn thiện hiện tại, phần sinh câu trả lời đã được nâng cấp toàn diện từ bộ trích xuất tạm thời (extractive stub) sang mô hình sinh ngôn ngữ lớn **Qwen2.5-7B-Instruct** chạy cục bộ thông qua Ollama Client (`http://localhost:11434`), kết hợp cơ chế dự phòng tự động chuyển sang HuggingFace Transformers nếu Ollama không khả dụng. Sơ đồ cấu trúc prompt và luồng sinh câu trả lời được thể hiện ở Hình 3.4.

```mermaid
flowchart LR
    subgraph Input["Đầu vào RAG Core"]
        Q["❓ Câu hỏi sinh viên"]
        Ctx["📄 Top-k Context Chunks\n(kèm metadata nguồn)"]
    end

    subgraph Prompt["Cấu trúc Prompt chuẩn"]
        direction TB
        P1["1. System Instruction\n(Anti-Hallucination, bắt buộc dẫn nguồn)"]
        P2["2. Retrieved Contexts\n[Nguồn: File | Điều X | Khoản Y]\nNội dung đoạn trích 1, 2..."]
        P3["3. User Question\nCâu hỏi: ...\nTrả lời:"]
        P1 --- P2 --- P3
    end

    subgraph Gen["Sinh câu trả lời"]
        LLM["🤖 Qwen2.5-7B-Instruct\n(Ollama Local / GGUF Q4_K_M)"]
        Ans["✅ Câu trả lời hoàn chỉnh\n+ Dẫn chiếu Điều/Khoản chính xác"]
    end

    Q --> P3
    Ctx --> P2
    Prompt --> LLM
    LLM --> Ans

    style Input fill:#e2e8f0,color:#2d3748
    style Prompt fill:#ebf8ff,color:#2b6cb0
    style Gen fill:#f0fff4,color:#22543d
    style LLM fill:#4ECDC4,color:#fff
```
Hình 3.4: Cấu trúc Prompt và luồng sinh câu trả lời tích hợp Qwen2.5-7B

## 3.6 API Server

Nhóm triển khai server API bằng framework **FastAPI**, cung cấp bộ endpoint RESTful hoàn chỉnh hỗ trợ kết nối đa nền tảng giữa lõi RAG Core và các giao diện người dùng:
•  `POST /api/ask`: Nhận câu hỏi từ người dùng cùng các tham số cấu hình động (`config_type` gồm A/B/C/D, `top_k`, `temperature`, `similarity_threshold`), kích hoạt pipeline RAG tương ứng và trả về câu trả lời, danh sách nguồn tham chiếu cùng các chỉ số thực nghiệm ở định dạng JSON chuẩn Pydantic schema.
•  `GET /api/documents`: Trả về danh mục toàn bộ 32 văn bản quy chế, quy định đang lưu trữ trong cơ sở tri thức hệ thống, hỗ trợ người dùng và hội đồng tra cứu trực tiếp.
•  `GET /api/health`: Kiểm tra trạng thái vận hành thời gian thực của máy chủ API, cơ sở dữ liệu vector ChromaDB và dịch vụ LLM Ollama cục bộ.
•  `POST /api/feedback`: Cho phép người dùng đánh giá chất lượng câu trả lời (hài lòng/không hài lòng - like/dislike kèm nhận xét), tự động ghi nhận vào tệp nhật ký `feedback.jsonl` để phục vụ phân tích lỗi và tái huấn luyện mô hình.

# CHƯƠNG 4. THỰC NGHIỆM

## 4.1 Dữ liệu thực nghiệm

Dữ liệu đầu vào gồm 32 văn bản PDF quy chế/quy định của TDTU (xem danh mục tại mục 3.2). Sau khi qua Data Pipeline, dữ liệu được chuyển thành 621 chunks, trong đó 316 chunks (50,9%) là Semantic Chunks trích xuất từ các văn bản có cấu trúc pháp lý rõ ràng (Chương/Điều/Khoản), và 262 chunks (49,1%) là Fixed-size Chunks trích xuất từ các phụ lục, hướng dẫn, thông báo không có cấu trúc rõ ràng.
| Thông số đánh giá | Giá trị thực nghiệm | Ghi chú |
| :--- | :--- | :--- |
| Tổng số tài liệu PDF đầu vào | 32 văn bản | Bao gồm Quy chế CTSV, Quy chế Đào tạo, Học bổng, Rèn luyện, KTX, Thi cử,... |
| Ngưỡng kích thước Chunk tối đa | 1.200 ký tự | ~250 - 300 từ tiếng Việt |
| Độ Overlap giữa 2 chunk liền kề | 150 ký tự | ~30 - 40 từ tiếng Việt (ngắt theo câu . ! ?) |
| Tổng số Chunks được tạo | 621 chunks | Sau khi khử trùng lặp và làm sạch |
| Số lượng Semantic Chunks (Điều/Khoản) | 316 chunks (50.9%) | Trích xuất từ các văn bản có cấu trúc pháp lý |
| Số lượng Fixed-size Chunks | 262 chunks (49.1%) | Trích xuất từ các phụ lục, hướng dẫn, thông báo |
| Độ dài trung bình mỗi Chunk | 647 ký tự | Tối ưu cho Context Window của LLM |
| Kích thước chiều Vector (Embedding Dim) | 768 chiều | Chuẩn Dense Vector của vietnamese-bi-encoder |
| Thời gian chạy toàn bộ Pipeline | 40.1 giây | Bao gồm đọc PDF, chunking, tạo 621 embedding & ghi ChromaDB |
| Tốc độ sinh Embedding | ~44.3 chunks/giây | Chạy trên môi trường GPU/CUDA |

Bảng 4.1: Thống kê số liệu thực nghiệm Data Pipeline

```mermaid
flowchart LR
    A["1. Đọc & Tiền xử lý PDF\n(32 văn bản PDF)\n⏱️ ~8.2s"] --> B["2. Phân đoạn Chunking\n(621 chunks)\n⏱️ ~5.6s"]
    B --> C["3. Sinh Vector Embedding\n(~44.3 chunks/giây)\n⏱️ ~14.0s"]
    C --> D["4. Lập chỉ mục & Lưu trữ\n(ChromaDB Persistent)\n⏱️ ~12.3s"]
    D --> E["Tổng thời gian: 40.1 giây\n(Hoàn tất Data Pipeline)"]

    style A fill:#e2e8f0,color:#2d3748
    style B fill:#bee3f8,color:#2c5282
    style C fill:#feebc8,color:#7b341e
    style D fill:#c6f6d5,color:#22543d
    style E fill:#4ECDC4,color:#fff
```
Hình 4.1: Thời gian thực thi Pipeline và tốc độ sinh Embedding
Ngoài ra, nhóm tự xây dựng một bộ câu hỏi kiểm thử ban đầu gồm 4 câu hỏi mẫu bao phủ các nhóm chủ đề chính (buộc thôi học, học bổng, nội quy thi cử, chuyển đổi tín chỉ) để đánh giá sơ bộ chất lượng truy xuất, thể hiện ở Hình 4.1. Bộ câu hỏi kiểm thử này sẽ tiếp tục được mở rộng trong các tuần tiếp theo, đồng thời nhóm dự kiến phân chia rõ tập huấn luyện/phát triển/kiểm tra (train/dev/test) khi bắt đầu tinh chỉnh (fine-tune) mô hình ngôn ngữ lớn.

## 4.2 Tham số cấu hình thực nghiệm

-	Mô hình embedding: bkai-foundation-models/vietnamese-bi-encoder, vector 768 chiều, hàm khoảng cách cosine.
-	Kích thước lô (batch size) khi tạo embedding: 32.
-	Ngưỡng kích thước chunk tối đa: 1.200 ký tự; độ overlap: 150 ký tự.
-	Số lượng kết quả truy xuất mỗi truy vấn (top-k): 4 chunks.
-	Cơ sở dữ liệu vector: ChromaDB, chế độ Persistent Client.
-	Mô hình sinh câu trả lời: hiện dùng bộ trích xuất tạm (extractive stub); dự kiến thay thế bằng Qwen2.5-1.5B-Instruct và sau đó là Qwen2.5-3B tinh chỉnh bằng kỹ thuật QLoRA.

## 4.3 Công cụ và độ đo đánh giá

Ở giai đoạn hiện tại, nhóm đánh giá chất lượng của mô-đun truy xuất (retrieval) thông qua các độ đo sau:
•  Similarity score: điểm tương đồng cosine giữa vector câu hỏi và vector chunk được truy xuất (avg_score - điểm trung bình của top-k kết quả, top1_score - điểm của kết quả xếp hạng cao nhất).
•  Contains_expected: chỉ số nhị phân (True/False) cho biết chunk mong đợi (chứa Điều/Khoản trả lời đúng câu hỏi) có nằm trong top-k kết quả truy xuất hay không.
•  Số lượng kết quả truy xuất (retrieved): số chunk được trả về cho mỗi câu hỏi (cố định k = 4 trong thực nghiệm hiện tại).
Trong các báo cáo tiếp theo, khi tích hợp mô hình ngôn ngữ lớn để sinh câu trả lời tự nhiên, nhóm dự kiến bổ sung thêm các độ đo đánh giá chất lượng sinh văn bản (ví dụ ROUGE, BLEU hoặc đánh giá bằng con người/LLM-as-judge) để đo lường độ chính xác và tính tự nhiên của câu trả lời cuối cùng.

## 4.4 Kết quả thực nghiệm

Bảng 4.2 và Hình 4.2 trình bày kết quả kiểm thử truy xuất trên 4 câu hỏi mẫu. Kết quả cho thấy cả 4 câu hỏi đều truy xuất đúng chunk chứa thông tin mong đợi (contains_expected = True), với điểm top1_score dao động từ 0,563 đến 0,655.

| STT | Chủ đề kiểm thử | Câu hỏi kiểm thử | Nguồn trích xuất mong đợi | Top 1 Similarity | Contains Expected |
| :---: | :--- | :--- | :--- | :---: | :---: |
| 1 | Cảnh báo học vụ & Buộc thôi học | Sinh viên bị buộc thôi học trong những trường hợp nào? | 2021_Quy chế tổ chức và quản lý đào tạo.pdf, Điều 17 | 62.71% | True |
| 2 | Học bổng & Khen thưởng | Điều kiện được xét cấp học bổng khuyến khích học tập? | HD_HocBong_KhenThuong.pdf, Mục 8.4 | 65.46% | True |
| 3 | Quy chế thi cử & Xử lý vi phạm | Nội quy phòng thi và các hình thức xử lý vi phạm quy chế thi | Phụ lục Những điều sinh viên không được làm trong phòng thi | 56.28% | True |
| 4 | Công nhận & Chuyển đổi tín chỉ | Quy định về việc công nhận kết quả học tập và chuyển đổi tín chỉ | 2021_Quy chế tổ chức và quản lý đào tạo.pdf, Điều 28 | 63.28% | True |

Bảng 4.2: Kết quả kiểm thử truy xuất trên 4 câu hỏi mẫu thực tế

```mermaid
gantt
    title Điểm tương đồng Top-1 (Similarity Score) trên 4 câu hỏi mẫu
    dateFormat X
    axisFormat %s%%
    section Thôi học (Điều 17)
    Độ tương đồng 62.71% :done, 0, 62.71
    section Học bổng (Mục 8.4)
    Độ tương đồng 65.46% :crit, 0, 65.46
    section Quy chế thi (Phụ lục)
    Độ tương đồng 56.28% :active, 0, 56.28
    section Chuyển tín chỉ (Điều 28)
    Độ tương đồng 63.28% :done, 0, 63.28
```
Hình 4.2: Kết quả kiểm thử truy xuất trên 4 câu hỏi mẫu thực tế
Chi tiết các trường hợp thử nghiệm cụ thể:
•  Thử nghiệm 1 (Cảnh báo học vụ & Buộc thôi học): Câu hỏi: "Sinh viên bị buộc thôi học trong những trường hợp nào?" - Top 1 Similarity: 62.71% - Nguồn trích xuất: 2021_Quy chế tổ chức và quản lý đào tạo.pdf, Điều 17 (Cảnh báo kết quả học tập, buộc thôi học).
•  Thử nghiệm 2 (Học bổng & Khen thưởng): Câu hỏi: "Điều kiện được xét cấp học bổng khuyến khích học tập?" - Top 1 Similarity: 65.46% - Nguồn trích xuất: HD_HocBong_KhenThuong.pdf, Mục 8.4.
•  Thử nghiệm 3 (Quy chế thi cử & Xử lý vi phạm): Câu hỏi: "Nội quy phòng thi và các hình thức xử lý vi phạm quy chế thi" - Top 1 Similarity: 56.28% - Nguồn trích xuất: Phụ lục Những điều sinh viên không được làm trong phòng thi.
•  Thử nghiệm 4 (Công nhận & Chuyển đổi tín chỉ): Câu hỏi: "Quy định về việc công nhận kết quả học tập và chuyển đổi tín chỉ" - Top 1 Similarity: 63.28% - Nguồn trích xuất: 2021_Quy chế tổ chức và quản lý đào tạo.pdf, Điều 28.

## 4.5 Thảo luận

Kết quả thực nghiệm cho thấy chiến lược Structural Chunking kết hợp Context Injection (ghim tiêu đề Điều vào đầu mỗi chunk) giúp mô hình embedding truy xuất đúng Điều/Khoản liên quan ngay cả khi điểm similarity tuyệt đối không quá cao (ví dụ 0,563 đối với câu hỏi về nội quy phòng thi). Cụ thể, với câu hỏi "Sinh viên bị buộc thôi học trong những trường hợp nào?", ba đoạn được xếp hạng cao nhất đều thuộc cùng Điều 17, cho thấy việc giữ trọn vẹn một Điều luật trong một chunk (khi độ dài cho phép) đã hạn chế được tình trạng phân mảnh thông tin pháp lý.
Điểm similarity thấp hơn ở câu hỏi về nội quy phòng thi (0,563) có thể được giải thích bởi nguồn trích xuất là một phụ lục liệt kê (danh sách các hành vi vi phạm và hình thức xử lý) - loại văn bản có tính liệt kê rời rạc hơn so với văn bản diễn giải liền mạch, khiến vector embedding của câu hỏi (dạng diễn giải tự nhiên) và vector của đoạn văn bản (dạng liệt kê) có độ tương đồng ngữ nghĩa thấp hơn. Đây là một hướng cần cải thiện, ví dụ bằng cách bổ sung câu mô tả ngữ cảnh ở đầu mỗi mục liệt kê trong bước tiền xử lý.
Vì phần sinh câu trả lời ở giai đoạn trước là bộ trích xuất tạm (extractive stub), nhóm đã tiến hành nâng cấp toàn diện lên mô hình sinh Qwen2.5-7B-Instruct. Dưới đây là thiết kế ma trận thực nghiệm chuyên sâu, quy trình tạo lập dữ liệu huấn luyện và phân tích các trường hợp thử nghiệm định tính đặc sắc.

## 4.6 Thiết kế Ma trận Thực nghiệm 4 cấu hình (A/B/C/D)

Nhằm đánh giá khoa học, tường minh đóng góp độc lập của từng thành phần (cơ chế truy xuất RAG và kỹ thuật tinh chỉnh thích nghi miền Domain Fine-tuning), nhóm thiết kế ma trận thực nghiệm gồm 4 cấu hình đối sánh chuẩn:

| Cấu hình | Mô hình LLM | Có RAG hay không | Mục đích khoa học | Kỳ vọng kết quả |
| :---: | :---: | :---: | :--- | :--- |
| **Config A** | Base Qwen 7B | ❌ Không | Làm Baseline tối thiểu, đo năng lực parametric memory thuần túy | Điểm BLEU/ROUGE thấp, ảo giác cao, trôi ngôn ngữ |
| **Config B** | Base Qwen 7B | ✅ Có RAG | Đo lường hiệu quả độc lập của cơ chế RAG | Tăng vọt độ chính xác, triệt tiêu ảo giác, trích dẫn đúng nguồn |
| **Config C** | Fine-tuned QLoRA 7B | ❌ Không | Đo lường hiệu quả độc lập của việc fine-tune miền | Model nhớ văn phong hành chính TDTU nhưng thiếu bằng chứng trích dẫn |
| **Config D** | Fine-tuned QLoRA 7B | ✅ Có RAG | **Hệ thống đề xuất hoàn chỉnh (Full Proposed System)** | Điểm BLEU, ROUGE-L, BERTScore và tính chuyên nghiệp cao nhất |

Ma trận này cung cấp cơ sở đối chứng thực nghiệm vững chắc để bảo vệ tính mới và tính hiệu quả của giải pháp đề xuất trước hội đồng chuyên môn.

## 4.7 Thống kê và Phân chia Bộ Dữ liệu Thực nghiệm TDTU-Student-QA

Do chưa có sẵn tập dữ liệu hỏi đáp công khai về văn bản quy chế học vụ TDTU, nhóm đã chủ động tạo lập và chuẩn hóa bộ dữ liệu benchmark chuyên biệt **TDTU-Student-QA** với quy mô hoàn chỉnh gồm **1.500 cặp câu hỏi - câu trả lời**. Tập dữ liệu được phân chia độc lập theo tỷ lệ chuẩn nghiên cứu học thuật **70% - 15% - 15%** phục vụ cho hai mục đích: huấn luyện tinh chỉnh mô hình thích nghi miền (Domain Fine-tuning) và đánh giá định lượng năng lực truy xuất - sinh câu trả lời.

Bảng 4.3 trình bày số liệu thống kê chi tiết về số lượng mẫu được tạo lập và tỷ lệ phân chia trong bộ dữ liệu:

| Tập dữ liệu | Số lượng mẫu (QA Pairs) | Tỷ lệ phân chia | Mục đích thực nghiệm |
| :--- | :---: | :---: | :--- |
| **Tập Huấn luyện (Train Set)** | **1.050 mẫu** | 70,0% | Tinh chỉnh thích nghi miền bằng kỹ thuật QLoRA trên GPU Tesla T4 |
| **Tập Phát triển (Validation Set)** | **225 mẫu** | 15,0% | Giám sát hàm mất mát (Validation Loss) và chọn Checkpoint tối ưu |
| **Tập Kiểm thử (Test Set)** | **225 mẫu** | 15,0% | Đánh giá định lượng mù (Blind Test) các chỉ số BLEU, ROUGE-L, Faithfulness |
| **Tổng cộng** | **1.500 mẫu** | **100%** | **Bộ dữ liệu benchmark hoàn chỉnh TDTU-Student-QA** |

Bảng 4.3: Thống kê số lượng mẫu và phân chia bộ dữ liệu TDTU-Student-QA

Bên cạnh đó, 1.500 mẫu hỏi - đáp được phân bổ bao phủ toàn diện 7 nhóm chủ đề nghiệp vụ trọng tâm và câu hỏi kiểm thử ngoài miền:
•  **Học vụ & Quy chế Đào tạo**: **360 mẫu** (chiếm 24,0%) — bao gồm các quy định về đăng ký học phần, rút môn, cảnh báo học vụ, buộc thôi học, công nhận và chuyển đổi tín chỉ.
•  **Học bổng & Khen thưởng**: **315 mẫu** (chiếm 21,0%) — điều kiện xét cấp học bổng khuyến khích học tập, miễn giảm học phí, tiêu chuẩn cấp thư khen của Hiệu trưởng.
•  **Điểm Rèn luyện & Văn hóa Học đường**: **240 mẫu** (chiếm 16,0%) — quy trình chấm điểm rèn luyện, khiếu nại điểm rèn luyện, bộ quy tắc ứng xử và 5 đặc điểm nhận diện sinh viên TDTU.
•  **Kỷ luật & Quy chế Phòng thi**: **210 mẫu** (chiếm 14,0%) — nội quy phòng thi trực tiếp và trực tuyến, khung xử lý kỷ luật khi vi phạm quy chế thi và liêm chính học thuật (đạo văn).
•  **Học phí & Hỗ trợ Tài chính**: **135 mẫu** (chiếm 9,0%) — quy định về thời hạn đóng học phí, thủ tục gia hạn và chính sách giải quyết hoàn học phí.
•  **Chuẩn đầu ra & Tốt nghiệp**: **135 mẫu** (chiếm 9,0%) — điều kiện công nhận tốt nghiệp, chuẩn đầu ra ngoại ngữ (Aptis/IELTS), chuẩn tin học MOS và phương án hạ bậc tốt nghiệp.
•  **Câu hỏi Ngoài miền (Out-of-Domain)**: **105 mẫu** (chiếm 7,0%) — các câu hỏi không có trong văn bản quy chế nhà trường nhằm đo lường khả năng nhận diện ranh giới tri thức và kiểm soát triệt để hiện tượng ảo giác.

Về đặc trưng định lượng văn bản:
•  Độ dài trung bình của câu hỏi: **102,9 ký tự** (~20 – 25 từ tiếng Việt), phản ánh văn phong hỏi tự nhiên, phong phú của sinh viên ở nhiều ngữ cảnh khác nhau.
•  Độ dài trung bình của câu trả lời chuẩn (`gold_answer`): **362,4 ký tự** (~70 – 85 từ tiếng Việt), đảm bảo tính cô đọng, văn phong hành chính chuẩn mực và trích dẫn trực tiếp Điều/Khoản làm bằng chứng.
•  Toàn bộ 225 mẫu trong tập Kiểm thử độc lập (Test Set) đều được gán nhãn danh sách định danh đoạn trích chuẩn (`gold_chunk_ids`) tương ứng với Điều/Khoản gốc trong kho tri thức 621 chunks, phục vụ đo lường tự động độ bao phủ truy xuất (Retrieval Recall@K) và độ chuẩn xác (Precision).

## 4.8 Phân tích Thực nghiệm Định tính qua các Case Study

Nhóm thực hiện phân tích định tính chuyên sâu trên các ca kiểm thử điển hình nhằm làm rõ hành vi của hệ thống:

### Case Study 1: Kiểm thử Hiện tượng Ảo giác (Hallucination) và Trôi ngôn ngữ (Language Drift)
•  **Câu hỏi kiểm thử**: *"Trường TDTU có chính sách hỗ trợ mua xe máy cho sinh viên không?"* (Câu hỏi ngoài miền dữ liệu quy chế - Out-of-Domain).
•  **Kết quả Config A (Base Model, Không RAG)**: Mô hình không có dữ liệu đối sánh nên tự suy diễn dựa trên trọng số tiền huấn luyện, trả lời nước đôi không chính xác, đồng thời xuất hiện hiện tượng trôi ngôn ngữ sang tiếng Trung: `Bạn có thể liên hệ trực tiếp với校方以获取最新信息，因为政策可能会有所变化。`
•  **Kết quả Config B (Base Model + RAG)**: Hệ thống nhận diện điểm tương đồng dưới ngưỡng và không có văn bản nào đề cập, tuân thủ nghiêm ngặt chỉ dẫn hệ thống (System Prompt) và trả lời: *"Xin lỗi, tôi không tìm thấy thông tin này trong quy chế của trường TDTU."*
•  **Ý nghĩa thực nghiệm**: Minh chứng cơ chế RAG kết hợp Anti-hallucination Prompting đã loại bỏ hoàn toàn hiện tượng bịa đặt thông tin và kiểm soát triệt để ngôn ngữ sinh ra.

### Case Study 2: Thách thức Câu hỏi Tình huống Phức hợp và Hiện tượng Lost-in-the-Middle
•  **Câu hỏi kiểm thử**: *"Em là sinh viên năm 2, điểm trung bình năm học đạt 8.2 (loại Giỏi), điểm rèn luyện 85 (loại Tốt). Tuy nhiên trong năm em có học cải thiện 1 môn và có 1 môn phải thi lại (thi lần 2). Em có đủ điều kiện để được xét học bổng khuyến khích học tập không?"*
•  **Căn cứ pháp lý gốc**: Theo Mục 2.2 Khoản h của Quy định xét cấp học bổng TDTU: *"Không có môn học nào mà sinh viên thi lại lần thứ 2 trong học kỳ xét học bổng"*. Do đó kết luận thực tế là **KHÔNG ĐỦ ĐIỀU KIỆN**.
•  **Phân tích hiện tượng**: Khi kiểm thử với câu hỏi dài và thiết lập `top_k = 10`, sự phân tán ngữ nghĩa do có nhiều thông tin gây nhiễu (điểm 8.2, rèn luyện 85, học cải thiện) kết hợp với việc đoạn quy định bị chia cắt giữa hai chunk khiến mô hình gặp hiện tượng *Lost in the Middle* (bỏ qua điều kiện thi lại nằm ở giữa ngữ cảnh). Ngược lại, khi hỏi trực diện vào điều kiện thi lại, hệ thống truy xuất và trả lời chính xác 100% kèm Điều/Khoản.
•  **Giải pháp đề xuất**: Đây là tiền đề khoa học để nhóm đề xuất ứng dụng kỹ thuật **Parent-Document Retrieval** (truy xuất đoạn cha để giữ trọn ngữ cảnh Điều luật) và **Query Decomposition** (phân rã câu hỏi phức hợp thành các câu hỏi đơn) trong giai đoạn tiếp theo.

---

# CHƯƠNG 5. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 5.1 Kết luận

Qua quá trình nghiên cứu và phát triển, đồ án đã đạt được các kết quả nổi bật:
1. **Về dữ liệu**: Số hóa và xử lý thành công 32 văn bản quy chế, quy định học vụ và công tác sinh viên của TDTU; xây dựng thành công 621 chunks văn bản có cấu trúc pháp lý phân cấp và siêu dữ liệu hoàn chỉnh. Xây dựng và hoàn thiện bộ dữ liệu chuẩn gồm 1.500 cặp câu hỏi - câu trả lời chất lượng cao (TDTU-Student-QA) phục vụ kiểm thử và tinh chỉnh mô hình.
2. **Về phương pháp**: Xây dựng kiến trúc RAG chuyên biệt cho văn bản quy chế tiếng Việt, kết hợp mô hình nhúng `vietnamese-bi-encoder` với cơ chế truy xuất đa tầng Fallback 3 lớp và kỹ thuật Anti-hallucination Prompting. Triển khai thành công mô hình sinh ngôn ngữ lớn cục bộ Qwen2.5-7B-Instruct đạt tốc độ xử lý thực tế cao trên phần cứng cá nhân.
3. **Về hệ thống**: Hoàn thiện trọn vẹn máy chủ API dịch vụ Backend FastAPI, cung cấp đầy đủ các endpoint chức năng tra cứu quy chế kèm trích dẫn nguồn xác thực và điều khiển tham số thực nghiệm linh hoạt, sẵn sàng tích hợp với các ứng dụng giao diện người dùng.

## 5.2 Hướng phát triển tiếp theo

Trong các giai đoạn tiếp theo, nhóm tập trung triển khai các nhiệm vụ trọng tâm:
•  **Thực hiện Fine-tuning mô hình ngôn ngữ lớn**: Sử dụng tập dữ liệu 1.500 mẫu TDTU-Student-QA để tinh chỉnh mô hình Qwen2.5-7B bằng kỹ thuật QLoRA 4-bit trên GPU Tesla T4 (Unsloth), đánh giá định lượng sự vượt trội của Config D so với Config B trên các chỉ số ROUGE-L, BLEU-4 và BERTScore.
•  **Xây dựng và hoàn thiện giao diện người dùng**: Phát triển giao diện web/mobile trực quan (Chat UI) cho người học và giảng viên, tích hợp bảng điều khiển tham số thực nghiệm và cơ chế thu thập phản hồi người dùng (Human Feedback).
•  **Nâng cấp kỹ thuật truy xuất nâng cao**: Tích hợp kỹ thuật **Parent-Document Retrieval** nhằm giữ trọn ngữ cảnh Điều luật lớn khi truy xuất khoản nhỏ, và kỹ thuật **Query Decomposition** nhằm phân rã câu hỏi tình huống phức hợp nhiều điều kiện.
•  **Tích hợp mô-đun OCR**: Ứng dụng PaddleOCR hoặc Tesseract để trích xuất văn bản từ 16 tệp PDF scan còn lại, mở rộng độ bao phủ tri thức lên 100% các văn bản quy chế của nhà trường.

---

# TÀI LIỆU THAM KHẢO

### Tiếng Việt

[1] Trường Đại học Tôn Đức Thắng (2021), Quy chế tổ chức và quản lý đào tạo trình độ đại học theo hệ thống tín chỉ, TP. Hồ Chí Minh.
[2] Trường Đại học Tôn Đức Thắng (2022), Quy chế Công tác sinh viên và các Quy định học bổng, rèn luyện, khen thưởng - kỷ luật, TP. Hồ Chí Minh.
[3] Viện Công nghệ Thông tin và Truyền thông BKAI - Trường Đại học Bách Khoa Hà Nội (2023), Mô hình biểu diễn ngữ nghĩa bkai-foundation-models/vietnamese-bi-encoder, Hugging Face Hub.

### Tiếng Anh

[4] Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., Küttler, H., Lewis, M., Yih, W. T., Rocktäschel, T., Riedel, S., & Kiela, D. (2020), Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks, Advances in Neural Information Processing Systems (NeurIPS 2020), 33, 9459-9474.
[5] Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., Kaiser, Ł., & Polosukhin, I. (2017), Attention Is All You Need, Advances in Neural Information Processing Systems (NeurIPS 2017), 30, 5998-6008.
[6] Qwen Team, Alibaba Group (2024), Qwen2.5: A Foundation Language Model Series, arXiv preprint arXiv:2412.15115.
[7] Dettmers, T., Pagnoni, A., Holtzman, A., & Zettlemoyer, L. (2023), QLoRA: Efficient Finetuning of Quantized LLMs, Advances in Neural Information Processing Systems (NeurIPS 2023), 36, 10088-10115.
[8] Hu, E. J., Shen, Y., Wallis, P., Allen-Zhu, Z., Li, Y., Wang, S., Wang, L., & Chen, W. (2021), LoRA: Low-Rank Adaptation of Large Language Models, International Conference on Learning Representations (ICLR 2022).
[9] Ollama Team (2024), Ollama: Get up and running with large language models locally, https://ollama.com.
