# -*- coding: utf-8 -*-
"""Sinh 40 câu hỏi tính toán cho bộ test_v2 -> data/eval/test_v2_calc.jsonl.

Mỗi câu = khuôn câu hỏi (đa dạng cách diễn đạt) x bộ tham số chọn tay (cân bằng kết luận CÓ/KHÔNG).
Đáp án chuẩn được TÍNH ĐỘC LẬP trong file này từ điều khoản quy chế (không gọi Rule Engine để lấy đáp án),
sau đó đối chiếu với Rule Engine: câu nào Rule Engine trích sai tham số hoặc kết luận khác sẽ được liệt kê
(đó là lỗi của Rule Engine, câu vẫn giữ trong bộ test). Trích dẫn (`evidence.quote`) được kiểm tra là đoạn
nguyên văn của chunk trong data/processed/chunks.json.

Chạy: python scripts/generate_calc_questions.py [--no-crosscheck]
"""

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

QD = "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o"
C_WARN = f"{QD}_dieu17_khoan1_1"
C_DOWN = f"{QD}_dieu31_khoan6"
C_RANK = f"{QD}_dieu31_khoan5"
C_BANG1 = f"{QD}_dieu24_khoan1"
C_BANG3 = f"{QD}_dieu26_khoan3"
C_DTB = f"{QD}_dieu27_khoan4"
C_DTBTL = f"{QD}_dieu27_khoan3"
C_DRL = "Quy_ch_nh_gi_k_t_qu_r_n_luy_n_dieu11"

Q_WARN = "điểm trung bình chung học kỳ đạt dưới 2,00 đối với học kỳ đầu của khóa học; đạt dưới 2,50 đối với các học kỳ tiếp theo"
Q_DOWN = "Khối lượng của các môn học phải học lại vượt quá 5% so với tổng số tín chỉ quy định cho toàn chương trình"
Q_DOWN_KL = "Sinh viên đã bị kỷ luật từ mức cảnh cáo trở lên trong thời gian học"
Q_DOWN_STEP = "thứ hạng tốt nghiệp sẽ bị giảm đi một mức"
Q_RANK = "2 Giỏi Từ 8,00 đến cận 9,00 3 Khá Từ 7,00 đến cận 8,00"
Q_BANG1 = "Giỏi từ 8,0 đến cận 9,0 A 3.5 Khá từ 7,0 đến cận 8,0 B 3.0 Trung bình khá từ 6,0 đến cận 7,0 C+ 2.5 Trung bình từ 5,0 đến cận 6,0 C 2.0"
Q_BANG3 = "Bảng 3. Xếp loại học lực"
Q_DTB = "được làm tròn đến 2 chữ số thập phân"
Q_DTBTL = "tính theo điểm chính thức của môn học và trọng số là số tín chỉ của môn học đó"
Q_DRL = "Từ 90 đến 100 điểm: loại xuất sắc; b) Từ 80 đến dưới 90 điểm: loại tốt; c) Từ 65 đến dưới 80 điểm: loại khá; d) Từ 50 đến dưới 65 điểm: loại trung bình"

RANKS10 = [(9.0, "Xuất sắc"), (8.0, "Giỏi"), (7.0, "Khá"), (6.0, "Trung bình khá"), (5.0, "Trung bình"), (4.0, "Yếu"), (0.0, "Kém")]
LETTERS = [(9.0, "A+"), (8.0, "A"), (7.0, "B"), (6.0, "C+"), (5.0, "C"), (4.0, "D+"), (3.0, "D"), (0.0, "F")]
DRL_TIERS = [(90, "xuất sắc"), (80, "tốt"), (65, "khá"), (50, "trung bình"), (35, "yếu"), (0, "kém")]
FALL = {"Xuất sắc": "Giỏi", "Giỏi": "Khá"}


def vn(x, nd=2):
    """Số theo kiểu Việt Nam: dấu phẩy thập phân."""
    return f"{x:.{nd}f}".replace(".", ",")


def pick(table, v):
    return next(name for lo, name in table if v >= lo)


def r2(x):
    return float(f"{x + 1e-9:.2f}")


