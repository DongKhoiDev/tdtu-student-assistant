"""Học bổng khuyến khích học tập (ma trận GPA × điểm rèn luyện, điều kiện chung)."""

from typing import Dict, Optional


def _scores(gpa: Optional[float], drl: Optional[float]) -> str:
    """"ĐTB 8.2 và ĐRL 85"; giá trị nào người hỏi chưa nêu thì ghi là chưa biết thay vì in None."""
    pairs = (("ĐTB", gpa), ("ĐRL", drl))
    known = " và ".join(f"{label} {v}" for label, v in pairs if v is not None)
    unknown = ", ".join(label for label, v in pairs if v is None)
    if not known:
        return f"chưa biết {unknown}"
    return known + (f" (chưa biết {unknown})" if unknown else "")


def _evaluate_scholarship(params: Dict, rules: Dict) -> Optional[Dict]:
    """Xét loại học bổng khuyến khích học tập."""
    gpa = params.get("gpa")
    drl = params.get("drl")
    credits = params.get("credits")
    has_f = params.get("has_f", False)
    penalty = params.get("penalty")

    scholarship_rules = rules.get("scholarship", {})
    tiers = scholarship_rules.get("tiers", [])
    general_conds = scholarship_rules.get("general_conditions", {})
    reference = scholarship_rules.get("reference", "")

    if not tiers:
        return None

    # Kiểm tra điều kiện chung trước
    disqualifications = []
    min_sem_credits = general_conds.get("min_semester_credits", 14)
    if credits is not None and credits < min_sem_credits:
        disqualifications.append(
            f"Số tín chỉ đăng ký trong kỳ ({int(credits)} tín chỉ) chưa đủ mức tối thiểu "
            f"theo quy định ({min_sem_credits} tín chỉ trong học kỳ chính)"
        )
    if has_f:
        disqualifications.append("Có học phần bị điểm F trong học kỳ xét")
    if penalty:
        disqualifications.append(f"Bị kỷ luật mức '{penalty}' trong học kỳ xét")

    if disqualifications:
        return {
            "matched": False,
            "tier": None,
            "disqualified": True,
            "explanation": (
                f"Với {_scores(gpa, drl)}, dù điểm số đạt mức xét nhưng sinh viên **KHÔNG ĐỦ ĐIỀU KIỆN** "
                f"nhận học bổng khuyến khích học tập do vi phạm điều kiện xét:\n"
                + "\n".join([f"- {d}" for d in disqualifications])
            ),
            "reference": reference,
        }

    # Duyệt từ tier cao nhất (Xuất sắc) xuống thấp nhất (Khá)
    for tier in tiers:
        conds = tier.get("conditions", {})
        gpa_min = conds.get("gpa_min", 0)
        drl_min = conds.get("drl_min", 0)

        gpa_ok = gpa is not None and gpa >= gpa_min
        drl_ok = drl is not None and drl >= drl_min

        if gpa_ok and drl_ok:
            extra_notes = []
            if credits is not None:
                extra_notes.append(f"đăng ký {int(credits)} tín chỉ (≥ {min_sem_credits} tín chỉ tối thiểu)")
            if ("has_f" in params and not has_f) or not has_f:
                extra_notes.append("không có môn nào bị điểm F")
            if not penalty:
                extra_notes.append("không bị kỷ luật")
            cond_str = f" và thỏa mãn đầy đủ các điều kiện xét ({', '.join(extra_notes)})" if extra_notes else ""

            return {
                "matched": True,
                "tier": tier["name"],
                "reward": tier.get("reward", ""),
                "reward_percent": tier.get("reward_percent"),
                "explanation": (
                    f"Với ĐTB {gpa} (≥ {gpa_min}) và ĐRL {drl} (≥ {drl_min}){cond_str}, "
                    f"sinh viên đủ điều kiện nhận **Học bổng loại {tier['name']}** — "
                    f"Mức: {tier.get('reward', '')}."
                ),
                "reference": reference,
            }

    # Không đạt tier nào do điểm chưa đủ
    lowest = tiers[-1] if tiers else {}
    lowest_conds = lowest.get("conditions", {})
    reasons = []
    if gpa is not None and gpa < lowest_conds.get("gpa_min", 0):
        reasons.append(f"ĐTB {gpa} chưa đạt mức tối thiểu {lowest_conds['gpa_min']}")
    if drl is not None and drl < lowest_conds.get("drl_min", 0):
        reasons.append(f"ĐRL {drl} chưa đạt mức tối thiểu {lowest_conds['drl_min']}")
    if not reasons and (gpa is None or drl is None):
        # Giá trị đã nêu đều đạt ngưỡng thấp nhất, chỉ thiếu dữ kiện: không được kết luận "chưa đủ điều kiện"
        explanation = (f"Với {_scores(gpa, drl)}, chưa đủ dữ kiện để kết luận về học bổng khuyến khích học tập; "
                       f"cần thêm {'ĐTB học kỳ' if gpa is None else 'điểm rèn luyện'}.")
    else:
        reason_str = " và ".join(reasons) if reasons else "chưa đạt ngưỡng tối thiểu"
        explanation = (f"Với {_scores(gpa, drl)}, sinh viên **chưa đủ điều kiện** "
                       f"nhận học bổng khuyến khích học tập vì {reason_str}.")

    return {
        "matched": False,
        "tier": None,
        "explanation": explanation,
        "reference": reference,
    }
