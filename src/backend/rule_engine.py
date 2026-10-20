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
from decimal import ROUND_HALF_UP, Decimal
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

    # --- Nhóm 0: Tính điểm trung bình học kỳ (GPA Calculation) từ danh sách môn ---
    # Không áp dụng cho các câu hỏi về tốt nghiệp / hạ bậc
    is_grad_query = any(kw in q for kw in ["tốt nghiệp", "xét tốt nghiệp", "hạ bậc", "hạng tốt nghiệp", "loại tốt nghiệp"])
    if not is_grad_query:
        course_matches = list(re.finditer(
            r'(?P<course>[^,;()]+?)\s*\(?\s*(?P<credits>\d+)\s*(?:tín chỉ|tín|tc)[^\w\n]*?(?:điểm|đạt|:)\s*(?P<grade>[A-Fa-f][+]|\b[A-Fa-f]\b|\b10(?:\.0)?\b|\b[0-9](?:[.,]\d+)?\b)\s*\)?',
            question,
            re.IGNORECASE
        ))
        if len(course_matches) >= 2 or (course_matches and any(kw in q for kw in ["tính giúp", "học kỳ", "đtbhk", "hệ 4", "thang 4", "điểm trung bình"])):
            courses = []
            for m in course_matches:
                raw_name = m.group("course").strip(" :,;")
                clean_name = re.sub(r'^(?:học kỳ này\s+)?(?:em\s+)?(?:học\s+)?(?:\d+\s+môn\s*[:\s]*)?', '', raw_name, flags=re.IGNORECASE).strip(" :,;")
                tc = int(m.group("credits"))
                grade_str = m.group("grade").strip().upper()
                courses.append({"course": clean_name, "credits": tc, "grade": grade_str})
            if courses:
                return {
                    "rule_type": "gpa_calculation",
                    "params": {"courses": courses, "raw_question": question},
                    "raw_question": question,
                }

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

        # Tìm mức kỷ luật (kiểm tra không bị phủ định)
        for pen in ["buộc thôi học", "đình chỉ", "cảnh cáo", "khiển trách"]:
            if pen in q:
                if not re.search(r'(?:không|chưa|chẳng|ko|k)\s*(?:bị\s*)?' + re.escape(pen), q):
                    params["penalty"] = pen
                    break

        if "gpa" in params or "drl" in params:
            params["raw_question"] = question
            return {"rule_type": "scholarship", "params": params, "raw_question": question}

    # --- Nhóm 2: Hạ bậc & Xếp loại tốt nghiệp ---
    grad_kws = [
        "hạ bậc", "hạ 1 bậc", "hạ một bậc", "tốt nghiệp",
        "xếp loại tốt nghiệp", "hạng tốt nghiệp", "tín chỉ học lại", "tín chỉ rớt",
        "loại tốt nghiệp", "xét tốt nghiệp",
    ]
    if any(kw in q for kw in grad_kws):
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
            frac_match = re.search(r'(?:học lại|rớt|nợ|không đạt)[^\d\n]*?(\d+)\s*(?:/|trên)\s*(\d+)\s*(?:tín chỉ|tín|tc)?', q)
            if not frac_match:
                frac_match = re.search(r'(\d+)\s*(?:/|trên)\s*(\d+)\s*(?:tín chỉ|tín|tc)[^\d\n]*?(?:học lại|rớt|nợ|không đạt)', q)
            if frac_match:
                params["retake_credits"] = float(frac_match.group(1))
                params["total_credits"] = float(frac_match.group(2))
            # Kiểm tra cụm từ phủ định (không có tín chỉ học lại, 0 tín chỉ học lại...)
            elif re.search(r'(?:không|chưa|chẳng|ko|k|0)\s*(?:có\s*)?(?:tín chỉ|tc)?\s*(?:nào\s*)?(?:học lại|rớt|nợ|không đạt|điểm f)', q):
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
        drl_match = re.search(r'(?:đrl|drl|rèn luyện)[^\d]*(\d+)', q)
        if drl_match:
            params["drl"] = float(drl_match.group(1))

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
        elif numbers:
            for n in numbers:
                # Điểm GPA có thể thuộc thang 10 hoặc thang 4
                if 2.0 <= n <= 10.0 and n != params.get("retake_credits") and n != params.get("total_credits") and n != params.get("drl"):
                    params["gpa"] = n
                    break

        # 5. Kỷ luật
        for pen in ["buộc thôi học", "đình chỉ", "cảnh cáo", "khiển trách"]:
            if pen in q:
                params["penalty"] = pen
                break

        if "retake_credits" in params or "gpa" in params or "total_credits" in params or "penalty" in params or "drl" in params:
            return {"rule_type": "graduation_downgrade", "params": params, "raw_question": question}

    # --- Nhóm 3: Cảnh báo học vụ & Buộc thôi học (Điều 17 Quy chế đào tạo) ---
    warning_kws = [
        "cảnh báo học vụ", "cảnh báo học tập", "cảnh báo kết quả học tập",
        "cảnh báo", "buộc thôi học", "bị đuổi học", "đuổi học", "nghỉ học",
    ]
    has_anomaly_sign = bool(re.search(r'(?:âm|-)\s*\d', q))
    if any(kw in q for kw in warning_kws) and (numbers or has_anomaly_sign):
        params: Dict[str, Any] = {"raw_question": question}

        # 1. Phát hiện học kỳ (semester)
        sem_match = re.search(r'(?:học kỳ|kỳ|hk)\s*(\d+|nhất|một|hai|ba|tư|bốn|đầu(?: tiên)?)', q)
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
            params["year"] = word_to_year.get(y_val, int(y_val) if y_val.isdigit() else 1)

        # 3. Làm sạch chuỗi trước khi trích xuất điểm để tránh ăn nhầm số thứ tự kỳ/năm
        clean_q = re.sub(r'(?:học kỳ|kỳ|hk)\s*(\d+|nhất|một|hai|ba|tư|bốn|đầu(?: tiên)?)', '', q, flags=re.IGNORECASE)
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
                clean_nums = _extract_numbers(clean_q)
                if clean_nums:
                    params["gpa"] = clean_nums[0]

        # Kiểm tra nếu câu hỏi cung cấp điểm của 2 kỳ liên tiếp
        all_clean_nums = _extract_numbers(clean_q)
        if len(all_clean_nums) >= 2 and all(0 <= n <= 10.0 for n in all_clean_nums[:2]):
            params["consecutive_gpas"] = all_clean_nums[:2]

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
    if semester == 1:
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


