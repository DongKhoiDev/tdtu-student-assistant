"""Cảnh báo kết quả học tập và buộc thôi học (Điều 17)."""

from typing import Dict, Optional


def _evaluate_academic_warning(params: Dict, rules: Dict) -> Optional[Dict]:
    """Kiểm tra cảnh báo kết quả học tập và buộc thôi học theo Điều 17 Quy chế đào tạo TDTU 2021."""
    gpa = params.get("gpa")
    semester = params.get("semester")
    year = params.get("year", 1)
    consecutive_gpas = params.get("consecutive_gpas")
    is_scale_4 = params.get("is_scale_4", False)

    warn_rules = rules.get("academic_warning", {})
    reference = warn_rules.get("reference", "2021_Quy chế tổ chức và quản lý đào tạo.pdf, Điều 17")
    sem_thresholds = warn_rules.get("semester_gpa_thresholds", {})
    first_min = float(sem_thresholds.get("first_semester_min", 2.00))
    subsequent_min = float(sem_thresholds.get("subsequent_semesters_min", 2.50))
    consecutive_min = float(sem_thresholds.get("consecutive_two_semesters_min", 3.00))
    max_warnings = warn_rules.get("max_consecutive_warnings", 2)

    if gpa is None and not consecutive_gpas:
        return None

    # 0. Kiểm tra dữ liệu đầu vào bất thường / phi lý (Anomaly Guard)
    anomalies = []
    if gpa is not None:
        if is_scale_4 and (gpa < 0 or gpa > 4.0):
            anomalies.append(f"Điểm GPA ({gpa}) không hợp lệ (thang điểm 4 tối đa là 4.00 và không được âm).")
        elif not is_scale_4 and (gpa < 0 or gpa > 10.0):
            anomalies.append(f"Điểm trung bình học kỳ ({gpa}) không hợp lệ (thang điểm 10 của TDTU có miền giá trị từ 0.00 đến 10.00 và không được âm).")

    if anomalies:
        explanation = (
            "🚨 **PHÁT HIỆN DỮ LIỆU ĐẦU VÀO KHÔNG HỢP LỆ (ANOMALY GUARD)**:\n\n"
            + "\n".join(f"- {a}" for a in anomalies)
            + "\n\nHệ thống từ chối tính toán cảnh báo học vụ với dữ liệu điểm số phi thực tế nhằm đảm bảo tính chuẩn mực pháp quy."
        )
        return {
            "is_anomaly": True,
            "explanation": explanation,
            "reference": reference,
            "rule_type": "academic_warning",
            "input_params": params,
        }

    # 1. Trường hợp xét 2 học kỳ liên tiếp (Điểm a Khoản 1 Điều 17)
    if consecutive_gpas and len(consecutive_gpas) >= 2:
        gpa1, gpa2 = consecutive_gpas[0], consecutive_gpas[1]
        is_warned = (gpa1 < consecutive_min) and (gpa2 < consecutive_min)
        lines = [
            f"1. **Căn cứ pháp lý**: Theo **Điểm a Khoản 1 Điều 17 Quy chế tổ chức và quản lý đào tạo** ({reference}):",
            f"   - Sinh viên bị cảnh báo kết quả học tập nếu Điểm trung bình học kỳ (ĐTBHK) đạt dưới **{consecutive_min:.2f}** đối với **02 học kỳ liên tiếp**.",
            f"2. **Đối chiếu kết quả của sinh viên**:",
            f"   - Học kỳ 1: ĐTBHK = **{gpa1:.2f}** ({'dưới ngưỡng' if gpa1 < consecutive_min else 'đạt ngưỡng'}).",
            f"   - Học kỳ 2: ĐTBHK = **{gpa2:.2f}** ({'dưới ngưỡng' if gpa2 < consecutive_min else 'đạt ngưỡng'}).",
        ]
        if is_warned:
            lines.append(
                f"3. **Kết luận**: Cả 2 học kỳ liên tiếp đều có ĐTBHK dưới {consecutive_min:.2f} → Sinh viên **BỊ CẢNH BÁO KẾT QUẢ HỌC TẬP**!"
            )
        else:
            lines.append(
                f"3. **Kết luận**: Sinh viên **KHÔNG BỊ CẢNH BÁO KẾT QUẢ HỌC TẬP** theo diện 2 học kỳ liên tiếp (vì không đồng thời cả 2 kỳ dưới {consecutive_min:.2f})."
            )
        lines.append(
            f"⚠️ *Lưu ý quan trọng (Khoản 2 Điều 17)*: Sinh viên bị cảnh báo kết quả học tập **{max_warnings} lần liên tiếp** sẽ **BỊ BUỘC THÔI HỌC**."
        )
        return {
            "is_warned": is_warned,
            "consecutive_gpas": [gpa1, gpa2],
            "threshold_gpa": consecutive_min,
            "explanation": "\n\n".join(lines),
            "reference": reference,
            "rule_type": "academic_warning",
            "input_params": params,
        }

    # 2. Trường hợp xét theo từng học kỳ
    if semester == 1 and year > 1:
        # "Học kỳ 1 năm hai" không phải "học kỳ đầu của khóa học" → ngưỡng các học kỳ tiếp theo
        threshold = subsequent_min
        sem_desc = f"học kỳ 1 của năm thứ {year} (các học kỳ tiếp theo, không phải học kỳ đầu của khóa học)"
        rule_clause = "Điểm a Khoản 1 Điều 17"
    elif semester == 1:
        threshold = first_min
        sem_desc = "học kỳ đầu tiên của khóa học"
        rule_clause = "Điểm a Khoản 1 Điều 17"
    elif semester is not None and semester >= 2:
        threshold = subsequent_min
        sem_desc = f"học kỳ thứ {semester} (các học kỳ tiếp theo)"
        rule_clause = "Điểm a Khoản 1 Điều 17"
    elif year > 1:
        threshold = subsequent_min
        sem_desc = f"năm thứ {year} (các học kỳ tiếp theo)"
        rule_clause = "Điểm a Khoản 1 Điều 17"
    else:
        threshold = None
        sem_desc = None
        rule_clause = "Khoản 1 Điều 17"

    lines = [
        f"1. **Căn cứ pháp lý**: Theo **{rule_clause} Quy chế tổ chức và quản lý đào tạo** ({reference}):",
        f"   - Cảnh báo kết quả học tập được thực hiện theo từng học kỳ:",
        f"     + ĐTBHK đạt dưới **{first_min:.2f}** đối với học kỳ đầu tiên của khóa học.",
        f"     + ĐTBHK đạt dưới **{subsequent_min:.2f}** đối với các học kỳ tiếp theo.",
        f"     + Hoặc ĐTBHK đạt dưới **{consecutive_min:.2f}** đối với 02 học kỳ liên tiếp.",
    ]

    scale_note = ""
    if is_scale_4:
        scale_note = f" *(Lưu ý: Quy chế TDTU quy định xét cảnh báo dựa trên thang điểm 10. Điểm {gpa} hệ 4 được đối chiếu tương đương)*"

    if threshold is not None:
        is_warned = gpa < threshold
        lines.append(
            f"2. **Đối chiếu kết quả**: Sinh viên đang xét cho **{sem_desc}**, ngưỡng cảnh báo là ĐTBHK < **{threshold:.2f}**.{scale_note}\n"
            f"   - Điểm trung bình học kỳ của sinh viên: **{gpa:.2f}**."
        )
        if is_warned:
            lines.append(
                f"3. **Kết luận**: ĐTBHK ({gpa:.2f}) < {threshold:.2f} → Sinh viên **BỊ CẢNH BÁO KẾT QUẢ HỌC TẬP**!"
            )
        else:
            lines.append(
                f"3. **Kết luận**: ĐTBHK ({gpa:.2f}) ≥ {threshold:.2f} → Sinh viên **KHÔNG BỊ CẢNH BÁO KẾT QUẢ HỌC TẬP** trong học kỳ này."
            )
    else:
        # Trường hợp câu hỏi không nói rõ học kỳ nào
        is_warned = gpa < first_min
        lines.append(
            f"2. **Đối chiếu kết quả với ĐTBHK = {gpa:.2f}**:{scale_note}\n"
            f"   - **Nếu đây là học kỳ đầu tiên**: Ngưỡng cảnh báo là **{first_min:.2f}** → "
            + (f"Điểm {gpa:.2f} < {first_min:.2f} → **BỊ CẢNH BÁO KẾT QUẢ HỌC TẬP**." if gpa < first_min else f"Điểm {gpa:.2f} ≥ {first_min:.2f} → **Không bị cảnh báo**.")
            + f"\n   - **Nếu đây là học kỳ tiếp theo (từ kỳ 2 trở đi)**: Ngưỡng cảnh báo là **{subsequent_min:.2f}** → "
            + (f"Điểm {gpa:.2f} < {subsequent_min:.2f} → **BỊ CẢNH BÁO KẾT QUẢ HỌC TẬP**." if gpa < subsequent_min else f"Điểm {gpa:.2f} ≥ {subsequent_min:.2f} → **Không bị cảnh báo**.")
        )
        threshold = subsequent_min

    lines.append(
        f"⚠️ *Lưu ý quan trọng về Buộc thôi học (Khoản 2 Điều 17)*:\n"
        f"- Cảnh báo học tập được đưa ra nhằm giúp sinh viên chấn chỉnh phương án học tập.\n"
        f"- Sinh viên bị cảnh báo kết quả học tập **{max_warnings} lần liên tiếp** sẽ **BỊ BUỘC THÔI HỌC**."
    )

    return {
        "is_warned": is_warned,
        "gpa": gpa,
        "semester": semester,
        "year": year,
        "threshold_gpa": threshold,
        "max_consecutive_warnings": max_warnings,
        "explanation": "\n\n".join(lines),
        "reference": reference,
        "rule_type": "academic_warning",
        "input_params": params,
    }
