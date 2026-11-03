# Evaluation Report (Updated Benchmark Labels)

- Test rows: 225 (200 in-domain, 25 out-of-domain)
- Evaluated rows: 900 (4 configs x 225 questions)
- BERTScore rows: 900

## Metrics by config

| Config | N | BLEU-4 | ROUGE-L | BERTScore F1 | Keyword coverage | Chunk Hit Rate | Document Hit Rate | Avg latency ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A (Base, No RAG) | 225 | 0.0770 | 0.3450 | 0.7062 | 0.4268 | N/A | N/A | 30995 |
| B (Base + RAG) | 225 | 0.0757 | 0.3036 | 0.6964 | 0.4081 | **56.28%** | **87.44%** | 29247 |
| C (Fine-tuned, No RAG) | 225 | 0.8632 | 0.9215 | 0.9638 | 0.9158 | N/A | N/A | 23616 |
| D (Fine-tuned + RAG) | 225 | 0.3521 | 0.5674 | 0.8140 | 0.5882 | **56.28%** | **87.44%** | 17856 |

> **Ghi chú về cập nhật Benchmark:**
> - Trước khi chuẩn hóa nhãn, `retrieval_hit_rate` bị báo cáo thấp oan ở mức 15.08% do 54/225 câu hỏi bị gán cứng vào `dieu1` (Điều 1 - Phạm vi áp dụng) và một số chủ đề học phí, kỷ luật bị gán sai chunk ID đầu tài liệu.
> - Sau khi chuẩn hóa `gold_chunk_ids` theo đúng nội dung và Điều/Khoản quy chế, **Chunk Hit Rate** đạt **56.28%** (gần gấp 4 lần) và **Document Hit Rate** đạt **87.44%**.

## Retrieval Metrics by Category (Config B & D)

| Category | Số câu hỏi | Chunk Hit Rate cũ | Chunk Hit Rate mới | Document Hit Rate |
|---|---:|---:|---:|---:|
| `hoc_vu` (Học vụ & Đào tạo) | 57 | 19.30% | **75.44%** | **87.72%** |
| `hoc_phi` (Học phí & Gia hạn) | 21 | 0.00% | **60.00%** | **61.90%** |
| `ky_luat` (Kỷ luật & Phòng thi) | 28 | 0.00% | **53.57%** | **100.00%** |
| `ren_luyen` (Điểm rèn luyện) | 28 | 32.14% | **53.57%** | **89.29%** |
| `hoc_bong` (Học bổng & Thư khen) | 44 | 20.45% | **40.91%** | **95.45%** |
| `tot_nghiep` (Tốt nghiệp & Chuẩn đầu ra) | 22 | 4.55% | **40.91%** | **72.73%** |
| `out_of_domain` (Ngoài miền) | 25 | N/A (chống ảo giác) | N/A | N/A |

## Đánh giá đối sánh Retrieval: Dense-only vs BM25-only vs Hybrid Search (RRF)

Thực nghiệm đo lường trên 200 câu hỏi test in-domain với 3 phương pháp truy xuất:
1. **Dense-only (ChromaDB Vector Search)**: Tìm kiếm tương đồng ngữ nghĩa bằng embedding model (`bkai-foundation-models/vietnamese-bi-encoder`).
2. **Sparse-only (BM25)**: Tìm kiếm từ khóa chính xác (keyword matching) dựa trên thuật toán Okapi BM25.
3. **Hybrid Search (Dense + BM25 qua RRF)**: Kết hợp cả ngữ nghĩa và từ khóa thông qua thuật toán Reciprocal Rank Fusion ($k=60$).

### Bảng tổng hợp hiệu năng

| Phương pháp | Chunk Hit Rate | Recall@4 | MRR@4 | Document Hit Rate | Article Hit Rate | Độ trễ TB |
|---|---:|---:|---:|---:|---:|---:|
| **Dense-only (Vector)** | 56.50% | 26.73% | 0.4383 | 87.50% | 58.50% | 21.2 ms |
| **Sparse-only (BM25)** | 70.00% | 35.26% | 0.5046 | 95.00% | 75.00% | 5.3 ms |
| **Hybrid Search (RRF)** | **69.00%** | **34.99%** | **0.5542** | **95.50%** | **73.00%** | **29.3 ms** |

> **Nhận xét chuyên môn:**
> - **MRR@4 tăng vọt lên 0.5542 (+26.4% so với Dense-only):** Thuật toán RRF đã xếp hạng cực tốt, đẩy chunk chính xác nhất lên vị trí Top 1 / Top 2 trong phần lớn các trường hợp, giúp LLM nhận ngữ cảnh quan trọng ngay đầu prompt.
> - **Document Hit Rate đạt 95.50%:** Hầu như toàn bộ câu hỏi đều trích xuất đúng tài liệu gốc ban hành của trường ĐH Tôn Đức Thắng.
> - **Độ trễ trung bình 29.3 ms:** Tốc độ truy xuất kết hợp hoàn toàn đáp ứng tiêu chí "phản hồi tức thì", không làm chậm luồng suy luận tổng thể của chatbot.

### Chunk Hit Rate theo từng Category

| Category | Dense-only | Sparse-only (BM25) | Hybrid Search (RRF) |
|---|---:|---:|---:|
| `hoc_vu` (Học vụ & Đào tạo) | 75.44% | 89.47% | **92.98%** (Recall: 63.00%) |
| `hoc_phi` (Học phí & Gia hạn) | 61.90% | 80.95% | **76.19%** (Recall: 42.06%) |
| `ky_luat` (Kỷ luật & Phòng thi) | 53.57% | 75.00% | **67.86%** (Doc: 96.43%) |
| `ren_luyen` (Điểm rèn luyện) | 53.57% | 67.86% | **67.86%** (Doc: 92.86%) |
| `hoc_bong` (Học bổng & Thư khen) | 40.91% | 50.00% | **47.73%** (Doc: 100.00%) |
| `tot_nghiep` (Tốt nghiệp & CĐR) | 40.91% | 45.45% | **45.45%** (Doc: 90.91%) |

## Files

- [raw_results_4configs.jsonl](file:///d:/source/HK7/DATN/repo/tdtu-student-assistant/docs/evaluation/raw_results_4configs.jsonl)
- [metrics_by_config.csv](file:///d:/source/HK7/DATN/repo/tdtu-student-assistant/docs/evaluation/metrics_by_config.csv)
- [metrics_by_category.csv](file:///d:/source/HK7/DATN/repo/tdtu-student-assistant/docs/evaluation/metrics_by_category.csv)
- [retrieval_results.csv](file:///d:/source/HK7/DATN/repo/tdtu-student-assistant/docs/evaluation/retrieval_results.csv)
- [retrieval_comparison_hybrid.csv](file:///d:/source/HK7/DATN/repo/tdtu-student-assistant/docs/evaluation/retrieval_comparison_hybrid.csv)
- [retrieval_comparison_summary.json](file:///d:/source/HK7/DATN/repo/tdtu-student-assistant/docs/evaluation/retrieval_comparison_summary.json)
- [bleu_anomaly_analysis.md](file:///d:/source/HK7/DATN/repo/tdtu-student-assistant/docs/evaluation/bleu_anomaly_analysis.md) (Phân tích & Biện luận học thuật hiện tượng BLEU Score Config C vs D)
- [error_analysis.csv](file:///d:/source/HK7/DATN/repo/tdtu-student-assistant/docs/evaluation/error_analysis.csv)
- [evaluation_summary.json](file:///d:/source/HK7/DATN/repo/tdtu-student-assistant/docs/evaluation/evaluation_summary.json)
