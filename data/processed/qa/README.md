---
language:
- vi
task_categories:
- question-answering
dataset_info:
  features:
    - name: id
      dtype: string
    - name: category
      dtype: string
    - name: question
      dtype: string
    - name: answer
      dtype: string
    - name: source
      dtype: string
    - name: article
      dtype: string
    - name: gold_chunk_ids
      sequence: string
  splits:
    - name: train
      num_examples: 1050
    - name: validation
      num_examples: 225
    - name: test
      num_examples: 225
configs:
  - config_name: default
    data_files:
      - split: train
        path: train.jsonl
      - split: validation
        path: valid.jsonl
      - split: test
        path: test_manual.jsonl
tags:
- rag
- education
- tdtu
- question-answering
- vietnamese
size_categories:
- 1K<n<10K
---

# TDTU Student Assistant QA Dataset (v1 — Synthetic Archive)

Bộ dữ liệu hỏi đáp tổng hợp gồm 1.500 cặp câu hỏi – câu trả lời về Quy chế Đào tạo và Công tác Sinh viên Trường Đại học Tôn Đức Thắng (TDTU), được tạo ở giai đoạn đầu (v1) của đồ án.

> **Lưu ý về thực nghiệm:** Đây là tập dữ liệu tổng hợp bản v1, được lưu lại nhằm phục vụ truy vết quá trình nghiên cứu. Do có trùng lặp giữa tập huấn luyện và kiểm thử ở bản v1, toàn bộ kết quả chính thức của đồ án được đánh giá trên tập kiểm thử độc lập v3 gồm 115 câu hỏi giữ kín (xem [`docs/evaluation/test_v3/README.md`](../../../docs/evaluation/test_v3/README.md)).

- Repository: [DongKhoiDev/tdtu-student-assistant](https://github.com/DongKhoiDev/tdtu-student-assistant)
- Tác giả: Trần Nhựt Đông Khởi, Nguyễn Quốc Bảo

## Cấu trúc tập dữ liệu

| Tập (Split) | Số mẫu | Mô tả |
| :--- | :---: | :--- |
| `train` (`train.jsonl`) | 1.050 | Dữ liệu huấn luyện SFT giai đoạn v1 |
| `validation` (`valid.jsonl`) | 225 | Dữ liệu thẩm định giai đoạn v1 |
| `test` (`test_manual.jsonl`) | 225 | Dữ liệu kiểm thử giai đoạn v1 |
| `tdtu_student_qa_1500.jsonl` | 1.500 | Toàn bộ tập v1 kèm phân loại chủ đề |
| `seed_qa.jsonl` | 20 | Tập mẫu kiểm tra nhanh ban đầu |

### Các trường dữ liệu

- `id`: Mã định danh câu hỏi.
- `category`: Nhóm quy chế (học bổng, học vụ, rèn luyện, chuẩn đầu ra).
- `question`: Nội dung câu hỏi.
- `answer`: Câu trả lời tham chiếu theo văn bản quy chế.
- `source`: Tên văn bản quy chế gốc.
- `article`: Điều, khoản liên quan.
- `gold_chunk_ids`: Danh sách mã đoạn văn bản đối chiếu chuẩn.

## Cách tải dữ liệu

```python
from datasets import load_dataset

dataset = load_dataset("decoyy/tdtu-student-qa")
print(dataset["train"][0])
```
