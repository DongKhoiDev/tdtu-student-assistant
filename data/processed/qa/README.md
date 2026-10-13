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

# TDTU Student Assistant QA Dataset

Bộ dữ liệu hỏi đáp (1.500 cặp câu hỏi - câu trả lời) về **Quy chế Đào tạo và Công tác Sinh viên Trường Đại học Tôn Đức Thắng (TDTU)**. Bộ dữ liệu được xây dựng để phục vụ huấn luyện (Supervised Fine-Tuning) và đánh giá đối sánh hệ sinh thái RAG (Retrieval-Augmented Generation).

- **GitHub Repository**: [DongKhoiDev/tdtu-student-assistant](https://github.com/DongKhoiDev/tdtu-student-assistant)
- **Tác giả**: Trần Nhựt Đông Khởi ([DongKhoiDev](https://github.com/DongKhoiDev))

---

## 📊 Cấu trúc tập dữ liệu (Dataset Structure)

| Tập (Split) | Số lượng mẫu | Mô tả |
| :--- | :--- | :--- |
| **`train`** | 1.050 | Dùng cho fine-tuning LoRA mô hình ngôn ngữ lớn |
| **`validation`** | 225 | Đánh giá quá trình huấn luyện và điều chỉnh siêu tham số |
| **`test`** | 225 | Đánh giá kiểm thử độc lập đối sánh 4 cấu hình RAG |
| **`tdtu_student_qa_1500.jsonl`** | 1.500 | Toàn bộ tập dữ liệu gốc kèm phân loại chủ đề |
| **`seed_qa.jsonl`** | 20 | Mẫu kiểm thử ban đầu |

### Các trường dữ liệu (Fields):
- `id`: Mã định danh duy nhất của câu hỏi.
- `category`: Nhóm quy chế (học bổng, học vụ, rèn luyện, chuẩn đầu ra...).
- `question`: Câu hỏi thực tế của sinh viên.
- `answer`: Câu trả lời chuẩn xác dựa trên văn bản quy chế.
- `source`: Tên tài liệu/văn bản quy chế gốc (VD: *Hướng dẫn học bổng, khen thưởng...*).
- `article`: Điều khoản liên quan trong văn bản.
- `gold_chunk_ids`: Danh sách ID các đoạn văn bản (chunks) chứa thông tin đối chiếu chuẩn (Ground Truth).

---

## 💻 Cách tải và sử dụng (Usage)

Sử dụng thư viện `datasets` của Hugging Face:

```python
from datasets import load_dataset

# Tải toàn bộ dataset (train, validation, test)
dataset = load_dataset("decoyy/tdtu-student-qa")

print(dataset["train"][0])
```