# ───────────────────────── Hạ bậc tốt nghiệp ─────────────────────────
# (khuôn câu hỏi, tổng TC, TC học lại, ĐTBTL, kỷ luật)
DOWN = [
    ("Em tích lũy 140 tín chỉ, GPA 8.65, học lại 12 tín chỉ. Em có bị hạ bậc tốt nghiệp không?", 140, 12, 8.65, None),
    ("Tổng chương trình của em là 130 tín chỉ, em rớt và học lại 5 tín chỉ, điểm trung bình tích lũy toàn khóa 8.3. Em có bị giảm hạng tốt nghiệp không ạ?", 130, 5, 8.3, None),
    ("Cho em hỏi, em sắp tốt nghiệp, ĐTBTL 9.1, toàn khóa 150 tín chỉ, trong đó học lại 8 tín chỉ thì bằng của em có bị hạ xuống không?", 150, 8, 9.1, None),
    ("em k21, gpa tích lũy 8.8, tổng 145 tc, em có học lại 7 tc. cho em hỏi có bị hạ bằng ko ạ", 145, 7, 8.8, None),
    ("Mình có 135 tín chỉ cả khóa, học lại 6 tín chỉ, GPA 8.5. Mình bị hạ hạng tốt nghiệp không?", 135, 6, 8.5, None),
    ("Em có ĐTB toàn khóa 9.25, chương trình 140 tín chỉ, học lại 3 tín chỉ nhưng bị kỷ luật cảnh cáo. Em có bị giảm loại tốt nghiệp không?", 140, 3, 9.25, "cảnh cáo"),
    ("Em bị khiển trách một lần, GPA 8.4, toàn khóa 138 tín chỉ, em học lại 4 tín chỉ. Hạng tốt nghiệp của em có bị tụt không?", 138, 4, 8.4, "khiển trách"),
    ("Em học lại 9 tín chỉ trên tổng 160 tín chỉ chương trình, điểm trung bình tích lũy 8.1. Em có bị hạ bậc tốt nghiệp không?", 160, 9, 8.1, None),
    ("GPA toàn khóa của em là 8.95, ngành em 120 tín chỉ, em rớt 1 môn 3 tín chỉ phải học lại. Em có bị hạ một mức tốt nghiệp không ạ?", 120, 3, 8.95, None),
    ("Em đã học lại 4 tín chỉ, tổng tín chỉ toàn khóa 128, GPA 9.4, và có bị kỷ luật cảnh cáo hồi năm 2. Cho em hỏi bằng em xếp loại gì sau khi xét hạ bậc?", 128, 4, 9.4, "cảnh cáo"),
    ("Em có ĐTBTL 7.6, học lại 15 tín chỉ trên tổng 140 tín chỉ. Em có bị hạ bậc tốt nghiệp không?", 140, 15, 7.6, None),
    ("Em chương trình 125 tín chỉ, học lại 10 tín chỉ, GPA 9.0. Có bị hạ loại tốt nghiệp không ạ?", 125, 10, 9.0, None),
]


def make_down(i, q, total, retake, gpa, penalty):
    pct = r2(retake / total * 100)
    limit = round(total * 0.05, 2)
    over = retake / total > 0.05
    disc = penalty == "cảnh cáo"
    initial = pick(RANKS10, gpa)
    applicable = initial in FALL
    downgraded = applicable and (over or disc)
    final = FALL[initial] if downgraded else initial
    parts = [f"Xếp loại ban đầu theo ĐTBTL {vn(gpa)}: {initial} (Bảng 4 Điều 31)."]
    if not applicable:
        ans = (f"Không. Quy định giảm một mức chỉ áp dụng cho sinh viên loại Giỏi và Xuất sắc (Khoản 6 Điều 31); "
               f"ĐTBTL {vn(gpa)} thuộc loại {initial} nên giữ nguyên {initial}, dù tỷ lệ học lại là {vn(pct)}%.")
        conclusion = "KHÔNG bị hạ bậc (không thuộc diện áp dụng)"
    else:
        parts.append(f"Số tín chỉ học lại {retake}/{total} = {vn(pct)}%, ngưỡng tối đa 5% = {vn(limit)} tín chỉ"
                     + (": vượt ngưỡng." if over else ": không vượt ngưỡng."))
        if penalty:
            parts.append("Bị kỷ luật " + penalty + (": thuộc diện giảm một mức (từ mức cảnh cáo trở lên)." if disc else ": chưa tới mức cảnh cáo nên không ảnh hưởng."))
        if downgraded:
            lydo = []
            if over:
                lydo.append("học lại vượt quá 5% tổng số tín chỉ")
            if disc:
                lydo.append("bị kỷ luật từ mức cảnh cáo trở lên")
            parts.append(f"Kết luận: BỊ hạ một mức ({' và '.join(lydo)}), từ {initial} xuống {final}.")
            conclusion = f"BỊ hạ bậc: {initial} -> {final}"
        else:
            parts.append(f"Kết luận: KHÔNG bị hạ bậc, giữ loại {initial}.")
            conclusion = f"KHÔNG bị hạ bậc, giữ loại {initial}"
        ans = " ".join(parts)
    ev = [(C_DOWN, Q_DOWN_STEP), (C_RANK, Q_RANK)]
    if applicable:
        ev.insert(1, (C_DOWN, Q_DOWN))
    if disc:
        ev.append((C_DOWN, Q_DOWN_KL))
    key = [pct, limit] if applicable else []
    exp = {"rule_type": "graduation_downgrade", "is_downgraded": bool(downgraded), "initial_rank": initial}
    return dict(id=f"calc_down_{i:02d}", group="hạ bậc tốt nghiệp", question=q, reference_answer=ans, evidence=ev,
                key_numbers=key, conclusion=conclusion, expected=exp)


