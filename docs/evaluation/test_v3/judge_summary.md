# Chấm mù bằng LLM làm giám khảo (sinh tự động bởi `scripts/judge_summary.py`)

Nguồn: `data/eval/judged_test_v3.jsonl` (không commit). Thang 1–5; "Bịa thông tin", "Đúng ≥ 4" là tỉ lệ câu; "Từ chối phù hợp" chỉ tính các câu giám khảo xác định là cần từ chối.

## Tất cả câu

| Cấu hình | Số câu | Đúng | Trung thực | Đầy đủ | Bịa thông tin | Đúng ≥ 4 | Từ chối phù hợp |
|---|---|---|---|---|---|---|---|
| L7 | 115 | 3,25 | 3,30 | 2,99 | 43% | 45% | 2/5 |
| L7-ft | 115 | 3,51 | 3,88 | 3,20 | 25% | 51% | 5/6 |
| L7@qwen3b | 115 | 2,90 | 2,92 | 2,76 | 52% | 37% | 1/6 |
| L7@llama8b | 115 | 2,98 | 3,28 | 2,76 | 38% | 40% | 0/4 |

## Câu hỏi thật của sinh viên

| Cấu hình | Số câu | Đúng | Trung thực | Đầy đủ | Bịa thông tin | Đúng ≥ 4 | Từ chối phù hợp |
|---|---|---|---|---|---|---|---|
| L7 | 75 | 2,44 | 2,63 | 2,08 | 61% | 17% | 2/5 |
| L7-ft | 75 | 2,83 | 3,53 | 2,36 | 32% | 25% | 5/6 |
| L7@qwen3b | 75 | 1,99 | 2,28 | 1,79 | 73% | 8% | 1/6 |
| L7@llama8b | 75 | 2,20 | 2,69 | 1,87 | 49% | 16% | 0/4 |

## Câu tính toán

| Cấu hình | Số câu | Đúng | Trung thực | Đầy đủ | Bịa thông tin | Đúng ≥ 4 | Từ chối phù hợp |
|---|---|---|---|---|---|---|---|
| L7 | 40 | 4,78 | 4,58 | 4,70 | 10% | 98% | 0/0 |
| L7-ft | 40 | 4,80 | 4,53 | 4,78 | 12% | 100% | 0/0 |
| L7@qwen3b | 40 | 4,60 | 4,12 | 4,58 | 12% | 90% | 0/0 |
| L7@llama8b | 40 | 4,45 | 4,38 | 4,42 | 18% | 85% | 0/0 |

## So sánh cặp với L7 (điểm "đúng", cùng câu hỏi)

| So sánh | Số câu | Hơn / bằng / kém | Hiệu TB | KTC 95% (bootstrap) | p (sign test) | Hiệu tỉ lệ bịa |
|---|---|---|---|---|---|---|
| L7 → L7-ft | 115 | 36 / 62 / 17 | +0,26 | [0,08; 0,44] | 0,0127 | -18,3 điểm % |
| L7 → L7@qwen3b | 115 | 16 / 58 / 41 | -0,36 | [-0,55; -0,17] | 0,0013 | +8,7 điểm % |
| L7 → L7@llama8b | 115 | 20 / 61 / 34 | -0,27 | [-0,49; -0,05] | 0,0759 | -5,2 điểm % |

## Độ ổn định của giám khảo (lượt gốc so với lượt chấm lặp, cùng mã ẩn khác)

20 lượt lặp: κ có trọng số — đúng 0,96, trung thực 0,92, đầy đủ 0,94; trùng khớp tuyệt đối — đúng 80%, trung thực 65%, đầy đủ 70%.

