# TÓM TẮT

Sinh viên thường hỏi về quy chế học vụ và công tác sinh viên: điều kiện học bổng, cảnh báo học vụ, hạ mức xếp loại tốt nghiệp, quy đổi điểm. Câu trả lời nằm rải rác trong nhiều văn bản, và nhiều câu hỏi đòi hỏi tính toán theo ngưỡng của quy chế. Mô hình ngôn ngữ lớn dùng riêng thường trả lời sai hoặc bịa nội dung cho loại câu hỏi này. Đồ án xây dựng và đánh giá một hệ thống hỏi đáp tăng cường truy xuất (RAG) cho quy chế của Trường Đại học Tôn Đức Thắng, chạy cục bộ với Qwen2.5-7B lượng tử hóa 4-bit.

Hệ thống dùng kho 32 văn bản (953 đoạn). Bộ truy xuất kết hợp BM25 với dense vector bằng RRF, sau đó xếp hạng lại bằng cross-encoder. Bộ đánh giá truy xuất loại đoạn không liên quan trước khi sinh câu trả lời. Với câu có số liệu, mô-đun suy luận dựa trên luật tính kết quả một cách tất định và đối chiếu kết luận của mô hình với kết quả đó. Với câu tra cứu, mô hình tự kiểm chứng câu trả lời theo các đoạn trích. Mô hình được tinh chỉnh theo phương pháp RAFT bằng QLoRA để dùng tài liệu truy xuất và từ chối khi tài liệu không đủ. Dữ liệu đánh giá là 871 câu hỏi thật của sinh viên đã ẩn danh hóa. Tập kiểm thử độc lập (held-out test set) gồm 115 câu (75 câu hỏi thật và 40 câu tính toán) và chỉ được chạy một lần.

Trên tập kiểm thử độc lập, ablation study trên tám cấu hình cho thấy:
- Độ chính xác dữ kiện then chốt tăng từ 34,9% (chỉ dùng mô hình) lên 60,8% (kiến trúc đầy đủ). Mô-đun luật đóng góp mức tăng lớn nhất (+15,5 điểm %, p = 0,002).
- Truy xuất lai và xếp hạng lại tăng recall theo đoạn chuẩn từ 49,6% lên 74,8%.
- Mức tăng do truy xuất và mô-đun luật lặp lại trên Qwen2.5-3B và Llama-3.1-8B.
- Bản tinh chỉnh được giám khảo chấm mù đánh giá cao hơn mô hình nền (3,51 so với 3,25 trên thang 5; p = 0,013). Tỉ lệ câu có nội dung bịa giảm từ 43% xuống 25%, đổi lại tỉ lệ từ chối nhầm tăng từ 9,1% lên 22,2%.

Hệ thống hiện phù hợp làm công cụ tra cứu có trích dẫn để sinh viên kiểm tra lại, chưa thay được cán bộ tư vấn. Toàn bộ mã nguồn, dữ liệu quy chế đã xử lý và kịch bản tái lập thực nghiệm được công bố tại `https://github.com/DongKhoiDev/tdtu-student-assistant`, cùng trọng số tinh chỉnh LoRA tại `https://huggingface.co/decoyy/qwen2.5-7b-tdtu-lora`.

**Từ khóa:** tạo sinh tăng cường truy xuất, mô hình ngôn ngữ lớn, quy chế đại học, suy luận dựa trên luật, tinh chỉnh RAFT, ablation study, tiếng Việt.

---

# ABSTRACT

Students often ask about academic and student-affairs regulations: scholarship eligibility, academic warnings, degree classification downgrades, grade conversion. The answers are spread across many documents, and many questions require calculations against regulatory thresholds. Large language models used on their own often answer such questions incorrectly or invent content. This thesis builds and evaluates a retrieval-augmented generation (RAG) question answering system for the regulations of Ton Duc Thang University. The system runs locally with a 4-bit quantized Qwen2.5-7B.

The system uses a corpus of 32 documents (953 chunks). Retrieval combines BM25 and dense vectors with reciprocal rank fusion, then reranks with a cross-encoder. A retrieval grader removes irrelevant passages before generation. For numeric questions, a rule-based reasoning module computes the result deterministically and checks the model's conclusion against it. For lookup questions, the model verifies its own answer against the retrieved passages. The model is fine-tuned with RAFT using QLoRA, so that it uses retrieved documents and refuses when they are insufficient. The evaluation data consists of 871 anonymized real student questions. The held-out test set has 115 questions (75 real questions and 40 calculation questions) and was run only once.

On the test set, an ablation over eight configurations shows:
- Key-fact accuracy rises from 34.9% (model only) to 60.8% (full architecture). The rule module gives the largest gain (+15.5 percentage points, p = 0.002).
- Hybrid retrieval with reranking raises gold-passage recall from 49.6% to 74.8%.
- The gains from retrieval and the rule module also hold for Qwen2.5-3B and Llama-3.1-8B.
- In blind LLM-judge evaluation, the fine-tuned model scores higher than the base model (3.51 vs. 3.25 on a 5-point scale; p = 0.013). The share of answers with fabricated content falls from 43% to 25%, while the false refusal rate rises from 9.1% to 22.2%.

The system is currently suited as a lookup tool with citations that students can verify. It does not replace student advisors. The source code, processed regulation corpus, and reproducibility scripts are publicly available at `https://github.com/DongKhoiDev/tdtu-student-assistant`, and the fine-tuned LoRA weights are hosted at `https://huggingface.co/decoyy/qwen2.5-7b-tdtu-lora`.

**Keywords:** retrieval-augmented generation, large language models, university regulations, rule-based reasoning, RAFT fine-tuning, ablation study, Vietnamese.