# ───────────────────────── Cảnh báo học vụ ─────────────────────────
# (khuôn câu hỏi, học kỳ, ĐTBHK)
WARN = [
    ("Học kỳ 1 năm nhất em được 1.95 điểm trung bình học kỳ (hệ 4), em có bị cảnh báo học vụ không?", 1, 1.95),
    ("Em mới học xong học kỳ đầu tiên, ĐTBHK là 2.00. Có bị cảnh báo kết quả học tập không ạ?", 1, 2.00),
    ("Học kỳ 2 em được ĐTBHK 2.45 thì có bị cảnh báo học vụ không?", 2, 2.45),
    ("Em đang học kỳ 3, điểm trung bình học kỳ 2.50, em có bị cảnh báo học tập không?", 3, 2.50),
    ("hk4 em được 2.49 hệ 4, có bị cảnh báo hok vụ hok ạ", 4, 2.49),
    ("Kỳ đầu tiên của em đạt 2.10, em có nằm trong diện cảnh báo không?", 1, 2.10),
    ("Học kỳ thứ 5 của em ĐTBHK là 2.80 thì có bị cảnh báo kết quả học tập không ạ?", 5, 2.80),
    ("Học kỳ 6 em chỉ đạt 1.80 điểm trung bình học kỳ, em có bị cảnh báo không?", 6, 1.80),
]


def make_warn(i, q, sem, gpa):
    thr = 2.0 if sem == 1 else 2.5
    warned = gpa < thr
    kind = "học kỳ đầu của khóa học" if sem == 1 else "các học kỳ tiếp theo"
    ans = (f"Ngưỡng cảnh báo cho {kind} là ĐTBHK dưới {vn(thr)} (Điều 17). "
           f"ĐTBHK của em là {vn(gpa)} " + ("< " if warned else ">= ") + f"{vn(thr)}, nên "
           + ("BỊ cảnh báo kết quả học tập." if warned else "KHÔNG bị cảnh báo kết quả học tập (theo tiêu chí điểm trung bình học kỳ)."))
    keys = [thr]
    # Điểm a Khoản 1 Điều 17 còn cảnh báo khi ĐTBHK dưới 3,00 ở 2 học kỳ liên tiếp: chỉ có một học kỳ thì kết luận có điều kiện
    if sem > 1 and not warned and gpa < 3.0:
        ans += (" Tuy nhiên, quy chế còn cảnh báo khi ĐTBHK dưới 3,00 ở 2 học kỳ liên tiếp: nếu học kỳ trước đó của em "
                "cũng dưới 3,00 thì em BỊ cảnh báo.")
        keys = [thr, 3.0]
    exp = {"rule_type": "academic_warning", "is_warned": warned}
    return dict(id=f"calc_warn_{i:02d}", group="cảnh báo học vụ", question=q, reference_answer=ans,
                evidence=[(C_WARN, Q_WARN)], key_numbers=keys,
                conclusion="BỊ cảnh báo" if warned else "KHÔNG bị cảnh báo", expected=exp)


