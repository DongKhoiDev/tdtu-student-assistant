"""Rule Engine: Bộ xử lý tính toán quy chế học vụ TDTU.

Kiến trúc Hybrid (Cách 3):
  1. Tầng tĩnh (Static):  Đọc configs/academic_rules.yaml → tính toán chính xác 100%.
  2. Tầng động (Dynamic): Nếu câu hỏi chứa số liệu nhưng không khớp rule nào trong YAML,
                           RAG sẽ truy xuất tài liệu gốc, LLM trích xuất bảng/ngưỡng rồi
                           hàm Python thực hiện phép so sánh.

Cơ chế phát hiện intent tính toán:
  - detect_calculation_intent(question) → trả về dict mô tả loại tính toán + tham số.
  - evaluate(intent_result, contexts) → kết quả xác định, kèm trích dẫn quy chế.

Module này hoạt động như một "bước chặn trước" (pre-generation interceptor):
  Nếu câu hỏi liên quan đến tính toán → trả kết quả xác định 100%,
  LLM chỉ cần diễn đạt lại cho tự nhiên thay vì tự suy luận số học.
"""

import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

# Cache singleton
_RULES: Optional[Dict] = None


# ============================================================
# 1. Load & Cache Rules
# ============================================================

def _load_rules(rules_path: Optional[str] = None) -> Dict:
    """Load academic_rules.yaml (singleton cache)."""
    global _RULES
    if _RULES is not None:
        return _RULES

    if rules_path is None:
        rules_path = str(Path(__file__).resolve().parents[2] / "configs" / "academic_rules.yaml")

    try:
        from src.common.io_utils import load_config
        _RULES = load_config(rules_path) or {}
    except Exception as e:
        logger.warning("Không thể load academic_rules.yaml: %s", e)
        _RULES = {}

    return _RULES


