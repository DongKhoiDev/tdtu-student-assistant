# Báo cáo soát nhãn TDTU-Student-QA

- Số câu hỏi: **1500**; số câu trả lời khác nhau: **64**
- Câu trả lời bị gắn cờ mức cao/trung bình: **0**
- Rò rỉ dữ liệu: **64/64** câu trả lời của tập test cũng có trong tập train

## Theo mức độ (mức cao nhất của mỗi câu trả lời)

| Mức | Số câu trả lời |
|---|---|
| cao | 0 |
| trung bình | 0 |
| thấp | 64 |
| không | 0 |

## Theo loại kiểm tra

| Kiểm tra | Mức | Số câu trả lời |
|---|---|---|
| `split_leakage` | thấp | 64 |
| `low_support` | thấp | 6 |

## Cần duyệt (mức cao)

## Cách duyệt
Mở `audit_by_answer.csv` (Excel), với mỗi dòng điền `review_status` = `ok` / `sửa` / `bỏ`,
nếu `sửa` thì ghi câu trả lời đúng vào `corrected_answer` (đối chiếu PDF).
Cờ do script sinh ra chỉ là NGHI VẤN: số liệu hoặc Điều có thể đúng nhưng nằm ở văn bản khác.