# ───────────────────────── Tính ĐTB học kỳ ─────────────────────────
# (khuôn câu hỏi, [(môn, tín chỉ, điểm)])
GPA = [
    ("Học kỳ này em học Toán 3 tín chỉ điểm 8.5, Lý 2 tín chỉ điểm 7, Anh văn 3 tín chỉ điểm 9. Tính giúp em điểm trung bình học kỳ", [("Toán", 3, 8.5), ("Lý", 2, 7.0), ("Anh văn", 3, 9.0)]),
    ("Em học Giải tích 4 tín chỉ được 6.5 điểm, Vật lý 3 tín chỉ được 7.5 điểm, Lập trình 4 tín chỉ được 9.0 điểm. ĐTBHK của em là bao nhiêu và xếp loại gì?", [("Giải tích", 4, 6.5), ("Vật lý", 3, 7.5), ("Lập trình", 4, 9.0)]),
    ("Kỳ này em đăng ký 4 môn: Kinh tế vi mô 3 tc điểm 5.5, Marketing 3 tc điểm 6.0, Kế toán 3 tc điểm 4.5, Pháp luật 2 tc điểm 8.0. Tính điểm trung bình học kỳ giúp em", [("Kinh tế vi mô", 3, 5.5), ("Marketing", 3, 6.0), ("Kế toán", 3, 4.5), ("Pháp luật", 2, 8.0)]),
    ("Em có 2 môn: Cấu trúc dữ liệu 4 tín chỉ điểm 9.5 và Triết học 3 tín chỉ điểm 9.0. Điểm trung bình học kỳ của em bao nhiêu?", [("Cấu trúc dữ liệu", 4, 9.5), ("Triết học", 3, 9.0)]),
    ("Học kỳ vừa rồi: Hóa đại cương 3 tín chỉ 7.0, Thí nghiệm hóa 1 tín chỉ 8.0, Anh văn 2 3 tín chỉ 6.2. Cho em hỏi ĐTBHK và học lực", [("Hóa đại cương", 3, 7.0), ("Thí nghiệm hóa", 1, 8.0), ("Anh văn 2", 3, 6.2)]),
    ("Tính ĐTBHK giúp em: Xác suất 3 tín chỉ điểm 3.5, Đại số 3 tín chỉ điểm 6.0, Tin học 2 tín chỉ điểm 8.5", [("Xác suất", 3, 3.5), ("Đại số", 3, 6.0), ("Tin học", 2, 8.5)]),
    ("Em học 5 tín chỉ môn Cơ sở dữ liệu được 7.8, 3 tín chỉ môn Mạng máy tính được 8.4, 2 tín chỉ môn Thể dục không tính. Điểm trung bình học kỳ của em là bao nhiêu nếu chỉ tính hai môn đầu?", [("Cơ sở dữ liệu", 5, 7.8), ("Mạng máy tính", 3, 8.4)]),
    ("Em học 3 môn 3 tín chỉ mỗi môn, điểm lần lượt 8.0, 7.0 và 5.0. ĐTB học kỳ của em là bao nhiêu?", [("Môn 1", 3, 8.0), ("Môn 2", 3, 7.0), ("Môn 3", 3, 5.0)]),
]


def make_gpa(i, q, courses):
    tc = sum(c for _, c, _ in courses)
    tong = sum(c * g for _, c, g in courses)
    gpa = r2(tong / tc)
    rank = pick(RANKS10, gpa)
    ct = " + ".join(f"{c}×{vn(g, 1)}" for _, c, g in courses)
    ans = (f"ĐTBHK = ({ct}) / {tc} = {vn(tong, 1)} / {tc} = {vn(gpa)} (làm tròn 2 chữ số thập phân, Khoản 4 Điều 27). "
           f"Theo Bảng 3 Điều 26, xếp loại học lực: {rank}.")
    exp = {"rule_type": "gpa_calculation", "gpa_10": gpa, "rank_10": rank}
    return dict(id=f"calc_gpa_{i:02d}", group="tính điểm trung bình", question=q, reference_answer=ans,
                evidence=[(C_DTB, Q_DTB), (C_BANG3, Q_BANG3)], key_numbers=[gpa],
                conclusion=f"ĐTBHK {vn(gpa)}, học lực {rank}", expected=exp)


