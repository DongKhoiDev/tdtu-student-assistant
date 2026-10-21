"""Điểm số: quy đổi điểm môn học (Bảng 1 Điều 24), xếp loại rèn luyện, tính ĐTBHK và xếp loại học lực (Khoản 4 Điều 27, Bảng 3 Điều 26)."""

from decimal import ROUND_HALF_UP, Decimal
from typing import Dict, List, Optional, Tuple


def _round_score(value: float) -> float:
    """Làm tròn đến 01 chữ số thập phân, nửa lên (Khoản 1 Điều 24): 8.95 → 9.0, không phải 8.9."""
    return float(Decimal(str(value)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def _find_grade(score: float, scale: List[Dict]) -> Optional[Dict]:
    """Bậc điểm chứa `score`: gpa10_min <= score < gpa10_max ("từ ... đến cận ..."), bậc cao nhất lấy cả 10,0."""
    top = max(scale, key=lambda e: e["gpa10_max"])
    for entry in scale:
        if entry["gpa10_min"] <= score < entry["gpa10_max"] or (entry is top and score == top["gpa10_max"]):
            return entry
    return None


def _evaluate_grade_conversion(params: Dict, rules: Dict) -> Optional[Dict]:
    """Quy đổi điểm môn học hệ 10 sang điểm chữ, hệ 4 (tham khảo) và xếp loại theo Bảng 1 Điều 24."""
    gpa10 = params.get("gpa10")
    scale = rules.get("grade_conversion", {}).get("scale", [])
    reference = rules.get("grade_conversion", {}).get("reference", "")

    if gpa10 is None or not scale:
        return None

    if not 0.0 <= gpa10 <= 10.0:
        return {
            "gpa10": gpa10,
            "is_anomaly": True,
            "explanation": f"Điểm {gpa10} không hợp lệ: thang điểm chính thức hệ 10 chỉ có giá trị từ 0,0 đến 10,0.",
            "reference": reference,
        }

    score = _round_score(gpa10)
    entry = _find_grade(score, scale)
    if entry is None:
        return None

    passed = bool(entry.get("passed"))
    rounded_note = f" (làm tròn đến 01 chữ số thập phân: **{score}**)" if score != gpa10 else ""
    return {
        "gpa10": score,
        "gpa4": entry["gpa4"],
        "letter": entry["letter"],
        "rank": entry.get("rank", ""),
        "passed": passed,
        "explanation": (
            f"Điểm **{gpa10}** (hệ 10){rounded_note} quy đổi sang điểm chữ **{entry['letter']}**, "
            f"hệ 4 (tham khảo) **{entry['gpa4']}**, xếp loại **{entry.get('rank', '')}**: "
            + ("**Đạt** (được tích lũy)." if passed else "**Không đạt** (không được tích lũy).")
            + " Theo Bảng 1 Điều 24 Quy chế tổ chức và quản lý đào tạo, điểm đạt là từ 5,0 trở lên."
        ),
        "reference": reference,
    }


def _evaluate_drl_classification(params: Dict, rules: Dict) -> Optional[Dict]:
    """Xếp loại điểm rèn luyện."""
    drl = params.get("drl")
    tiers = rules.get("drl_classification", {}).get("tiers", [])
    reference = rules.get("drl_classification", {}).get("reference", "")

    if drl is None or not tiers:
        return None

    for tier in tiers:
        if tier["min"] <= drl <= tier["max"]:
            return {
                "drl": drl,
                "classification": tier["name"],
                "explanation": (
                    f"Điểm rèn luyện **{drl}** (nằm trong khoảng {tier['min']} - {tier['max']}) "
                    f"→ Xếp loại: **{tier['name']}**."
                ),
                "reference": reference,
            }

    return None


def _round_half_up(value: float, decimals: int) -> float:
    q = Decimal(1).scaleb(-decimals)
    return float(Decimal(str(value)).quantize(q, rounding=ROUND_HALF_UP))


def _academic_rank(gpa: float, rules: Dict) -> str:
    """Xếp loại học lực theo Bảng 3 Điều 26 (thang 10)."""
    tiers = rules.get("academic_classification", {}).get("tiers", [])
    top = max(tiers, key=lambda t: t["max"]) if tiers else None
    for t in tiers:
        if t["min"] <= gpa < t["max"] or (t is top and gpa == t["max"]):
            return t["name"]
    return ""


def _course_score_range(grade: str, scale: List[Dict], cls_rules: Dict) -> Tuple[Optional[float], Optional[float], str]:
    """Khoảng điểm hệ 10 [thấp, cao] của một môn và ghi chú.

    - Điểm số hệ 10: khoảng suy biến [x, x].
    - Điểm chữ Bảng 1 (A+, A, B, C+, C, D+, D, F): cả khoảng của bậc điểm; điểm môn làm tròn
      01 chữ số thập phân nên "đến cận 9,0" nghĩa là cao nhất 8,9.
    - V (vắng thi không phép): tính như 0. H, M, R, P, K: không tính vào ĐTB → (None, None).
    """
    g = grade.strip().upper()
    try:
        x = float(g.replace(",", "."))
        return x, x, ""
    except ValueError:
        pass
    if g in cls_rules.get("zero_special_grades", ["V"]):
        return 0.0, 0.0, f"điểm {g} tính như điểm 0"
    if g in cls_rules.get("excluded_special_grades", []):
        return None, None, f"điểm {g} không tính vào ĐTB (Bảng 2 Điều 24)"
    top = max(scale, key=lambda e: e["gpa10_max"]) if scale else None
    for e in scale:
        if e["letter"] == g:
            hi = e["gpa10_max"] if e is top else round(e["gpa10_max"] - 0.1, 1)
            return e["gpa10_min"], hi, f"điểm chữ {g}: từ {e['gpa10_min']:g} đến {hi:g}"
    return None, None, f"điểm chữ '{g}' không có trong Bảng 1 Điều 24, không tính"


def _evaluate_gpa_calculation(params: Dict, rules: Dict) -> Optional[Dict]:
    """Tính điểm trung bình học kỳ theo Khoản 4 Điều 27 và xếp loại học lực theo Bảng 3 Điều 26.

    ĐTB tính từ điểm chính thức hệ 10. Nếu đầu vào có điểm chữ (một khoảng điểm), kết quả là
    KHOẢNG ĐTB [thấp nhất, cao nhất]; chỉ kết luận xếp loại khi cả khoảng thuộc cùng một loại.
    """
    courses = params.get("courses", [])
    if not courses:
        return None

    cls_rules = rules.get("academic_classification", {})
    scale = rules.get("grade_conversion", {}).get("scale", [])
    decimals = int(cls_rules.get("gpa_decimals", 2))

    anomalies = []
    for c in courses:
        try:
            v = float(str(c.get("grade", "")).replace(",", "."))
        except ValueError:
            continue
        if not 0.0 <= v <= 10.0:
            anomalies.append(f"Điểm {v:g} của môn {c.get('course', '')} không hợp lệ (thang 10 chỉ từ 0 đến 10).")
    if anomalies:
        return {
            "rule_type": "gpa_calculation",
            "is_anomaly": True,
            "explanation": "**DỮ LIỆU ĐẦU VÀO KHÔNG HỢP LỆ**\n" + "\n".join(f"- {a}" for a in anomalies),
            "reference": cls_rules.get("reference", ""),
            "input_params": params,
        }

    total_tc = 0
    sum_lo = sum_hi = sum_gpa4 = 0.0
    has_letter = False
    course_lines, excluded_lines = [], []
    terms_lo, tc_terms = [], []
    for c in courses:
        name = c.get("course", "Môn học")
        tc = c.get("credits", 0)
        lo, hi, note = _course_score_range(str(c.get("grade", "")), scale, cls_rules)
        if lo is None:
            excluded_lines.append(f"- **{name}** ({tc} tín chỉ): {note}.")
            continue
        has_letter = has_letter or lo != hi
        total_tc += tc
        sum_lo += tc * lo
        sum_hi += tc * hi
        conv = _find_grade(_round_score(lo), scale) if scale else None
        sum_gpa4 += tc * (conv["gpa4"] if conv and lo == hi else _letter_gpa4(c, scale))
        tc_terms.append(str(tc))
        if lo == hi:
            course_lines.append(f"- **{name}**: {tc} tín chỉ, điểm {lo:.1f} → {tc} × {lo:.1f} = **{tc * lo:.1f}**")
            terms_lo.append(f"{tc} \\times {lo:.1f}")
        else:
            course_lines.append(f"- **{name}**: {tc} tín chỉ, {note}")

    if total_tc == 0:
        return None

    gpa_lo = _round_half_up(sum_lo / total_tc, decimals)
    gpa_hi = _round_half_up(sum_hi / total_tc, decimals)
    gpa4_ref = _round_half_up(sum_gpa4 / total_tc, decimals)
    rank_lo, rank_hi = _academic_rank(gpa_lo, rules), _academic_rank(gpa_hi, rules)
    exact = not has_letter

    if rank_lo == rank_hi:
        rank_10 = rank_lo
        rank_sentence = f"xếp loại học lực học kỳ: **{rank_10}**."
    else:
        rank_10 = f"{rank_lo}/{rank_hi}"
        rank_sentence = (f"xếp loại học lực **chưa xác định chính xác**: từ **{rank_lo}** đến **{rank_hi}** "
                         f"tùy điểm số cụ thể của các môn chỉ có điểm chữ.")

    # Cảnh báo học vụ (Điểm a Khoản 1 Điều 17): ngưỡng 2,00 học kỳ đầu, 2,50 các học kỳ tiếp theo
    warn_cfg = rules.get("academic_warning", {}).get("semester_gpa_thresholds", {})
    first_min = float(warn_cfg.get("first_semester_min", 2.00))
    next_min = float(warn_cfg.get("subsequent_semesters_min", 2.50))
    if gpa_hi < first_min:
        is_warned, warn_msg = True, f"ĐTBHK dưới {first_min:.2f}: **BỊ CẢNH BÁO KẾT QUẢ HỌC TẬP** (dù là học kỳ đầu hay học kỳ tiếp theo)."
    elif gpa_lo >= next_min:
        is_warned, warn_msg = False, f"ĐTBHK từ {next_min:.2f} trở lên: **KHÔNG BỊ CẢNH BÁO** về điểm trung bình học kỳ."
    elif exact and gpa_lo >= first_min:
        is_warned = True
        warn_msg = (f"ĐTBHK {gpa_lo:.2f}: nếu là **học kỳ đầu** (ngưỡng {first_min:.2f}) thì chưa bị cảnh báo; "
                    f"nếu là **các học kỳ tiếp theo** (ngưỡng {next_min:.2f}) thì **BỊ CẢNH BÁO KẾT QUẢ HỌC TẬP**.")
    else:
        is_warned, warn_msg = None, "Chưa đủ thông tin để kết luận về cảnh báo (cần điểm số cụ thể của các môn chỉ có điểm chữ)."

    gpa_text = f"**{gpa_lo:.2f}**" if exact else f"từ **{gpa_lo:.2f}** đến **{gpa_hi:.2f}**"
    tiers = cls_rules.get("tiers", [])
    tier_lines = "\n".join(
        f"  + **{t['name']}**: " + (f"từ {t['min']:.2f} đến {t['max']:.2f}" if t["max"] == 10.0
                                     else (f"dưới {t['max']:.2f}" if t["min"] == 0 else f"từ {t['min']:.2f} đến cận {t['max']:.2f}"))
        for t in tiers
    )
    formula = ""
    if exact:
        formula = (
            f"$$\n\\text{{ĐTBHK}} = \\frac{{{' + '.join(terms_lo)}}}{{{' + '.join(tc_terms)}}} = "
            f"\\frac{{{sum_lo:.1f}}}{{{total_tc}}} = {gpa_lo:.2f}\n$$\n\n"
        )
    explanation = (
        "1. **Điểm các môn học (thang điểm 10)**:\n\n" + "\n".join(course_lines)
        + ("\n" + "\n".join(excluded_lines) if excluded_lines else "")
        + "\n\n2. **Công thức (Khoản 4 Điều 27 Quy chế đào tạo)**: ĐTBHK là trung bình các điểm chính thức của môn học, "
        "trọng số là số tín chỉ, làm tròn đến 2 chữ số thập phân.\n\n"
        + formula
        + ("" if exact else
           f"Vì có môn chỉ cho điểm chữ (mỗi điểm chữ là một khoảng điểm theo Bảng 1 Điều 24), ĐTBHK nằm trong khoảng "
           f"{gpa_text}.\n\n")
        + f"- Tham khảo thang điểm hệ 4 (Bảng 1 Điều 24): khoảng **{gpa4_ref:.2f}**.\n\n"
        "3. **Xếp loại học lực (Khoản 3 Điều 26, Bảng 3)**:\n\n" + tier_lines + "\n"
        f"- Với ĐTBHK {gpa_text}, {rank_sentence}\n\n"
        f"4. **Cảnh báo kết quả học tập (Điểm a Khoản 1 Điều 17)**: {warn_msg}\n"
        "- *Lưu ý*: Sinh viên bị cảnh báo kết quả học tập 02 lần liên tiếp sẽ **bị buộc thôi học**."
    )

    return {
        "rule_type": "gpa_calculation",
        "gpa_10": gpa_lo if exact else None,
        "gpa_10_range": [gpa_lo, gpa_hi],
        "gpa4_ref": gpa4_ref,
        "total_credits": total_tc,
        "rank_10": rank_10,
        "rank_determined": rank_lo == rank_hi,
        "is_warned": is_warned,
        "explanation": explanation,
        "reference": "2021_Quy chế tổ chức và quản lý đào tạo.pdf, Khoản 4 Điều 27 (Cách tính ĐTB), "
                     "Khoản 3 Điều 26 (Bảng 3 Xếp loại học lực), Điều 17 (Cảnh báo học tập)",
        "input_params": params,
    }


def _evaluate_gpa_projection(params: Dict, rules: Dict) -> Optional[Dict]:
    """ĐTBTL sau khi thêm một môn mới (Khoản 3 Điều 27: trung bình có trọng số theo tín chỉ).

    params: current_gpa, current_credits, new_credits, new_grade, target (tùy chọn).
    Kết quả: ĐTBTL mới (làm tròn 2 chữ số), mức tối đa nếu môn mới được 10, điểm cần có để đạt mục tiêu.
    """
    try:
        g_cur = float(params["current_gpa"])
        c_cur = float(params["current_credits"])
        c_new = float(params["new_credits"])
        g_new = float(params["new_grade"])
    except (KeyError, TypeError, ValueError):
        return None
    target = params.get("target")
    reference = "2021_Quy chế tổ chức và quản lý đào tạo.pdf, Khoản 3 và Khoản 4 Điều 27 (Cách tính điểm trung bình tích lũy)"

    bad = []
    if not 0.0 <= g_cur <= 10.0:
        bad.append(f"ĐTBTL hiện tại {g_cur:g} không hợp lệ (thang 10 chỉ từ 0 đến 10).")
    if not 0.0 <= g_new <= 10.0:
        bad.append(f"Điểm môn mới {g_new:g} không hợp lệ (thang 10 chỉ từ 0 đến 10).")
    if c_cur <= 0 or c_new <= 0:
        bad.append("Số tín chỉ phải lớn hơn 0.")
    if bad:
        return {"rule_type": "gpa_projection", "is_anomaly": True, "reference": reference, "input_params": params,
                "explanation": "**DỮ LIỆU ĐẦU VÀO KHÔNG HỢP LỆ**\n" + "\n".join(f"- {b}" for b in bad)}

    decimals = int(rules.get("academic_classification", {}).get("gpa_decimals", 2))
    total = c_cur + c_new
    raw = (g_cur * c_cur + g_new * c_new) / total
    new_gpa = _round_half_up(raw, decimals)
    max_gpa = _round_half_up((g_cur * c_cur + 10.0 * c_new) / total, decimals)
    rank = _academic_rank(new_gpa, rules)
    delta = round(new_gpa - g_cur, 2)

    sum_cur, sum_new = g_cur * c_cur, g_new * c_new
    formula = (
        "$$\n\\text{ĐTBTL mới} = \\frac{\\text{ĐTBTL}_{\\text{cũ}} \\times \\text{TC}_{\\text{cũ}} + \\text{điểm}_{\\text{mới}} \\times \\text{TC}_{\\text{mới}}}"
        "{\\text{TC}_{\\text{cũ}} + \\text{TC}_{\\text{mới}}} = "
        f"\\frac{{{g_cur:g} \\times {c_cur:g} + {g_new:g} \\times {c_new:g}}}{{{c_cur:g} + {c_new:g}}} = "
        f"\\frac{{{sum_cur + sum_new:.2f}}}{{{total:g}}} \\approx {new_gpa:.2f}\n$$\n\n"
    )
    lines = [
        f"1. **Dữ kiện**: ĐTBTL hiện tại **{g_cur:g}** (đã tích lũy **{c_cur:g}** tín chỉ); môn mới **{c_new:g}** tín chỉ, điểm **{g_new:g}**.\n",
        "2. **Công thức (Khoản 3 và Khoản 4 Điều 27 Quy chế đào tạo)**: ĐTBTL là trung bình các điểm chính thức của môn học, "
        "trọng số là số tín chỉ, làm tròn đến 2 chữ số thập phân.\n\n" + formula,
        f"3. **Kết quả**: ĐTBTL mới ≈ **{new_gpa:.2f}** ({'tăng' if delta >= 0 else 'giảm'} {abs(delta):.2f} so với {g_cur:g}), xếp loại học lực **{rank}**.",
        f"- Nếu môn mới đạt điểm tối đa 10 thì ĐTBTL cao nhất chỉ đạt **{max_gpa:.2f}**.",
    ]
    result = {
        "rule_type": "gpa_projection",
        "new_gpa": new_gpa,
        "max_gpa": max_gpa,
        "rank_10": rank,
        "input_params": params,
        "reference": reference,
    }
    if target is not None:
        target = float(target)
        reached = new_gpa >= target
        # Điểm môn mới tối thiểu để ĐTBTL (sau làm tròn) đạt mục tiêu: raw ≥ target − 0,005
        need = ((target - 0.5 * 10 ** -decimals) * total - sum_cur) / c_new
        feasible = need <= 10.0 + 1e-9
        result.update({"target": target, "reaches_target": reached, "required_grade": round(max(need, 0.0), 2), "target_feasible": feasible})
        if reached:
            lines.append(f"4. **So với mục tiêu {target:g}**: ĐTBTL mới {new_gpa:.2f} **ĐẠT** mục tiêu.")
        elif feasible:
            lines.append(f"4. **So với mục tiêu {target:g}**: ĐTBTL mới {new_gpa:.2f} **CHƯA ĐẠT**; cần điểm môn mới tối thiểu **{need:.2f}** mới đạt.")
        else:
            lines.append(f"4. **So với mục tiêu {target:g}**: ĐTBTL mới {new_gpa:.2f} **CHƯA ĐẠT**, và dù môn mới được 10 điểm thì cũng chỉ đạt {max_gpa:.2f} "
                         f"(cần điểm {need:.2f} > 10, **không thể** đạt chỉ bằng môn này).")
    result["explanation"] = "\n".join(lines)
    return result


def _letter_gpa4(course: Dict, scale: List[Dict]) -> float:
    g = str(course.get("grade", "")).strip().upper()
    for e in scale:
        if e["letter"] == g:
            return float(e["gpa4"])
    return 0.0


def _evaluate_gpa_formula(params: Dict, rules: Dict) -> Dict:
    """Trả về công thức tính ĐTBHK và ĐTBTL chuẩn xác theo Điều 27 Quy chế đào tạo TDTU."""
    explanation = (
        "Theo **Khoản 4 Điều 27 Quy chế tổ chức và quản lý đào tạo** của Trường Đại học Tôn Đức Thắng, "
        "Điểm trung bình học kỳ (ĐTBHK) và Điểm trung bình tích lũy (ĐTBTL) được tính theo công thức sau và được làm tròn đến 2 chữ số thập phân:\n\n"
        "$$\\text{A} = \\frac{\\sum_{i=1}^{n} (a_i \\times n_i)}{\\sum_{i=1}^{n} n_i}$$\n\n"
        "**Trong đó:**\n"
        "- $\\text{A}$: Điểm trung bình học kỳ (ĐTBHK) hoặc Điểm trung bình tích lũy (ĐTBTL).\n"
        "- $a_i$: Điểm chính thức của môn học thứ $i$ (theo thang điểm 10 hoặc thang điểm 4 sau khi quy đổi).\n"
        "- $n_i$: Số tín chỉ của môn học thứ $i$.\n"
        "- $n$: Tổng số môn học được tính trong học kỳ hoặc tính từ đầu khóa học.\n\n"
        "**Các quy định đặc biệt cần lưu ý theo quy chế TDTU:**\n"
        "1. Các môn học đánh giá bằng điểm chữ theo Bảng 2 (như môn điều kiện: Giáo dục thể chất, Giáo dục quốc phòng) **không tính** vào ĐTBHK, ĐTBTL.\n"
        "2. Đối với các môn có **điểm F hoặc điểm V**, được tính như điểm 0 và **vẫn tính** vào ĐTBHK, ĐTBTL.\n"
        "3. Các môn học được công nhận điểm bảo lưu hoặc chuyển điểm: **không tính** vào ĐTBHK, chỉ tính vào ĐTBTL."
    )
    return {
        "rule_type": "gpa_formula",
        "explanation": explanation,
        "reference": "2021_Quy chế tổ chức và quản lý đào tạo.pdf, Điều 27 (Cách tính điểm trung bình học kỳ và tích lũy)",
        "input_params": params,
    }
