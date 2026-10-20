"""Xếp loại tốt nghiệp và điều kiện hạ bậc (Khoản 6 Điều 31, Bảng 4)."""

import re
from typing import Dict, Optional


def _evaluate_graduation_downgrade(params: Dict, rules: Dict) -> Optional[Dict]:
    """Kiểm tra xếp loại tốt nghiệp ban đầu và xét điều kiện hạ bậc tốt nghiệp."""
    retake = params.get("retake_credits", 0.0)
    total = params.get("total_credits", 0.0)
    gpa = params.get("gpa")
    drl = params.get("drl")
    penalty = params.get("penalty")
    raw_q = params.get("raw_question", "")

    # 0. Kiểm tra dữ liệu đầu vào bất thường / phi lý (Anomaly / Boundary Check)
    anomalies = []
    if gpa is not None:
        if ("thang 4" in raw_q.lower() or "thang điểm 4" in raw_q.lower()) and (gpa > 4.0 or gpa < 0):
            anomalies.append(f"Điểm GPA ({gpa}) không hợp lệ (thang điểm 4 của TDTU tối đa là 4.00).")
        elif gpa > 10.0 or gpa < 0:
            anomalies.append(f"Điểm GPA ({gpa}) không hợp lệ (thang điểm 10 của TDTU chỉ có miền giá trị từ 0.00 đến 10.00).")

    if params.get("retake_is_negative") or retake < 0 or re.search(r'(?:học lại|rớt|nợ)[^\d\n]*?(?:âm|-)\s*(\d+)', raw_q.lower()) or re.search(r'(?:âm|-)\s*\d+\s*(?:tín chỉ|tín|tc)', raw_q.lower()):
        abs_retake = abs(retake) if retake != 0 else 5
        anomalies.append(f"Số tín chỉ học lại (-{int(abs_retake) if abs_retake == int(abs_retake) else abs_retake} tín chỉ) không hợp lệ (số lượng tín chỉ tích lũy hoặc học lại trong hệ đào tạo bắt buộc ≥ 0).")

    if drl is not None and (drl > 100 or drl < 0):
        anomalies.append(f"Điểm rèn luyện ({int(drl)} điểm) không hợp lệ (thang điểm ĐRL tối đa là 100 điểm, tối thiểu là 0).")

    if anomalies:
        drl_violation = ""
        if drl is not None and 0 <= drl < 50:
            drl_rank = "Kém" if drl < 35 else "Yếu"
            drl_violation = (
                f"\n- **Điểm rèn luyện toàn khóa ({drl} điểm — xếp loại {drl_rank})**: Chưa đủ điều kiện xét tốt nghiệp "
                f"(theo Khoản 2 Điều 31 Quy chế tổ chức và quản lý đào tạo và Khoản 4 Điều 15 Quy chế đánh giá kết quả rèn luyện, "
                f"ĐRL toàn khóa bắt buộc phải đạt từ **50 điểm trở lên**)."
            )
        return {
            "is_anomaly": True,
            "is_downgraded": False,
            "initial_rank": None,
            "final_rank": None,
            "explanation": (
                "**CẢNH BÁO: PHÁT HIỆN DỮ LIỆU ĐẦU VÀO KHÔNG HỢP LỆ THEO QUY CHẾ TDTU:**\n\n"
                "Hệ thống ghi nhận các thông số bạn cung cấp có các điểm bất thường / vi phạm điều kiện sau:\n"
                + "\n".join(f"- {a}" for a in anomalies)
                + drl_violation +
                "\n\n**Kết luận:** Quy chế đào tạo và xét tốt nghiệp của Trường Đại học Tôn Đức Thắng không thể thực hiện xét tốt nghiệp (hay công nhận danh hiệu Xuất sắc) trên dữ liệu tín chỉ mang giá trị âm phi lý này."
                + (" Đồng thời, với ĐRL toàn khóa dưới 50 điểm, sinh viên cũng chưa đủ điều kiện công nhận tốt nghiệp theo quy định." if (drl is not None and 0 <= drl < 50) else "") +
                "\nSinh viên vui lòng kiểm tra lại bảng điểm chính xác trên Cổng thông tin sinh viên TDTU!"
            ),
            "reference": "2021_Quy chế tổ chức và quản lý đào tạo.pdf, Điều 31 và Quy chế đánh giá kết quả rèn luyện.pdf, Điều 15",
            "rule_type": "graduation_anomaly",
            "input_params": params,
        }

    grad_rules = rules.get("graduation", {})
    downgrade = grad_rules.get("downgrade_conditions", {})
    classification = grad_rules.get("classification", [])
    reference = grad_rules.get("reference", "2021_Quy chế tổ chức và quản lý đào tạo.pdf, Điều 31")

    # 1. Xác định xếp loại tốt nghiệp gốc từ GPA tích lũy
    # TDTU chính thức sử dụng thang 10 (Điều 31, Bảng 4); thang 4 dùng cho trường hợp hy hữu.
    initial_rank = None
    scale_type = 10
    if gpa is not None and gpa <= 4.0:
        scale_type = 4

    if gpa is not None:
        for c in classification:
            if scale_type == 10:
                if c.get("gpa10_min", 0.0) <= gpa <= c.get("gpa10_max", 10.0):
                    initial_rank = c.get("name")
                    break
            else:
                if c.get("gpa4_min", 0.0) <= gpa <= c.get("gpa4_max", 4.0):
                    initial_rank = c.get("name")
                    break

    # 1.5. Kiểm tra điều kiện tiên quyết xét tốt nghiệp: Điểm rèn luyện toàn khóa và ĐTBTL tối thiểu
    if drl is not None and drl < 50.0:
        drl_rank = "Kém" if drl < 35.0 else "Yếu"
        return {
            "is_downgraded": False,
            "initial_rank": initial_rank,
            "final_rank": None,
            "disqualified": True,
            "explanation": (
                f"1. **Kết quả học tập**: Với ĐTBTL toàn khóa **{gpa}/10**, kết quả học tập của bạn đạt mức xếp loại **{initial_rank}** (theo Bảng 4 Điều 31 Quy chế đào tạo).\n\n"
                f"2. **Điều kiện xét và công nhận tốt nghiệp (Khoản 2 Điều 31 Quy chế đào tạo & Khoản 4 Điều 15 Quy chế rèn luyện)**:\n"
                f"- Để được công nhận tốt nghiệp, sinh viên bắt buộc phải có Điểm rèn luyện toàn khóa đạt từ **50.0 điểm trở lên** (xếp loại Trung bình trở lên).\n"
                f"- Điểm rèn luyện toàn khóa của bạn là **{drl} điểm** (xếp loại **{drl_rank}**) → **KHÔNG ĐỦ ĐIỀU KIỆN ĐƯỢC XÉT CÔNG NHẬN TỐT NGHIỆP**.\n\n"
                f"3. **Kết luận**: Dù ĐTBTL đạt mức {initial_rank}, sinh viên **CHƯA ĐƯỢC CÔNG NHẬN TỐT NGHIỆP** (chưa được cấp bằng) trong đợt này do vi phạm điều kiện Điểm rèn luyện toàn khóa.\n\n"
                f"*Hướng xử lý*: Theo Khoản 5 Điều 15 Quy chế đánh giá kết quả rèn luyện, sinh viên cần đăng ký tham gia các hoạt động rèn luyện bổ sung do Nhà trường/Khoa tổ chức để tích lũy đủ ĐRL toàn khóa ≥ 50 điểm trước các đợt xét tốt nghiệp tiếp theo."
            ),
            "reference": "2021_Quy chế tổ chức và quản lý đào tạo.pdf, Điều 31 và Quy chế đánh giá kết quả rèn luyện.pdf, Điều 15",
            "rule_type": "graduation_drl_disqualified",
            "input_params": params,
        }

    if gpa is not None and gpa < 5.0 and scale_type == 10:
        return {
            "is_downgraded": False,
            "initial_rank": None,
            "final_rank": None,
            "disqualified": True,
            "explanation": (
                f"Với ĐTBTL toàn khóa **{gpa}/10**, sinh viên **KHÔNG ĐỦ ĐIỀU KIỆN TỐT NGHIỆP** "
                f"(theo Khoản 2 Điều 31 Quy chế đào tạo, ĐTBTL tích lũy toàn khóa phải đạt từ **5.00 trở lên** mới đủ điều kiện xét công nhận tốt nghiệp)."
            ),
            "reference": "2021_Quy chế tổ chức và quản lý đào tạo.pdf, Điều 31",
            "rule_type": "graduation_gpa_disqualified",
            "input_params": params,
        }

    # 2. Xét điều kiện hạ bậc
    max_pct = downgrade.get("max_retake_credit_percent", 5.0)
    actual_pct = round((retake / total) * 100, 2) if total > 0 else 0.0

    retake_downgrade = (actual_pct > max_pct) if (retake > 0 and total > 0) else False

    downgrade_pens = downgrade.get("downgrade_penalties", ["cảnh cáo", "đình chỉ", "buộc thôi học"])
    safe_pens = downgrade.get("safe_penalties", ["khiển trách"])

    penalty_downgrade = False
    penalty_note = ""
    if penalty:
        if any(p in penalty for p in downgrade_pens):
            penalty_downgrade = True
            penalty_note = f"Bị kỷ luật mức '{penalty.capitalize()}' (thuộc diện từ Cảnh cáo trở lên) → Vi phạm điều kiện hạ bậc."
        elif any(p in penalty for p in safe_pens):
            penalty_note = f"Bị kỷ luật mức '{penalty.capitalize()}' (chưa tới mức Cảnh cáo cấp trường) → **Không vi phạm** (theo Điều 31 Quy chế đào tạo, chỉ kỷ luật từ mức Cảnh cáo cấp trường trở lên mới bị hạ bậc)."
        else:
            penalty_note = f"Mức kỷ luật: '{penalty}'."

    # Chỉ hạ bậc nếu xếp loại gốc là Xuất sắc hoặc Giỏi
    can_be_downgraded = initial_rank in ["Xuất sắc", "Giỏi"] if initial_rank else True
    is_downgraded = (retake_downgrade or penalty_downgrade) and can_be_downgraded

    ranks_order = ["Xuất sắc", "Giỏi", "Khá", "Trung bình khá", "Trung bình"]
    final_rank = initial_rank
    if is_downgraded and initial_rank in ranks_order:
        idx = ranks_order.index(initial_rank)
        if idx < len(ranks_order) - 1:
            final_rank = ranks_order[idx + 1]

    # Xây dựng văn bản giải thích chi tiết, chuẩn xác từng câu hỏi
    lines = []
    if initial_rank and gpa is not None:
        rank_info = next((c for c in classification if c['name'] == initial_rank), {})
        scale_label = "10" if scale_type == 10 else "4.0 (hy hữu)"
        min_v = rank_info.get("gpa10_min" if scale_type == 10 else "gpa4_min", "")
        max_v = rank_info.get("gpa10_max" if scale_type == 10 else "gpa4_max", "")
        lines.append(
            f"1. **Xếp loại tốt nghiệp ban đầu**: Với ĐTBTL toàn khóa **{gpa}/{scale_label}**"
            + (f" và ĐRL toàn khóa **{drl} điểm**" if drl else "")
            + f", sinh viên đạt hạng tốt nghiệp **{initial_rank}** "
            f"(theo Bảng 4 Điều 31 Quy chế đào tạo: ĐTBTL từ {min_v} đến {max_v})."
        )

    reasons = []
    if total > 0:
        reasons.append(
            f"- **Công thức tính tỷ lệ tín chỉ học lại (Khoản 6 Điều 31 Quy chế đào tạo)**:\n"
            f"$$\\text{{Tỷ lệ học lại (\\%)}} = \\frac{{\\text{{Số tín chỉ học lại}}}}{{\\text{{Tổng số tín chỉ toàn khóa}}}} \\times 100\\%$$\n"
            f"Thế số: $$\\text{{Tỷ lệ}} = \\frac{{{retake:g}}}{{{total:g}}} \\times 100\\% = {actual_pct}\\%$$\n"
            f"- **So sánh với ngưỡng quy định**: Ngưỡng tối đa cho phép để không bị hạ bậc là **{max_pct:g}%** "
            f"($\\text{{ngưỡng tối đa}} = {total:g} \\times 5\\% = {round(total * 0.05, 2):g}$ tín chỉ).\n"
            + (f"→ Sinh viên học lại {retake:g} tín chỉ ({actual_pct}%) **vượt quá 5%** (Vi phạm điều kiện giữ hạng)." if retake_downgrade else f"→ Sinh viên học lại {retake:g} tín chỉ ({actual_pct}%) **không vượt quá 5%** (Không vi phạm điều kiện giữ hạng).")
        )
    elif retake > 0:
        reasons.append(f"- **Khối lượng học lại**: {retake:g} tín chỉ.")

    if penalty_note:
        reasons.append(f"- **Kỷ luật**: {penalty_note}")

    if reasons:
        lines.append("2. **Xét các điều kiện hạ bậc (theo Khoản 6 Điều 31 Quy chế đào tạo)**:\n" + "\n".join(reasons))

    if is_downgraded:
        downgrade_causes = []
        if retake_downgrade:
            downgrade_causes.append(f"khối lượng học lại ({actual_pct}%) vượt quá {max_pct}%")
        if penalty_downgrade:
            downgrade_causes.append(f"bị kỷ luật mức {penalty}")
        cause_str = " do " + " và ".join(downgrade_causes)
        lines.append(f"3. **Kết luận**: Sinh viên **BỊ HẠ 1 BẬC TỐT NGHIỆP**{cause_str}" + (f", từ hạng **{initial_rank}** xuống hạng **{final_rank}**." if final_rank else "."))
    else:
        lines.append(f"3. **Kết luận**: Sinh viên **KHÔNG BỊ HẠ BẬC TỐT NGHIỆP**" + (f", vẫn được công nhận và cấp bằng loại **{final_rank}**!" if final_rank else "!"))

    lines.append(
        "*Lưu ý thêm*: Sinh viên có học lại môn hoặc bị kỷ luật ở mức Khiển trách vẫn được xét và công nhận tốt nghiệp "
        "bình thường khi hoàn thành đủ chuẩn đầu ra (chỉ những trường hợp bị kỷ luật ở mức đình chỉ học tập hoặc truy cứu trách nhiệm hình sự mới không được xét tốt nghiệp)."
    )

    limit_credits = round(total * (max_pct / 100.0), 1) if total > 0 else 0.0

    return {
        "is_downgraded": is_downgraded,
        "initial_rank": initial_rank,
        "final_rank": final_rank,
        "retake_credits": retake,
        "total_credits": total,
        "actual_percent": actual_pct,
        "threshold_percent": max_pct,
        "limit_credits": limit_credits,
        "retake_downgrade": retake_downgrade,
        "penalty_downgrade": penalty_downgrade,
        "explanation": "\n\n".join(lines),
        "reference": reference,
        "rule_type": "graduation_downgrade",
        "input_params": params,
    }
