"""Tóm tắt "Hệ thống hiểu" từ câu hỏi (tham số đã trích, phần còn thiếu, số chưa dùng) + mức chắc chắn."""

import re
from typing import Any, Dict, List, Optional

from src.rules.extraction import _extract_numbers, _normalize_course_credits, _strip_third_party


_TOPICS = {
    "graduation_downgrade": "Xếp loại / hạ bậc tốt nghiệp",
    "academic_warning": "Cảnh báo kết quả học tập",
    "scholarship": "Học bổng khuyến khích học tập",
    "grade_conversion": "Quy đổi điểm môn học",
    "drl_classification": "Xếp loại điểm rèn luyện",
    "gpa_calculation": "Tính điểm trung bình học kỳ",
    "gpa_projection": "ĐTB tích lũy sau khi thêm môn mới",
}


def _fmt(v: Any) -> str:
    """8.65 → "8,65"; 140.0 → "140"."""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v).replace(".", ",")


def _unused_numbers(question: str, params: Dict[str, Any]) -> List[float]:
    """Các con số có trong câu hỏi mà Rule Engine không dùng tới: dấu hiệu có thể đã hiểu sai."""
    q = _normalize_course_credits(_strip_third_party(question.lower()))
    for pattern in (
        r"(?<!\w)(?:học kỳ|kỳ|hk)\s*(?:thứ\s*)?\d+",      # số thứ tự học kỳ
        r"năm\s*(?:thứ\s*)?\d+",                           # năm học / năm dương lịch
        r"(?:thang|hệ)\s*(?:điểm\s*)?\d+",                 # "thang 10", "hệ 4"
        r"(?:điều|khoản|bảng)\s*\d+",                      # trích dẫn quy chế
        r"\d+\s*(?:lần|đợt|môn|học kỳ|kỳ|năm)\b",          # số đếm
    ):
        q = re.sub(pattern, " ", q)
    used: List[float] = []

    def _collect(v):
        if isinstance(v, bool):
            return
        if isinstance(v, (int, float)):
            used.append(abs(float(v)))
        elif isinstance(v, (list, tuple)):
            for x in v:
                _collect(x)
        elif isinstance(v, dict):
            for x in v.values():
                _collect(x)
        elif isinstance(v, str):
            try:
                used.append(float(v.replace(",", ".")))
            except ValueError:
                pass

    for k, v in params.items():
        if k != "raw_question":
            _collect(v)
    return [n for n in _extract_numbers(q) if 1900 > n and not any(abs(n - u) <= 0.011 for u in used)]


def describe_understanding(rule_type: str, params: Dict[str, Any], result: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Tóm tắt những gì hệ thống hiểu từ câu hỏi để hiển thị cho sinh viên, kèm mức chắc chắn.

    confident = False khi thiếu tham số quyết định kết luận hoặc có số trong câu chưa được dùng;
    khi đó Rule Guard không ép kết luận và LLM phải trả lời có điều kiện, hỏi lại thông tin.
    """
    if rule_type not in _TOPICS:
        return None
    items: List[Dict[str, str]] = []
    missing: List[str] = []

    def add(label, value):
        items.append({"label": label, "value": value})

    if result.get("is_anomaly"):
        add("Dữ liệu", "không hợp lệ (ngoài miền giá trị)")
    elif rule_type == "graduation_downgrade":
        retake, total, gpa = params.get("retake_credits"), params.get("total_credits"), params.get("gpa")
        if retake is not None:
            pct = f" ({_fmt(result['actual_percent'])}%)" if total and result.get("actual_percent") is not None else ""
            add("Tín chỉ học lại", f"{_fmt(retake)}/{_fmt(total)}{pct}" if total else _fmt(retake))
        else:
            missing.append("số tín chỉ học lại")
        if total is None and retake:
            missing.append("tổng số tín chỉ của chương trình đào tạo")
        if gpa is not None:
            add("ĐTB tích lũy", f"{_fmt(gpa)} (thang 4)" if gpa <= 4.0 else _fmt(gpa))
        else:
            missing.append("điểm trung bình tích lũy")
        add("Kỷ luật", params.get("penalty") or "không nêu")
        if params.get("drl") is not None:
            add("Điểm rèn luyện", _fmt(params["drl"]))
    elif rule_type == "academic_warning":
        if params.get("consecutive_gpas"):
            add("ĐTBHK 2 học kỳ liên tiếp", " và ".join(_fmt(x) for x in params["consecutive_gpas"]))
        else:
            gpa = params.get("gpa")
            add("ĐTBHK", _fmt(gpa))
            sem, year = params.get("semester"), params.get("year")
            if sem is not None:
                add("Học kỳ", f"{sem}" + (f" (năm {year})" if year else ""))
            elif year:
                add("Năm học", str(year))
            elif gpa is not None and 2.0 <= gpa < 2.5:
                # Kết luận phụ thuộc học kỳ đầu (ngưỡng 2,00) hay học kỳ sau (2,50)
                missing.append("đây là học kỳ đầu của khóa học hay các học kỳ tiếp theo")
    elif rule_type == "scholarship":
        for key, label in (("gpa", "ĐTB học kỳ"), ("drl", "Điểm rèn luyện"), ("credits", "Tín chỉ đăng ký")):
            if params.get(key) is not None:
                add(label, _fmt(params[key]))
        if "has_f" in params:
            add("Môn điểm F", "có" if params["has_f"] else "không")
        if params.get("penalty"):
            add("Kỷ luật", params["penalty"])
        if not result.get("disqualified"):
            for key, label in (("gpa", "điểm trung bình học kỳ"), ("drl", "điểm rèn luyện"), ("credits", "số tín chỉ đăng ký")):
                if params.get(key) is None:
                    missing.append(label)
    elif rule_type == "grade_conversion":
        add("Điểm môn học", _fmt(result.get("gpa10", params.get("gpa10"))))
    elif rule_type == "drl_classification":
        add("Điểm rèn luyện", _fmt(params.get("drl")))
    elif rule_type == "gpa_projection":
        add("ĐTBTL hiện tại", f"{_fmt(params.get('current_gpa'))} ({_fmt(params.get('current_credits'))} tín chỉ)")
        add("Môn mới", f"{_fmt(params.get('new_credits'))} tín chỉ, điểm {_fmt(params.get('new_grade'))}")
        if params.get("target") is not None:
            add("Mục tiêu ĐTBTL", _fmt(params["target"]))
        if params.get("program_credits") is not None:
            add("Tổng tín chỉ chương trình", _fmt(params["program_credits"]))
        if params.get("remaining_credits") is not None:
            add("Tín chỉ còn lại (chưa tính)", _fmt(params["remaining_credits"]))
    elif rule_type == "gpa_calculation":
        for c in params.get("courses", []):
            add(c.get("course", "Môn học"), f"{c.get('credits')} tín chỉ, điểm {_fmt(c.get('grade'))}")
        if result.get("rank_determined") is False:
            missing.append("điểm số hệ 10 của các môn chỉ có điểm chữ")

    unused = [] if result.get("is_anomaly") else _unused_numbers(params.get("raw_question", ""), params)
    ambiguous = [f"số {_fmt(n)} trong câu hỏi chưa được dùng" for n in unused]
    return {
        "topic": _TOPICS[rule_type],
        "items": items,
        "missing": missing,
        "ambiguous": ambiguous,
        "confident": not missing and not ambiguous,
    }