# ============================================================
# 2. Phát hiện Intent tính toán trong câu hỏi
# ============================================================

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
    q = question.lower().strip()
    numbers = _extract_numbers(q)

    # --- Nhóm 1: Học bổng khuyến khích học tập ---
    scholarship_kws = [
        "học bổng", "hb ", "hbkkht", "khuyến khích học tập",
        "xét học bổng", "được học bổng", "nhận học bổng",
    ]
    if any(kw in q for kw in scholarship_kws):
        params: Dict[str, Any] = {}
        # Tìm GPA và DRL
        drl_match = re.search(r'(?:rèn luyện|đrl|drl)[^\d]*(\d+(?:[.,]\d+)?)', q)
        gpa_match = re.search(r'(?:trung bình|đtb|gpa|học tập)[^\d]*(\d+(?:[.,]\d+)?)', q)
        if drl_match:
            params["drl"] = float(drl_match.group(1).replace(',', '.'))
        if gpa_match:
            params["gpa"] = float(gpa_match.group(1).replace(',', '.'))

        # Heuristic phân biệt nếu regex trên không khớp
        if "gpa" not in params or "drl" not in params:
            for n in numbers:
                if n <= 10.0 and "gpa" not in params:
                    params["gpa"] = n
                elif n > 10.0 and "drl" not in params:
                    params["drl"] = n

        # Tìm số tín chỉ đăng ký trong kỳ (ví dụ: đăng ký 11 tín chỉ)
        sem_tc = re.search(r'(\d+)\s*(?:tín chỉ|tín|tc)', q)
        if sem_tc:
            params["credits"] = float(sem_tc.group(1))

        # Tìm điểm F hoặc rớt môn
        if re.search(r'(?:điểm f|bị f|rớt môn|học lại|nợ môn)', q):
            params["has_f"] = True

        # Tìm mức kỷ luật
        for pen in ["buộc thôi học", "đình chỉ", "cảnh cáo", "khiển trách"]:
            if pen in q:
                params["penalty"] = pen
                break

        if "gpa" in params or "drl" in params:
            return {"rule_type": "scholarship", "params": params, "raw_question": question}

    # --- Nhóm 2: Hạ bậc & Xếp loại tốt nghiệp ---
    grad_kws = [
        "hạ bậc", "hạ 1 bậc", "hạ một bậc", "tốt nghiệp",
        "xếp loại tốt nghiệp", "hạng tốt nghiệp", "tín chỉ học lại", "tín chỉ rớt",
        "loại tốt nghiệp", "xét tốt nghiệp",
    ]
    if any(kw in q for kw in grad_kws):
        params = {}
        # 1. Tín chỉ học lại / rớt (bắt chính xác số đi liền với tín chỉ, bỏ qua số môn)
        retake_tc = re.search(r'(?:học lại|rớt|nợ|không đạt|điểm f|thi lại)[^\d.,\n]*?(?:(\d+)\s*môn[^\d.,\n]*)?(\d+)\s*(?:tín chỉ|tín|tc)', q)
        if retake_tc:
            params["retake_credits"] = float(retake_tc.group(2))
        else:
            retake_rev = re.search(r'(\d+)\s*(?:tín chỉ|tín|tc)[^\d.,\n]*?(?:học lại|rớt|nợ|không đạt|điểm f|thi lại)', q)
            if retake_rev:
                params["retake_credits"] = float(retake_rev.group(1))

        # 2. Tổng tín chỉ toàn chương trình đào tạo
        total_tc = re.search(r'(?:tổng cộng|tổng số|toàn chương trình|chương trình đào tạo|ctđt|chương trình|tổng)\s*(?:của em)?\s*(?:có)?[^\d.,\n]*(\d+)\s*(?:tín chỉ|tín|tc)', q)
        if total_tc:
            params["total_credits"] = float(total_tc.group(1))
        else:
            # Fallback nếu câu có số 3 chữ số (thường là tổng tín chỉ CTĐT 100-200)
            large_nums = [n for n in numbers if 100 <= n <= 200]
            if large_nums:
                params["total_credits"] = float(large_nums[0])

        # 3. GPA tích lũy
        gpa_match = re.search(r'(?:gpa|điểm tích lũy|đtbtl|đtb tích lũy|đtb toàn khóa|điểm trung bình tích lũy|điểm trung bình|đtb)[^\d]*(\d+[.,]\d+)', q)
        if gpa_match:
            params["gpa"] = float(gpa_match.group(1).replace(',', '.'))
        elif numbers:
            for n in numbers:
                # Điểm GPA có thể thuộc thang 10 (5.0 - 10.0) hoặc thang 4 (2.0 - 4.0)
                if 2.0 <= n <= 10.0 and n != params.get("retake_credits") and n != params.get("total_credits"):
                    params["gpa"] = n
                    break

        # 4. ĐRL toàn khóa
        drl_match = re.search(r'(?:đrl|drl|rèn luyện)[^\d]*(\d+)', q)
        if drl_match:
            params["drl"] = float(drl_match.group(1))

        # 5. Kỷ luật
        for pen in ["buộc thôi học", "đình chỉ", "cảnh cáo", "khiển trách"]:
            if pen in q:
                params["penalty"] = pen
                break

        if "retake_credits" in params or "gpa" in params or "total_credits" in params or "penalty" in params:
            return {"rule_type": "graduation_downgrade", "params": params, "raw_question": question}

    # --- Nhóm 3: Cảnh báo học vụ ---
    warning_kws = [
        "cảnh báo học vụ", "cảnh báo", "buộc thôi học",
        "bị đuổi học", "nghỉ học",
    ]
    if any(kw in q for kw in warning_kws) and numbers:
        params = {}
        gpa_match = re.search(r'(?:gpa|điểm trung bình|đtb|tích lũy)[^\d]*(\d+[.,]?\d*)', q)
        year_match = re.search(r'(?:năm|năm thứ)\s*(\d+|nhất|một|hai|ba|tư|bốn)', q)
        if gpa_match:
            params["gpa4"] = float(gpa_match.group(1).replace(',', '.'))
        if year_match:
            y_val = year_match.group(1)
            word_to_num = {"nhất": 1, "một": 1, "hai": 2, "ba": 3, "tư": 4, "bốn": 4}
            params["year"] = word_to_num.get(y_val, int(y_val) if y_val.isdigit() else 1)
        # Heuristic: nếu có 1 số < 4.0, coi là GPA hệ 4
        if "gpa4" not in params:
            for n in numbers:
                if n <= 4.0:
                    params["gpa4"] = n
                    break
        if params:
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
            for n in numbers:
                if 0 <= n <= 100:
                    return {
                        "rule_type": "drl_classification",
                        "params": {"drl": n},
                        "raw_question": question,
                    }

    return None


