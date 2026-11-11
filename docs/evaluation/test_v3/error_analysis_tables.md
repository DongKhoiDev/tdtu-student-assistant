# Phân tích lỗi tập kiểm tra giữ kín v3 (sinh tự động bởi `scripts/analyze_errors.py`)

Chỉ ghi `question_id`; nội dung câu hỏi xem trong `data/eval/test_v3.jsonl, test_v2_calc.jsonl` (không commit).

## 1. Lỗi do truy xuất hay do sinh câu trả lời (câu tra cứu + thủ tục, điểm judge 'đúng' 1–5)

| Cấu hình | Chunk chuẩn | Số câu | TB đúng | Phân bố điểm 1–5 | Số câu ≥ 4 |
|---|---|---|---|---|---|
| L7 · + Tự kiểm chứng (đề xuất) | trúng | 54 | 2.63 | 1: 9 · 2: 20 · 3: 13 · 4: 6 · 5: 6 | 12 |
| L7 · + Tự kiểm chứng (đề xuất) | trượt | 11 | 1.91 | 1: 4 · 2: 4 · 3: 3 · 4: 0 · 5: 0 | 0 |
| L7 · + Tự kiểm chứng (đề xuất) · tinh chỉnh | trúng | 55 | 2.91 | 1: 5 · 2: 13 · 3: 23 · 4: 10 · 5: 4 | 14 |
| L7 · + Tự kiểm chứng (đề xuất) · tinh chỉnh | trượt | 10 | 2.20 | 1: 3 · 2: 3 · 3: 3 · 4: 1 · 5: 0 | 1 |

## 2. Dạng lỗi nhận ra bằng luật (số câu trả lời)

| Dạng lỗi | L0 · Chỉ LLM | L5 · + Kiểm chứng bằng luật | L7 · + Tự kiểm chứng (đề xuất) | L0 · Chỉ LLM · tinh chỉnh | L5 · + Kiểm chứng bằng luật · tinh chỉnh | L7 · + Tự kiểm chứng (đề xuất) · tinh chỉnh |
|---|---|---|---|---|---|---|
| Lẫn chữ Trung Quốc | 0/115 | 0/115 | 0/115 | 0/115 | 0/115 | 0/115 |
| Lộ chữ `None` | 0/115 | 0/115 | 0/115 | 0/115 | 0/115 | 0/115 |
| Lộ `[THAM SỐ CHƯA CHẮC CHẮN]` | 0/115 | 0/115 | 3/115 | 0/115 | 0/115 | 0/115 |
| Tra cứu/thủ tục không nêu số Điều | 65/65 | 7/65 | 3/65 | 65/65 | 23/65 | 18/65 |
| Tra cứu có số không có trong ngữ cảnh | – | 5/38 | 1/38 | – | 1/38 | 3/38 |
| Rule Engine kích hoạt ở câu không phải tính toán | 0/73 | 7/73 | 7/73 | 0/73 | 7/73 | 7/73 |

## 3. L7 · + Tự kiểm chứng (đề xuất) và L7 · + Tự kiểm chứng (đề xuất) · tinh chỉnh trên cùng câu hỏi

| Loại câu | Số liệu: L7 hơn | L7-ft hơn | Bằng | Judge: L7 hơn | L7-ft hơn | Bằng |
|---|---|---|---|---|---|---|
| mơ hồ | 0 | 0 | 0 | 0 | 1 | 1 |
| ngoài phạm vi | 0 | 0 | 0 | 0 | 5 | 1 |
| thủ tục | 0 | 0 | 0 | 2 | 7 | 11 |
| tra cứu | 8 | 15 | 21 | 11 | 19 | 15 |
| tính toán | 2 | 3 | 30 | 4 | 4 | 34 |

Câu judge chấm L7 đúng hơn L7-ft (17): `calc_conv_03`, `calc_down_02`, `calc_gpa_05`, `calc_proj_05`, `t3_R110`, `t3_R146`, `t3_R191`, `t3_R278`, `t3_R301`, `t3_R354`, `t3_R401`, `t3_R429`, `t3_R446`, `t3_R703`, `t3_R764`, `t3_R786`, `t3_R885`

## 3b. Từ chối nhầm (câu có đáp án)

| Cấu hình | Số câu | Theo loại câu |
|---|---|---|
| L0 · Chỉ LLM | 6/109 | tra cứu 3, tính toán 2, thủ tục 1 |
| L5 · + Kiểm chứng bằng luật | 19/109 | tra cứu 9, thủ tục 9, tính toán 1 |
| L7 · + Tự kiểm chứng (đề xuất) | 11/109 | tra cứu 8, thủ tục 3 |
| L0 · Chỉ LLM · tinh chỉnh | 15/109 | tính toán 7, tra cứu 5, thủ tục 3 |
| L5 · + Kiểm chứng bằng luật · tinh chỉnh | 24/109 | tra cứu 14, thủ tục 7, mơ hồ 2, tính toán 1 |
| L7 · + Tự kiểm chứng (đề xuất) · tinh chỉnh | 25/109 | thủ tục 12, tra cứu 11, tính toán 1, mơ hồ 1 |

- L7 · + Tự kiểm chứng (đề xuất): `t3_R211`, `t3_R289`, `t3_R429`, `t3_R553`, `t3_R568`, `t3_R656`, `t3_R704`, `t3_R818`, `t3_R820`, `t3_R823`, `t3_R944`
- L7 · + Tự kiểm chứng (đề xuất) · tinh chỉnh: `calc_proj_06`, `t3_R077`, `t3_R137`, `t3_R191`, `t3_R211`, `t3_R249`, `t3_R257`, `t3_R281`, `t3_R335`, `t3_R429`, `t3_R446`, `t3_R553`, `t3_R568`, `t3_R619`, `t3_R704`, `t3_R766`, `t3_R786`, `t3_R794`, `t3_R813`, `t3_R818`, `t3_R820`, `t3_R885`, `t3_R897`, `t3_R929`, `t3_R944`

## 4. Truy xuất trượt (L7 · + Tự kiểm chứng (đề xuất)): 23/115 câu có chunk chuẩn

| Loại | Số câu | question_id |
|---|---|---|
| sai văn bản | 10 | `t3_R024`, `t3_R263`, `t3_R274`, `t3_R371`, `t3_R553`, `t3_R586`, `t3_R704`, `t3_R794`, `t3_R818`, `t3_R820` |
| đúng văn bản, sai Điều | 9 | `calc_down_03`, `calc_down_04`, `calc_down_08`, `calc_drl_02`, `calc_proj_04`, `t3_R009`, `t3_R167`, `t3_R929`, `t3_R944` |
| đúng Điều, sai Khoản/đoạn | 4 | `calc_conv_03`, `calc_gpa_08`, `t3_R568`, `t3_R619` |

## 5. Rule Engine kích hoạt ở câu không phải tính toán (7 câu, L7 · + Tự kiểm chứng (đề xuất))

- Loại luật: gpa_formula 2, scholarship 2, graduation_downgrade 2, grade_conversion 1
- Hành động Guard: keep 7
- question_id: `t3_R301`, `t3_R314`, `t3_R422`, `t3_R429`, `t3_R567`, `t3_R703`, `t3_R861`

