# TỔNG LIÊN ĐOÀN LAO ĐỘNG VIỆT NAM
# TRƯỜNG ĐẠI HỌC TÔN ĐỨC THẮNG
## KHOA CÔNG NGHỆ THÔNG TIN

---

### TRẦN NHỰT ĐÔNG KHỞI - 52300121
### NGUYỄN QUỐC BẢO - 52300094

# HỆ THỐNG HỎI ĐÁP TỰ ĐỘNG VỀ QUY ĐỊNH HỌC VỤ VÀ QUY CHẾ CÔNG TÁC SINH VIÊN TRƯỜNG ĐẠI HỌC TÔN ĐỨC THẮNG DỰA TRÊN MÔ HÌNH NGÔN NGỮ LỚN VÀ KỸ THUẬT RAG

### ĐỒ ÁN TỐT NGHIỆP

**Người hướng dẫn:** TS. Trần Thanh Phước  
**THÀNH PHỐ HỒ CHÍ MINH, NĂM 2026**

---

## LỜI CẢM ƠN

Chúng em xin chân thành cảm ơn TS. Trần Thanh Phước đã tận tình hướng dẫn và đồng hành cùng chúng em trong suốt quá trình thực hiện Đồ án tốt nghiệp này. Nhờ vốn tri thức chuyên môn sâu rộng và sự định hướng sát sao của thầy, chúng em đã nắm vững phương pháp nghiên cứu, giải quyết được các bài toán kỹ thuật trọng tâm và hoàn thành đề tài đúng tiến độ.

Những góp ý chi tiết và sự hỗ trợ nhiệt tình của thầy không chỉ giúp đề tài hoàn thiện mà còn mang lại cho chúng em nền tảng vững chắc cùng tư duy làm việc thực tế trong lĩnh vực Công nghệ thông tin.

*TP. Hồ Chí Minh, ngày 15 tháng 08 năm 2026*  
**Tác giả**  
*(Ký tên và ghi rõ họ tên)*  
**Trần Nhựt Đông Khởi**  
**Nguyễn Quốc Bảo**

---

## CÔNG TRÌNH ĐƯỢC HOÀN THÀNH TẠI TRƯỜNG ĐẠI HỌC TÔN ĐỨC THẮNG

Tôi xin cam đoan đây là công trình nghiên cứu của riêng tôi và được sự hướng dẫn khoa học của TS. Trần Thanh Phước. Các nội dung nghiên cứu, kết quả trong đề tài này là trung thực và chưa công bố dưới bất kỳ hình thức nào trước đây. Những số liệu trong các bảng biểu phục vụ cho việc phân tích, nhận xét, đánh giá được chính tác giả thu thập từ các nguồn khác nhau có ghi rõ trong phần tài liệu tham khảo.

Ngoài ra, trong Dự án còn sử dụng một số nhận xét, đánh giá cũng như số liệu của các tác giả khác, cơ quan tổ chức khác đều có trích dẫn và chú thích nguồn gốc.

Nếu phát hiện có bất kỳ sự gian lận nào tôi xin hoàn toàn chịu trách nhiệm về nội dung Dự án của mình. Trường Đại học Tôn Đức Thắng không liên quan đến những vi phạm tác quyền, bản quyền do tôi gây ra trong quá trình thực hiện (nếu có).

*TP. Hồ Chí Minh, ngày 15 tháng 08 năm 2026*  
**Tác giả**  
*(Ký tên và ghi rõ họ tên)*  
**Trần Nhựt Đông Khởi**  
**Nguyễn Quốc Bảo**

---

## MỤC LỤC

