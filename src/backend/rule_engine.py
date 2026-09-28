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
    if any(kw in q for kw in scholarship_kws) and numbers:
        params: Dict[str, Any] = {}
        # Heuristic: Phân biệt GPA (thang 10, thường < 10.1) vs DRL (thang 100, thường > 10)
        for n in numbers:
            if n <= 10.0 and "gpa" not in params:
                params["gpa"] = n
            elif n > 10.0 and "drl" not in params:
                params["drl"] = n

        # Nếu có 2 số nhưng chưa phân biệt được, dùng thứ tự xuất hiện
        if len(numbers) >= 2 and len(params) < 2:
            # Thử pattern: "điểm rèn luyện X ... điểm trung bình Y"
            drl_match = re.search(r'(?:rèn luyện|đrl|drl)[^\d]*(\d+(?:[.,]\d+)?)', q)
            gpa_match = re.search(r'(?:trung bình|đtb|gpa|điểm tích lũy)[^\d]*(\d+(?:[.,]\d+)?)', q)
            if drl_match:
                params["drl"] = float(drl_match.group(1).replace(',', '.'))
            if gpa_match:
                params["gpa"] = float(gpa_match.group(1).replace(',', '.'))

        if params:
            return {"rule_type": "scholarship", "params": params, "raw_question": question}

    # --- Nhóm 2: Hạ bậc xếp loại tốt nghiệp ---
    grad_kws = [
        "hạ bậc", "hạ 1 bậc", "hạ một bậc", "tốt nghiệp",
        "xếp loại tốt nghiệp", "tín chỉ học lại", "tín chỉ rớt",
    ]
    if any(kw in q for kw in grad_kws) and numbers:
        params = {}
        # Tìm số tín chỉ học lại / rớt
        retake_match = re.search(r'(?:học lại|rớt|nợ|không đạt)[^\d]*(\d+)', q)
        total_match = re.search(r'(?:tổng|tổng cộng|tích lũy)[^\d]*(\d+)', q)
        if retake_match:
            params["retake_credits"] = float(retake_match.group(1))
        if total_match:
            params["total_credits"] = float(total_match.group(1))
        # Nếu chỉ có 2 số, giả định: số nhỏ = rớt, số lớn = tổng
        if len(numbers) >= 2 and len(params) < 2:
            sorted_nums = sorted(numbers)
            params.setdefault("retake_credits", sorted_nums[0])
            params.setdefault("total_credits", sorted_nums[-1])

        if "retake_credits" in params and "total_credits" in params:
            return {"rule_type": "graduation_downgrade", "params": params, "raw_question": question}

    # --- Nhóm 3: Cảnh báo học vụ ---
    warning_kws = [
        "cảnh báo học vụ", "cảnh báo", "buộc thôi học",
        "bị đuổi học", "nghỉ học",
    ]
    if any(kw in q for kw in warning_kws) and numbers:
        params = {}
        gpa_match = re.search(r'(?:gpa|điểm trung bình|đtb|tích lũy)[^\d]*(\d+[.,]?\d*)', q)
        year_match = re.search(r'(?:năm|năm thứ)\s*(\d+)', q)
        if gpa_match:
            params["gpa4"] = float(gpa_match.group(1).replace(',', '.'))
        if year_match:
            params["year"] = int(year_match.group(1))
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
    scholarship_rules = rules.get("scholarship", {})
    tiers = scholarship_rules.get("tiers", [])
    reference = scholarship_rules.get("reference", "")

    if not tiers:
        return None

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

    # Không đạt tier nào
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
    """Kiểm tra có bị hạ 1 bậc xếp loại tốt nghiệp không."""
    retake = params.get("retake_credits", 0)
    total = params.get("total_credits", 1)
    grad_rules = rules.get("graduation", {})
    downgrade = grad_rules.get("downgrade_conditions", {})
    reference = grad_rules.get("reference", "")

    max_pct = downgrade.get("max_retake_credit_percent", 5.0)
    actual_pct = round((retake / total) * 100, 2) if total > 0 else 0

    is_downgraded = actual_pct > max_pct

    return {
        "is_downgraded": is_downgraded,
        "retake_credits": retake,
        "total_credits": total,
        "actual_percent": actual_pct,
        "threshold_percent": max_pct,
        "explanation": (
            f"Tỷ lệ tín chỉ học lại: {retake}/{total} = **{actual_pct}%** "
            f"(ngưỡng tối đa: {max_pct}%). "
            + (f"Vượt ngưỡng → **Bị hạ 1 bậc** xếp loại tốt nghiệp."
               if is_downgraded else
               f"Chưa vượt ngưỡng → **Không bị hạ bậc** xếp loại tốt nghiệp.")
        ),
        "reference": reference,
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
