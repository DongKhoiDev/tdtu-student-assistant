"""Nhận diện câu hỏi tính toán và trích tham số (điểm, tín chỉ, học kỳ, kỷ luật...) bằng regex.

Đầu vào: câu hỏi tiếng Việt tự nhiên. Đầu ra: `{"rule_type", "params", "raw_question"}` hoặc None.
"""

import re
from typing import Any, Dict, List, Optional, Tuple


_NUM = r"(\d+(?:[.,]\d+)?)"


_CREDIT_UNIT = r"(?:tín chỉ|tín|tc)"


# Chữ đệm được phép nằm giữa từ khóa và con số: "GPA của em là 8.5", "rèn luyện chỉ 82"
_FILLER = r"(?:\s|:|=|của|em|mình|là|đạt|được|chỉ|khoảng|tầm|có|toàn khóa|tích lũy|học kỳ|hk|này|nay|năm nay|hiện tại|hiện giờ|bây giờ|hiện nay|vừa rồi)*"
# Số đi kèm đơn vị này KHÔNG phải điểm: "suốt 4 năm", "24 tuổi", "lần 3"
_NOT_A_SCORE_UNIT = rf"(?:{_CREDIT_UNIT}|năm|tháng|ngày|tuổi|lần|đợt|buổi|môn|tuần|học kỳ|hk)\b"
# Ngưỡng quy định mà người hỏi trích lại, không phải điểm của chính họ: "GPA>7.0", "drl>65", "từ 5 trở lên", "phải đạt 8.0"
_THRESHOLD = re.compile(rf"(?:[<>≥≤]=?\s*|(?:phải|cần)\s+(?:đạt\s+)?(?:trên\s+|từ\s+)?){_NUM}|(?:từ\s+)?{_NUM}\s*(?:điểm\s*)?trở lên")
_PENALTIES = ("buộc thôi học", "đình chỉ", "cảnh cáo", "khiển trách")


def _mask_thresholds(q: str) -> str:
    return _THRESHOLD.sub(" ", q)


def _penalty(q: str) -> Optional[str]:
    """Mức kỷ luật người hỏi bị; bỏ qua khi phủ định ("không bị khiển trách", "không từ khiển trách trở lên")."""
    for pen in _PENALTIES:
        if pen in q and not re.search(
                r'(?:không|chưa|chẳng|ko|k)\s*(?:bị\s*)?(?:xử lý\s*)?(?:kỷ luật\s*)?(?:từ\s*)?(?:mức\s*)?' + re.escape(pen), q):
            return pen
    return None


def _strip_third_party(q: str) -> str:
    """Bỏ phần nói về người khác trong câu so sánh: "bạn em GPA 8.65 còn em 7.2" → "còn em 7.2"."""
    if not re.search(r"\bcòn\s+(?:em|mình|tôi)\b", q):
        return q
    return re.sub(
        r"\b(?:bạn|anh|chị|bạn cùng lớp)\s+(?:của\s+)?(?:em|mình|tôi)\b.*?(?=\bcòn\s+(?:em|mình|tôi)\b)",
        " ", q,
    )


def _normalize_course_credits(q: str) -> str:
    """Quy về tổng số tín chỉ:
    "4 môn (mỗi môn 3 tín)" / "2 môn mỗi môn 4 tín" → "12 tín chỉ" / "8 tín chỉ";
    "3 môn tổng cộng 9 tín" → "9 tín chỉ" (để "tổng cộng" không bị hiểu là tổng tín chỉ CTĐT).
    """
    def _mul(m):
        return f"{int(m.group(1)) * int(m.group(2))} tín chỉ"

    q = re.sub(rf"(\d+)\s*môn\s*\(?\s*,?\s*mỗi\s*môn\s*(\d+)\s*{_CREDIT_UNIT}\s*\)?", _mul, q)
    q = re.sub(rf"\d+\s*môn\s*(?:,\s*)?(?:tổng cộng|tổng|cả thảy|tất cả)\s*(\d+)\s*{_CREDIT_UNIT}", r"\1 tín chỉ", q)
    return q