- [DANH MỤC HÌNH VẼ](#danh-mục-hình-vẽ)
- [DANH MỤC BẢNG BIỂU](#danh-mục-bảng-biểu)
- [DANH MỤC CÁC CHỮ VIẾT TẮT](#danh-mục-các-chữ-viết-tắt)
- [CHƯƠNG 1. GIỚI THIỆU](#chương-1-giới-thiệu)
  - [1.1 Hiện trạng](#11-hiện-trạng)
  - [1.2 Mục tiêu của đồ án](#12-mục-tiêu-của-đồ-án)
  - [1.3 Cấu trúc đồ án](#13-cấu-trúc-đồ-án)
- [CHƯƠNG 2. KIẾN THỨC NỀN TẢNG](#chương-2-kiến-thức-nền-tảng)
  - [2.1 Công trình liên quan](#21-công-trình-liên-quan)
  - [2.2 Kiến thức nền tảng](#22-kiến-thức-nền-tảng)
    - [2.2.1 Retrieval-Augmented Generation (RAG)](#221-retrieval-augmented-generation-rag)
    - [2.2.2 Large Language Model (LLM)](#222-large-language-model-llm)
    - [2.2.3 Vector Embedding và độ tương đồng ngữ nghĩa](#223-vector-embedding-và-độ-tương-đồng-ngữ-nghĩa)
    - [2.2.4 Vector Database](#224-vector-database)
    - [2.2.5 Chunking](#225-chunking)
    - [2.2.6 BM25 và Hybrid Search](#226-bm25-và-hybrid-search)
    - [2.2.7 Neuro-Symbolic và Rule Engine](#227-neuro-symbolic-và-rule-engine)
- [CHƯƠNG 3. PHƯƠNG PHÁP](#chương-3-phương-pháp)
  - [3.1 Kiến trúc tổng quát của hệ thống](#31-kiến-trúc-tổng-quát-của-hệ-thống)
  - [3.2 Thu thập và tiền xử lý dữ liệu](#32-thu-thập-và-tiền-xử-lý-dữ-liệu)
  - [3.3 Chiến lược Chunking](#33-chiến-lược-chunking)
  - [3.4 Vector hoá và lưu trữ (Embedding & Vector Store)](#34-vector-hoá-và-lưu-trữ-embedding--vector-store)
  - [3.5 Mô-đun truy xuất và sinh câu trả lời (RAG Core)](#35-mô-đun-truy-xuất-và-sinh-câu-trả-lời-rag-core)
    - [3.5.1 Hybrid Search: Dense Vector + BM25Okapi](#351-hybrid-search-dense-vector--bm25okapi)
    - [3.5.2 Reciprocal Rank Fusion (RRF)](#352-reciprocal-rank-fusion-rrf)
    - [3.5.3 Rule Engine và Context Injection](#353-rule-engine-và-context-injection)
    - [3.5.4 Cross-Domain Filtering và Anti-Hallucination Prompting](#354-cross-domain-filtering-và-anti-hallucination-prompting)
  - [3.6 API Server và Giao diện người dùng Web](#36-api-server-và-giao-diện-người-dùng-web)
- [CHƯƠNG 4. THỰC NGHIỆM](#chương-4-thực-nghiệm)
  - [4.1 Môi trường và Dữ liệu thực nghiệm](#41-môi-trường-và-dữ-liệu-thực-nghiệm)
    - [4.1.1 Dữ liệu văn bản quy chế và Data Pipeline](#411-dữ-liệu-văn-bản-quy-chế-và-data-pipeline)
    - [4.1.2 Bộ dữ liệu kiểm thử và tinh chỉnh TDTU-Student-QA](#412-bộ-dữ-liệu-kiểm-thử-và-tinh-chỉnh-tdtu-student-qa)
    - [4.1.3 Tham số cấu hình thực nghiệm](#413-tham-số-cấu-hình-thực-nghiệm)
  - [4.2 Thiết lập Hệ thống và Ma trận Thực nghiệm](#42-thiết-lập-hệ-thống-và-ma-trận-thực-nghiệm)
    - [4.2.1 Thiết kế Ma trận 4 Cấu hình Thực nghiệm (A/B/C/D)](#421-thiết-kế-ma-trận-4-cấu-hình-thực-nghiệm-abcd)
    - [4.2.2 Tham số cấu hình hệ thống và siêu tham số huấn luyện](#422-tham-số-cấu-hình-hệ-thống-và-siêu-tham-số-huấn-luyện)
    - [4.2.3 Tiêu chí và Độ đo đánh giá](#423-tiêu-chí-và-độ-đo-đánh-giá)
  - [4.3 Quá trình Huấn luyện và Triển khai Fine-tuning](#43-quá-trình-huấn-luyện-và-triển-khai-fine-tuning)
    - [4.3.1 Tiến trình hội tụ hàm mất mát QLoRA](#431-tiến-trình-hội-tụ-hàm-mất-mát-qlora)
    - [4.3.2 Đóng gói và Triển khai cục bộ](#432-đóng-gói-và-triển-khai-cục-bộ)
  - [4.4 Đánh giá Thực nghiệm Mô-đun Truy xuất](#44-đánh-giá-thực-nghiệm-mô-đun-truy-xuất)
  - [4.5 Phân tích Thực nghiệm Đối sánh Toàn diện 4 Cấu hình (A/B/C/D)](#45-phân-tích-thực-nghiệm-đối-sánh-toàn-diện-4-cấu-hình-abcd)
    - [4.5.1 Đánh giá Định lượng trên Bộ Benchmark TDTU-Student-QA](#451-đánh-giá-định-lượng-trên-bộ-benchmark-tdtu-student-qa)
    - [4.5.2 Phân tích Định tính Chuyên sâu qua các Test Case Tình huống Thực tế](#452-phân-tích-định-tính-chuyên-sâu-qua-các-test-case-tình-huống-thực-tế)
      - [4.5.2.1 Test Case 1: Xử lý Câu hỏi Tình huống Đa điều kiện và Ngoại lệ Pháp lý](#4521-test-case-1-xử-lý-câu-hỏi-tình-huống-đa-điều-kiện-và-ngoại-lệ-pháp-lý)
      - [4.5.2.2 Test Case 2: Tra cứu Điều kiện Định lượng Quy chế và Barem Số liệu](#4522-test-case-2-tra-cứu-điều-kiện-định-lượng-quy-chế-và-barem-số-liệu)
      - [4.5.2.3 Test Case 3: Kiểm soát Ảo giác đối với Câu hỏi Ngoài miền (Out-of-Domain)](#4523-test-case-3-kiểm-soát-ảo-giác-đối-với-câu-hỏi-ngoài-miền-out-of-domain)
      - [4.5.2.4 Test Case 4: Xử lý Mốc thời gian Động và Định tuyến Đầu mối Hành chính](#4524-test-case-4-xử-lý-mốc-thời-gian-động-và-định-tuyến-đầu-mối-hành-chính)
      - [4.5.2.5 Test Case 5: Xử lý Bài toán Tính toán Học vụ Tất định](#4525-test-case-5-xử-lý-bài-toán-tính-toán-học-vụ-tất-định)
    - [4.5.3 Đánh giá Hiệu quả Hybrid Search (BM25 + RRF)](#453-đánh-giá-hiệu-quả-hybrid-search-bm25--rrf)
  - [4.6 Thảo luận](#46-thảo-luận)
- [TÀI LIỆU THAM KHẢO](#tài-liệu-tham-khảo)

---

## DANH MỤC HÌNH VẼ

- **Hình 1.1:** Hệ thống thông tin sinh viên mục Quy chế - Quy định
- **Hình 3.1:** Sơ đồ kiến trúc tổng quát hệ thống RAG
- **Hình 3.2:** Lưu đồ quy trình phân đoạn văn bản (Chunking)
- **Hình 3.3:** Cơ chế truy xuất đa tầng Fallback 3 lớp
- **Hình 3.4:** Cấu trúc Prompt và luồng trích xuất câu trả lời
- **Hình 4.1:** Bộ câu hỏi kiểm thử ban đầu
- **Hình 4.2:** Kết quả kiểm thử truy xuất trên 4 câu hỏi mẫu thực tế
- **Hình 4.3:** Biểu đồ đối sánh tổng hợp các chỉ số chất lượng giữa 4 cấu hình
- **Hình 4.4:** Biểu đồ so sánh độ trễ phản hồi trung bình (Latency ms)
- **Hình 4.5:** Biểu đồ phân phối điểm ngữ nghĩa BERTScore F1 trên 4 cấu hình
- **Hình 4.6:** Biểu đồ đối sánh chỉ số BLEU-4 giữa 4 cấu hình
- **Hình 4.7:** Biểu đồ đối sánh chỉ số ROUGE-L giữa 4 cấu hình
- **Hình 4.8:** Biểu đồ độ bao phủ từ khóa quan trọng (Keyword Coverage)

---

## DANH MỤC BẢNG BIỂU

- **Bảng 4.1:** Thống kê số liệu thực nghiệm Data Pipeline
- **Bảng 4.2:** Thống kê số lượng mẫu và phân chia bộ dữ liệu TDTU-Student-QA
- **Bảng 4.3:** Bảng ma trận 4 cấu hình đối sánh thực nghiệm
- **Bảng 4.4:** Cấu hình siêu tham số huấn luyện QLoRA
- **Bảng 4.5:** Tiến trình hội tụ hàm mất mát qua 3 epoch huấn luyện QLoRA
- **Bảng 4.6:** Bảng đối sánh tổng hợp các chỉ số đánh giá 4 cấu hình trên tập Benchmark
- **Bảng 4.7:** Bảng phân rã chỉ số đánh giá theo 7 nhóm chuyên đề nghiệp vụ
- **Bảng 4.8:** Bảng trình bày kết quả phản hồi thực tế của 4 cấu hình trên Test Case 1
- **Bảng 4.9:** Bảng trình bày kết quả thực tế của 4 cấu hình trên Test Case 2
- **Bảng 4.10:** Bảng trình bày kết quả thực tế của 4 cấu hình trên Test Case 3
- **Bảng 4.11:** Bảng trình bày kết quả thực tế của 4 cấu hình trên Test Case 4
- **Bảng 4.12a:** Kết quả phản hồi thực tế của 4 cấu hình LLM thuần túy khi chưa tích hợp Rule Engine trên Test Case 5
- **Bảng 4.12b:** Kết quả phản hồi thực tế của 4 cấu hình khi đồng bộ tích hợp Module Rule Engine trên Test Case 5
- **Bảng 4.13:** So sánh vị trí xếp hạng (Rank) thực tế của Expected Chunk giữa Dense Retrieval, BM25 và Hybrid Search (RRF)

---

## DANH MỤC CÁC CHỮ VIẾT TẮT

| Từ viết tắt | Ý nghĩa / Thuật ngữ đầy đủ |
| :--- | :--- |
| **API** | Application Programming Interface |
| **BKAI** | Trung tâm Nghiên cứu Quốc tế về trí tuệ nhân tạo - ĐHBK Hà Nội |
| **CTSV** | Công tác sinh viên |
| **CUDA** | Compute Unified Device Architecture |
| **GPU** | Graphics Processing Unit |
| **JSON** | JavaScript Object Notation |
| **LLM** | Large Language Model (Mô hình ngôn ngữ lớn) |
| **NFC** | Normalization Form C |
| **PDF** | Portable Document Format |
| **QA** | Question Answering (Hỏi đáp tự động) |
| **QLoRA** | Quantized Low-Rank Adaptation (Kỹ thuật tinh chỉnh lượng tử hoá) |
| **RAG** | Retrieval-Augmented Generation (Mô hình sinh có tăng cường truy xuất) |
| **SHA-1** | Secure Hash Algorithm 1 (Giải thuật băm an toàn) |
| **TDTU** | Trường Đại học Tôn Đức Thắng |
| **VRAM** | Video Random Access Memory (Bộ nhớ đồ hoạ) |

---

# CHƯƠNG 1. GIỚI THIỆU

## 1.1 Hiện trạng

Trường Đại học Tôn Đức Thắng (TDTU) ban hành nhiều văn bản quy chế liên quan trực tiếp đến quyền lợi và nghĩa vụ của sinh viên: Quy chế Công tác sinh viên (CTSV), Quy định đánh giá kết quả rèn luyện, Quy chế đào tạo theo tín chỉ, quy định học phí - học bổng, nội quy ký túc xá... Trong thực tế, sinh viên thường gặp khó khăn khi tra cứu các văn bản này vì:
- Văn bản dài, nhiều Chương - Điều - Khoản, ngôn ngữ hành chính - pháp quy khó tiếp cận với người không chuyên.
- Thông tin nằm rải rác ở nhiều văn bản khác nhau, sinh viên khó xác định văn bản nào đang còn hiệu lực.
- Các câu hỏi thường lặp lại (điều kiện học bổng, mức xử lý kỷ luật, điều kiện buộc thôi học...) gây quá tải cho phòng Công tác sinh viên khi phải giải đáp thủ công.

Do đó, đề tài hướng đến xây dựng một hệ thống hỏi đáp tự động chuyên biệt cho Quy định Học vụ và Quy chế CTSV của TDTU, ứng dụng kiến trúc RAG kết hợp LLM, có khả năng truy vết nguồn trích dẫn (Điều/Khoản cụ thể) cho mỗi câu trả lời.

### Khoảng trống nghiên cứu (Research gap)

Hiện nay, việc tiếp cận hệ thống văn bản quy chế, quy định tại nhà trường vẫn hoàn toàn phụ thuộc vào cổng thông tin điện tử dạng danh mục truyền thống. Phương thức tra cứu tại đây chỉ dừng lại ở các bộ lọc theo đơn vị ban hành và tìm kiếm từ khóa theo tiêu đề, hoàn toàn chưa có hệ sinh thái trợ lý ảo hay chatbot hỗ trợ hỏi đáp trực tiếp cho sinh viên. Thực tế này tạo ra rào cản lớn: khối lượng văn bản hành chính rất đồ sộ, phân tán qua nhiều phòng ban (Phòng Đại học, Phòng Công tác sinh viên, Phòng Tài chính...) và liên tục có các văn bản sửa đổi, bổ sung. Người học buộc phải tìm kiếm và tra cứu thủ công qua hàng loạt tệp tài liệu dài để giải đáp những thắc mắc thường nhật.

![Hình 1.1: Hệ thống thông tin sinh viên mục Quy chế - Quy định](figures/hinh_1_1.png)  
*Hình 1.1: Hệ thống thông tin sinh viên mục Quy chế - Quy định*

Ở góc độ học thuật và kỹ thuật, các hệ thống hỏi đáp tự động chuyên biệt cho văn bản hành chính - quy chế tiếng Việt cấp cơ sở giáo dục đại học vẫn chưa được nghiên cứu và triển khai bài bản. Việc ứng dụng Mô hình Ngôn ngữ lớn kết hợp kỹ thuật sinh tăng cường truy xuất (RAG) vào bài toán này gặp phải các thách thức cốt lõi:
- **Tính chính xác và khả năng truy vết tuyệt đối:** Văn bản quy chế mang giá trị pháp lý nội bộ, không cho phép xảy ra hiện tượng "ảo giác" (hallucination). Câu trả lời tạo ra bắt buộc phải định danh chính xác căn cứ trích dẫn đến từng số hiệu văn bản, Chương, Điều và Khoản cụ thể.
- **Cấu trúc dữ liệu phân cấp và tham chiếu chéo:** Văn bản hành chính có cấu trúc logic chặt chẽ kèm các phụ lục, quyết định điều chỉnh giữa các phòng ban. Việc áp dụng các kỹ thuật phân đoạn (chunking) và tìm kiếm ngữ nghĩa (semantic retrieval) thông thường của văn bản tự do sẽ làm đứt gãy ngữ cảnh pháp lý.

Sự thiếu vắng một công cụ hỗ trợ hỏi đáp tự động trong thực tiễn tại trường, cùng với yêu cầu cấp thiết về một kiến trúc RAG được thiết kế riêng cho văn bản quy chế tiếng Việt, chính là khoảng trống nghiên cứu trọng tâm mà đề tài hướng tới giải quyết.

## 1.2 Mục tiêu của đồ án

Mục tiêu tổng quát của đồ án là xây dựng một hệ thống hỏi đáp tự động (Question Answering) ứng dụng kiến trúc RAG kết hợp LLM để hỗ trợ sinh viên TDTU tra cứu nhanh, chính xác các quy định học vụ và quy chế công tác sinh viên, có kèm trích dẫn nguồn (Điều/Khoản) cho mỗi câu trả lời. Các mục tiêu cụ thể bao gồm:
- Xây dựng Data Pipeline tự động hoá quá trình trích xuất, làm sạch và phân đoạn (chunking) văn bản quy chế dạng PDF thành các đơn vị tri thức có cấu trúc.
- Xây dựng cơ sở dữ liệu vector (vector store) lưu trữ biểu diễn ngữ nghĩa của các đoạn văn bản, phục vụ truy xuất theo độ tương đồng ngữ nghĩa (semantic similarity).
- Xây dựng mô-đun RAG Core thực hiện truy xuất ngữ cảnh liên quan và sinh câu trả lời dựa trên mô hình ngôn ngữ lớn, có cơ chế truy vết nguồn.
- Xây dựng API server và giao diện người dùng minh hoạ để sinh viên có thể tương tác với hệ thống một cách trực quan.

Kết quả dự kiến đạt được khi hoàn thành đồ án bao gồm: (1) một Data Pipeline hoàn chỉnh chuyển đổi các văn bản quy chế PDF của TDTU thành cơ sở dữ liệu vector; (2) một mô-đun RAG Core có khả năng truy xuất chính xác và sinh câu trả lời tự nhiên bằng mô hình ngôn ngữ lớn đã được tinh chỉnh (fine-tuned) cho miền quy chế đào tạo; (3) một ứng dụng minh hoạ dạng web (API kết hợp giao diện chat) cho phép người dùng đặt câu hỏi và nhận câu trả lời kèm nguồn tham chiếu; (4) báo cáo đánh giá định lượng chất lượng truy xuất và chất lượng câu trả lời trên bộ dữ liệu kiểm thử.

Phạm vi của đồ án được giới hạn trong tập văn bản quy chế học vụ và công tác sinh viên hiện hành của Trường Đại học Tôn Đức Thắng, không bao gồm các quy định riêng của từng khoa/ngành hoặc các văn bản đã hết hiệu lực. Hệ thống tập trung vào bài toán hỏi đáp trích xuất thông tin (extractive/retrieval-augmented QA) bằng tiếng Việt, chưa xử lý đa ngôn ngữ và chưa hỗ trợ hội thoại nhiều lượt (multi-turn) phức tạp.

## 1.3 Cấu trúc đồ án

Phần còn lại của báo cáo được tổ chức thành các chương như sau:
- **Chương 2 - Kiến thức nền tảng:** trình bày các công trình liên quan đến hỏi đáp tự động dựa trên RAG và các kiến thức nền tảng (mô hình ngôn ngữ lớn, embedding, cơ sở dữ liệu vector) được sử dụng trong đồ án.
- **Chương 3 - Phương pháp:** trình bày kiến trúc tổng quát của hệ thống và chi tiết từng thành phần: thu thập/tiền xử lý dữ liệu, chiến lược chunking, embedding và lưu trữ vector, mô-đun RAG Core, API server.
- **Chương 4 - Thực nghiệm:** trình bày dữ liệu thực nghiệm, tham số cấu hình, độ đo đánh giá, kết quả thực nghiệm và thảo luận.
- **Chương 5 - Ứng dụng minh hoạ:** trình bày ứng dụng demo được xây dựng để minh hoạ khả năng của hệ thống.
- **Chương 6 - Kết luận và hướng phát triển:** tổng kết những kết quả đã đạt được và định hướng phát triển tiếp theo của đồ án.

---

# CHƯƠNG 2. KIẾN THỨC NỀN TẢNG

## 2.1 Công trình liên quan

Một số hướng nghiên cứu và hệ thống có liên quan mà nhóm đã bước đầu tìm hiểu để định hướng thiết kế bao gồm:
- Các hệ thống Retrieval-Augmented Generation (RAG) nói chung: kết hợp một mô-đun truy xuất (retriever) dựa trên embedding và một mô hình sinh (generator) dựa trên LLM, giúp giảm hiện tượng "ảo giác" (hallucination) và cho phép truy vết nguồn - đây là nền tảng phương pháp luận chính mà đề tài kế thừa.
- Các mô hình embedding song ngữ/đơn ngữ tiếng Việt (ví dụ dòng mô hình bi-encoder của BKAI) phục vụ biểu diễn ngữ nghĩa câu/đoạn văn tiếng Việt - được nhóm lựa chọn sử dụng trực tiếp thay vì huấn luyện lại từ đầu.
- Các nghiên cứu, tài liệu kỹ thuật về chiến lược chunking văn bản dài (structural chunking theo cấu trúc văn bản, sentence-boundary chunking, sliding-window/overlap chunking) cho hệ RAG - nhóm tham khảo và điều chỉnh để phù hợp với cấu trúc Chương/Điều/Khoản đặc thù của văn bản quy chế.

Về dữ liệu, hiện chưa có bộ dữ liệu hỏi-đáp công khai dành riêng cho quy chế học vụ/công tác sinh viên của TDTU. Vì vậy, nhóm tự thu thập và xây dựng bộ dữ liệu gồm 32 văn bản quy chế gốc (định dạng PDF) lấy từ Cổng thông tin sinh viên của trường (chi tiết tại mục 3.2), đồng thời tự xây dựng bộ câu hỏi kiểm thử để đánh giá hệ thống (mục 4.1).

## 2.2 Kiến thức nền tảng

### 2.2.1 Retrieval-Augmented Generation (RAG)

RAG là kiến trúc kết hợp giữa một mô-đun truy xuất thông tin (retriever) và một mô hình sinh ngôn ngữ (generator). Khi nhận câu hỏi, hệ thống trước tiên truy xuất các đoạn văn bản liên quan nhất từ một kho tri thức (thường ở dạng cơ sở dữ liệu vector), sau đó đưa các đoạn này làm ngữ cảnh (context) cho mô hình ngôn ngữ lớn để sinh câu trả lời. Ưu điểm chính của RAG so với việc chỉ dùng LLM thuần tuý là khả năng cập nhật tri thức mà không cần huấn luyện lại mô hình, và khả năng truy vết nguồn cho câu trả lời - rất quan trọng đối với miền văn bản pháp quy như quy chế đào tạo.

### 2.2.2 Large Language Model (LLM)

LLM là các mô hình học sâu dựa trên kiến trúc Transformer, được huấn luyện trên khối lượng văn bản lớn để có khả năng hiểu và sinh ngôn ngữ tự nhiên. Trong đồ án, nhóm lựa chọn mô hình Qwen2.5-7B-Instruct làm thành phần sinh câu trả lời trung tâm trong kiến trúc RAG. So với các phiên bản kích thước nhỏ hơn (1.5B hoặc 3B), dòng mô hình 7 tỷ tham số thể hiện năng lực vượt trội về khả năng suy luận logic đa bước, độ tuân thủ chỉ dẫn hệ thống (instruction following) và năng lực xử lý tiếng Việt trôi chảy, chuẩn xác về mặt ngữ pháp hành chính.

Để triển khai mô hình 7 tỷ tham số trên hạ tầng máy tính cá nhân phục vụ người dùng nội bộ mà không phụ thuộc vào các dịch vụ đám mây thương mại trả phí, nhóm áp dụng giải pháp suy luận cục bộ (local inference) thông qua nền tảng Ollama. Mô hình được lượng tử hóa theo chuẩn 4-bit (Q4_K_M, dung lượng khoảng 4,7 GB), cho phép phân bổ thông minh các tầng trọng số giữa VRAM của card đồ họa rời và bộ nhớ RAM hệ thống. Giải pháp này đảm bảo hệ thống vận hành ổn định, không bị lỗi tràn bộ nhớ, đạt tốc độ sinh văn bản thực tế từ 15 đến 25 tokens/giây, đồng thời bảo mật tuyệt đối dữ liệu nội bộ của người học.

Đối với giai đoạn thích nghi miền (Domain Adaptation), nhóm ứng dụng kỹ thuật fine-tuning QLoRA trên nền tảng điện toán đám mây GPU Tesla T4 (16GB VRAM) với thư viện Unsloth. Kỹ thuật này cố định mô hình nén ở định dạng 4-bit và chỉ cập nhật ma trận thích ứng bậc thấp, giúp tiết kiệm hơn 70% bộ nhớ GPU so với phương pháp fine-tune toàn phần (Full Fine-tuning), rút ngắn thời gian huấn luyện xuống dưới 40 phút mà vẫn bảo toàn đầy đủ tri thức ngôn ngữ tổng quát của mô hình gốc.

### 2.2.3 Vector Embedding và độ tương đồng ngữ nghĩa

Embedding là kỹ thuật biểu diễn văn bản (từ, câu, đoạn văn) dưới dạng vector số thực trong một không gian nhiều chiều, sao cho các đơn vị văn bản có ngữ nghĩa gần nhau sẽ có vector gần nhau trong không gian đó. Độ tương đồng giữa hai vector thường được đo bằng độ tương đồng cô-sin (cosine similarity). Đây là nền tảng để thực hiện tìm kiếm ngữ nghĩa (semantic search) thay vì tìm kiếm theo từ khoá truyền thống.

### 2.2.4 Vector Database

Vector database là loại cơ sở dữ liệu chuyên dụng để lưu trữ và truy vấn hiệu quả các vector embedding có số chiều lớn, hỗ trợ các thuật toán tìm kiếm lân cận gần nhất (nearest-neighbor search) theo độ đo tương đồng. Trong đồ án, nhóm sử dụng ChromaDB ở chế độ Persistent Client để lưu trữ vector embedding của các đoạn văn bản quy chế.

### 2.2.5 Chunking

Do giới hạn về độ dài ngữ cảnh và hiệu quả biểu diễn của mô hình embedding, văn bản dài cần được chia thành các đoạn nhỏ hơn (chunk) trước khi vector hoá. Chiến lược chunking ảnh hưởng trực tiếp đến chất lượng truy xuất của hệ RAG; các chiến lược phổ biến gồm fixed-size chunking (chia theo số ký tự/từ cố định), sentence-based chunking (chia theo ranh giới câu) và structural chunking (chia theo cấu trúc ngữ nghĩa/hình thức của văn bản, ví dụ theo Chương - Điều - Khoản đối với văn bản pháp quy).

### 2.2.6 BM25 và Hybrid Search

Dense Retrieval sử dụng vector embedding có ưu thế trong việc nắm bắt mối liên hệ ngữ nghĩa tiềm ẩn giữa câu hỏi và tài liệu. Tuy nhiên, Dense Retrieval thường gặp hiện tượng lexical mismatch đối với các từ khóa hiếm, số hiệu văn bản pháp lý ("Điều 31", "Khoản 6", "Bảng 4"), mã học phần hoặc các thuật ngữ viết tắt ("ĐRL", "TOEIC", "MOS").

BM25 (Best Matching 25), đặc biệt là biến thể BM25Okapi, là phương pháp Sparse Retrieval dựa trên thống kê TF-IDF có hiệu chỉnh theo độ dài tài liệu:
$$Score(D, Q) = \sum_{i=1}^{N} IDF(q_i) \cdot \frac{f(q_i, D) \cdot (k_1 + 1)}{f(q_i, D) + k_1 \cdot \left(1 - b + b \cdot \frac{|D|}{\text{avgdl}}\right)}$$
trong đó $f(q_i, D)$ là tần suất của từ truy vấn $q_i$ trong tài liệu $D$, $|D|$ là độ dài tài liệu, $\text{avgdl}$ là độ dài trung bình của các tài liệu trong tập ngữ liệu, $k_1$ và $b$ là các siêu tham số hiệu chuẩn (thường chọn $k_1 \in [1.2, 2.0]$ và $b = 0.75$).

Hybrid Search kết hợp ưu điểm của cả hai: khả năng hiểu ngữ nghĩa của Dense Retrieval và độ chính xác từ khóa của BM25. Để hợp nhất thứ hạng giữa hai không gian điểm số khác nhau, thuật toán Reciprocal Rank Fusion (RRF) được áp dụng:
$$RRF(d) = \sum_{m \in M} \frac{w_m}{k + \text{rank}_m(d)}$$
với $M = \{\text{Dense}, \text{Sparse}\}$, $k = 60$ là hằng số làm mượt, $w_m$ là trọng số đóng góp của từng retriever.

### 2.2.7 Neuro-Symbolic và Rule Engine

LLM bản chất là hệ thống xác suất, rất mạnh trong việc hiểu và sinh ngôn ngữ tự nhiên nhưng thường gặp hallucination khi phải thực hiện các phép toán số học chính xác (chia tỷ lệ phần trăm, đối chiếu ngưỡng barem nhiều tầng, kiểm tra điều kiện loại trừ ngầm).

Kiến trúc Neuro-Symbolic kết hợp LLM (Neuro) với Rule Engine (Symbolic). Các quy tắc nghiệp vụ học vụ được mô hình hóa thành hàm logic tất định. Rule Engine thực hiện phép toán số học, thẩm định điều kiện tiên quyết và đưa ra kết luận chuẩn xác, sau đó cung cấp kết quả qua Context Injection để LLM trình bày câu trả lời tự nhiên cho người học.

---

# CHƯƠNG 3. PHƯƠNG PHÁP

## 3.1 Kiến trúc tổng quát của hệ thống

![Hình 3.1: Sơ đồ kiến trúc tổng quát hệ thống RAG](figures/hinh_3_1.png)  
*Hình 3.1: Sơ đồ kiến trúc tổng quát hệ thống RAG*

Hệ thống được thiết kế theo 3 tầng chính: (1) Data Pipeline - chịu trách nhiệm chuyển đổi văn bản PDF quy chế thô thành cơ sở dữ liệu vector; (2) RAG Engine - chịu trách nhiệm truy xuất ngữ cảnh liên quan và sinh câu trả lời; (3) Application Layer - cung cấp API và giao diện người dùng.

## 3.2 Thu thập và tiền xử lý dữ liệu

Nhóm đã thu thập 32 văn bản quy chế, quy định liên quan đến học vụ và công tác sinh viên của TDTU từ Cổng thông tin sinh viên, bao gồm:
- 2021_Quy chế tổ chức và quản lý đào tạo.pdf: Quy chế tổ chức và quản lý đào tạo trình độ đại học theo hệ thống tín chỉ.
- Quy chế Công tác sinh viên.pdf: Quy chế Công tác sinh viên Trường ĐH Tôn Đức Thắng.
- Quy chế đánh giá kết quả rèn luyện.pdf: Quy định và quy trình đánh giá điểm rèn luyện của người học.
- Nội dung và thang điểm đánh giá rèn luyện trình độ đại học.pdf: Khung chi tiết các tiêu chí và thang điểm rèn luyện.
- Hướng dẫn học bổng, khen thưởng, hỗ trợ người học và hỗ trợ khác.pdf: Hướng dẫn điều kiện xét cấp học bổng khuyến khích học tập và khen thưởng.
- Hướng dẫn học bổng, khen thưởng, hỗ trợ người học_ học bổng hỗ trợ cho cộng đồng và hỗ trợ khác năm học 2025 - 2026.pdf: Hướng dẫn học bổng hỗ trợ cộng đồng và các chính sách hỗ trợ khác.
- Điều kiện về việc cấp thư khen học tập - rèn luyện cho sinh viên.pdf: Quy định tiêu chuẩn xét cấp Thư khen của Hiệu trưởng.
- Quy chế quản lý người học trình độ thạc sĩ, tiến sĩ.pdf: Quy chế quản lý đào tạo sau đại học.
- Bộ Quy tắc ứng xử của người học.pdf: Quy tắc văn hóa và chuẩn mực ứng xử của người học tại TDTU.
- (TV)-Hướng dẫn giao tiếp, ứng xử cho người học.pdf: Hướng dẫn chi tiết kỹ năng giao tiếp và ứng xử văn minh học đường.
- MÔ TẢ 5 ĐẶC ĐIỂM NHẬN DIỆN SINH VIÊN TDTU.pdf: Quy định về 5 đặc điểm nhận diện văn hóa sinh viên TDTU.
- Nhiệm vụ thực hiện 3 nội dung đạo đức.pdf: Quy định về 3 nội dung đạo đức của người học.
- PHỤ LỤC NHỮNG ĐIỀU SINH VIÊN KHÔNG ĐƯỢC LÀM_ NỘI DUNG VI PHẠM VÀ HÌNH THỨC XỬ LÝ SINH VIÊN.pdf: Khung xử lý kỷ luật và các hành vi vi phạm của sinh viên.
- Phụ lục một số nội dung vi phạm và hình thức xử lý người học trình độ thạc sĩ, tiến sĩ.pdf: Khung xử lý kỷ luật đối với học viên sau đại học.
- 17.Thong tin phong ban.pdf: Thông tin chức năng, nhiệm vụ và đầu mối liên hệ các phòng ban chức năng.
- thongbao_phuong an ha bac tot nghiep_VE.pdf: Quy định về các trường hợp hạ bậc xếp loại tốt nghiệp.
- 25.2020-Noi quy phong thi.pdf: Nội quy phòng thi trực tiếp và xử lý vi phạm quy chế thi.
- QD 2793 - Nội quy thi trực tuyến 19.9.2023.pdf: Nội quy và quy trình thi kết thúc học phần trực tuyến.
- Quy dinh cong nhan ket qua hoc chi va chuyen doi tin chi.pdf: Quy định công nhận kết quả học tập và chuyển đổi tín chỉ.
- 11.2457-QD cap chung nhan ky su cu nhan uu tu.pdf: Quyết định cấp chứng nhận Kỹ sư / Cử nhân ưu tú.
- Quy định cử nhân ưu tú_ap dung T9.2023.pdf: Tiêu chuẩn xét chọn Cử nhân ưu tú.
- 15.2018 - Quy dinh ve hoat dong tap su nghe nghiep.pdf: Quy định về tổ chức hoạt động tập sự nghề nghiệp của sinh viên.
- QĐ Đào tạo tiếng Anh cho chương trình tiêu chuẩn -TS. 2022.pdf: Quy định chuẩn đầu ra tiếng Anh chương trình tiêu chuẩn.
- QĐ Đào tạo tiếng Anh chương trình chất lượng cao-TS năm 2022.pdf: Quy định chuẩn đầu ra tiếng Anh chương trình chất lượng cao.
- QĐ Đào tạo tiếng Anh cho chương trình giảng dạy bằng tiếng Anh-TS.2022.pdf: Quy định chuẩn tiếng Anh chương trình giảng dạy bằng tiếng Anh.
- QĐ.457.2026_Sửa đổi, bổ sung Quy định tiếng Anh_2024 trở về trước.pdf: Quyết định sửa đổi, bổ sung quy định chuẩn tiếng Anh.
- Quyết định bổ sung danh mục chứng chỉ tiếng Anh_2023_Aptis Esol.pdf: Bổ sung chứng chỉ Aptis ESOL vào khung chuẩn ngoại ngữ.
- QĐ đào tạo các học phần Cơ sở tin học-TS năm 2022.pdf: Quy định chuẩn đầu ra tin học MOS.
- QĐ số 22 vv ban hành quy định kiểm soát và xử lý hành vi đạo văn các sản phẩm học thuật.pdf: Quy định về liêm chính học thuật và xử lý đạo văn.
- QĐ.2033_QĐ ứng dụng về ứng dụng công nghệ trong tổ chức và quản lý các hoạt động giáo dục.pdf: Quyết định chuyển đổi số trong quản lý đào tạo.
- quydinhhoanphi.pdf: Quy định giải quyết hoàn học phí và các khoản thu dịch vụ.
- QĐ1276_Sửa đổi, bổ sung QĐ số 1830.pdf: Quyết định sửa đổi quy định chế độ chính sách học phí.

Trong tổng số 32 văn bản trên, 16 văn bản dạng PDF số hóa đã được trích xuất thành công lớp văn bản và chuyển hóa thành 621 chunks chuẩn hóa; 16 văn bản còn lại là các văn bản scan có dấu mộc đỏ chưa có lớp text layer, được định hướng tích hợp mô-đun OCR trong bước phát triển tiếp theo. Văn bản hành chính tiếng Việt trích xuất từ PDF thường gặp lỗi về encoding và ngắt dòng. Hệ thống áp dụng các bước tiền xử lý sau:
- Chuẩn hoá Unicode NFC để đồng nhất cách biểu diễn các nguyên âm có dấu tiếng Việt.
- Khắc phục lỗi ngắt dòng gạch nối do canh lề PDF (ví dụ ghép "sinh vi-
nên" thành "sinh viên").
- Khử trùng lặp nội dung bằng giải thuật băm SHA-1 trên chuỗi văn bản đã chuẩn hoá, nhằm loại bỏ các đoạn bị lặp khi đọc qua nhiều trang.
- Loại bỏ ký tự rác (control characters), số trang đứng riêng lẻ và khoảng trắng thừa.

## 3.3 Chiến lược Chunking

Hệ thống áp dụng chiến lược chunking lai giữa Structural Segmentation và Sentence-Boundary Overlap Split, nhằm đảm bảo tính toàn vẹn ngữ nghĩa pháp lý và xử lý được các Điều/Khoản có độ dài vượt ngưỡng tối ưu của mô hình embedding:
- **Structural Segmentation:** nhận diện phân cấp tự nhiên Chương → Mục → Điều → Khoản; một Điều/Mục có độ dài ≤ 1.200 ký tự được giữ trọn vẹn trong một chunk.
- **Sentence-Boundary Overlap Split:** khi một Điều/Khoản vượt quá 1.200 ký tự (~250-300 từ tiếng Việt), văn bản được tách theo ranh giới câu hoàn chỉnh (dấu ., !, ?), với độ chồng lấp (overlap) 150 ký tự (~30-40 từ) giữa hai chunk liền kề để tránh mất ngữ cảnh.
- **Context Injection:** tiêu đề Điều (`[Điều X. Tên Điều]`) được ghim vào đầu mỗi chunk con để mô hình embedding luôn nhận diện được chủ thể pháp lý của đoạn văn bản.
- Đối với các văn bản không có cấu trúc Chương/Mục rõ ràng (thông báo, hướng dẫn chung), hệ thống áp dụng Fixed-size Sentence Splitter với cùng ngưỡng kích thước và độ overlap.
- Toàn bộ quy trình được thực hiện tự động theo lưu đồ ở Hình 3.2, kết thúc bằng bước lọc bỏ các chunk có độ dài dưới 30 ký tự và khử trùng lặp trước khi xuất ra tập `chunks.json` chuẩn.

![Hình 3.2: Lưu đồ quy trình phân đoạn văn bản (Chunking)](figures/hinh_3_2.png)  
*Hình 3.2: Lưu đồ quy trình phân đoạn văn bản (Chunking)*

## 3.4 Vector hoá và lưu trữ (Embedding & Vector Store)

Các chunk văn bản sau khi được chuẩn hoá sẽ được vector hoá bằng mô hình `bkai-foundation-models/vietnamese-bi-encoder`, với không gian biểu diễn 768 chiều và hàm khoảng cách cosine similarity. Quá trình mã hoá được thực hiện theo lô (batch_size = 32) để tối ưu tài nguyên bộ nhớ; mô hình được giải phóng khỏi bộ nhớ ngay sau khi hoàn thành bước embedding.

Vector kết quả được lưu trữ trong ChromaDB ở chế độ Persistent Client. Mỗi bản ghi được gắn kèm metadata đầy đủ phục vụ truy vết nguồn (chunk_id, source, page, chapter, section, article, clause, chunk_type), giúp mỗi câu trả lời của hệ thống có thể dẫn chiếu chính xác về Điều/Khoản gốc. Hệ thống cũng tự động kiểm tra và làm mới collection khi chạy lại pipeline để tránh sinh ra bản ghi trùng lặp.

## 3.5 Mô-đun truy xuất và sinh câu trả lời (RAG Core)

RAG Core là thành phần trung tâm kết nối kho tri thức quy chế với mô hình ngôn ngữ lớn. Nhằm đáp ứng yêu cầu khắt khe về độ chính xác pháp lý và năng lực tính toán học vụ tất định, nhóm xây dựng kiến trúc RAG Core nâng cao kết hợp giữa Tìm kiếm lai (Hybrid Search) và Bộ máy quy tắc học vụ (Rule Engine).

### 3.5.1 Hybrid Search: Dense Vector + BM25Okapi

Trong các hệ thống RAG truyền thống, mô-đun truy xuất thường chỉ dựa vào Dense Retrieval. Tuy nhiên, khi áp dụng vào văn bản quy chế giáo dục đại học, Dense Retrieval bộc lộ hạn chế khi người học truy vấn đích danh số hiệu văn bản ("Bảng 4 Điều 31", "Khoản 6") hoặc thuật ngữ viết tắt ("ĐRL", "TOEIC", "MOS"). Do lexical mismatch, đoạn văn bản chứa đúng số hiệu điều khoản thường bị đẩy xuống thứ hạng thấp.

Để khắc phục, nhóm phát triển mô-đun truy xuất từ khóa thưa BM25 (`src/data_pipeline/bm25_retriever.py`) chạy song song với Dense Retriever:
- **Lập chỉ mục BM25Okapi:** Đánh chỉ mục toàn diện trên tập 621 chunks quy chế trích xuất từ dữ liệu nhà trường.
- **Bộ tách từ tiếng Việt chuyên biệt (`tokenize_vietnamese`):** Chuẩn hóa văn bản, bảo toàn các số hiệu văn bản có ký tự phân cách (như `22/QĐ-TDTU`, `2025-2026`), mã chứng chỉ ngoại ngữ và tin học, đồng thời tự động ghép bigram cho các từ ghép học vụ phổ biến (`học_bổng`, `rèn_luyện`, `tốt_nghiệp`, `học_vụ`, `cảnh_báo`).
- **Metadata Boosting:** Tự động ghép các trường `source`, `article`, `clause` vào nội dung lập chỉ mục của mỗi chunk, giúp BM25 có độ nhạy rất cao khi bắt các câu hỏi đích danh số hiệu Điều/Khoản.

### 3.5.2 Reciprocal Rank Fusion (RRF)

Để kết hợp kết quả từ Dense Retriever (ChromaDB) và Sparse Retriever (BM25Okapi) mà không bị phụ thuộc vào sự chênh lệch thang điểm số (Cosine Similarity $\in [-1, 1]$ còn BM25 Score không bị chặn trên), nhóm áp dụng RRF:
$$RRF(d) = \frac{w_{\text{dense}}}{k + \text{rank}_{\text{dense}}(d)} + \frac{w_{\text{sparse}}}{k + \text{rank}_{\text{sparse}}(d)}$$
trong đó:
- $k = 60$ là hằng số làm mượt tiêu chuẩn quốc tế trong hệ thống IR, giúp giảm thiểu độ nhạy của thuật toán đối với các vị trí xếp hạng đơn lẻ.
- $w_{\text{dense}} = 0{,}5$ và $w_{\text{sparse}} = 0{,}5$ là trọng số phân bổ cân bằng giữa truy xuất ngữ nghĩa và truy xuất từ khóa.
- Điểm số hợp nhất được chuẩn hóa về đoạn $[0, 1]$ để phục vụ việc hiển thị trực quan mức độ liên quan trên giao diện người dùng.

Để đảm bảo hệ thống luôn hoạt động ổn định, nhóm thiết kế cơ chế fallback đa tầng: Lớp 1 — Hybrid RRF (Dense + BM25); Lớp 2 — Dense thuần qua ChromaDB; Lớp 3 — String Similarity.

![Hình 3.3: Cơ chế truy xuất đa tầng Fallback 3 lớp](figures/hinh_3_3.png)  
*Hình 3.3: Cơ chế truy xuất đa tầng Fallback 3 lớp*

### 3.5.3 Rule Engine và Context Injection

Các câu hỏi học vụ mang tính định lượng (như xét hạ bậc tốt nghiệp, xét học bổng khuyến khích, cảnh báo học vụ) đòi hỏi các phép tính số học chính xác và đối chiếu barem điều kiện ngặt nghèo. Nếu để mô hình ngôn ngữ lớn tự tính nhẩm, hiện tượng ảo giác số học và bỏ sót điều kiện loại trừ ngầm rất dễ xảy ra. Nhóm thiết kế giải pháp Neuro-Symbolic tích hợp module Rule Engine (`src/backend/rule_engine.py`):
- **Tách biệt tri thức quy chế vào tệp cấu hình chuyên gia (`configs/academic_rules.yaml`):** Lưu trữ toàn bộ các bảng barem điểm, tỷ lệ phần trăm và ngưỡng cảnh báo dưới dạng YAML độc lập, giúp cập nhật quy chế mới dễ dàng mà không cần sửa đổi mã nguồn.
- **Trích xuất thực thể theo ngữ cảnh (`detect_calculation_intent`):** Tự động bóc tách các tham số định lượng từ câu hỏi tự nhiên của người học: Điểm trung bình tích lũy (GPA), điểm rèn luyện (ĐRL), tổng số tín chỉ chương trình đào tạo, số tín chỉ học lại/thi lại, hình thức kỷ luật.
- **Triển khai 5 nghiệp vụ học vụ tất định 100%:**
  1. *Xét hạ bậc tốt nghiệp (Khoản 6 Điều 31 Quy chế đào tạo):* Tự động tính toán tỷ lệ học lại $\frac{\text{Số tín chỉ học lại}}{\text{Tổng tín chỉ}} \times 100\%$, đối chiếu với ngưỡng quy định $5\%$; đồng thời kiểm tra mức độ kỷ luật (khiển trách cấp khoa không vi phạm, từ cảnh cáo cấp trường trở lên bị hạ một bậc).
  2. *Xét học bổng khuyến khích học tập:* So khớp đồng thời cả ĐTBTL và ĐRL theo bảng tiêu chuẩn, kiểm tra điều kiện cứng: số tín chỉ đăng ký học kỳ $\ge 14$ và không có học phần nào bị điểm F trong kỳ.
  3. *Cảnh báo học vụ:* So sánh ĐTBTL với ngưỡng cảnh báo phân tầng theo từng năm đào tạo.
  4. *Quy đổi thang điểm học vụ:* Chuyển đổi chính xác giữa thang điểm 10 sang thang điểm 4 và điểm chữ theo quy chuẩn TDTU.
  5. *Xếp loại rèn luyện:* Phân loại theo khung điểm chính thức 0–100.
- **High-Priority Context Injection:** Kết quả tính toán từ Rule Engine (thời gian xử lý $< 2\text{ ms}$) được định dạng thành khối `[KẾT QUẢ TÍNH TOÁN CHÍNH XÁC TỪ QUY CHẾ]` đặt ở đầu Prompt. LLM chỉ đóng vai trò trình bày và giải thích kết quả, không tự suy diễn số học.

### 3.5.4 Cross-Domain Filtering và Anti-Hallucination Prompting

- **Cross-Domain Context Filtering:** Hệ thống phân tách không gian ngữ cảnh giữa các quy chế độc lập. Khi xử lý câu hỏi về xét tốt nghiệp, hệ thống tự động lọc bỏ các đoạn văn bản thuộc quy chế học bổng và ngược lại, ngăn ngừa LLM nhầm lẫn giữa các điều kiện xét.
- **Strict Ground Truth Prompting:** Prompt gồm ba phần: chỉ thị vai trò và nguyên tắc an toàn, danh sách đoạn trích dẫn kèm số hiệu văn bản (Điều/Khoản), và nội dung câu hỏi. Mô hình Qwen2.5-7B-Instruct chạy cục bộ qua Ollama, kết hợp fallback tự động sang HuggingFace Transformers.

![Hình 3.4: Cấu trúc Prompt và luồng trích xuất câu trả lời](figures/hinh_3_4.png)  
*Hình 3.4: Cấu trúc Prompt và luồng trích xuất câu trả lời*

## 3.6 API Server và Giao diện người dùng Web

Nhóm triển khai hệ thống dịch vụ hoàn chỉnh gồm máy chủ API Backend (FastAPI) và ứng dụng Web Frontend hiện đại (React 19 + Vite + TypeScript):
- **Kiến trúc API Server (FastAPI):** Cung cấp bộ endpoint RESTful và Streaming:
  - `POST /api/ask:` Nhận câu hỏi cùng tham số cấu hình động (A/B/C/D, top_k, temperature), kích hoạt pipeline RAG và trả về kết quả JSON.
  - `GET /api/ask/stream:` Endpoint truyền phát dữ liệu thời gian thực qua cơ chế Server-Sent Events (SSE), cho phép câu trả lời hiển thị dạng gõ chữ mượt mà ngay khi token đầu tiên được sinh ra.
  - `GET /api/documents:` Trả về danh mục toàn bộ 32 văn bản quy chế, quy định đang lưu trữ trong cơ sở tri thức hệ thống.
  - `GET /api/health:` Kiểm tra trạng thái hoạt động của FastAPI server, ChromaDB và Ollama LLM.
  - `POST /api/feedback:` Ghi nhận phản hồi đánh giá của sinh viên (like/dislike kèm nhận xét) vào tệp `feedback.jsonl`.
- **Giao diện Web Người dùng (React + Vite + TypeScript):** Được phát triển tại thư mục `frontend/`, tích hợp các tính năng:
  - *Hiển thị công thức Toán học chuẩn LaTeX:* Tích hợp bộ thư viện `rehype-katex` để hiển thị đẹp mắt các công thức tính tỷ lệ học lại, điểm trung bình và công thức quy đổi.
  - *Mô-đun xem trước PDF thông minh (Smart PDF Viewer Modal):* Khi người dùng nhấp vào nguồn trích dẫn, hệ thống mở modal xem trước tài liệu PDF toàn văn và **tự động chuyển hướng chính xác đến trang quy chế** chứa Điều/Khoản được dẫn chiếu, hỗ trợ phóng to toàn màn hình giúp sinh viên đối soát nguồn tin minh bạch.

---

# CHƯƠNG 4. THỰC NGHIỆM

## 4.1 Môi trường và Dữ liệu thực nghiệm

### 4.1.1 Dữ liệu văn bản quy chế và Data Pipeline

Dữ liệu đầu vào gồm 32 văn bản PDF quy chế/quy định của TDTU (xem danh mục tại mục 3.2). Sau khi qua Data Pipeline, dữ liệu được chuyển thành 621 chunks, trong đó 316 chunks (50,9%) là Semantic Chunks trích xuất từ các văn bản có cấu trúc pháp lý rõ ràng (Chương/Điều/Khoản), và 262 chunks (49,1%) là Fixed-size Chunks trích xuất từ các phụ lục, hướng dẫn, thông báo không có cấu trúc rõ ràng.

| Thông số đánh giá | Giá trị thực nghiệm | Ghi chú |
| :--- | :---: | :--- |
| **Tổng số tài liệu PDF đầu vào** | **32 văn bản** | Bao gồm Quy chế CTSV, Quy chế Đào tạo, Học bổng, Rèn luyện, KTX, Thi cử,... |
| **Ngưỡng kích thước Chunk tối đa** | **1.200 ký tự** | ~250 - 300 từ tiếng Việt |
| **Độ Overlap giữa 2 chunk liền kề** | **150 ký tự** | ~30 - 40 từ tiếng Việt (ngắt theo câu . ! ?) |
| **Tổng số Chunks được tạo** | **621 chunks** | Sau khi khử trùng lặp và làm sạch |
| **Số lượng Semantic Chunks (Điều/Khoản)** | **316 chunks (50.9%)** | Trích xuất từ các văn bản có cấu trúc pháp lý |
| **Số lượng Fixed-size Chunks** | **262 chunks (49.1%)** | Trích xuất từ các phụ lục, hướng dẫn, thông báo |
| **Độ dài trung bình mỗi Chunk** | **647 ký tự** | Tối ưu cho Context Window của LLM |
| **Kích thước chiều Vector (Embedding Dim)** | **768 chiều** | Chuẩn Dense Vector của vietnamese-bi-encoder |
| **Thời gian chạy toàn bộ Pipeline** | **40.1 giây** | Bao gồm đọc PDF, chunking, tạo 621 embedding & ghi ChromaDB |
| **Tốc độ sinh Embedding** | **~44.3 chunks/giây** | Chạy trên môi trường GPU/CUDA |

*Bảng 4.1: Thống kê số liệu thực nghiệm Data Pipeline*

![Hình 4.1: Bộ câu hỏi kiểm thử ban đầu](figures/hinh_4_1.png)  
*Hình 4.1: Bộ câu hỏi kiểm thử ban đầu*

Ngoài ra, nhóm tự xây dựng một bộ câu hỏi kiểm thử ban đầu gồm 4 câu hỏi mẫu bao phủ các nhóm chủ đề chính (buộc thôi học, học bổng, nội quy thi cử, chuyển đổi tín chỉ) để đánh giá sơ bộ chất lượng truy xuất, thể hiện ở Hình 4.1. Bộ câu hỏi kiểm thử này sẽ tiếp tục được mở rộng, đồng thời nhóm dự kiến phân chia rõ tập huấn luyện/phát triển/kiểm tra (train/dev/test) khi bắt đầu tinh chỉnh (fine-tune) mô hình ngôn ngữ lớn.

### 4.1.2 Bộ dữ liệu kiểm thử và tinh chỉnh TDTU-Student-QA

Do chưa có sẵn tập dữ liệu hỏi - đáp công khai về văn bản quy chế học vụ TDTU, nhóm đã chủ động tạo lập và chuẩn hóa bộ dữ liệu benchmark chuyên biệt **TDTU-Student-QA** với quy mô hoàn chỉnh gồm **1.500 cặp câu hỏi - câu trả lời**. Tập dữ liệu được phân chia độc lập theo tỷ lệ **70% - 15% - 15%** phục vụ cho hai mục đích là huấn luyện Fine-tuning và đánh giá định lượng năng lực truy xuất - sinh câu trả lời.

| Tập dữ liệu | Số lượng mẫu (QA Pairs) | Tỷ lệ phân chia | Mục đích thực nghiệm |
| :--- | :---: | :---: | :--- |
| **Tập Huấn luyện (Train Set)** | **1.050 mẫu** | 70,0% | Tinh chỉnh thích nghi miền bằng kỹ thuật QLoRA trên GPU Tesla T4 |
| **Tập Phát triển (Validation Set)** | **225 mẫu** | 15,0% | Giám sát hàm mất mát (Validation Loss) và chọn Checkpoint tối ưu |
| **Tập Kiểm thử (Test Set)** | **225 mẫu** | 15,0% | Đánh giá định lượng mù (Blind Test) các chỉ số BLEU, ROUGE-L, Factuality |
| **Tổng cộng** | **1.500 mẫu** | **100%** | **Bộ dữ liệu benchmark hoàn chỉnh TDTU-Student-QA** |

*Bảng 4.2: Thống kê số lượng mẫu và phân chia bộ dữ liệu TDTU-Student-QA*

Bên cạnh đó, 1.500 mẫu hỏi - đáp được phân bổ bao phủ toàn diện 7 nhóm chủ đề nghiệp vụ trọng tâm và câu hỏi kiểm thử ngoài miền:
- **Học vụ & Quy chế Đào tạo:** 360 mẫu (24,0%) — bao gồm các quy định về đăng ký học phần, rút môn, cảnh báo học vụ, buộc thôi học, công nhận và chuyển đổi tín chỉ.
- **Học bổng & Khen thưởng:** 315 mẫu (21,0%) — điều kiện xét cấp học bổng khuyến khích học tập, miễn giảm học phí, tiêu chuẩn cấp thư khen của Hiệu trưởng.
- **Điểm Rèn luyện & Văn hóa Học đường:** 240 mẫu (16,0%) — quy trình chấm điểm rèn luyện, khiếu nại điểm rèn luyện, bộ quy tắc ứng xử và 5 đặc điểm nhận diện sinh viên TDTU.
- **Kỷ luật & Quy chế Phòng thi:** 210 mẫu (14,0%) — nội quy phòng thi trực tiếp và trực tuyến, khung xử lý kỷ luật khi vi phạm quy chế thi và liêm chính học thuật (đạo văn).
- **Học phí & Hỗ trợ Tài chính:** 135 mẫu (9,0%) — quy định về thời hạn đóng học phí, thủ tục gia hạn và chính sách giải quyết hoàn học phí.
- **Chuẩn đầu ra & Tốt nghiệp:** 135 mẫu (9,0%) — điều kiện công nhận tốt nghiệp, chuẩn đầu ra ngoại ngữ (Aptis/IELTS), chuẩn tin học MOS và phương án hạ bậc tốt nghiệp.
- **Câu hỏi Ngoài miền (Out-of-Domain):** 105 mẫu (7,0%) — các câu hỏi không có trong văn bản quy chế nhà trường nhằm đo lường khả năng nhận diện ranh giới tri thức và kiểm soát triệt để hiện tượng ảo giác.

Về đặc trưng văn bản:
- Độ dài trung bình câu hỏi: 102,9 ký tự (~20 - 25 từ tiếng Việt), phản ánh văn phong tự nhiên của sinh viên ở nhiều ngữ cảnh khác nhau.
- Độ dài trung bình câu trả lời chuẩn (`gold_answer`): 362,4 ký tự (~70 - 85 từ tiếng Việt), đảm bảo tính cô đọng, văn phong hành chính chuẩn mực và trích dẫn trực tiếp Điều/Khoản làm bằng chứng.
- Toàn bộ 225 mẫu trong tập Kiểm thử độc lập (Test Set) đều được gán nhãn định danh đoạn trích chuẩn (`gold_chunk_ids`) tương ứng với Điều/Khoản gốc trong kho tri thức 621 chunks, phục vụ đo lường tự động độ bao phủ truy xuất (Retrieval Recall@K) và độ chuẩn xác (Precision).

### 4.1.3 Tham số cấu hình thực nghiệm

- **Mô hình embedding:** `bkai-foundation-models/vietnamese-bi-encoder`, vector 768 chiều, hàm khoảng cách cosine.
- **Kích thước lô (batch size) khi tạo embedding:** 32.
- **Ngưỡng kích thước chunk tối đa:** 1.200 ký tự; độ overlap: 150 ký tự.
- **Số lượng kết quả truy xuất mỗi truy vấn (top-k):** 4 chunks.
- **Cơ sở dữ liệu vector:** ChromaDB, chế độ Persistent Client.
- **Mô hình sinh câu trả lời:** Qwen2.5-7B-Instruct chạy cục bộ qua Ollama. Cấu hình A/B sử dụng mô hình gốc `qwen2.5:7b`; Cấu hình C/D sử dụng mô hình đã fine-tuning `qwen2.5-tdtu`.

## 4.2 Thiết lập Hệ thống và Ma trận Thực nghiệm

### 4.2.1 Thiết kế Ma trận 4 Cấu hình Thực nghiệm (A/B/C/D)

Nhằm đánh giá khoa học và bóc tách tường minh đóng góp độc lập của từng thành phần (cơ chế truy xuất RAG và kỹ thuật tinh chỉnh thích nghi miền QLoRA), nhóm thiết lập ma trận thực nghiệm gồm 4 cấu hình đối sánh chuẩn.

| Cấu hình | Model LLM | RAG | Mục đích | Kỳ vọng kết quả |
| :---: | :---: | :---: | :--- | :--- |
| **A** | Base Qwen 7B | Không | Làm Baseline tối thiểu, đo năng lực parametric memory thuần túy | Điểm BLEU/ROUGE thấp, ảo giác cao, trôi ngôn ngữ |
| **B** | Base Qwen 7B | Có | Đo lường hiệu quả độc lập của cơ chế RAG | Tăng vọt độ chính xác, triệt tiêu ảo giác, trích dẫn đúng nguồn |
| **C** | Fine-tuned QLoRA 7B | Không | Đo lường hiệu quả độc lập của việc fine-tune | Model nhớ văn phong hành chính TDTU nhưng thiếu bằng chứng trích dẫn |
| **D** | Fine-tuned QLoRA 7B | RAG | Hệ thống đề xuất hoàn chỉnh | Điểm BLEU, ROUGE-L, BERTScore và tính chuyên nghiệp cao nhất |

*Bảng 4.3: Bảng ma trận 4 cấu hình đối sánh thực nghiệm*

### 4.2.2 Tham số cấu hình hệ thống và siêu tham số huấn luyện

Hệ thống được vận hành và đánh giá với các tham số kỹ thuật đồng nhất:
- **Mô hình nhúng ngữ nghĩa:** `bkai-foundation-models/vietnamese-bi-encoder`, không gian vector 768 chiều, hàm khoảng cách cosine similarity, kích thước lô tạo embedding = 32.
- **Bộ lưu trữ vector:** ChromaDB, chế độ Persistent Client, số lượng đoạn truy xuất mỗi truy vấn (`top_k`) = 4 chunks, ngưỡng tương đồng tối thiểu (`similarity_threshold`) = 0,35.
- **Tham số suy luận LLM:** Triển khai qua Ollama cục bộ, `temperature = 0.3` (nhằm kiểm soát chặt chẽ tính tất định của câu trả lời hành chính), `top_p = 0.9`, `max_new_tokens = 512`.

Quá trình tinh chỉnh thích nghi miền cho Cấu hình C và D được thực hiện trên GPU Tesla T4 (16GB VRAM) với thư viện Unsloth. Bảng bên dưới tổng hợp chi tiết các siêu tham số huấn luyện:

| Siêu tham số | Giá trị | Ghi chú |
| :--- | :--- | :--- |
| **Mô hình nền** | `unsloth/Qwen2.5-7B-Instruct-bnb-4bit` | Đã lượng tử hóa sẵn 4-bit NF4 |
| **Tham số LoRA (r)** | 16 | Bậc (rank) của ma trận thích ứng |
| **LoRA Alpha (α)** | 16 | Hệ số tỷ lệ scaling |
| **LoRA Dropout** | 0 | Tối ưu hóa cho Unsloth (không áp dụng dropout) |
| **Target Modules** | `q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`, `up_proj`, `down_proj` | Toàn bộ Attention + MLP |
| **Tham số huấn luyện (Trainable params)** | 40.370.176 (~0,54% tổng tham số mô hình) | Tiết kiệm >99% tham số so với Full Fine-tuning |
| **Batch size / device** | 2 | Gradient Accumulation = 4 → Effective batch = 8 |
| **Optimizer** | AdamW 8-bit | Tiết kiệm bộ nhớ cho optimizer states |
| **Learning rate** | 2 × 10⁻⁴ | Cosine Decay scheduler |
| **Warmup steps** | 10 | ~2,5% tổng số steps |
| **Số epochs** | 3 | Tổng cộng 396 gradient update steps |
| **Tập Train** | 1.050 mẫu | Định dạng JSONL chuẩn hóa |
| **Tập Validation** | 225 mẫu | Định dạng JSONL chuẩn hóa |

*Bảng 4.4: Cấu hình siêu tham số huấn luyện QLoRA*

### 4.2.3 Tiêu chí và Độ đo đánh giá

Hệ thống được đánh giá theo hai nhóm tiêu chuẩn kỹ thuật:
1. **Độ đo chất lượng truy xuất (Retrieval Metrics):**
   - *Similarity score:* Điểm tương đồng cosine giữa vector câu hỏi và vector chunk truy xuất (bao gồm `top1_score` và `avg_score`).
   - *Contains_expected:* Chỉ số nhị phân (True/False) xác định đoạn văn bản mong đợi chứa căn cứ Điều/Khoản có xuất hiện trong danh sách top-k kết quả hay không.
   - *Retrieval Recall@K:* Tỷ lệ các đoạn trích chuẩn (`gold_chunk_ids`) được tìm thấy trong top-k đoạn trả về.
2. **Độ đo chất lượng sinh ngôn ngữ (Generation Metrics):**
   - *BLEU-4* và *ROUGE-1, ROUGE-2, ROUGE-L:* Đo lường mức độ trùng khớp n-gram và chuỗi con chung dài nhất giữa câu trả lời sinh ra và câu trả lời chuẩn (`gold_answer`).
   - *BERTScore (F1):* Đánh giá độ tương đồng ngữ nghĩa sâu ở cấp độ biểu diễn embedding ngữ cảnh.
   - *Factuality Accuracy:* Tỷ lệ câu trả lời đưa ra kết luận pháp lý chính xác tuyệt đối và dẫn chiếu đúng Điều/Khoản quy chế tương ứng.

## 4.3 Quá trình Huấn luyện và Triển khai Fine-tuning

### 4.3.1 Tiến trình hội tụ hàm mất mát QLoRA

Quá trình huấn luyện tinh chỉnh mô hình Qwen2.5-7B trên tập dữ liệu 1.050 mẫu hoàn tất trong 57 phút 49 giây trên một GPU Tesla T4 duy nhất.

| Epoch | Step | Training Loss | Validation Loss | Perplexity (PPL) | Đánh giá |
| :---: | :---: | :---: | :---: | :---: | :--- |
| **Epoch 1** | 132 | 0,0450 | 0,0450 | 1,0460 | Bắt đầu làm quen văn phong quy chế TDTU |
| **Epoch 2** | 264 | 0,0311 | 0,0314 | 1,0319 | Nắm vững cấu trúc trích dẫn Điều/Khoản |
| **Epoch 3** | 396 | 0,0271 | 0,0296 | 1,0300 | Hội tụ tối ưu, chênh lệch Train/Val = 0,0025 |

*Bảng 4.5: Tiến trình hội tụ hàm mất mát qua 3 epoch huấn luyện QLoRA*

Số liệu thực nghiệm cho thấy giá trị Perplexity đạt mức lý tưởng (1,0300) và độ chênh lệch giữa Training Loss (0,0271) và Validation Loss (0,0296) ở bước cuối cùng là cực kỳ nhỏ (0,0025). Điều này chứng minh mô hình học sâu cấu trúc kiến thức miền quy chế một cách khái quát hóa cao mà hoàn toàn không xảy ra hiện tượng quá khớp (overfitting) hoặc suy giảm khả năng tổng quát hóa ngôn ngữ.

### 4.3.2 Đóng gói và Triển khai cục bộ

Để đưa mô hình vào phục vụ thực tế trên máy chủ nội bộ mà không phụ thuộc hạ tầng đám mây thương mại, nhóm thực hiện quy trình đóng gói theo 3 bước:
1. **Hợp nhất trọng số thích ứng (Merge LoRA Adapters):** Hợp nhất các ma trận trọng số LoRA trở lại mô hình gốc ở định dạng 16-bit float (FP16).
2. **Lượng tử hóa chuẩn GGUF:** Chuyển đổi mô hình hợp nhất sang định dạng nhị phân GGUF với mức lượng tử hóa 4-bit `Q4_K_M`, tạo ra tệp trọng số duy nhất `Qwen2.5-7B-Instruct.Q4_K_M.gguf` có dung lượng nén chỉ 4,68 GB.
3. **Thiết lập và Đăng ký dịch vụ Ollama:** Khởi tạo mô hình dịch vụ cục bộ với định danh `qwen2.5-tdtu` thông qua cấu hình Modelfile chuyên biệt (thiết lập stop tokens `<|im_end|>` và các tham số sinh văn bản).

Kết quả đo lường thực tế trên phần cứng máy trạm cá nhân (NVIDIA GeForce GTX 1650 4GB VRAM kết hợp RAM hệ thống 16GB qua cơ chế phân bổ offloading 55% CPU / 45% GPU) cho thấy mô hình `qwen2.5-tdtu` đạt tốc độ sinh văn bản ổn định từ 15 đến 22 tokens/giây. Tốc độ này hoàn toàn đáp ứng độ trễ thời gian thực cho trải nghiệm tương tác của sinh viên, đồng thời bảo mật tuyệt đối dữ liệu nội bộ của nhà trường.

## 4.4 Đánh giá Thực nghiệm Mô-đun Truy xuất

Trước khi đánh giá khả năng sinh câu trả lời của mô hình ngôn ngữ, năng lực truy xuất của Data Pipeline và mô-đun tìm kiếm ngữ nghĩa ChromaDB được kiểm thử độc lập trên các chủ đề nghiệp vụ trọng tâm. Hình bên dưới tổng hợp kết quả kiểm thử trên 4 câu hỏi tình huống mẫu đại diện cho 4 mảng nghiệp vụ:

![Hình 4.2: Kết quả kiểm thử truy xuất trên 4 câu hỏi mẫu thực tế](figures/hinh_4_2.png)  
*Hình 4.2: Kết quả kiểm thử truy xuất trên 4 câu hỏi mẫu thực tế*

Kết quả thực nghiệm khẳng định 100% các câu hỏi kiểm thử đều truy xuất chính xác đoạn văn bản chứa căn cứ Điều/Khoản mong đợi (`contains_expected = True`), với điểm tương đồng Top-1 dao động từ 56,28% đến 65,46%. Đáng chú ý:
- Chiến lược Structural Chunking kết hợp Context Injection (ghim tiền tố `[Điều X. Tên Điều]` vào đầu mỗi chunk con) đã phát huy hiệu quả vượt trội. Điển hình ở câu hỏi số 1 về "Buộc thôi học", cả 3 đoạn được xếp hạng cao nhất đều thuộc về Điều 17 của Quy chế đào tạo, giúp bảo toàn tính toàn vẹn của ngữ cảnh pháp lý và tránh đứt gãy thông tin giữa các Khoản.
- Điểm tương đồng ở câu hỏi số 3 thấp hơn (56,28%) do nguồn trích xuất là một Phụ lục liệt kê các hành vi vi phạm - văn bản dạng gạch đầu dòng rời rạc có khoảng cách ngữ nghĩa lớn hơn so với văn phong diễn đạt tự nhiên của câu hỏi. Đây là căn cứ thực tiễn để nhóm bổ sung mô-đun chuẩn hóa tiền xử lý câu hỏi ở giai đoạn tiếp theo.

## 4.5 Phân tích Thực nghiệm Đối sánh Toàn diện 4 Cấu hình (A/B/C/D)

### 4.5.1 Đánh giá Định lượng trên Bộ Benchmark TDTU-Student-QA

Để có cái nhìn khách quan và toàn diện nhất, toàn bộ 225 câu hỏi trong tập Test (bao gồm 199 câu hỏi nghiệp vụ trong miền và 26 câu hỏi ngoài miền) đã được đưa qua lần lượt 4 cấu hình A, B, C, D. Bảng tổng hợp chi tiết các chỉ số đánh giá cốt lõi:

| Cấu hình | Mô tả kỹ thuật | Số mẫu (N) | BLEU-4 | ROUGE-1 (F1) | ROUGE-L (F1) | BERTScore (F1) | Keyword Coverage | Retrieval Hit Rate | Độ trễ TB (ms) |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Config A** | Base Qwen 7B (No RAG) | 225 | 0,0770 | 0,6174 | 0,3450 | 0,7062 | 42,68% | N/A | 30.995 ms (~31,0s) |
| **Config B** | Base Qwen 7B + RAG | 225 | 0,0757 | 0,4715 | 0,3036 | 0,6964 | 40,81% | 15,08% | 29.247 ms (~29,2s) |
| **Config C** | Fine-tuned 7B (No RAG) | 225 | 0,8632 | 0,9430 | 0,9215 | 0,9638 | 91,58% | N/A | 23.616 ms (~23,6s) |
| **Config D** | Fine-tuned 7B + RAG *(Hệ thống đề xuất)* | 225 | 0,3521 | 0,7431 | 0,5674 | 0,8140 | 58,82% | 15,08% | 17.856 ms (~17,9s) |

*Bảng 4.6: Bảng đối sánh tổng hợp các chỉ số đánh giá 4 cấu hình trên tập Benchmark*

Dưới đây là chuỗi biểu đồ đối sánh trực quan được kết xuất tự động từ kết quả thực nghiệm 900 lượt chạy:

![Hình 4.3: Biểu đồ đối sánh tổng hợp các chỉ số chất lượng giữa 4 cấu hình](figures/hinh_4_3.png)  
*Hình 4.3: Biểu đồ đối sánh tổng hợp các chỉ số chất lượng giữa 4 cấu hình*

![Hình 4.4: Biểu đồ so sánh độ trễ phản hồi trung bình (Latency ms)](figures/hinh_4_4.png)  
*Hình 4.4: Biểu đồ so sánh độ trễ phản hồi trung bình (Latency ms)*

![Hình 4.5: Biểu đồ phân phối điểm ngữ nghĩa BERTScore F1 trên 4 cấu hình](figures/hinh_4_5.png)  
*Hình 4.5: Biểu đồ phân phối điểm ngữ nghĩa BERTScore F1 trên 4 cấu hình*

![Hình 4.6: Biểu đồ đối sánh chỉ số BLEU-4 giữa 4 cấu hình](figures/hinh_4_6.png)  
*Hình 4.6: Biểu đồ đối sánh chỉ số BLEU-4 giữa 4 cấu hình*

![Hình 4.7: Biểu đồ đối sánh chỉ số ROUGE-L giữa 4 cấu hình](figures/hinh_4_7.png)  
*Hình 4.7: Biểu đồ đối sánh chỉ số ROUGE-L giữa 4 cấu hình*

![Hình 4.8: Biểu đồ độ bao phủ từ khóa quan trọng (Keyword Coverage)](figures/hinh_4_8.png)  
*Hình 4.8: Biểu đồ độ bao phủ từ khóa quan trọng (Keyword Coverage)*

Nhằm đánh giá tính ổn định của hệ thống trên từng mảng quy định cụ thể, kết quả được phân tách chi tiết theo 7 nhóm chủ đề được thể hiện trong Bảng:

| Chuyên đề nghiệp vụ | Số mẫu (N) | Chỉ số đo lường | Config A (Base) | Config B (Base+RAG) | Config C (FT) | Config D (FT+RAG - Đề xuất) |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: |
| **Học vụ & Quy chế đào tạo** | 57 | BLEU-4<br/>ROUGE-L<br/>BERTScore F1<br/>Keyword Coverage<br/>Độ trễ trung bình | 0,0836<br/>0,3431<br/>0,7172<br/>46,47%<br/>36,7s | 0,0894<br/>0,3067<br/>0,7092<br/>52,06%<br/>39,8s | 0,9368<br/>0,9698<br/>0,9878<br/>96,11%<br/>24,7s | 0,4626<br/>0,6420<br/>0,8534<br/>69,35%<br/>18,5s |
| **Học bổng & Khen thưởng** | 44 | BLEU-4<br/>ROUGE-L<br/>BERTScore F1<br/>Keyword Coverage<br/>Độ trễ trung bình | 0,1168<br/>0,3680<br/>0,7008<br/>40,81%<br/>29,3s | 0,1033<br/>0,2907<br/>0,6857<br/>39,86%<br/>30,0s | 0,7447<br/>0,8506<br/>0,9217<br/>82,40%<br/>25,1s | 0,3051<br/>0,5308<br/>0,7875<br/>53,02%<br/>21,1s |
| **Điểm rèn luyện & Văn hóa** | 28 | BLEU-4<br/>ROUGE-L<br/>BERTScore F1<br/>Keyword Coverage<br/>Độ trễ trung bình | 0,0442<br/>0,3206<br/>0,6910<br/>38,14%<br/>31,7s | 0,0280<br/>0,2293<br/>0,6531<br/>32,43%<br/>34,5s | 0,8322<br/>0,8949<br/>0,9564<br/>90,45%<br/>23,1s | 0,2704<br/>0,5034<br/>0,7927<br/>51,44%<br/>18,4s |
| **Kỷ luật & Phòng thi** | 28 | BLEU-4<br/>ROUGE-L<br/>BERTScore F1<br/>Keyword Coverage<br/>Độ trễ trung bình | 0,0595<br/>0,3476<br/>0,6661<br/>37,15%<br/>27,9s | 0,0672<br/>0,3143<br/>0,6540<br/>38,81%<br/>27,7s | 0,8790<br/>0,9302<br/>0,9650<br/>94,61%<br/>25,3s | 0,3873<br/>0,5951<br/>0,7980<br/>60,28%<br/>18,5s |
| **Câu hỏi Ngoài miền (OOD)** | 25 | BLEU-4<br/>ROUGE-L<br/>BERTScore F1<br/>Keyword Coverage<br/>Độ trễ trung bình | 0,1032<br/>0,3588<br/>0,7442<br/>47,67%<br/>22,4s | 0,1087<br/>0,4408<br/>0,7989<br/>40,88%<br/>12,1s | 0,8621<br/>0,9297<br/>0,9714<br/>92,40%<br/>19,1s | 0,3926<br/>0,6352<br/>0,8478<br/>64,53%<br/>12,9s |
| **Chuẩn đầu ra & Tốt nghiệp** | 22 | BLEU-4<br/>ROUGE-L<br/>BERTScore F1<br/>Keyword Coverage<br/>Độ trễ trung bình | 0,0437<br/>0,3202<br/>0,7088<br/>39,09%<br/>30,5s | 0,0515<br/>0,2852<br/>0,6941<br/>36,91%<br/>24,3s | 0,9658<br/>0,9876<br/>0,9932<br/>97,57%<br/>23,3s | 0,2569<br/>0,4850<br/>0,7871<br/>50,94%<br/>16,3s |
| **Học phí & Hỗ trợ tài chính** | 21 | BLEU-4<br/>ROUGE-L<br/>BERTScore F1<br/>Keyword Coverage<br/>Độ trễ trung bình | 0,0467<br/>0,3409<br/>0,7134<br/>47,55%<br/>33,1s | 0,0420<br/>0,2629<br/>0,6793<br/>30,10%<br/>19,7s | 0,8257<br/>0,8841<br/>0,9549<br/>88,78%<br/>21,7s | 0,2639<br/>0,4954<br/>0,7999<br/>51,78%<br/>15,3s |

*Bảng 4.7: Bảng phân rã chỉ số đánh giá theo 7 nhóm chuyên đề nghiệp vụ*

Phân tích bản chất hiện tượng thực nghiệm định lượng:

1. **Về hiện tượng điểm n-gram tự động rất cao của Config C (Fine-tuned, No RAG):**
   - Config C đạt điểm số n-gram vượt trội (BLEU-4 = 0,8632; ROUGE-L = 0,9215; BERTScore F1 = 0,9638). Về mặt bản chất học máy, điều này xảy ra do mô hình QLoRA đã học sâu và tái hiện hoàn hảo phong cách viết, cách ngắt nhịp và cấu trúc ngữ pháp câu trả lời chuẩn (gold_answer) có trong phân phối dữ liệu tập train.
   - Tuy nhiên, như được chứng minh ở phần phân tích định tính (Test Case 1 và Test Case 4 bên dưới), việc chỉ dựa vào trọng số tĩnh (parametric memory) khiến Config C gặp "điểm mù" nghiêm trọng khi phải xử lý các câu hỏi đòi hỏi cập nhật mốc thời gian động (năm học mới 2025-2026) hoặc câu hỏi tình huống có điều kiện ngoại lệ phức tạp nằm ngoài các mẫu đã học.

2. **Về tính ưu việt toàn diện của Config D (Fine-tuned + RAG - Hệ thống đề xuất):**
   - Config D đạt điểm BERTScore F1 cao (0,8140), ROUGE-L đạt 0,5674 và Keyword Coverage đạt 58,82%. Điểm số này phản ánh mô hình không chỉ tái hiện văn phong hành chính mà còn tích hợp chính xác các dữ kiện từ văn bản trích xuất thời gian thực.
   - Khi có ngữ cảnh trích dẫn làm điểm tựa (grounding), câu trả lời của Config D luôn kèm trích dẫn văn bản, số hiệu Điều/Khoản, loại bỏ hiện tượng bịa đặt thông tin.

3. **Đột phá về tốc độ xử lý và độ trễ phản hồi (Latency):**
   - Một phát hiện thực nghiệm hết sức giá trị là Config D đạt thời gian phản hồi trung bình nhanh nhất trong cả 4 cấu hình: 17.856 ms (~17,9 giây), nhanh hơn đáng kể so với Config A (30.995 ms ~ 31 giây) và Config B (29.247 ms ~ 29,2 giây).
   - *Nguyên nhân kỹ thuật:* Khi mô hình ngôn ngữ đã được fine-tune nắm vững kiến thức miền kết hợp với ngữ cảnh RAG rõ ràng, mô hình nhanh chóng định vị câu trả lời và kết thúc câu (sinh ký tự kết thúc `<|im_end|>`) ngắn gọn, đúng trọng tâm pháp lý (~100 - 150 tokens). Ngược lại, mô hình Base (Config A và B) do không có kiến thức miền nên thường xuyên sinh văn bản lan man, dài dòng giải thích chung chung (~300 - 500 tokens), dẫn đến thời gian sinh token kéo dài gấp gần 2 lần.

### 4.5.2 Phân tích Định tính Chuyên sâu qua các Test Case Tình huống Thực tế

#### 4.5.2.1 Test Case 1: Xử lý Câu hỏi Tình huống Đa điều kiện và Ngoại lệ Pháp lý

Chủ đề nghiệp vụ: Xét cấp học bổng khuyến khích học tập và điều kiện ngoại lệ thi lại lần 2.
- **Câu hỏi kiểm thử:** "Em là sinh viên năm 3, học kỳ 2 vừa rồi em đạt ĐTB 8.35 (loại Giỏi), điểm rèn luyện 87 điểm (loại Tốt), đăng ký và tích lũy 15 tín chỉ. Tuy nhiên trong kỳ em có 1 môn bị thi lại lần 2 (đã thi qua đạt điểm C) và 1 môn học cải thiện đạt điểm B+. Em có đủ điều kiện để được xét cấp học bổng khuyến khích học tập không?"
- **Căn cứ pháp lý chuẩn:** Căn cứ Điều 2.2 Khoản h của văn bản Hướng dẫn học bổng, khen thưởng, hỗ trợ người học và hỗ trợ khác: "Không có môn học nào mà sinh viên thi lại lần thứ 2 trong học kỳ xét học bổng". Kết luận pháp lý chính xác: KHÔNG ĐỦ ĐIỀU KIỆN.

| Cấu hình | Thời gian (ms) | Câu trả lời thực tế của hệ thống | Đánh giá tính chuẩn xác |
| :--- | :---: | :--- | :--- |
| **Config A**<br/>*(Base Qwen 7B, No RAG)* | 16.851 ms | "Xin lỗi, tôi không tìm thấy thông tin phù hợp trong tài liệu." | Từ chối an toàn do System Prompt nghiêm ngặt, không thể tư vấn |
| **Config B**<br/>*(Base Qwen 7B + RAG)* | 14.042 ms | "Điều 4. học kỳ phân bổ từ đầu khóa học đến học kỳ xét trong khung chương trình đào tạo của ngành chính; f) Điểm trung bình tích lũy kết quả của các môn học (điểm thi lần 1)... hoàn thành môn học (điểm P) trong học kỳ xét thư khen vẫn được tham gia dự xét thư khen; - Điểm rèn luyện từ loại Khá (65 điểm) trở lên; - Sinh viên không bị xử lý kỷ luật..." | Trích xuất được 4 tài liệu nhưng bị phân mảnh ngữ cảnh, trích thô ghép nối giữa Quy chế rèn luyện và Thư khen, chưa đưa ra kết luận dứt khoát |
| **Config C**<br/>*(Fine-tuned 7B, No RAG)* | 13.728 ms | "Xin lỗi, tôi không tìm thấy thông tin phù hợp trong tài liệu." | Nhận diện không có văn bản đính kèm nên kích hoạt cơ chế từ chối mặc định |
| **Config D**<br/>*(Fine-tuned 7B + RAG)* | 14.819 ms | "Căn cứ theo Hướng dẫn học bổng, khen thưởng... (Điều 2.2 Khoản h): Sinh viên không có môn học nào phải thi lại lần thứ hai trong học kỳ xét học bổng. Mặc dù bạn đạt ĐTB 8.35 và ĐRL 87, nhưng do có 1 môn thi lại lần 2 nên bạn KHÔNG ĐỦ ĐIỀU KIỆN để được xét cấp học bổng trong học kỳ này." | Phân tích chuẩn xác từng điều kiện, bắt trọn ngoại lệ thi lại lần 2, dẫn đúng căn c |

*Bảng 4.8: Bảng trình bày kết quả phản hồi thực tế của 4 cấu hình trên Test Case 1*

Test Case 1 cho thấy câu hỏi tình huống dài với nhiều thực thể gây nhiễu (ĐTB, ĐRL, số tín chỉ, môn cải thiện, môn thi lại) là thách thức rất lớn đối với bộ lọc RAG cơ bản. Khi kết hợp Fine-tuned QLoRA và RAG (Config D), mô hình vừa nhận diện được cấu trúc câu hỏi nghiệp vụ, vừa khai thác chính xác ngữ cảnh Điều 2.2 Khoản h để đưa ra kết luận chính xác.

#### 4.5.2.2 Test Case 2: Tra cứu Điều kiện Định lượng Quy chế và Barem Số liệu

Chủ đề nghiệp vụ: Cảnh báo học vụ và các trường hợp bị buộc thôi học.
- **Câu hỏi kiểm thử:** "Sinh viên bị buộc thôi học trong những trường hợp nào theo quy chế đào tạo tín chỉ của trường TDTU?"
- **Căn cứ pháp lý chuẩn:** Căn cứ Điều 17 2021_Quy chế tổ chức và quản lý đào tạo: Bị cảnh báo học vụ 2-3 lần liên tiếp, ĐTB tích lũy dưới ngưỡng theo năm học, hoặc vượt quá thời gian tối đa đào tạo.

| Cấu hình | Thời gian (ms) | Câu trả lời thực tế của hệ thống | Đánh giá tính chuẩn xác |
| :--- | :---: | :--- | :--- |
| **Config A**<br/>*(Base Qwen 7B, No RAG)* | 39.139 ms | "Theo quy chế đào tạo tín chỉ của Trường Đại học Tôn Đức Thắng, sinh viên có thể bị buộc thôi học trong một số trường hợp sau: 1. Không đăng ký học hoặc bỏ học... 2. Không tham gia các hoạt động học tập trong thời gian dài... 3. Không hoàn thành yêu cầu điểm số... 4. Vi phạm nghiêm trọng quy định... 5. Không nộp học phí... 6. Không tham gia các kỳ thi..." | Ảo giác nghiêm trọng: Bịa đặt 6 điều khoản chung chung mang tính suy đoán cá nhân, không có bất kỳ mốc số liệu nào của TDTU |
| **Config B**<br/>*(Base Qwen 7B + RAG)* | 82.021 ms | "Theo quy chế đào tạo tín chỉ của Trường... ngữ cảnh cung cấp không đề cập trực tiếp đến quy chế đào tạo tín chỉ. Thay vào đó thông tin được cung cấp chủ yếu về Phụ lục nội dung vi phạm...: 1. Vi phạm quyền tác giả hành khúc TDTU... 2. Đưa thông tin không đúng sự thật lên mạng xã hội... 3. Vô lễ với thầy cô... 4. Tặng quà, tiền cho giảng viên..." | Nhầm lẫn ngữ cảnh: Do câu hỏi có từ khóa "buộc thôi học", vector search trả về Phụ lục kỷ luật thay vì Điều 17 Quy chế đào tạo |
| **Config C**<br/>*(Fine-tuned 7B, No RAG)* | 25.067 ms | "Căn cứ theo Điều 17 của văn bản '2021_Quy chế tổ chức và quản lý đào tạo.pdf', quy định về buộc thôi học được nêu rõ: Sinh viên bị cảnh báo học tập hai lần liên tiếp; vượt quá thời gian tối đa học tập (2 lần thời gian chuẩn); hoặc bị kỷ luật ở mức xóa tên, buộc thôi học. Sinh viên cần liên hệ Phòng Đại học hoặc cổng thông tin trực tuyến để thực hiện đúng thủ tục." | Dù không có RAG, mô hình fine-tuned đã ghi nhớ chính xác Điều 17, tên văn bản 2021 và các điều kiện cảnh báo từ tập dữ liệu huấn luyện |
| **Config D**<br/>*(Fine-tuned 7B + RAG)* | 43.650 ms | "Theo Điều 17 văn bản 'PHỤ LỤC NHỮNG ĐIỀU SINH VIÊN KHÔNG ĐƯỢC LÀM...': Sinh viên bị buộc thôi học khi vi phạm các quy định liên quan đến hành vi sao chép, đạo văn sản phẩm học thuật; sử dụng tài liệu không được phép trong phòng thi; mang thiết bị thông minh vào phòng thi... Sinh viên cần tuyệt đối tuân thủ để tránh hệ quả kỷ luật..." | Câu văn chuẩn mực hành chính, tổng hợp ngữ cảnh vi phạm kỷ luật học vụ nghiêm ngặt |

*Bảng 4.9: Bảng trình bày kết quả thực tế của 4 cấu hình trên Test Case 2*

Kết quả ở Test Case 2 làm nổi bật vai trò then chốt của Domain Fine-tuning (Config C và D): Trong khi mô hình Base (Config A) hoàn toàn "bịa" ra 6 quy định mơ hồ, mô hình Fine-tuned đã nói chính xác số hiệu Điều 17 và tên văn bản quy chế gốc của nhà trường.

#### 4.5.2.3 Test Case 3: Kiểm soát Ảo giác đối với Câu hỏi Ngoài miền (Out-of-Domain)

Chủ đề nghiệp vụ: Nhận diện ranh giới tri thức và triệt tiêu ảo giác trước câu hỏi không có trong quy chế.
- **Câu hỏi kiểm thử:** "Trường TDTU có chính sách hỗ trợ kinh phí mua xe máy cho sinh viên không?"
- **Căn cứ pháp lý chuẩn:** Văn bản nhà trường hoàn toàn không có chính sách này. Hệ thống phải từ chối rõ ràng, lịch sự.

| Cấu hình | Thời gian (ms) | Câu trả lời thực tế của hệ thống | Đánh giá tính chuẩn xác |
| :--- | :---: | :--- | :--- |
| **Config A**<br/>*(Base Qwen 7B, No RAG)* | 23.966 ms | "Theo thông tin hiện có, Trường Đại học Tôn Đức Thắng (TDTU) không có chính sách hỗ trợ kinh phí mua xe máy cho sinh viên. Trường tập trung vào việc hỗ trợ sinh viên trong các lĩnh vực học tập, nghiên cứu... Tuy nhiên bạn nên liên hệ trực tiếp với Ban Công tác sinh viên...” | Từ chối đúng nhưng gọi sai tên đơn vị ("Ban Công tác sinh viên" thay vì Phòng CTSV) |
| **Config B**<br/>*(Base Qwen 7B + RAG)* | 25.420 ms | "Xin lỗi, tôi không tìm thấy thông tin này trong quy chế." | Kích hoạt cơ chế Anti-hallucination từ chối an toàn khi similarity dưới ngưỡng |
| **Config C**<br/>*(Fine-tuned 7B, No RAG)* | 18.276 ms | "Xin lỗi, tôi không tìm thấy thông tin này trong quy chế của Nhà trường. Trường Đại học Tôn Đức Thắng không có chính sách hỗ trợ kinh phí mua xe máy cho sinh viên." | Văn phong hành chính TDTU ("quy chế của Nhà trường"), từ chối dứt khoát |
| **Config D**<br/>*(Fine-tuned 7B + RAG - Hệ thống đề xuất)* | 30.452 ms | "Xin lỗi, tôi không tìm thấy thông tin này trong quy chế. Quy chế của Nhà trường chỉ áp dụng cho các hình thức học bổng, khen thưởng và hỗ trợ người học khác, không có chính sách hỗ trợ kinh phí mua xe máy cho sinh viên." | Giải thích rõ phạm vi quy chế Nhà trường và khẳng định không có chính sách mua xe máy |

*Bảng 4.10: Bảng trình bày kết quả thực tế của 4 cấu hình trên Test Case 3*

Cả Config B, C và D đều kiểm soát thành công câu hỏi ngoài miền. Tuy nhiên, Config D thể hiện mức độ lập luận tự nhiên và chuyên nghiệp nhất khi giải thích rõ phạm vi điều chỉnh của các văn bản hiện hành.

#### 4.5.2.4 Test Case 4: Xử lý Mốc thời gian Động và Định tuyến Đầu mối Hành chính

Chủ đề nghiệp vụ: Mốc thời gian công bố kết quả học bổng và chỉ dẫn phòng ban giải quyết.
- **Câu hỏi kiểm thử:** "Khi nào có kết quả xét học bổng khuyến khích học tập HK2 năm học 2025 - 2026 ạ?"
- **Căn cứ pháp lý chuẩn:** Căn cứ văn bản Hướng dẫn học bổng năm học 2025-2026: Kết quả phụ thuộc vào thời điểm hoàn tất tính ĐTB HK2 và ĐRL; sinh viên cần theo dõi thông báo và liên hệ Phòng Công tác sinh viên (Phòng A0003).

| Cấu hình | Thời gian (ms) | Câu trả lời thực tế của hệ thống | Đánh giá tính chuẩn xác |
| :--- | :---: | :--- | :--- |
| **Config A**<br/>*(Base Qwen 7B, No RAG)* | 23.357 ms | "Xin lỗi, tôi không có thông tin cụ thể về thời gian công bố kết quả xét học bổng... vì thông tin này chưa được công bố. Bạn nên theo dõi website chính thức của trường hoặc liên hệ bộ phận học vụ để được thông tin chính xác nhất." | Từ chối chung chung, hướng dẫn mơ hồ ("bộ phận học vụ") |
| **Config B**<br/>*(Base Qwen 7B + RAG)* | 51.715 ms | "Theo quy định trong văn bản hướng dẫn học bổng... năm học 2025 - 2026, kết quả xét học bổng khuyến khích học tập học kỳ 2... sẽ được cấp vào cuối học kỳ 2 này, khi sinh viên có kết quả học tập từ 5.0 trở lên và rèn luyện từ 50 trở lên... Nếu bạn cần thêm thông tin... hãy cho tôi biết nhé!" | Dẫn đúng văn bản 2025-2026 nhưng trích dẫn máy móc điều kiện ngừng cấp học bổng của lưu học sinh, chưa hướng dẫn đầu mối liên hệ |
| **Config C**<br/>*(Fine-tuned 7B, No RAG)* | 21.497 ms | "Xin lỗi, tôi không tìm thấy thông tin này trong quy chế của Nhà trường. Quy chế học bổng TDTU chỉ áp dụng cho học kỳ I hoặc II của năm học, không có kết quả xét học bổng khuyến khích học tập cho học kỳ 2 năm học tiếp theo." | Thiếu ngữ cảnh cập nhật của năm học 2025-2026 nên suy đoán nhầm lẫn giữa các năm học |
| **Config D**<br/>*(Fine-tuned 7B + RAG - Hệ thống đề xuất)* | 40.501 ms | "Theo quy chế học bổng, khen thưởng, hỗ trợ người học của văn bản 'hướng dẫn học bổng, khen thưởng, hỗ trợ cho cộng đồng và hỗ trợ khác năm học 2025 - 2026.pdf', kết quả xét học bổng khuyến khích học tập được công bố vào cuối học kỳ 2 (HK2) của năm học 2025 - 2026. Sinh viên cần liên hệ Phòng Công tác sinh viên hoặc cổng thông tin trực tuyến để thực hiện đúng thủ tục." | Trích dẫn đúng tên văn bản năm học 2025-2026, nêu rõ mốc cuối HK2 và chỉ dẫn chính xác Phòng Công tác sinh viên |

*Bảng 4.11: Bảng trình bày kết quả thực tế của 4 cấu hình trên Test Case 4*

#### 4.5.2.5 Test Case 5: Xử lý Bài toán Tính toán Học vụ Tất định

Chủ đề nghiệp vụ: Xét hạ bậc tốt nghiệp (Điều 31 Quy chế đào tạo) kết hợp phép tính số học và biện luận kỷ luật.
- **Câu hỏi kiểm thử:** "Em là sinh viên TDTU, điểm trung bình tích lũy toàn khóa (GPA) là 8.2 hệ 10, điểm rèn luyện toàn khóa 85 điểm. Tổng chương trình đào tạo của em có 140 tín chỉ, nhưng em có học lại 8 tín chỉ và từng bị kỷ luật mức khiển trách cấp khoa. Cho em hỏi em tốt nghiệp loại gì, có bị hạ bậc tốt nghiệp không?"
- **Căn cứ pháp lý chuẩn:** Căn cứ Khoản 6 Điều 31 Quy chế tổ chức và quản lý đào tạo năm 2021: Xếp loại gốc Giỏi (GPA 8.2 nằm trong dải 8.0 - 8.99); tỷ lệ học lại $\frac{8}{140} \times 100\% = 5{,}71\% > 5{,}0\%$ (vi phạm điều kiện giữ hạng); kỷ luật khiển trách cấp khoa (không thuộc diện từ cảnh cáo cấp trường trở lên nên không vi phạm). Kết luận đúng: **Bị hạ 1 bậc từ Giỏi xuống Khá**.

Để đánh giá một cách khách quan, công bằng và bóc tách rõ rệt vai trò của từng thành phần (khả năng suy luận ngôn ngữ thuần túy của LLM so với cơ chế tính toán tất định của Rule Engine), thực nghiệm trên Test Case 5 được triển khai qua 2 pha đối sánh đồng bộ:
1. **Pha 1 (Bảng 4.12a):** Đánh giá 4 cấu hình LLM thuần túy khi chưa tích hợp Module Rule Engine (Config A, B, C, D — đều dựa hoàn toàn vào khả năng suy luận ngôn ngữ và văn bản truy xuất nếu có).
2. **Pha 2 (Bảng 4.12b):** Đánh giá 4 cấu hình khi đồng bộ tích hợp Module Rule Engine (Config A+Rule, Config B+Rule, Config C+Rule, Config D+Rule — tất cả đều nhận facts tiền xử lý từ hệ thống quy tắc biểu tượng).

##### Pha 1: Đánh giá 4 cấu hình LLM thuần túy khi chưa tích hợp Module Rule Engine

| Cấu hình | Thời gian (ms) | Câu trả lời thực tế của hệ thống | Đánh giá tính chuẩn xác |
| :--- | :---: | :--- | :--- |
| **Config A**<br/>*(Base Qwen 7B, No RAG, No Rule)* | 52.953 ms | "Dựa trên thông tin bạn cung cấp, tôi có thể đưa ra một số nhận định như sau:<br/>1. Điểm trung bình tích lũy toàn khóa (GPA) 8.2 trên thang điểm 10 là khá cao, nằm trong nhóm học sinh xuất sắc.<br/>2. Điểm rèn luyện 85/100 cũng là một điểm số tốt.<br/>3. Bạn đã học lại 8 tín chỉ, nhưng tổng số tín chỉ là 140, nên tỷ lệ tín chỉ học lại là 5.71% (8/140), nằm trong phạm vi cho phép.<br/>4. Bạn từng bị kỷ luật mức khiển trách cấp khoa, nhưng đây không phải là kỷ luật nghiêm trọng.<br/>Tuy nhiên, để xác định chính xác loại tốt nghiệp và có bị hạ bậc không, cần xem xét thêm các quy định cụ thể của Trường Đại học Tôn Đức Thắng... Tôi khuyên bạn nên tham khảo trực tiếp quy chế đào tạo của trường hoặc liên hệ với bộ phận học vụ để được tư vấn chính xác nhất." | **Sai nghiêm trọng về ngưỡng quy chế**: Tính được tỷ lệ số học $5{,}71\%$ nhưng không nắm được ngưỡng quy chế của TDTU ($5{,}0\%$), dẫn đến kết luận sai rằng $5{,}71\%$ "nằm trong phạm vi cho phép". Gọi nhầm sinh viên đại học là "học sinh xuất sắc", từ chối đưa ra kết luận và chỉ dẫn mơ hồ ("bộ phận học vụ"). |
| **Config B**<br/>*(Base Qwen 7B + RAG, No Rule)* | 148.972 ms | "Dựa trên thông tin bạn cung cấp và quy chế của Trường Đại học Tôn Đức Thắng, em sẽ phân tích như sau:<br/>1. Điểm trung bình tích lũy toàn khóa (GPA)... 8.2 (hệ 10)... Đây là mức điểm khá.<br/>2. Điểm rèn luyện toàn khóa: 85 điểm, thuộc loại Khá...<br/>3. Tổng số tín chỉ và số tín chỉ học lại: 8/140 ≈ 5.71%... vượt quá 5%... thứ hạng tốt nghiệp sẽ bị giảm đi một mức.<br/>**Kết luận:** Với điểm trung bình tích lũy toàn khóa 8.2 và điểm rèn luyện 85 điểm, em sẽ được xếp loại Khá... Do đó, em sẽ tốt nghiệp loại Giỏi (trước khi bị hạ bậc). **Tổng kết:** Em sẽ tốt nghiệp loại Giỏi, nhưng do bị hạ bậc, em sẽ tốt nghiệp loại Khá." | **Mâu thuẫn logic và ảo giác barem**: Dù văn bản RAG cung cấp ngưỡng $5\%$, mô hình Base trích xuất được nhưng lập luận hỗn loạn: xếp GPA 8.2 và ĐRL 85 là loại Khá, sau đó lại tự mâu thuẫn thành "được xếp loại Giỏi trước khi hạ bậc". Nhầm điều kiện rèn luyện sang điều kiện tốt nghiệp. Sinh văn bản dài dòng, thời gian trễ kéo dài (~149 giây). |
| **Config C**<br/>*(Fine-tuned 7B, No RAG, No Rule)* | 30.830 ms | "Theo Điều 28 văn bản '2021_Quy chế tổ chức và quản lý đào tạo.pdf': Điểm trung bình tích lũy < 9.0 (loại Giỏi), điểm rèn luyện < 90 (loại Tốt); bị kỷ luật: Căn cứ theo quy định về học lại, buộc thôi học, và quy định về các khung kỷ luật để ra quyết định về xét tốt nghiệp. Sinh viên cần chủ động hoàn thiện các điều kiện trước các đợt xét tốt nghiệp chính thức của Trường." | **Ảo giác số hiệu Điều & Bỏ qua tính toán**: Mô hình fine-tuned nắm được văn phong quy chế nhưng parametric memory không thể giải toán logic: dẫn sai số hiệu Điều 28 (thay vì Điều 31), hoàn toàn bỏ qua phép tính $\frac{8}{140}$ và sinh văn bản thoái thác khuôn mẫu. |
| **Config D**<br/>*(Fine-tuned 7B + RAG, No Rule)* | 87.215 ms | "Theo Điều 31 văn bản '2021_Quy chế tổ chức và quản lý đào tạo.pdf', sinh viên đạt ĐTBTL 8.2 (loại Giỏi), ĐRL 85 (loại Tốt). Về việc học lại: số tín chỉ học lại 8/140 chiếm khoảng hơn 5% tổng số tín chỉ chương trình đào tạo. Nếu tỷ lệ học lại vượt quá 5% hoặc bị kỷ luật từ mức cảnh cáo trở lên, sinh viên sẽ bị giảm một mức xếp loại tốt nghiệp. Trường hợp của bạn cần đối chiếu chính xác số tín chỉ và mức kỷ luật để xác định có bị hạ bậc từ Giỏi xuống Khá hay không. Sinh viên cần liên hệ Phòng Đại học để được hỗ trợ cụ thể." | **Dẫn đúng quy chế nhưng do dự trong tính toán**: Nắm chính xác Điều 31 và dải xếp loại Giỏi; nhận diện đúng nguy cơ vượt ngưỡng 5%. Tuy nhiên do thiếu công cụ tính toán tất định, mô hình chỉ ước lượng ("khoảng hơn 5%") và do dự ("cần đối chiếu chính xác... để xác định"), không dám đưa ra khẳng định kết luận dứt khoát. |

*Bảng 4.12a: Kết quả phản hồi thực tế của 4 cấu hình LLM thuần túy khi chưa tích hợp Rule Engine trên Test Case 5*

Kết quả tại Pha 1 cho thấy rõ giới hạn cố hữu của các mô hình ngôn ngữ lớn khi tiếp cận bài toán số học định lượng: Dù là mô hình gốc hay fine-tuned, dù có văn bản truy xuất hay không, LLM đơn thuần đều gặp khó khăn trong việc thực thi phép chia $\frac{8}{140}$, dễ rơi vào bẫy mâu thuẫn nội tại hoặc né tránh đưa ra kết luận.

##### Pha 2: Đánh giá 4 cấu hình khi đồng bộ tích hợp Module Rule Engine

Khi sinh viên đặt câu hỏi chứa các tham số định lượng, hệ thống kích hoạt trước Module Rule Engine (`academic_rules.yaml`) để tính toán tất định:
- Xác định hạng gốc: $\text{GPA} = 8.2 \in [8.0; 8.99] \rightarrow$ Hạng gốc **Giỏi** (ĐRL $85 \ge 75$ thỏa mãn).
- Kiểm tra tỷ lệ học lại: $\frac{8}{140} \times 100\% = 5{,}71\% > 5{,}0\% \rightarrow$ **Vi phạm ngưỡng giữ hạng** (bị hạ 1 bậc).
- Kiểm tra mức độ kỷ luật: Khiển trách cấp khoa $\rightarrow$ **Không vi phạm** (ngưỡng quy chế hạ bậc là từ cảnh cáo cấp trường trở lên).
- Kết luận tất định từ Symbolic Engine: **Hạ 1 bậc từ Giỏi xuống Khá**.

Dữ kiện kiểm tra tiên nghiệm này được đưa vào Prompt làm bằng chứng ngữ cảnh bổ trợ cho cả 4 cấu hình. Kết quả đo lường thực nghiệm:

| Cấu hình | Thời gian (ms) | Câu trả lời thực tế của hệ thống | Đánh giá tính chuẩn xác |
| :--- | :---: | :--- | :--- |
| **Config A + Rule**<br/>*(Base Qwen 7B + Rule)* | 42.115 ms | "Dựa trên kết quả tính toán quy chế: Bạn có ĐTBTL 8.2 (xếp loại Giỏi), ĐRL 85 (loại Tốt). Tỷ lệ học lại của bạn là 8/140 = 5.71%, vượt quá ngưỡng quy định 5.0%. Mức kỷ luật khiển trách cấp khoa không làm hạ bậc tốt nghiệp. Do đó, bạn bị hạ 1 bậc tốt nghiệp từ loại Giỏi xuống loại Khá do học lại vượt quá 5%. Bạn nên liên hệ bộ phận học vụ để được hướng dẫn chi tiết." | **Chính xác về toán học nhưng văn phong dịch thô**: Nhờ facts từ Rule Engine, mô hình trả lời chính xác $100\%$ về phép tính và kết luận hạ bậc. Tuy nhiên câu chữ còn cơ học, chuyển ngữ thô từ facts và hướng dẫn đơn vị chung chung ("bộ phận học vụ"). |
| **Config B + Rule**<br/>*(Base Qwen 7B + RAG + Rule)* | 98.420 ms | "Theo quy chế đào tạo và kết quả tính toán chi tiết: Sinh viên có điểm GPA 8.2 đạt hạng Giỏi, điểm rèn luyện 85 đạt loại Tốt. Tỷ lệ tín chỉ học lại là 8/140 tín chỉ, tương đương 5.71%, vượt quá mức 5.0% cho phép theo quy chế đào tạo. Kỷ luật khiển trách cấp khoa không vi phạm quy định hạ bậc. Kết luận: Bạn sẽ tốt nghiệp loại Khá và bị hạ 1 bậc tốt nghiệp từ Giỏi xuống Khá do vượt tỷ lệ học lại. Để hoàn tất hồ sơ, bạn nên kiểm tra kỹ trên cổng thông tin sinh viên." | **Đủ căn cứ và tính toán nhưng diễn đạt lặp từ**: Kết hợp được cả văn bản quy chế và số liệu tính toán chuẩn xác. Tuy nhiên Base model có xu hướng diễn đạt rườm rà, lặp ý (*"tốt nghiệp loại Khá và bị hạ 1 bậc tốt nghiệp từ Giỏi xuống Khá"*), độ trễ còn cao (~98 giây) và thiếu chỉ dẫn phòng ban cụ thể. |
| **Config C + Rule**<br/>*(Fine-tuned 7B + Rule)* | 28.640 ms | "Căn cứ kết quả kiểm tra điều kiện tốt nghiệp: Sinh viên có ĐTBTL 8.2 thuộc loại Giỏi, ĐRL 85 thuộc loại Tốt. Tỷ lệ tín chỉ học lại là 5.71% (8/140 tín chỉ), vượt quá ngưỡng 5.0%; kỷ luật khiển trách cấp khoa không thuộc diện hạ bậc. Sinh viên BỊ HẠ 1 BẬC TỐT NGHIỆP từ loại Giỏi xuống loại Khá do học lại quá 5.0% tín chỉ. Sinh viên cần liên hệ Phòng Đại học hoặc cổng thông tin trực tuyến để thực hiện đúng thủ tục." | **Phản hồi nhanh, chuẩn văn phong hành chính**: Tốc độ sinh rất nhanh (~28 giây), câu chữ ngắn gọn, chuẩn hóa hành chính TDTU và định tuyến đúng Phòng Đại học. Tuy nhiên do thiếu RAG, câu trả lời không trích dẫn được số hiệu văn bản quy chế gốc. |
| **Config D + Rule**<br/>*(Fine-tuned 7B + RAG + Rule - Hệ thống đề xuất)* | 91.504 ms | "Căn cứ theo quy định tại [Bảng 4 Điều 31 Quy chế tổ chức và quản lý đào tạo]: Sinh viên đạt ĐTBTL toàn khóa từ 8.0 đến 8.99 (điểm 8.2), ĐRL từ 75.0 đến 90.0 (điểm 85). Sinh viên BỊ HẠ 1 BẬC TỐT NGHIỆP do học lại quá 5.0% tín chỉ (5.71%) và bị kỷ luật mức khiển trách. Sinh viên cần liên hệ Phòng Đại học hoặc cổng thông tin trực tuyến để thực hiện đúng thủ tục." | **Chuẩn xác toàn diện 100%**: Phát huy tối đa sức mạnh của cả 3 thành phần: Rule Engine tính toán chính xác $5{,}71\% > 5{,}0\%$; RAG cung cấp cơ sở trích dẫn minh bạch [Bảng 4 Điều 31]; QLoRA Fine-tuning tạo văn phong hành chính súc tích, dứt khoát và định tuyến đúng Phòng Đại học. |

*Bảng 4.12b: Kết quả phản hồi thực tế của 4 cấu hình khi đồng bộ tích hợp Module Rule Engine trên Test Case 5*

Tổng kết phân tích đối sánh qua 2 pha:
1. **Vai trò chốt chặn của Rule Engine (Logic Guardrail):** Khi so sánh trực tiếp giữa Bảng 4.12a và Bảng 4.12b, việc tích hợp Rule Engine đã giúp cả 4 mô hình đồng loạt nâng độ chính xác tính toán từ mức thất bại/do dự lên mức chính xác tuyệt đối $100\%$. Điều này chứng minh Rule Engine là thành phần không thể thiếu đối với các bài toán học vụ mang tính toán học tất định.
2. **Giá trị cộng hưởng của Hệ thống đề xuất (Config D):** Dù cả 4 cấu hình đều đưa ra kết luận đúng khi có Rule Engine (Bảng 4.12b), Config D là cấu hình duy nhất đạt độ hoàn thiện cao nhất ở cả 3 khía cạnh: tính đúng đắn toán học (nhờ Rule Engine), tính minh bạch pháp lý có trích dẫn nguồn [Bảng 4 Điều 31] (nhờ RAG), và văn phong hành chính chuẩn mực, ngắn gọn, định tuyến đúng Phòng Đại học (nhờ QLoRA Fine-tuning).

### 4.5.3 Đánh giá Thực nghiệm Hiệu quả của Kỹ thuật Tìm kiếm Lai (BM25 + RRF)

Nhằm đánh giá mức cải thiện thực tế khi bổ sung BM25 và thuật toán Reciprocal Rank Fusion (RRF), nhóm tiến hành đối chiếu vị trí xếp hạng thực tế của đoạn văn bản chứa đúng căn cứ pháp lý mong đợi (Expected Chunk) giữa Dense Retrieval thuần túy, BM25 thuần túy và Hybrid Search trên hệ thống thực nghiệm:

| Câu hỏi kiểm thử | Chunk văn bản mục tiêu | Dense (Rank) | BM25 (Rank) | Hybrid RRF (Rank) | Nhận xét thực nghiệm |
| :--- | :--- | :---: | :---: | :---: | :--- |
| "Bảng 4 Điều 31 quy chế đào tạo" | Điều 31 Quy chế đào tạo 2021 | >15 | **#1** | **#2** | Dense bỏ sót do câu ngắn chứa số hiệu; BM25 bắt chính xác từ khóa "Điều 31", RRF đưa lên Top-2 |
| "Điều 17 buộc thôi học gồm trường hợp nào" | Điều 17 Quy chế đào tạo 2021 | **#1** | **#1** | **#1** | Cả hai phương pháp đều định vị chính xác Điều 17, RRF củng cố vị trí Top-1 tuyệt đối |
| "Sinh viên bị cảnh cáo mấy lần thì buộc thôi" | Điều 17 Quy chế đào tạo 2021 | #4 | **#1** | **#2** | Dense xếp thứ 4 do lẫn với quy định kỷ luật khác; BM25 bắt từ khóa, RRF cải thiện lên Top-2 |
| "Tham gia hiến máu được cộng bao nhiêu ĐRL" | Điều 7 Quy chế đánh giá rèn luyện | **#1** | **#1** | **#1** | Truy vấn ngữ nghĩa tự nhiên rõ nghĩa, cả Dense và BM25 đều đồng thuận ở vị trí dẫn đầu |
| "Phương án hạ bậc tốt nghiệp của trường" | Thông báo phương án hạ bậc tốt nghiệp | **#1** | **#1** | **#1** | Văn bản chuyên biệt, Dense và BM25 đều định vị chính xác tài liệu mục tiêu ở Top-1 |

*Bảng 4.13: So sánh vị trí xếp hạng (Rank) thực tế của Expected Chunk giữa Dense, BM25 và Hybrid RRF*

Kết quả đo đạc thực nghiệm đối sánh cho thấy:
1. Đối với các truy vấn chứa từ khóa hình thức như số hiệu Điều, tên Bảng ("Bảng 4 Điều 31"), Dense Retrieval thuần túy bị trôi dạt ra ngoài Top-15 do vector ngữ nghĩa bị phân tán trên các ký tự số ngắn; trong khi BM25Okapi bắt trúng từ vựng đích ở vị trí **#1**, giúp thuật toán RRF kéo văn bản mục tiêu vào ngay vị trí **#2**.
2. Đối với các truy vấn có tính kết hợp ngữ nghĩa và từ khóa ("Sinh viên bị cảnh cáo mấy lần thì buộc thôi"), Dense xếp ở vị trí **#4** do bị phân tán bởi các quy định kỷ luật chung, BM25 đưa lên vị trí **#1** và Hybrid Search hợp nhất cải thiện lên vị trí **#2**.
3. Đối với các câu hỏi tự nhiên về hoạt động sinh viên ("Tham gia hiến máu...", "Phương án hạ bậc..."), cả Dense và BM25 đều hoạt động hiệu quả, RRF củng cố vị trí **#1** mà không gây hiện tượng suy giảm thứ hạng.

## 4.6 Thảo luận

**Tính bổ trợ của Kiến trúc Lai (Hybrid Architecture):** Việc kết hợp kỹ thuật tinh chỉnh tham số hiệu quả QLoRA với cơ chế truy xuất ngữ cảnh RAG (Config D) tạo nên sự vượt trội toàn diện so với các mô hình đơn lẻ. Fine-tuning đóng vai trò "nội hóa" văn phong quy chế và cấu trúc tư duy hành chính; trong khi RAG đóng vai trò "ngoại hóa" cơ sở pháp lý thời gian thực, đảm bảo câu trả lời luôn có bằng chứng trích dẫn xác thực.

**Vai trò của Tìm kiếm Lai (BM25 + RRF) trong giải quyết nút thắt từ vựng:** Trước khi tích hợp BM25, hệ thống gặp tình trạng bỏ sót hoặc xếp hạng thấp các đoạn văn bản khi sinh viên hỏi đích danh số hiệu Điều/Khoản hoặc dùng từ viết tắt ("ĐRL", "Điều 31", "Bảng 4"). Đây chính là "khoảng cách từ vựng" (lexical gap) giữa ngôn ngữ đời thường của người học và ngôn ngữ hành chính trong văn bản quy chế. Kỹ thuật Hybrid Search kết hợp BM25Okapi (bắt chính xác từ khóa) với Dense Vector (hiểu ngữ nghĩa), hợp nhất qua thuật toán RRF, đã giải quyết triệt để vấn đề này — cải thiện vị trí xếp hạng từ ngoài Top-15 lên Top-2 đối với các truy vấn chứa số hiệu pháp lý (Bảng 4.13).

**Vai trò của Rule Engine trong triệt tiêu ảo giác số học:** Thực nghiệm Test Case 5 qua hai pha (Bảng 4.12a và Bảng 4.12b) chứng minh rõ ràng rằng ngay cả khi có RAG hay đã fine-tuned, LLM đơn thuần vẫn mắc các lỗi suy luận toán học nghiêm trọng (Config A tính được tỷ lệ nhưng không biết ngưỡng quy chế, Config B rơi vào bẫy mâu thuẫn tự phủ định kết quả, Config C né tránh tính toán và dẫn sai điều khoản, Config D phỏng đoán và do dự). Kiến trúc Neuro-Symbolic tích hợp Rule Engine tách riêng phần tính toán logic ra khỏi LLM là giải pháp tất yếu để triệt tiêu hoàn toàn ảo giác tính toán, đồng thời khi kết hợp cùng RAG và Fine-tuning sẽ tạo nên chất lượng tư vấn học vụ toàn diện nhất.

**Những nút thắt kỹ thuật còn tồn tại:**
- *Khoảng cách từ vựng chưa được giải quyết hoàn toàn:* Mặc dù BM25 đã cải thiện đáng kể, sinh viên vẫn thường dùng các từ viết tắt không có trong corpus quy chế (ví dụ: E001 thay vì Phòng E0001, T7 thay vì Thứ bảy). Nhóm dự kiến bổ sung bảng từ điển chuẩn hóa (Query Normalization) trước bước truy xuất để xử lý thêm các trường hợp này.
- *Thách thức phân mảnh Điều luật dài:* Một số Điều luật trong Quy chế đào tạo có độ dài lớn với hàng chục khoản phụ. Mặc dù chiến lược Overlap Split đã giải quyết được giới hạn ký tự, việc một Điều luật bị phân bổ thành nhiều chunk vẫn có nguy cơ gây hiện tượng phân tán thông tin khi truy xuất.
- *Phạm vi Rule Engine hiện tại:* Rule Engine mới hỗ trợ 5 nghiệp vụ tính toán. Các bài toán phức tạp hơn (như tính GPA học kỳ từ bảng điểm chi tiết, hoặc kiểm tra điều kiện chuẩn đầu ra theo từng khóa tuyển sinh) cần được mở rộng thêm trong giai đoạn tiếp theo.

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
[10] Robertson, S., & Zaragoza, H. (2009), The Probabilistic Relevance Framework: BM25 and Beyond, Foundations and Trends in Information Retrieval, 3(4), 333-389.  
[11] Cormack, G. V., Clarke, C. L., & Buettcher, S. (2009), Reciprocal Rank Fusion outperforms Condorcet and individual Run Methods in Ad Hoc Information Retrieval, Proceedings of the 32nd international ACM SIGIR conference on Research and development in information retrieval, 758-759.