def _evaluate_gpa_calculation(params: Dict, rules: Dict) -> Optional[Dict]:
    """Tính điểm trung bình học kỳ theo thang điểm 10 (mặc định tại TDTU) từ danh sách môn học."""
    courses = params.get("courses", [])
    if not courses:
        return None

    LETTER_TO_10 = {
        "A+": 9.5, "A": 8.5,
        "B+": 8.0, "B": 7.0,
        "C+": 6.5, "C": 5.5,
        "D+": 5.0, "D": 4.0,
        "F": 0.0,
    }

    total_tc = sum(c.get("credits", 0) for c in courses)
    total_pts_10 = 0.0
    course_lines = []
    calc_terms_10 = []
    tc_terms_list = []

    for c in courses:
        name = c.get("course", "Môn học")
        tc = c.get("credits", 0)
        gr = c.get("grade", "").upper()
        try:
            gr_10 = float(gr)
        except ValueError:
            gr_10 = LETTER_TO_10.get(gr, 0.0)

        pts_10 = tc * gr_10
        total_pts_10 += pts_10
        course_lines.append(
            f"- **{name}**: {tc} tín chỉ, điểm {gr_10:.1f} → Điểm chất lượng: {tc} × {gr_10:.1f} = **{pts_10:.1f}** điểm"
        )
        calc_terms_10.append(f"{tc} \\times {gr_10:.1f}")
        tc_terms_list.append(str(tc))

    gpa_10 = round(total_pts_10 / total_tc, 2) if total_tc > 0 else 0.0

    # Xếp loại học lực theo Thang điểm 10 (Điều 28 Quy chế đào tạo TDTU):
    # Xuất sắc: 9.0 - 10.0
    # Giỏi: 8.0 - 8.99 (từ 8.0 trở lên mới đạt Giỏi)
    # Khá: 7.0 - 7.99
    # Trung bình: 5.0 - 6.99
    # Yếu/Kém: < 5.0
    if gpa_10 >= 9.0:
        rank_10 = "Xuất sắc"
        rank_desc = "từ 9.0 đến 10.0"
    elif gpa_10 >= 8.0:
        rank_10 = "Giỏi"
        rank_desc = "từ 8.0 đến 8.99"
    elif gpa_10 >= 7.0:
        rank_10 = "Khá"
        rank_desc = "từ 7.0 đến cận 8.0 (quy chế quy định từ 8.0 trở lên mới đạt loại Giỏi)"
    elif gpa_10 >= 5.0:
        rank_10 = "Trung bình"
        rank_desc = "từ 5.0 đến 6.99"
    else:
        rank_10 = "Yếu/Kém"
        rank_desc = "dưới 5.0"

    # Xét cảnh báo học vụ theo Điều 17 Quy chế đào tạo TDTU
    if gpa_10 < 2.00:
        is_warned = True
        warn_msg = f"- Với ĐTBHK đạt **{gpa_10:.2f}** (< 2.00), sinh viên **BỊ CẢNH BÁO KẾT QUẢ HỌC TẬP** (áp dụng cho cả học kỳ đầu tiên lẫn các học kỳ tiếp theo)."
    elif gpa_10 < 2.50:
        is_warned = True
        warn_msg = (
            f"- Với ĐTBHK đạt **{gpa_10:.2f}**:\n"
            f"  + Nếu là học kỳ đầu tiên (ngưỡng 2.00): Sinh viên **chưa bị cảnh báo**.\n"
            f"  + Nếu là học kỳ tiếp theo (ngưỡng 2.50): Sinh viên **BỊ CẢNH BÁO KẾT QUẢ HỌC TẬP**."
        )
    else:
        is_warned = False
        warn_msg = f"- Với ĐTBHK đạt **{gpa_10:.2f}** (≥ 2.50), sinh viên **KHÔNG BỊ CẢNH BÁO KẾT QUẢ HỌC TẬP** trong học kỳ này."

    calc_str_10 = " + ".join(calc_terms_10)
    tc_terms = " + ".join(tc_terms_list)

    explanation = (
        f"1. **Chi tiết điểm các học phần (Thang điểm 10)**:\n\n"
        + "\n".join(course_lines)
        + f"\n\n2. **Công thức tính điểm trung bình học kỳ (Khoản 4 Điều 27 Quy chế đào tạo)**:\n\n"
        f"$$\n\\text{{ĐTBHK}} = \\frac{{\\sum_{{i=1}}^{{n}} (a_i \\times n_i)}}{{\\sum_{{i=1}}^{{n}} n_i}}\n$$\n\n"
        f"**Trong đó:**\n"
        f"- $a_i$: Điểm số của học phần thứ $i$ (theo thang điểm 10).\n"
        f"- $n_i$: Số tín chỉ của học phần thứ $i$.\n"
        f"- $n$: Tổng số học phần đã học trong học kỳ ($n = {len(courses)}$).\n\n"
        f"**Thế số vào công thức:**\n"
        f"- Tổng số tín chỉ: $\\sum_{{i=1}}^{{n}} n_i = {tc_terms} = {total_tc}$ tín chỉ.\n"
        f"- Tổng điểm chất lượng: $\\sum_{{i=1}}^{{n}} (a_i \\times n_i) = {calc_str_10} = {total_pts_10:.1f}$ điểm.\n\n"
        f"$$\n\\text{{ĐTBHK}} = \\frac{{{calc_str_10}}}{{{tc_terms}}} = \\frac{{{total_pts_10:.1f}}}{{{total_tc}}} = {gpa_10:.2f}\n$$\n\n"
        f"3. **Xếp loại học lực học kỳ (theo Điều 28 Quy chế đào tạo)**:\n\n"
        f"- Tiêu chuẩn xếp loại học lực theo thang điểm 10 tại TDTU:\n"
        f"  + **Xuất sắc**: Từ 9.00 đến 10.00\n"
        f"  + **Giỏi**: Từ 8.00 đến cận 9.00 (theo quy định: **từ 8.00 trở lên mới đạt loại Giỏi**)\n"
        f"  + **Khá**: Từ 7.00 đến cận 8.00\n"
        f"  + **Trung bình**: Từ 5.00 đến cận 7.00\n"
        f"  + **Yếu / Kém**: Dưới 5.00\n"
        f"- Với ĐTBHK đạt **{gpa_10:.2f}**, sinh viên xếp loại học lực học kỳ: **{rank_10}** ({rank_desc}).\n\n"
        f"4. **Xét cảnh báo kết quả học tập (theo Điều 17 Quy chế đào tạo)**:\n\n"
        f"- Theo quy định của TDTU (Điểm a Khoản 1 Điều 17), sinh viên bị cảnh báo kết quả học tập nếu ĐTBHK dưới **2.00** (đối với học kỳ đầu tiên), "
        f"dưới **2.50** (đối với các học kỳ tiếp theo), hoặc dưới **3.00** đối với 02 học kỳ liên tiếp.\n"
        f"{warn_msg}\n"
        f"- *Lưu ý*: Sinh viên bị cảnh báo kết quả học tập 02 lần liên tiếp sẽ **bị buộc thôi học**."
    )

    return {
        "rule_type": "gpa_calculation",
        "gpa_10": gpa_10,
        "total_credits": total_tc,
        "rank_10": rank_10,
        "is_warned": is_warned,
        "explanation": explanation,
        "reference": "2021_Quy chế tổ chức và quản lý đào tạo.pdf, Điều 17 (Cảnh báo học tập), Điều 27 (Cách tính ĐTB) và Điều 28 (Xếp loại học lực)",
        "input_params": params,
    }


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


# Bảng dispatch: rule_type → hàm evaluate tương ứng
_EVALUATORS = {
    "scholarship": _evaluate_scholarship,
    "graduation_downgrade": _evaluate_graduation_downgrade,
    "academic_warning": _evaluate_academic_warning,
    "grade_conversion": _evaluate_grade_conversion,
    "drl_classification": _evaluate_drl_classification,
    "gpa_calculation": _evaluate_gpa_calculation,
    "gpa_formula": _evaluate_gpa_formula,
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