def _number_near(q: str, keyword: str, lo: float, hi: float, skip: Tuple[float, ...] = ()) -> Optional[float]:
    """Số đứng NGAY cạnh từ khóa (chỉ cách nhau bởi chữ đệm), nằm trong [lo, hi].

    Ưu tiên số đứng sau ("GPA 8.5", "rèn luyện chỉ 82"), rồi số đứng trước ("8.5 điểm trung bình",
    "64 điểm rèn luyện", "9.5 GPA"). Không bắc cầu qua dấu phẩy sang mệnh đề khác.
    Số bị trừ đứng trước không phải điểm: "-5 đrl", "bị trừ 5drl".
    """
    for m in re.finditer(keyword, q):
        after = re.match(rf"{_FILLER}{_NUM}(?!\s*{_NOT_A_SCORE_UNIT})", q[m.end():])
        start = max(0, m.start() - 15)
        before = re.search(rf"{_NUM}\s*(?:điểm\s*)?$", q[start:m.start()])
        if before and re.search(r"(?:trừ|-)\s*$", q[:start + before.start(1)]):
            before = None
        for cand in (after, before):
            if cand:
                v = float(cand.group(1).replace(",", "."))
                if lo <= v <= hi and v not in skip:
                    return v
    return None


def _extract_numbers(text: str) -> List[float]:
    """Trích xuất tất cả số (int và float) từ chuỗi văn bản."""
    matches = re.findall(r'\b(\d+(?:[.,]\d+)?)\b', text)
    results = []
    for m in matches:
        m_clean = m.replace(',', '.')
        try:
            results.append(float(m_clean))
        except ValueError:
            pass
    return results


_TICHLUY = r"tích\s*l\w{1,2}y"


def _detect_gpa_projection(q: str, question: str) -> Optional[Dict[str, Any]]:
    """ĐTBTL sau khi thêm một môn mới: "đang tích lũy 147 tín chỉ, ĐTBTL 6.89, vừa xong môn 5 tín chỉ được 8.0, lên 7 không?".

    Cần đủ 4 dữ kiện: ĐTBTL hiện tại, số tín chỉ đã tích lũy, số tín chỉ và điểm của môn mới. Mục tiêu (tùy chọn): "lên 7".
    """
    if any(kw in q for kw in ("hạ bậc", "học bổng", "cảnh báo", "thôi học", "rèn luyện")):
        return None
    cur_gpa = _number_near(
        q, rf"điểm trung bình {_TICHLUY}|đtbtl|đtb {_TICHLUY}|gpa {_TICHLUY}|điểm {_TICHLUY}|gpa|đtb|điểm trung bình|\bđang", 0, 10)
    if cur_gpa is None:
        return None
    m_cur = re.search(rf"{_TICHLUY}\s*(?:được|đủ)?\s*(\d+)\s*{_CREDIT_UNIT}", q) or re.search(rf"(\d+)\s*{_CREDIT_UNIT}\s*{_TICHLUY}", q)
    if not m_cur:
        # Không nói "tích lũy" nhưng số tín chỉ đứng ngay sau ĐTBTL: "ĐTBTL 6.89 với 147 tín chỉ", "8.50 sau 110 tín chỉ"
        m_cur = re.search(rf"{_NUM}\s*(?:,|với|và|sau|trên|qua)?\s*(\d+)\s*{_CREDIT_UNIT}", q)
        if not m_cur or float(m_cur.group(1).replace(",", ".")) != cur_gpa:
            return None
        cur_credits = float(m_cur.group(2))
    else:
        cur_credits = float(m_cur.group(1))

    new = None
    patterns = (
        # "vừa xong môn TSNN và được 8.0, môn này là 5 tín chỉ"
        (rf"(?:vừa|mới)\s+(?:thực hiện\s+)?(?:xong|thi|học|hoàn thành)[^.\n]{{0,60}}?(?:được|đạt|điểm)\s*{_NUM}[^.\n]{{0,40}}?(\d+)\s*{_CREDIT_UNIT}", "grade_first"),
        # "kỳ này học 15 tín chỉ và đạt 9.0" / "môn TSNN 5 tín chỉ được 8"
        # "học thêm 20 tín chỉ, nếu được trung bình 9.0" / "nếu 12 tín chỉ này được 9.5"
        (rf"(?:học|đăng ký|thêm|nếu|môn[^,.\n]{{0,25}}?)\s*(\d+)\s*{_CREDIT_UNIT}[^.\n]{{0,25}}?(?:được|đạt|điểm)(?:\s*trung bình)?\s*{_NUM}", "credits_first"),
    )
    new_span = None
    for pat, order in patterns:
        for m in re.finditer(pat, q):
            if order == "grade_first":
                grade, credits, g_idx = float(m.group(1).replace(",", ".")), float(m.group(2)), 1
            else:
                credits, grade, g_idx = float(m.group(1)), float(m.group(2).replace(",", ".")), 2
            if credits != cur_credits and 0 < credits <= 30 and 0 <= grade <= 20:
                new, new_span = (credits, grade), m.span(g_idx)
                break
        if new:
            break
    if not new:
        return None

    params: Dict[str, Any] = {
        "current_gpa": cur_gpa, "current_credits": cur_credits,
        "new_credits": new[0], "new_grade": new[1], "raw_question": question,
    }
    tm = re.search(rf"(?:kéo|nâng|đưa|tăng|lên|đạt)[^\n?]{{0,40}}?\blên\s*{_NUM}", q)
    if tm:
        params["target"] = float(tm.group(1).replace(",", "."))
    else:
        # Mục tiêu ở cuối câu hỏi: "có lên 8.0 không", "còn giữ được trên 8.0", "có đạt 7.0 không", "còn từ 8.0"
        # (bỏ số vừa được hiểu là điểm môn mới)
        cands = [c for c in re.finditer(rf"(?:\blên|\bđạt|\btrên|\btừ)\s*{_NUM}(?!\s*(?:{_CREDIT_UNIT}|%))", q)
                 if c.start(1) != new_span[0] and 0 < float(c.group(1).replace(",", ".")) <= 10]
        if cands:
            params["target"] = float(cands[-1].group(1).replace(",", "."))
    pc = re.search(rf"tổng\s+(?:số\s+)?tín(?:\s*chỉ)?\s*(?:{_TICHLUY})?[^\d\n]{{0,15}}(\d+)", q)
    if pc and float(pc.group(1)) != cur_credits:
        params["program_credits"] = float(pc.group(1))
    rc = re.search(rf"còn\s+(?:môn\s+)?(\d+)\s*{_CREDIT_UNIT}", q)
    if rc:
        params["remaining_credits"] = float(rc.group(1))
    return {"rule_type": "gpa_projection", "params": params, "raw_question": question}


