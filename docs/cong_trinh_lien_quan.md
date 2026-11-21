# Công trình liên quan và bộ dữ liệu (bản nháp để viết Chương 2)

Tra cứu ngày 22/10/2026. Cột **Mức kiểm chứng**:
- **A**: đã mở trang gốc (arXiv/nhà xuất bản) và đọc tóm tắt; tiêu đề, tác giả, ngày đăng là chính xác.
- **B**: chỉ thấy trong kết quả tìm kiếm (tên bài, nơi đăng, ý chính), **chưa mở bài gốc**. Phải mở đọc trước khi trích dẫn.

Mô tả "họ làm gì" dưới đây chỉ dựa trên phần tóm tắt; khi viết báo cáo cần đọc bài để bổ sung chi tiết (số liệu, thiết lập thực nghiệm).

## 1. Nền tảng RAG và truy xuất

| # | Công trình | Năm | Họ làm gì | Liên hệ với đồ án | Mức |
|---|---|---|---|---|---|
| 1 | Lewis và cs., [*Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks*](https://arxiv.org/abs/2005.11401), NeurIPS 2020 | 2020 | Kết hợp mô hình sinh seq2seq (bộ nhớ tham số) với chỉ mục vector Wikipedia truy xuất bằng bộ truy xuất thần kinh (bộ nhớ phi tham số); đạt kết quả tốt nhất trên ba bài toán hỏi đáp mở. | Đặt nền cho kiến trúc truy xuất rồi sinh; đồ án áp dụng cho miền quy chế một trường đại học. | A |
| 2 | Karpukhin và cs., [*Dense Passage Retrieval for Open-Domain QA*](https://aclanthology.org/2020.emnlp-main.550), EMNLP 2020 | 2020 | Bộ truy xuất hai tháp (dual-encoder) học vector dày; hơn BM25 (Lucene) 9 đến 19 điểm ở top-20 trên các bộ hỏi đáp mở. | Cơ sở của nhánh truy xuất dày (embedding) trong hybrid. | A |
| 3 | Cormack, Clarke, Büttcher, [*Reciprocal Rank Fusion outperforms Condorcet and individual rank learning methods*](https://research.google/pubs/pub36196/), SIGIR 2009 | 2009 | Hợp nhất nhiều bảng xếp hạng bằng tổng 1/(k + hạng), k = 60; vượt từng hệ riêng lẻ và Condorcet Fuse trên các thí nghiệm TREC. | Đồ án dùng RRF để hợp nhất dense và BM25. | A |
| 4 | Gao và cs., [*Retrieval-Augmented Generation for Large Language Models: A Survey*](https://arxiv.org/abs/2312.10997) | 2023 | Tổng quan RAG: giảm ảo giác, cập nhật tri thức, các biến thể và thành phần. | Khung phân loại để mô tả hệ thống và ablation. | A |
| 5 | Chen và cs., [*M3-Embedding (BGE M3)*](https://arxiv.org/abs/2402.03216) | 2024 | Embedding đa ngôn ngữ (hơn 100 ngôn ngữ), hỗ trợ dày, đa vector và thưa, đầu vào đến 8192 token. | Cùng họ BAAI với reranker `bge-reranker-v2-m3` mà đồ án dùng (L3 trong ablation). **Cần xác nhận trong bài**: reranker v2-m3 có được mô tả ở đây hay không. | A |

## 2. Hỏi đáp và RAG tiếng Việt

| # | Công trình | Năm | Họ làm gì | Khác biệt với đồ án | Mức |
|---|---|---|---|---|---|
| 6 | Nguyen Quang Duc và cs., [*Towards Comprehensive Vietnamese Retrieval-Augmented Generation and Large Language Models*](https://arxiv.org/abs/2403.01616) | 2024 | Công bố bộ dữ liệu mở và mô hình tiền huấn luyện cho RAG và LLM tiếng Việt. Nguồn của mô hình `vietnamese-bi-encoder` (BKAI) mà đồ án dùng làm embedding. | Đồ án dùng mô hình này như một thành phần, không huấn luyện lại. Số liệu thực nghiệm của bài chưa đọc. | A |
| 7 | Ba và cs., [*Vietnamese Legal Information Retrieval in Question-Answering System*](https://arxiv.org/abs/2409.13699), arXiv | 2024 | RAG cho pháp luật tiếng Việt: tiền xử lý, RRF chuẩn hóa hợp nhất từ khóa và vector, xếp hạng lại bằng "Active Retrieval" (LLM thử các đoạn xếp thấp hơn khi chưa tìm được đáp án). Trang tóm tắt không nêu số liệu. | Rất gần về truy xuất hybrid + RRF. Đồ án thêm mô-đun suy luận dựa trên luật để tính toán tất định và bước kiểm chứng kết luận bằng luật. | A |
| 8 | Pham Thi Xuan Hien và cs., *Integrating Information Retrieval and Large Language Models for Vietnamese Legal Document Query Systems*, SciTePress 2025 ([liên kết](https://scitepress.org/PublishedPapers/2025/137512)) | 2025 | RAG trên 45.000 văn bản pháp luật; đánh giá bằng RAGAs và khảo sát người dùng. | Cùng hướng đánh giá RAGAs/người dùng; khác ở miền (pháp luật so với quy chế trường). | B |
| 9 | Thanh Ma và cs., [*REBot: From RAG to CatRAG with Semantic Enrichment and Graph Routing*](https://arxiv.org/abs/2510.01800), 2025 (Đại học Cần Thơ) | 2025 | Chatbot tư vấn **quy chế học vụ**: RAG kết hợp suy luận trên đồ thị tri thức có phân loại, bộ phân loại ý định định tuyến truy vấn; tự xây bộ dữ liệu quy chế; F1 98,89% là của phần hỏi đáp (CatRAG + gpt-4o-mini); bộ phân loại ý định FastText đạt F1 95,67%. Không có BM25, xếp hạng lại hay tinh chỉnh mô hình sinh; dữ liệu 1.313 cặp do chuyên viên soạn. (Đã đọc toàn văn 15/11/2026.) | **Công trình gần nhất về miền.** Cần đọc kỹ cách xây dữ liệu và cách đo. Đồ án khác ở tính toán tất định cho câu hỏi có số liệu, kiểm tra kết luận, bộ test câu hỏi thật và ablation. | A |
| 10 | Long Nguyen, Tho Quan, [*URAG: Unified Hybrid RAG for University Admission Chatbots, a Case Study at HCMUT*](https://arxiv.org/abs/2501.16276), 2025 | 2025 | "Lai" nghĩa là hai tầng (câu hỏi thường gặp rồi văn bản theo ngưỡng cosine), không phải BM25 + vector. Mô hình mở ura-llama-7b, không tinh chỉnh trong bài; 500 câu hỏi thật của học sinh, độ chính xác 62,8% so với GPT-4o 54,4%; không có ablation. (Đã đọc toàn văn 15/11/2026.) | Tương đồng ràng buộc triển khai cục bộ với mô hình nhỏ. | A |
| 11 | Nguyen-Duc và cs., [*An Empirical Study of Multi-Agent RAG for Real-World University Admissions Counseling (MARAUS)*](https://arxiv.org/abs/2507.11272), 2025 | 2025 | Hệ thống tư vấn tuyển sinh đa tác tử, hybrid retrieval; triển khai thật với hơn 6.000 lượt hỏi, độ chính xác trung bình 92% (nhóm tác giả xem lại 6.079 lượt); ảo giác 15% → 1,45% đo trên bộ 100 cặp của trường. BM25 + vector, xếp hạng lại bằng GPT-4o mini, sinh bằng API OpenAI, có tác tử tính điểm (không mô tả cách tính), chỉ kiểm tra có trích dẫn. (Đã đọc toàn văn 15/11/2026.) | Là bằng chứng cho hướng "RAG giảm ảo giác"; đồ án đo thêm bằng ablation có kiểm soát. | A |
| 12 | Một số báo trong nước về chatbot tư vấn học vụ: mô hình RAG + HITL (Tạp chí Quản lý Nhà nước); chatbot tư vấn học vụ Đại học Thủ đô Hà Nội (VJOL, 2025); ChatCVHT (PTIT, VJOL, 2026) | 2025 đến 2026 | Chatbot tư vấn sinh viên bằng RAG; ChatCVHT dùng truy xuất ngữ nghĩa với định tuyến chủ đề trên 748 cặp hỏi đáp. | Cần mở bài gốc để lấy tác giả, thiết lập và kết quả. | B |

## 3. Tính toán chính xác, ảo giác và kiểm chứng

| # | Công trình | Năm | Họ làm gì | Liên hệ | Mức |
|---|---|---|---|---|---|
| 13 | Gao và cs., [*PAL: Program-aided Language Models*](https://arxiv.org/abs/2211.10435), ICML 2023 | 2022 | LLM chuyển bài toán thành chương trình, trình thông dịch Python tính ra đáp án; thử trên 13 bài toán suy luận số học, ký hiệu, thuật toán. | Cùng ý tưởng giao phép tính cho bộ thực thi tất định. Khác: đồ án dùng bộ luật viết tay từ quy chế (mô-đun suy luận dựa trên luật), không để LLM sinh mã, và đối chiếu kết luận của LLM với kết quả của luật. | A |
| 14 | Ji và cs., [*Survey of Hallucination in Natural Language Generation*](https://arxiv.org/abs/2202.03629), ACM Computing Surveys 2023 | 2023 | Tổng quan ảo giác, thước đo, cách giảm thiểu, và ảo giác trong hỏi đáp sinh. | Khung khái niệm cho chỉ số tỷ lệ trích dẫn ảo và bước kiểm chứng kết luận bằng luật. | A |

## 3b. RAG tự hiệu chỉnh, viết lại truy vấn và tự kiểm chứng

Thêm ngày 07/11/2026; đã mở trang tóm tắt arXiv (mục 20 đã đọc thêm bản HTML để lấy chi tiết bộ đánh giá).

| # | Công trình | Năm | Họ làm gì | Liên hệ | Mức |
|---|---|---|---|---|---|
| 20 | Yan và cs., [*Corrective Retrieval Augmented Generation*](https://arxiv.org/abs/2401.15884) (CRAG) | 2024 | Bộ đánh giá truy xuất nhẹ (T5-large tinh chỉnh) chấm tài liệu truy xuất; theo độ tin cậy mà chọn một trong ba hành động: Correct thì tinh lọc tài liệu (phân rã rồi tái hợp), Incorrect thì bỏ tài liệu và tìm kiếm web, Ambiguous thì kết hợp cả hai. | Cơ sở của bộ đánh giá truy xuất (L6). Khác: đồ án dùng LLM được nhắc thay cho T5 tinh chỉnh, viết lại truy vấn và truy xuất lại trong kho quy chế thay cho tìm kiếm web, không phân rã tài liệu. | A |
| 21 | Asai và cs., [*Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection*](https://arxiv.org/abs/2310.11511) | 2023 | Huấn luyện một mô hình vừa truy xuất khi cần vừa sinh "reflection token" để tự phê bình đoạn truy xuất và câu trả lời. | Cùng mục tiêu tự kiểm chứng; đồ án không huấn luyện, chỉ dùng prompt. | A |
| 22 | Madaan và cs., [*Self-Refine: Iterative Refinement with Self-Feedback*](https://arxiv.org/abs/2303.17651) | 2023 | Cùng một LLM sinh bản nháp, tự nhận xét rồi sửa lặp lại, không cần huấn luyện thêm. | Gần nhất với bước tự kiểm chứng (L7): nhận xét rồi sinh lại, đồ án giới hạn một vòng và đối chiếu với văn bản truy xuất. | A |
| 23 | Dhuliawala và cs., [*Chain-of-Verification Reduces Hallucination in Large Language Models*](https://arxiv.org/abs/2309.11495) | 2023 | Sinh bản nháp, lập các câu hỏi kiểm chứng, trả lời độc lập với bản nháp, rồi viết câu trả lời cuối. | Hướng khác để giảm ảo giác bằng kiểm chứng sau sinh; có thể dùng làm điểm so sánh khi viết. | A |
| 24 | Ma và cs., [*Query Rewriting for Retrieval-Augmented Large Language Models*](https://arxiv.org/abs/2305.14283), EMNLP 2023 | 2023 | LLM viết lại truy vấn trước khi truy xuất; sau đó huấn luyện bộ viết lại nhỏ bằng học tăng cường theo phản hồi của LLM đọc. | Cơ sở của bước viết lại truy vấn khi không đủ căn cứ; đồ án chỉ dùng LLM viết lại, không huấn luyện. | A |

## 4. Mô hình và huấn luyện

| # | Công trình | Năm | Nội dung | Liên hệ | Mức |
|---|---|---|---|---|---|
| 15 | Qwen Team, [*Qwen2.5 Technical Report*](https://arxiv.org/abs/2412.15115) | 2024 | Họ mô hình 0,5B đến 72B; tiền huấn luyện 18 nghìn tỉ token; hậu huấn luyện SFT và học tăng cường. | Mô hình nền của đồ án (7B, và 3B dự kiến). | A |
| 16 | Dettmers và cs., [*QLoRA*](https://arxiv.org/abs/2305.14314), NeurIPS 2023 | 2023 | Tinh chỉnh bộ điều hợp LoRA trên mô hình lượng tử hóa 4 bit (NF4, double quantization, paged optimizers). | Phương pháp fine-tune của đồ án. | A |
| 17 | Nguyen và cs., [*PhoGPT: Generative Pre-training for Vietnamese*](https://arxiv.org/abs/2311.02945) | 2023 | Mô hình 4B (bản v3) huấn luyện từ đầu trên khoảng 102 tỉ token tiếng Việt, ngữ cảnh 8192, có bản chat. | Ứng viên mô hình thứ hai để so sánh (thầy yêu cầu nhiều mô hình). Chưa thử trên đồ án. | A |

## 5. Đánh giá

| # | Công trình | Năm | Nội dung | Liên hệ | Mức |
|---|---|---|---|---|---|
| 18 | Es và cs., [*Ragas*](https://arxiv.org/abs/2309.15217), EACL 2024 (demo) | 2023 | Đánh giá RAG không cần đáp án chuẩn: chất lượng truy xuất, độ trung thực, chất lượng sinh. | Tham chiếu cho nhóm chỉ số truy xuất và trung thực; đồ án dùng đáp án chuẩn có trích dẫn nên đo thêm độ đúng. | A |
| 19 | Zheng và cs., [*Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena*](https://arxiv.org/abs/2306.05685), NeurIPS 2023 | 2023 | Dùng LLM mạnh làm giám khảo; phân tích thiên lệch vị trí, độ dài, tự ưu ái. | Cơ sở của judge trong `src/evaluation/judge.py` và việc đo κ với người chấm. | A |

## 6. Bộ dữ liệu liên quan (tiếng Việt)

| Bộ dữ liệu | Nội dung | Phù hợp thế nào | Lưu ý |
|---|---|---|---|
| **UIT-ViQuAD 2.0** ([VLSP 2021 ViMRC](https://arxiv.org/abs/2203.11400)) | Đọc hiểu tiếng Việt kiểu trích đoạn; thêm hơn 12 nghìn câu không có đáp án trên cùng đoạn văn. Bài phân tích sau đó ([arXiv 2303.13355](https://arxiv.org/abs/2303.13355)) cho rằng câu không đáp án chưa đủ khó. | Có thể dùng thử khả năng **từ chối khi ngữ cảnh không có đáp án** của khâu sinh, với ngữ cảnh cho sẵn. Không đo được truy xuất của đồ án. | Dạng trích đoạn, khác bài toán sinh có trích dẫn. |
| **ALQAC 2023** ([trang cuộc thi](https://sites.google.com/view/ALQAC2023)) | Bộ dữ liệu hỏi đáp pháp luật tiếng Việt gán nhãn tay: nhiệm vụ 1 truy xuất điều luật, nhiệm vụ 2 hỏi đáp (đúng/sai, trắc nghiệm, tự luận). | Gần nhất về bản chất (truy xuất điều khoản rồi trả lời); phù hợp kiểm tra tính tổng quát của truy xuất hybrid + sinh sang miền khác. | Trang không nêu quy mô, giấy phép hay cách tải (chỉ liên kết nộp bài lên eval.ai). **Cần liên hệ ban tổ chức** trước khi dựa vào. |
| **Zalo AI Challenge 2021: Legal Text Retrieval** | Truy xuất văn bản pháp luật. Theo thẻ mô hình BKAI, 80% tập huấn luyện của bộ này đã được dùng để huấn luyện `vietnamese-bi-encoder`. | **Không nên** dùng để đánh giá truy xuất của đồ án nếu giữ embedding BKAI: có nguy cơ rò rỉ dữ liệu huấn luyện. | Chưa mở trang gốc của cuộc thi. |

## 7. Khoảng trống nghiên cứu (nháp, cần kiểm lại trước khi viết)

Trong số các bài đã xem, các hệ thống chatbot quy chế/tuyển sinh (REBot, URAG, MARAUS) tập trung vào truy xuất và sinh. Chưa thấy bài nào (trong phạm vi tìm kiếm này) kết hợp đồng thời:
1. bộ luật tính toán tất định cho câu hỏi có số liệu (ngưỡng hạ bậc, cảnh báo, học bổng) làm nguồn sự thật cho phần số học,
2. bước kiểm chứng kết luận bằng luật sau khi sinh và đo tỉ lệ can thiệp của nó,
3. bộ test câu hỏi thật của sinh viên độc lập với dữ liệu huấn luyện, cùng ablation từng thành phần.

**Không khẳng định "chưa ai làm" trong báo cáo** khi chưa tìm kỹ hơn (Google Scholar, ACL Anthology, các hội nghị trong nước như FAIR, KSE, VLSP); chỉ nên viết "theo hiểu biết của chúng tôi" kèm phạm vi đã khảo sát.

## 8. Việc cần làm tiếp
- Mở và đọc bài gốc của các mục mức **B**; bổ sung tác giả đầy đủ và thiết lập thực nghiệm.
- Tìm thêm 3 đến 5 công trình: hỏi đáp có số liệu/bảng, kiểm chứng sự thật cho RAG (đã thêm CRAG, Self-RAG, Self-Refine, Chain-of-Verification ở mục 3b; còn fact verification), chunking cho văn bản pháp quy, OCR văn bản scan tiếng Việt.
- Hỏi thầy về việc dùng ALQAC 2023 (và liên hệ ban tổ chức để lấy dữ liệu hợp lệ).