# ============================================================
# 3. Evaluate: Tính toán xác định dựa trên rules
# ============================================================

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
                f"Với ĐTB {gpa} và ĐRL {drl}, dù điểm số đạt mức xét nhưng sinh viên **KHÔNG ĐỦ ĐIỀU KIỆN** "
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
            return {
                "matched": True,
                "tier": tier["name"],
                "reward": tier.get("reward", ""),
                "reward_percent": tier.get("reward_percent"),
                "explanation": (
                    f"Với ĐTB {gpa} (≥ {gpa_min}) và ĐRL {drl} (≥ {drl_min}), "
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
    reason_str = " và ".join(reasons) if reasons else "chưa đạt ngưỡng tối thiểu"

    return {
        "matched": False,
        "tier": None,
        "explanation": (
            f"Với ĐTB {gpa} và ĐRL {drl}, sinh viên **chưa đủ điều kiện** "
            f"nhận học bổng khuyến khích học tập vì {reason_str}."
        ),
        "reference": reference,
    }


def _evaluate_graduation_downgrade(params: Dict, rules: Dict) -> Optional[Dict]:
    """Kiểm tra xếp loại tốt nghiệp ban đầu và xét điều kiện hạ bậc tốt nghiệp."""
    retake = params.get("retake_credits", 0.0)
    total = params.get("total_credits", 0.0)
    gpa = params.get("gpa")
    drl = params.get("drl")
    penalty = params.get("penalty")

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
            f"- **Khối lượng học lại**: Sinh viên học lại {retake}/{total} tín chỉ = **{actual_pct}%** "
            f"(ngưỡng tối đa cho phép: **{max_pct}%**). "
            + (f"→ **Vượt quá 5%** (Vi phạm điều kiện giữ hạng)." if retake_downgrade else f"→ **Không vượt quá 5%** (Không vi phạm).")
        )
    elif retake > 0:
        reasons.append(f"- **Khối lượng học lại**: {retake} tín chỉ.")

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

    return {
        "is_downgraded": is_downgraded,
        "initial_rank": initial_rank,
        "final_rank": final_rank,
        "retake_credits": retake,
        "total_credits": total,
        "actual_percent": actual_pct,
        "threshold_percent": max_pct,
        "explanation": "\n\n".join(lines),
        "reference": reference,
        "rule_type": "graduation_downgrade",
        "input_params": params,
    }


def _evaluate_academic_warning(params: Dict, rules: Dict) -> Optional[Dict]:
    """Kiểm tra cảnh báo học vụ theo GPA tích lũy hệ 4 và năm học."""
    gpa4 = params.get("gpa4")
    year = params.get("year", 1)
    warn_rules = rules.get("academic_warning", {})
    thresholds = warn_rules.get("thresholds_by_year", [])
    reference = warn_rules.get("reference", "")
    max_warnings = warn_rules.get("max_consecutive_warnings", 2)

    if gpa4 is None or not thresholds:
        return None

    # Tìm ngưỡng phù hợp theo năm
    applicable_threshold = None
    for t in thresholds:
        if year >= t.get("year", 0):
            applicable_threshold = t

    if applicable_threshold is None:
        applicable_threshold = thresholds[-1]

    min_gpa = applicable_threshold.get("gpa4_min", 0)
    is_warned = gpa4 < min_gpa

    return {
        "is_warned": is_warned,
        "gpa4": gpa4,
        "year": year,
        "threshold_gpa4": min_gpa,
        "max_consecutive_warnings": max_warnings,
        "explanation": (
            f"GPA tích lũy hệ 4: **{gpa4}** — "
            f"Ngưỡng cảnh báo năm thứ {year}: **{min_gpa}**. "
            + (f"GPA dưới ngưỡng → **Bị cảnh báo học vụ**. "
               f"Lưu ý: Nếu bị cảnh báo {max_warnings} lần liên tiếp sẽ bị buộc thôi học."
               if is_warned else
               f"GPA đạt ngưỡng → **Không bị cảnh báo học vụ**.")
        ),
        "reference": reference,
    }


def _evaluate_grade_conversion(params: Dict, rules: Dict) -> Optional[Dict]:
    """Quy đổi điểm hệ 10 sang hệ 4 và điểm chữ."""
    gpa10 = params.get("gpa10")
    scale = rules.get("grade_conversion", {}).get("scale", [])
    reference = rules.get("grade_conversion", {}).get("reference", "")

    if gpa10 is None or not scale:
        return None

    for entry in scale:
        if entry["gpa10_min"] <= gpa10 <= entry["gpa10_max"]:
            return {
                "gpa10": gpa10,
                "gpa4": entry["gpa4"],
                "letter": entry["letter"],
                "explanation": (
                    f"Điểm **{gpa10}** (hệ 10) quy đổi sang: "
                    f"**{entry['letter']}** (điểm chữ), **{entry['gpa4']}** (hệ 4)."
                ),
                "reference": reference,
            }

    return {
        "gpa10": gpa10,
        "explanation": f"Điểm {gpa10} nằm ngoài thang quy đổi hợp lệ (0 - 10).",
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


# Bảng dispatch: rule_type → hàm evaluate tương ứng
_EVALUATORS = {
    "scholarship": _evaluate_scholarship,
    "graduation_downgrade": _evaluate_graduation_downgrade,
    "academic_warning": _evaluate_academic_warning,
    "grade_conversion": _evaluate_grade_conversion,
    "drl_classification": _evaluate_drl_classification,
}


def evaluate(intent: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Hàm tổng hợp: Nhận intent từ detect_calculation_intent(), trả về kết quả tính toán.

    Args:
        intent: Dict từ detect_calculation_intent() với keys: rule_type, params, raw_question.

    Returns:
        Dict kết quả tính toán kèm explanation và reference.
        None nếu rule_type không được hỗ trợ.
    """
    rule_type = intent.get("rule_type", "")
    params = intent.get("params", {})
    rules = _load_rules()

    evaluator = _EVALUATORS.get(rule_type)
    if evaluator is None:
        logger.warning("Rule type '%s' chưa được hỗ trợ trong Rule Engine.", rule_type)
        return None

    try:
        result = evaluator(params, rules)
        if result:
            result["rule_type"] = rule_type
            result["input_params"] = params
            logger.info(
                "Rule Engine (%s): params=%s → %s",
                rule_type, params,
                result.get("explanation", "")[:80],
            )
        return result
    except Exception as e:
        logger.error("Rule Engine error (%s): %s", rule_type, e)
        return None
