# Phân tích lỗi đánh giá v2 (sinh tự động bởi `scripts/analyze_errors.py`)

Chỉ ghi `question_id`; nội dung câu hỏi xem trong `data/eval/test_v2*.jsonl` (không commit).

## 1. Lỗi do truy xuất hay do sinh câu trả lời (câu tra cứu + thủ tục, điểm judge 'đúng' 1–5)

| Cấu hình | Chunk chuẩn | Số câu | TB đúng | Phân bố điểm 1–5 | Số câu ≥ 4 |
|---|---|---|---|---|---|
| B · Base + RAG | trúng | 45 | 3.09 | 1: 3 · 2: 0 · 3: 34 · 4: 6 · 5: 2 | 8 |
| B · Base + RAG | trượt | 16 | 2.38 | 1: 5 · 2: 0 · 3: 11 · 4: 0 · 5: 0 | 0 |
| D · Fine-tuned + RAG | trúng | 45 | 2.44 | 1: 14 · 2: 0 · 3: 28 · 4: 3 · 5: 0 | 3 |
| D · Fine-tuned + RAG | trượt | 16 | 1.75 | 1: 10 · 2: 0 · 3: 6 · 4: 0 · 5: 0 | 0 |

## 2. Dạng lỗi nhận ra bằng luật (số câu trả lời)

| Dạng lỗi | A · Base, không RAG | B · Base + RAG | C · Fine-tuned, không RAG | D · Fine-tuned + RAG |
|---|---|---|---|---|
| Lẫn chữ Trung Quốc | 5/116 | 3/116 | 6/116 | 5/116 |
| Lộ chữ `None` | 2/116 | 1/116 | 0/116 | 1/116 |
| Lộ `[THAM SỐ CHƯA CHẮC CHẮN]` | 7/116 | 9/116 | 0/116 | 0/116 |
| Tra cứu/thủ tục không nêu số Điều | 52/61 | 10/61 | 38/61 | 14/61 |
| Tra cứu có số không có trong ngữ cảnh | – | 6/42 | – | 5/42 |
| Rule Engine kích hoạt ở câu không phải tính toán | 16/70 | 16/70 | 16/70 | 16/70 |

## 3. B và D trên cùng câu hỏi

| Loại câu | Số liệu: B hơn | D hơn | Bằng | Judge: B hơn | D hơn | Bằng |
|---|---|---|---|---|---|---|
| tra cứu | 19 | 5 | 11 | 22 | 5 | 26 |
| tính toán | 2 | 1 | 34 | 7 | 7 | 32 |

Câu tra cứu B đúng số liệu hơn D (19): `rq_R018`, `rq_R023`, `rq_R042`, `rq_R044`, `rq_R075`, `rq_R098`, `rq_R132`, `rq_R207`, `rq_R269`, `rq_R270`, `rq_R276`, `rq_R284`, `rq_R307`, `rq_R311`, `rq_R316`, `rq_R443`, `rq_R564`, `rq_R843`, `rq_R955`

## 4. Truy xuất trượt (B · Base + RAG): 32/111 câu có chunk chuẩn

| Loại | Số câu | question_id |
|---|---|---|
| đúng văn bản, sai Điều | 17 | `calc_conv_03`, `calc_down_03`, `calc_down_04`, `calc_down_08`, `calc_down_11`, `calc_drl_02`, `calc_proj_04`, `calc_warn_04`, `calc_warn_07`, `calc_warn_08`, `rq_R027`, `rq_R108`, `rq_R130`, `rq_R140`, `rq_R307`, `rq_R452`, `rq_R838` |
| sai văn bản | 8 | `rq_R020`, `rq_R113`, `rq_R126`, `rq_R241`, `rq_R305`, `rq_R313`, `rq_R475`, `rq_R815` |
| đúng Điều, sai Khoản/đoạn | 7 | `calc_gpa_01`, `calc_gpa_08`, `rq_R132`, `rq_R133`, `rq_R142`, `rq_R207`, `rq_R749` |

## 5. Rule Engine kích hoạt ở câu không phải tính toán (16 câu, B · Base + RAG)

- Loại luật: graduation_downgrade 10, scholarship 3, academic_warning 2, gpa_formula 1
- Hành động Guard: keep 16
- question_id: `rq_R111`, `rq_R286`, `rq_R305`, `rq_R310`, `rq_R311`, `rq_R313`, `rq_R315`, `rq_R316`, `rq_R415`, `rq_R426`, `rq_R447`, `rq_R475`, `rq_R498`, `rq_R564`, `rq_R655`, `rq_R843`

## 6. Đặc điểm dữ liệu fine-tune v2

- Mẫu tra cứu: 1062; có phần **Số liệu**: 30; nêu số Điều: 484
- Mẫu tính toán (có khối KẾT QUẢ ĐÃ TÍNH): 260