# ───────────────────────── Dự báo ĐTB tích lũy ─────────────────────────
# (khuôn câu hỏi, ĐTBTL hiện tại, TC đã tích lũy, TC môn mới, điểm môn mới, mục tiêu)
PROJ = [
    ("Em tích lũy 100 tín chỉ, điểm trung bình tích lũy 7.80. Học kỳ này em học thêm 20 tín chỉ, nếu được trung bình 9.0 thì ĐTBTL có lên 8.0 không?", 7.80, 100, 20, 9.0, 8.0),
    ("ĐTBTL của em hiện giờ 6.89 với 147 tín chỉ. Em vừa xong môn 5 tín chỉ được 8.0, điểm tích lũy mới là bao nhiêu và có lên 7.0 được không ạ?", 6.89, 147, 5, 8.0, 7.0),
    ("Em có 60 tín chỉ tích lũy, ĐTB 8.20. Kỳ tới em học 15 tín chỉ, nếu chỉ đạt 7.0 thì ĐTBTL còn giữ được trên 8.0 không?", 8.20, 60, 15, 7.0, 8.0),
    ("Mình đang 7.97 với 120 tín chỉ, còn 12 tín chỉ cuối. Nếu 12 tín chỉ này được 9.5 thì có đạt 8.0 để tốt nghiệp loại Giỏi không?", 7.97, 120, 12, 9.5, 8.0),
    ("Em tích lũy 90 tín chỉ, điểm tích lũy 6.5. Kỳ này em học 18 tín chỉ và được 8.5. ĐTBTL mới là bao nhiêu, có đạt 7.0 không?", 6.5, 90, 18, 8.5, 7.0),
    ("Em đạt ĐTBTL 8.50 sau 110 tín chỉ. Nếu 30 tín chỉ cuối chỉ được 6.0 thì cuối khóa ĐTBTL có còn từ 8.0 không?", 8.50, 110, 30, 6.0, 8.0),
]


def make_proj(i, q, cur, cur_tc, new_tc, new_gr, target):
    new = r2((cur * cur_tc + new_gr * new_tc) / (cur_tc + new_tc))
    ok = new >= target
    ans = (f"ĐTBTL mới = ({vn(cur)}×{cur_tc} + {vn(new_gr, 1)}×{new_tc}) / ({cur_tc}+{new_tc}) = {vn(new)} "
           f"(trọng số là số tín chỉ, làm tròn 2 chữ số thập phân, Khoản 3 và 4 Điều 27). "
           f"So với mục tiêu {vn(target, 1)}: " + ("ĐẠT." if ok else "CHƯA đạt."))
    exp = {"rule_type": "gpa_projection", "new_gpa": new, "reaches_target": ok}
    return dict(id=f"calc_proj_{i:02d}", group="dự báo điểm tích lũy", question=q, reference_answer=ans,
                evidence=[(C_DTBTL, Q_DTBTL), (C_DTB, Q_DTB)], key_numbers=[new],
                conclusion=f"ĐTBTL mới {vn(new)}, " + ("đạt" if ok else "chưa đạt") + f" mục tiêu {vn(target, 1)}", expected=exp)


# ───────────────────────── Quy đổi điểm chữ ─────────────────────────
CONV = [
    ("Điểm 8.2 là điểm chữ gì?", 8.2),
    ("Môn này em được 6.5, quy ra điểm chữ là gì và có đạt không?", 6.5),
    ("Em được 4.5 điểm môn Giải tích 2, đổi ra điểm chữ thì là gì, có phải học lại không?", 4.5),
    ("Điểm tổng kết 9.3 thì tương ứng điểm chữ nào, xếp loại gì ạ?", 9.3),
]


def make_conv(i, q, g):
    letter = pick(LETTERS, g)
    rank = pick(RANKS10, g) if g >= 4 else "Kém"
    passed = g >= 5.0
    nhom = {"D+": "Yếu", "D": "Kém", "F": "Kém"}.get(letter, rank)
    ans = (f"Điểm {vn(g, 1)} (thang 10) tương ứng điểm chữ {letter}, xếp loại {nhom} (Bảng 1 Điều 24). "
           + ("Đây là điểm đạt (được tích lũy)." if passed else "Đây là điểm không đạt, không được tích lũy, sinh viên phải học lại hoặc học cải thiện theo quy định."))
    exp = {"rule_type": "grade_conversion", "letter": letter, "passed": passed}
    return dict(id=f"calc_conv_{i:02d}", group="quy đổi điểm", question=q, reference_answer=ans,
                evidence=[(C_BANG1, Q_BANG1)], key_numbers=[],
                conclusion=f"Điểm chữ {letter}, " + ("đạt" if passed else "không đạt"), expected=exp)


# ───────────────────────── Phân loại điểm rèn luyện ─────────────────────────
DRL = [
    ("Điểm rèn luyện của em là 85 thì xếp loại gì?", 85),
    ("Học kỳ này em được 62 điểm rèn luyện, xếp loại gì ạ?", 62),
]


