# Đánh giá Rule Engine: trích tham số và kết luận

> Ngày 2026-10-20. Bộ câu hỏi: `tests/data/rule_engine_cases.jsonl` (61 câu) và `tests/data/rule_engine_holdout.jsonl` (15 câu).
> Đáp án **tính tay theo quy chế** (Bảng 1 Điều 24, Bảng 3 Điều 26, Điều 17, Khoản 6 Điều 31, quy định học bổng, xếp loại ĐRL),
> không lấy từ output của engine. Chạy lại: `python scripts/eval_rule_engine.py [--cases <file>]`.

## Thước đo
- **Nhận diện intent**: đúng loại câu hỏi tính toán (hoặc đúng là *không* phải câu hỏi tính toán).
- **Trích tham số**: mọi tham số mong đợi đều đúng (sai số 0,011), không có tham số thừa sai (ví dụ `penalty` khi câu nói "không bị kỷ luật").
- **Kết luận**: kết quả tính đúng (bị/không bị hạ bậc, cảnh báo, loại học bổng, điểm chữ, xếp loại…).
- **Đúng hoàn toàn**: cả ba đều đúng.

## Kết quả

| Bộ câu | Thời điểm | Intent | Tham số | Kết luận | Đúng hoàn toàn |
|---|---|---:|---:|---:|---:|
| Phát triển (60 câu chấm + 1 xfail) | Trước khi sửa | 93,3% | 83,3% | 85,0% | **81,7%** (49/60) |
| Phát triển | Sau khi sửa | 100% | 100% | 100% | 100% (60/60) |
| Kiểm tra độc lập (15 câu, viết sau khi sửa, chạy 1 lần) | Lần chạy đầu | 100% | 80,0% | 93,3% | **80,0%** (12/15) |
| Kiểm tra độc lập | Sau khi sửa 3 lỗi lộ ra | 100% | 100% | 100% | 100% |

**Cách đọc cho báo cáo:** con số đại diện cho khả năng tổng quát hoá là **80% đúng hoàn toàn / 93,3% đúng kết luận**
trên bộ độc lập ở lần chạy đầu. Các dòng "sau khi sửa" chỉ cho thấy lỗi đã được khắc phục; vì code đã được chỉnh theo
chính các câu đó nên chúng **không còn là phép đo độc lập**. Đánh giá cuối cùng dùng bộ `test_v2` viết tay (P3).

## Các lỗi đã sửa

| Lỗi | Ví dụ | Hệ quả trước khi sửa |
|---|---|---|
| Không nhận từ đồng nghĩa | "rớt 4 tín", "hạ bằng", "xuống hạng" | Không nhận ra câu hỏi hạ bậc |
| Không nhân "N môn × M tín" | "4 môn (mỗi môn 3 tín)" | Lấy 3 thay vì 12 tín chỉ → **sai kết luận** (8,57% bị hạ bậc thành 2,14% không bị) |
| Lấy nhầm số liệu của người khác | "Bạn em GPA 8.65 còn em 7.2" | Xếp loại Giỏi thay vì Khá |
| "Học kỳ thứ N" hiểu là điểm | "1.15, đây là học kỳ thứ 3" | Coi 3 là điểm kỳ thứ hai → **sai kết luận** (không bị cảnh báo) |
| Không nhận câu hỏi ngầm | "Học kỳ 1 em được 0.9 điểm trung bình thì sao?" | Không tính |
| "Học kỳ 1 năm hai" dùng ngưỡng học kỳ đầu khóa | "Năm hai học kỳ 1 em được 2.3" | Dùng 2,00 thay vì 2,50 → **sai kết luận** |
| Học bổng lấy số xa từ khóa | "8.5 điểm trung bình, rèn luyện 85" | GPA = 85 |
| Số đếm hiểu là điểm | "bị cảnh báo 2 lần liên tiếp" | Tính cảnh báo với điểm 2 |
| "hk" khớp giữa từ "đtb**hk**" | "ĐTBHK 2.0" | Đọc điểm thành **0,0** |
| Phủ định "chưa phải học lại" | | Không nhận 0 tín chỉ học lại |
| "N tín trên M tín" có chữ "tổng" | "học lại tổng 15 tín trên 150 tín" | Tổng tín chỉ = 15 → tỷ lệ 100% |

## Giới hạn đã biết (chưa hỗ trợ)
- **G08**: chiều ngược hệ 4 → điểm chữ ("3.5 hệ 4 là điểm chữ nào") bị hiểu là điểm hệ 10.
- Trích tham số vẫn dựa trên regex. Bộ 75 câu không bao phủ hết cách diễn đạt của sinh viên; vì vậy giao diện nên
  hiện "Hệ thống hiểu: …" (P1.3), và khi tham số mơ hồ thì không nên ép kết luận (P1.4).