def detect_calculation_intent(question: str) -> Optional[Dict[str, Any]]:
    """Phân tích câu hỏi của sinh viên để phát hiện intent tính toán.

    Returns:
        None nếu không phải câu hỏi tính toán.
        Dict với keys:
            - rule_type: "scholarship" | "graduation_downgrade" | "academic_warning" |
                         "grade_conversion" | "gpa_calculation" | "drl_classification"
            - params: Dict chứa các tham số số học đã trích xuất.
            - raw_question: Câu hỏi gốc.
    """
    q = _strip_third_party(question.lower().strip())
    numbers = _extract_numbers(q)

    # --- Nhóm 0.1: Hỏi về công thức tính ĐTBHK / ĐTBTL / GPA (Formula Inquiry) ---
    formula_triggers = [
        "công thức tính điểm trung bình", "công thức tính gpa", "công thức đtb",
        "công thức tính đtb", "cách tính điểm trung bình", "cách tính gpa",
        "công thức tính đtbhk", "công thức tính đtbtl",
        "(∑_{i=1}^n", "∑_{i=1}^n", "∑_{i=1}^", "∑(a_i", "a_i * n_i", "a_i × n_i",
        "công thức tính điểm tích lũy", "công thức tính học kỳ",
    ]
    if any(ft in q for ft in formula_triggers):
        return {
            "rule_type": "gpa_formula",
            "params": {"raw_question": question},
            "raw_question": question,
        }

    # --- Nhóm 0.5 (trước Nhóm 0 vì cùng nhắc "điểm trung bình"/"tín chỉ"): ĐTB tích lũy sau khi thêm môn mới ---
    projection = _detect_gpa_projection(q, question)
    if projection:
        return projection

    # --- Nhóm 0: Tính điểm trung bình học kỳ (GPA Calculation) từ danh sách môn ---
    # Không áp dụng cho các câu hỏi về tốt nghiệp / hạ bậc
    is_grad_query = any(kw in q for kw in ["tốt nghiệp", "xét tốt nghiệp", "hạ bậc", "hạng tốt nghiệp", "loại tốt nghiệp"])
    if not is_grad_query:
        # Điểm đứng sau "điểm/đạt/được/:" hoặc đứng trơn sau số tín chỉ (khi đó phải là số thập phân hoặc điểm chữ có dấu +)
        course_matches = list(re.finditer(
            r'(?P<course>[^,;()]+?)\s*\(?\s*(?P<credits>\d+)\s*(?:tín chỉ|tín|tc)[^\w\n]*?'
            r'(?:(?:điểm|đạt|được|:)\s*(?P<grade>[A-Fa-f][+]|\b[A-Fa-f]\b|\b10(?:\.0)?\b|\b[0-9](?:[.,]\d+)?\b)'
            r'|(?P<grade2>[A-Fa-f][+]|\b10[.,]\d+\b|\b\d[.,]\d+\b))\s*\)?',
            question,
            re.IGNORECASE
        ))
        # "5 tín chỉ môn Cơ sở dữ liệu được 7.8, 3 tín chỉ môn Mạng máy tính được 8.4"
        credits_first = list(re.finditer(
            r'(?P<credits>\d+)\s*(?:tín chỉ|tín|tc)\s*môn\s+(?P<course>[^,;.()\d]+?)\s*(?:điểm|đạt|được|:)\s*(?P<grade>\d{1,2}(?:[.,]\d+)?)',
            question, re.IGNORECASE))
        if len(credits_first) >= 2 and len(credits_first) > len(course_matches):
            course_matches = credits_first
        # "3 môn 3 tín chỉ mỗi môn, điểm lần lượt 8.0, 7.0 và 5.0"
        each = re.search(
            r'(\d+)\s*môn[^.\n]*?(\d+)\s*(?:tín chỉ|tín|tc)\s*(?:mỗi|một)\s*môn[^.\n]*?(?:lần lượt|là|:)\s*(\d+(?:[.,]\d+)?(?:\s*(?:,|và)\s*\d+(?:[.,]\d+)?)+)',
            q)
        if each and not course_matches:
            grades = re.findall(r'\d+(?:[.,]\d+)?', each.group(3))
            if len(grades) == int(each.group(1)):
                courses = [{"course": f"Môn {i}", "credits": int(each.group(2)), "grade": g.replace(",", ".")}
                           for i, g in enumerate(grades, 1)]
                return {
                    "rule_type": "gpa_calculation",
                    "params": {"courses": courses, "raw_question": question},
                    "raw_question": question,
                }
        if len(course_matches) >= 2 or (course_matches and any(kw in q for kw in ["tính giúp", "học kỳ", "đtbhk", "hệ 4", "thang 4", "điểm trung bình"])):
            courses = []
            for m in course_matches:
                raw_name = m.group("course").strip(" :,;")
                clean_name = re.sub(r'^(?:(?:học )?kỳ này\s+|kỳ vừa rồi\s+)?(?:em\s+)?(?:có\s+|học\s+)?(?:các\s+)?(?:\d+\s+)?(?:môn(?!\s*học)\s*[:\s]*)?', '', raw_name, flags=re.IGNORECASE).strip(" :,;")
                tc = int(m.group("credits"))
                grade_str = (m.group("grade") or m.groupdict().get("grade2") or "").strip().upper().replace(",", ".")
                courses.append({"course": clean_name, "credits": tc, "grade": grade_str})
            if courses:
                return {
                    "rule_type": "gpa_calculation",
                    "params": {"courses": courses, "raw_question": question},
                    "raw_question": question,
                }

    # Từ đây số chỉ ngưỡng quy định không được hiểu là điểm của người hỏi
    q = _mask_thresholds(q)

    # --- Nhóm 1: Học bổng khuyến khích học tập ---
    scholarship_kws = [
        "học bổng", "hb ", "hbkkht", "khuyến khích học tập",
        "xét học bổng", "được học bổng", "nhận học bổng",
    ]
    if any(kw in q for kw in scholarship_kws):
        params: Dict[str, Any] = {}
        # Số tín chỉ đăng ký trong kỳ (ví dụ: đăng ký 11 tín chỉ)
        sem_tc = re.search(rf'(\d+)\s*{_CREDIT_UNIT}', q)
        if sem_tc:
            params["credits"] = float(sem_tc.group(1))

        # GPA và ĐRL: chỉ lấy số đứng ngay cạnh từ khóa
        drl = _number_near(q, r'rèn luyện|đrl|drl', 0, 100)
        gpa = _number_near(q, r'gpa|đtb|điểm trung bình|trung bình|điểm học tập|học tập', 0, 10, skip=(drl,) if drl else ())
        if drl is not None:
            params["drl"] = drl
        if gpa is not None:
            params["gpa"] = gpa

        # Không có từ khóa: chỉ nhận SỐ THẬP PHÂN ≤ 10 làm GPA ("8.5"). Số nguyên tự do ("kỳ 2", "5 năm")
        # không phải điểm; ĐRL bắt buộc đứng cạnh từ khóa "rèn luyện/đrl".
        if "gpa" not in params:
            credit_nums = {float(n) for n in re.findall(rf'(\d+)\s*{_CREDIT_UNIT}', q)}
            for raw in re.findall(r'\d+[.,]\d+', q):
                n = float(raw.replace(',', '.'))
                if n <= 10.0 and n not in credit_nums and n != params.get("drl"):
                    params["gpa"] = n
                    break

        # Tìm điểm F hoặc rớt môn (xử lý chính xác cả thể phủ định và thể khẳng định)
        neg_f_pattern = r'(?:không|chưa|chẳng|ko|k|0)\s*(?:có\s*)?(?:môn\s*(?:nào\s*)?)?(?:bị\s*|dính\s*)?(?:điểm\s*f|f\b|rớt(?:\s*môn)?|nợ(?:\s*môn)?|học\s*lại)(?:\s*nào)?'
        has_neg_f = bool(re.search(neg_f_pattern, q))
        # Loại bỏ cụm phủ định trước khi kiểm tra xem có khẳng định về F / rớt môn không
        q_pos_check = re.sub(neg_f_pattern, '', q)
        pos_f_pattern = r'(?:bị\s*(?:\d+\s*môn\s*)?(?:điểm\s*)?f\b|dính\s*(?:\d+\s*môn\s*)?(?:điểm\s*)?f\b|có\s*(?:\d+\s*môn\s*)?(?:bị\s*)?(?:điểm\s*)?f\b|điểm\s*f\b|\brớt(?:\s*\d+)?\s*môn|\bnợ(?:\s*\d+)?\s*môn|\bhọc\s*lại)'
        has_pos_f = bool(re.search(pos_f_pattern, q_pos_check))

        if has_pos_f:
            params["has_f"] = True
        elif has_neg_f:
            params["has_f"] = False

        penalty = _penalty(q)
        if penalty:
            params["penalty"] = penalty

        if "gpa" in params or "drl" in params:
            params["raw_question"] = question
            return {"rule_type": "scholarship", "params": params, "raw_question": question}

    # --- Nhóm 2: Hạ bậc & Xếp loại tốt nghiệp ---
    grad_kws = [
        "hạ bậc", "hạ 1 bậc", "hạ một bậc", "tốt nghiệp",
        "xếp loại tốt nghiệp", "hạng tốt nghiệp", "tín chỉ học lại", "tín chỉ rớt",
        "loại tốt nghiệp", "xét tốt nghiệp",
        "hạ bằng", "hạ loại", "xuống hạng", "xuống loại", "giảm hạng", "giảm bậc",
    ]
    if any(kw in q for kw in grad_kws):
        q = _normalize_course_credits(q)
        numbers = _extract_numbers(q)
        params = {"raw_question": question}
        # 1. Tín chỉ học lại / rớt (bắt chính xác số đi liền với tín chỉ, kiểm tra số âm)
        neg_retake = re.search(r'(?:học lại|rớt|nợ|không đạt)[^\d\n]*?(?:âm|-)\s*(\d+)', q)
        if not neg_retake:
            neg_retake = re.search(r'(?:âm|-)\s*(\d+)\s*(?:tín chỉ|tín|tc)[^\d\n]*?(?:học lại|rớt|nợ|không đạt)', q)
        if neg_retake:
            params["retake_credits"] = -float(neg_retake.group(1))
            params["retake_is_negative"] = True
        else:
            # Kiểm tra dạng tỉ lệ: học lại 10/140 tín chỉ hoặc 10 trên 140 tín chỉ
            frac_match = re.search(r'(?:học lại|rớt|nợ|không đạt)[^\d\n]*?(\d+)\s*(?:tín chỉ|tín|tc)?\s*(?:/|trên)\s*(\d+)\s*(?:tín chỉ|tín|tc)?', q)
            if not frac_match:
                frac_match = re.search(r'(\d+)\s*(?:tín chỉ|tín|tc)?\s*(?:/|trên)\s*(\d+)\s*(?:tín chỉ|tín|tc)[^\d\n]*?(?:học lại|rớt|nợ|không đạt)', q)
            if frac_match:
                params["retake_credits"] = float(frac_match.group(1))
                params["total_credits"] = float(frac_match.group(2))
            # Kiểm tra cụm từ phủ định (không có tín chỉ học lại, 0 tín chỉ học lại...)
            elif re.search(r'(?:không|chưa|chẳng|ko|k|0)\s*(?:có\s*|phải\s*|bị\s*)?(?:tín chỉ|tc)?\s*(?:nào\s*)?(?:học lại|rớt|nợ|không đạt|điểm f)', q):
                params["retake_credits"] = 0.0
            else:
                retake_tc = re.search(r'(?:học lại|rớt|nợ|không đạt|điểm f|thi lại)[^\d.,\n]*?(?:(\d+)\s*môn[^\d.,\n]*)?(\d+)\s*(?:tín chỉ|tín|tc)', q)
                if retake_tc:
                    params["retake_credits"] = float(retake_tc.group(2))
                else:
                    retake_rev = re.search(r'(\d+)\s*(?:tín chỉ|tín|tc)[^\d.,\n]*?(?:học lại|rớt|nợ|không đạt|điểm f|thi lại)', q)
                    if retake_rev:
                        params["retake_credits"] = float(retake_rev.group(1))

        # 2. ĐRL toàn khóa (tìm trước để tránh large_nums nhận nhầm DRL làm tổng tín chỉ CTĐT)
        # Cho phép ngoài 0–100 để Anomaly Guard bắt được ĐRL phi thực tế (vd 120)
        drl_value = _number_near(q, r'rèn luyện|đrl|drl', 0, 1000)
        if drl_value is not None:
            params["drl"] = drl_value

        # 3. Tổng tín chỉ toàn chương trình đào tạo
        if "total_credits" not in params:
            total_tc = re.search(r'(?:tổng cộng|tổng số|toàn chương trình|chương trình đào tạo|ctđt|chương trình|tổng)\s*(?:của em)?\s*(?:có)?[^\d.,\n]*(\d+)\s*(?:tín chỉ|tín|tc)', q)
            if total_tc:
                params["total_credits"] = float(total_tc.group(1))
            else:
                # Fallback nếu câu có số 3 chữ số (loại trừ DRL nếu đã trùng)
                drl_v = params.get("drl")
                large_nums = [n for n in numbers if 100 <= n <= 200 and n != drl_v]
                if large_nums:
                    params["total_credits"] = float(large_nums[0])

        # 4. GPA tích lũy
        gpa_match = re.search(r'(?:gpa|điểm tích lũy|đtbtl|đtb tích lũy|đtb toàn khóa|điểm trung bình tích lũy|điểm trung bình|đtb)[^\d]*(\d+[.,]\d+)', q)
        if gpa_match:
            params["gpa"] = float(gpa_match.group(1).replace(',', '.'))
        else:
            # GPA ngoài từ khóa (thang 10 hoặc 4): chỉ nhận số thập phân ("8.65"),
            # không nhận số nguyên tự do như "tháng 10", "5 năm", "24 tuổi". Câu phải nhắc tới điểm/GPA, nếu không
            # số thập phân có thể là kết quả sinh viên tự tính ("5% của 145 là 7,25 tín chỉ") chứ không phải ĐTBTL.
            if re.search(r"gpa|đtb|tbtl|điểm|tích\s*l\w{1,2}y|học lực|xếp loại", question.lower()):
                for raw in re.findall(r'\d+[.,]\d+', q):
                    n = float(raw.replace(',', '.'))
                    if 2.0 <= n <= 10.0 and n != params.get("retake_credits") and n != params.get("total_credits") and n != params.get("drl"):
                        params["gpa"] = n
                        break

        # 5. Kỷ luật
        penalty = _penalty(q)
        if penalty:
            params["penalty"] = penalty

        # Phải có dữ kiện tính toán thật: tín chỉ học lại, ĐRL toàn khóa, hỏi rõ chuyện hạ bậc, hoặc hỏi xếp loại kèm ĐTBTL.
        # Chỉ nhắc "tốt nghiệp" kèm ĐTBTL ("GPA 7.5 lên loại giỏi được không", "tốt nghiệp sẽ có mấy loại bằng")
        # là câu tra cứu/tư vấn: luật hạ bậc không tính được gì mà còn chèn kết luận "không bị hạ bậc" lạc đề.
        asks_downgrade = bool(re.search(r'hạ (?:1 |một )?bậc|hạ bằng|hạ loại|hạ hạng|xuống (?:hạng|loại)|giảm (?:hạng|bậc)', q))
        asks_class = bool(re.search(r'loại (?:gì|nào)|(?:xếp|được) (?:loại|bằng) (?:gì|nào)', q))
        has_data = any(k in params for k in ("retake_credits", "gpa", "total_credits", "drl", "penalty"))
        if ("retake_credits" in params or "drl" in params or (asks_downgrade and has_data)
                or (asks_class and "gpa" in params)):
            return {"rule_type": "graduation_downgrade", "params": params, "raw_question": question}

    # --- Nhóm 3: Cảnh báo học vụ & Buộc thôi học (Điều 17 Quy chế đào tạo) ---
    warning_kws = [
        "cảnh báo học vụ", "cảnh báo học tập", "cảnh báo kết quả học tập",
        "cảnh báo", "buộc thôi học", "bị đuổi học", "đuổi học", "nghỉ học",
    ]
    has_anomaly_sign = bool(re.search(r'(?:âm|-)\s*\d', q))
    # Số đếm ("cảnh báo 2 lần liên tiếp") không phải điểm
    q_scores = re.sub(r'\d+\s*(?:lần|đợt)\b|(?:lần|đợt)\s*\d+', ' ', q)
    score_numbers = _extract_numbers(q_scores)
    # Câu hỏi ngầm về hệ quả của điểm học kỳ: "học kỳ 1 em được 0.9 điểm trung bình thì sao ạ?"
    implicit_warning = bool(
        re.search(r'(?<!\w)(?:học kỳ|kỳ|hk)\s*(?:thứ\s*)?(?:\d+(?!\d|[.,]\d)|nhất|một|hai|ba|tư|bốn|đầu)', q)
        and re.search(r'điểm trung bình|đtbhk|đtb', q)
        and re.search(r'thì sao|có sao (?:không|ko)|có bị (?:gì|sao)|ảnh hưởng gì|có ổn (?:không|ko)', q)
    )
    if (any(kw in q for kw in warning_kws) or implicit_warning) and (score_numbers or has_anomaly_sign):
        q = q_scores
        params: Dict[str, Any] = {"raw_question": question}

        # 1. Phát hiện học kỳ (semester), kể cả "học kỳ thứ 3"
        # "học kỳ 2.50" là điểm 2.50, không phải học kỳ 2
        sem_match = re.search(r'(?<!\w)(?:học kỳ|kỳ|hk)\s*(?:thứ\s*)?(\d+(?!\d|[.,]\d)|nhất|một|hai|ba|tư|bốn|đầu(?: tiên)?)', q)
        if sem_match:
            s_val = sem_match.group(1).lower()
            word_to_sem = {"nhất": 1, "một": 1, "đầu": 1, "đầu tiên": 1, "hai": 2, "ba": 3, "tư": 4, "bốn": 4}
            params["semester"] = word_to_sem.get(s_val, int(s_val) if s_val.isdigit() else None)
        elif "học kỳ đầu" in q or "kỳ đầu" in q:
            params["semester"] = 1

        # 2. Phát hiện năm học (year)
        year_match = re.search(r'(?:năm|năm thứ)\s*(\d+|nhất|một|hai|ba|tư|bốn)', q)
        if year_match:
            y_val = year_match.group(1).lower()
            word_to_year = {"nhất": 1, "một": 1, "hai": 2, "ba": 3, "tư": 4, "bốn": 4}
            year = word_to_year.get(y_val, int(y_val) if y_val.isdigit() else 1)
            if 1 <= year <= 6:  # bỏ "năm 2025" (năm dương lịch)
                params["year"] = year

        # 3. Làm sạch chuỗi trước khi trích xuất điểm để tránh ăn nhầm số thứ tự kỳ/năm
        clean_q = re.sub(r'(?<!\w)(?:học kỳ|kỳ|hk)\s*(?:thứ\s*)?(\d+(?!\d|[.,]\d)|nhất|một|hai|ba|tư|bốn|đầu(?: tiên)?)', '', q, flags=re.IGNORECASE)
        # Nhãn thang điểm ("hệ 4", "thang 10") không phải điểm: "điểm trung bình (hệ 4) 1.95"
        clean_q = re.sub(r'(?:hệ|thang(?: điểm)?)\s*(?:4|10)(?![\d.,]\d)\b', ' ', clean_q)
        clean_q = re.sub(r'(?:năm|năm thứ)\s*(\d+|nhất|một|hai|ba|tư|bốn)', '', clean_q, flags=re.IGNORECASE)

        # Bắt điểm âm (Adversarial Anomaly)
        neg_match = re.search(r'(?:âm|-)\s*(\d+(?:[.,]\d+)?)', clean_q)
        if neg_match:
            params["gpa"] = -float(neg_match.group(1).replace(',', '.'))
        else:
            gpa_match = re.search(r'(?:gpa|đtbhk|đtb|điểm trung bình|điểm học kỳ|điểm)[^\d.,-]*?(\d+(?:[.,]\d+)?)', clean_q, re.IGNORECASE)
            if gpa_match:
                params["gpa"] = float(gpa_match.group(1).replace(',', '.'))
            else:
                # Ngoài từ khóa chỉ nhận số thập phân ("2.6"); số nguyên tự do không phải điểm
                decimals = [float(x.replace(',', '.')) for x in re.findall(r'\d+[.,]\d+', clean_q)]
                if decimals:
                    params["gpa"] = decimals[0]

        # Kiểm tra nếu câu hỏi cung cấp điểm của 2 kỳ liên tiếp
        decimals_all = [float(x.replace(',', '.')) for x in re.findall(r'\d+[.,]\d+', clean_q)]
        if len(decimals_all) >= 2 and all(0 <= n <= 10.0 for n in decimals_all[:2]):
            params["consecutive_gpas"] = decimals_all[:2]

        if "thang 4" in q or "hệ 4" in q or "thang điểm 4" in q:
            params["is_scale_4"] = True

        if "gpa" in params or "consecutive_gpas" in params:
            return {"rule_type": "academic_warning", "params": params, "raw_question": question}

    # --- Nhóm 4: Quy đổi thang điểm ---
    conv_kws = [
        "quy đổi", "đổi điểm", "chuyển đổi điểm", "hệ 4",
        "điểm chữ", "thang 4", "thang điểm",
    ]
    if any(kw in q for kw in conv_kws) and numbers:
        params = {}
        for n in numbers:
            if n <= 10.0:
                params["gpa10"] = n
                break
        if params:
            return {"rule_type": "grade_conversion", "params": params, "raw_question": question}

    # --- Nhóm 5: Xếp loại điểm rèn luyện ---
    drl_kws = [
        "xếp loại rèn luyện", "điểm rèn luyện", "đrl",
        "loại rèn luyện", "rèn luyện đạt loại",
    ]
    if any(kw in q for kw in drl_kws) and numbers:
        # Chỉ trigger nếu KHÔNG phải hỏi học bổng (đã xử lý ở trên)
        if not any(kw in q for kw in scholarship_kws):
            drl_value = _number_near(q, r'rèn luyện|đrl|drl', 0, 100)
            if drl_value is not None:
                return {
                    "rule_type": "drl_classification",
                    "params": {"drl": drl_value},
                    "raw_question": question,
                }

    return None