def make_drl(i, q, d):
    c = pick(DRL_TIERS, d)
    ans = f"Điểm rèn luyện {d} thuộc loại {c} (Điều 11 Quy chế đánh giá kết quả rèn luyện)."
    exp = {"rule_type": "drl_classification", "classification": c}
    return dict(id=f"calc_drl_{i:02d}", group="điểm rèn luyện", question=q, reference_answer=ans,
                evidence=[(C_DRL, Q_DRL)], key_numbers=[], conclusion=f"Loại {c}", expected=exp)


def build():
    items = []
    for i, a in enumerate(DOWN, 1):
        items.append(make_down(i, *a))
    for i, a in enumerate(WARN, 1):
        items.append(make_warn(i, *a))
    for i, a in enumerate(GPA, 1):
        items.append(make_gpa(i, *a))
    for i, a in enumerate(PROJ, 1):
        items.append(make_proj(i, *a))
    for i, a in enumerate(CONV, 1):
        items.append(make_conv(i, *a))
    for i, a in enumerate(DRL, 1):
        items.append(make_drl(i, *a))
    return items


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def check_quotes(items):
    chunks = {c["chunk_id"]: norm(c["text"]) for c in json.load(open(ROOT / "data/processed/chunks.json", encoding="utf-8"))}
    bad = []
    for it in items:
        for cid, quote in it["evidence"]:
            if cid not in chunks:
                bad.append((it["id"], cid, "chunk không tồn tại"))
            elif norm(quote) not in chunks[cid]:
                bad.append((it["id"], cid, "trích dẫn không nằm trong chunk: " + quote[:60]))
    return bad


def crosscheck(items):
    """Đối chiếu với Rule Engine; trả về danh sách câu lệch (không dùng để sinh đáp án)."""
    from src.rules.rule_engine import detect_calculation_intent, evaluate
    diffs = []
    for it in items:
        e = it["expected"]
        intent = detect_calculation_intent(it["question"])
        if not intent or intent.get("rule_type") != e["rule_type"]:
            diffs.append((it["id"], f"nhận diện {intent and intent.get('rule_type')} thay vì {e['rule_type']}"))
            continue
        res = evaluate(intent) or {}
        for k, v in e.items():
            if k == "rule_type":
                continue
            got = res.get(k)
            if isinstance(v, float):
                if got is None or abs(got - v) > 0.011:
                    diffs.append((it["id"], f"{k}: Rule Engine {got} khác chuẩn {v}"))
            elif (got.lower() if isinstance(got, str) else got) != (v.lower() if isinstance(v, str) else v):
                diffs.append((it["id"], f"{k}: Rule Engine {got!r} khác chuẩn {v!r}"))
    return diffs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-crosscheck", action="store_true")
    ap.add_argument("--out", default=str(ROOT / "data/eval/test_v2_calc.jsonl"))
    args = ap.parse_args()

    items = build()
    bad = check_quotes(items)
    if bad:
        for b in bad:
            print("LỖI TRÍCH DẪN", *b)
        return 1
    out = []
    for it in items:
        out.append({
            "id": it["id"], "source": "sinh tự động từ khuôn câu hỏi + tham số chọn tay; đáp án tính độc lập",
            "group": it["group"], "type": "tính toán", "question": it["question"],
            "reference_answer": it["reference_answer"],
            "evidence": [{"chunk_id": c, "quote": q} for c, q in it["evidence"]],
            "should_refuse": False, "reviewed_by_user": True, "reviewer_note": "người dùng duyệt 2026-10-25",
            "key_numbers": it["key_numbers"], "conclusion": it["conclusion"],
        })
    path = Path(args.out)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for o in out:
            f.write(json.dumps(o, ensure_ascii=False) + "\n")
    by = {}
    for o in out:
        by[o["group"]] = by.get(o["group"], 0) + 1
    print(f"{len(out)} câu -> {path}\n  theo nhóm: {by}")
    pos = sum(1 for o in out if o["conclusion"].startswith(("BỊ", "ĐTBTL mới")) and "KHÔNG" not in o["conclusion"])
    print(f"  trích dẫn: đã kiểm tra khớp nguyên văn {sum(len(o['evidence']) for o in out)} đoạn")
    if not args.no_crosscheck:
        diffs = crosscheck(items)
        print(f"  đối chiếu Rule Engine: {len(items) - len({d[0] for d in diffs})}/{len(items)} câu khớp hoàn toàn")
        for d in diffs:
            print("   LỆCH", *d)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
