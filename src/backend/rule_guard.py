"""Rule Guard: ràng buộc LLM bằng kết quả tính toán tất định của Rule Engine.

Vai trò phân công:
  - Rule Engine : trích tham số và TÍNH (số liệu, kết luận đúng/sai theo ngưỡng).
  - LLM         : DIỄN GIẢI kết quả đó cho sinh viên, kết hợp các điều khoản truy xuất được.
  - Rule Guard  : KIỂM TRA IM LẶNG (Silent Check):
                  + Kết luận đúng (boolean) -> giữ nguyên câu trả lời của LLM, không chèn gì (chỉ ghi log debug).
                  + Kết luận đúng nhưng thiếu số liệu -> chỉ nối 1 dòng số liệu ngắn.
                  + Kết luận sai (đảo ngược kết luận) -> THAY THẾ (không nối thêm) bằng kết quả chuẩn của Rule Engine.
                  + Chấp nhận các cách diễn đạt tương đương (7.0 tín chỉ, 5%, 2.86, 2,86).

Ngoại lệ: dữ liệu đầu vào phi lý (`is_anomaly`) được từ chối tất định, không qua LLM.
"""

import logging
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

# Giá trị do Rule Engine TÍNH RA mà câu trả lời nên đối chiếu.
_NUMERIC_ANCHOR_KEYS = (
    "gpa_10", "gpa4", "threshold_gpa", "actual_percent", "threshold_percent",
)
_DERIVED_TOTAL_CREDITS_RULES = ("gpa_calculation",)

# Sai số cho phép khi so khớp số học (làm tròn 2 chữ số thập phân).
_NUMBER_TOLERANCE = 0.011

_NUMBER_RE = re.compile(r"(?<![\d.,])(\d+(?:[.,]\d+)?)")


def should_bypass_llm(rule_fact: Optional[Dict]) -> bool:
    """Dữ liệu đầu vào phi lý -> trả lời tất định, không để LLM suy diễn."""
    return bool(rule_fact and rule_fact.get("is_anomaly"))


def build_rule_context(rule_fact: Dict) -> Dict:
    """Đóng gói facts của Rule Engine thành context có cấu trúc số liệu tính sẵn cho LLM."""
    rule_type = rule_fact.get("rule_type", "unknown")
    chunk_id = f"rule_engine_{rule_type}"

    summary_lines = ["[KẾT QUẢ ĐÃ TÍNH TOÁN XÁC ĐỊNH TỪ QUY CHẾ TDTU - HÃY DÙNG ĐÚNG CÁC SỐ LIỆU VÀ KẾT LUẬN NÀY]"]

    if rule_type == "graduation_downgrade":
        initial = rule_fact.get("initial_rank", "N/A")
        final = rule_fact.get("final_rank", initial)
        retake = rule_fact.get("retake_credits", 0)
        total = rule_fact.get("total_credits", 0)
        actual_pct = rule_fact.get("actual_percent", 0.0)
        max_pct = rule_fact.get("threshold_percent", 5.0)
        limit_cred = rule_fact.get("limit_credits", round(total * max_pct / 100.0, 1) if total else 0.0)
        is_down = rule_fact.get("is_downgraded", False)

        summary_lines.append(f"- Xếp loại tốt nghiệp ban đầu: {initial}")
        summary_lines.append(f"- Số tín chỉ học lại: {retake:g}/{total:g} tín chỉ -> Tỷ lệ học lại thực tế: {actual_pct}%")
        summary_lines.append(f"- Ngưỡng tối đa cho phép: {max_pct:g}% (tương đương tối đa {limit_cred:g} tín chỉ)")
        summary_lines.append(f"- Vi phạm tỷ lệ học lại: {f'CÓ (vượt ngưỡng {max_pct:g}%)' if actual_pct > max_pct else f'KHÔNG (không vượt ngưỡng {max_pct:g}%)'}")
        if rule_fact.get("input_params", {}).get("penalty"):
            pen = rule_fact["input_params"]["penalty"]
            summary_lines.append(f"- Kỷ luật: {pen} -> {'BỊ HẠ BẬC' if rule_fact.get('penalty_downgrade') else 'KHÔNG vi phạm điều kiện hạ bậc'}")
        summary_lines.append(f"- KẾT LUẬN CUỐI CÙNG: {'BỊ HẠ BẬC XUỐNG ' + str(final) if is_down else 'KHÔNG BỊ HẠ BẬC TỐT NGHIỆP, vẫn được công nhận và cấp bằng loại ' + str(initial)}")

    elif rule_type == "academic_warning":
        gpa = rule_fact.get("gpa")
        sem = rule_fact.get("semester")
        thresh = rule_fact.get("threshold_gpa")
        is_warned = rule_fact.get("is_warned")
        summary_lines.append(f"- Điểm xét cảnh báo: {gpa} (Học kỳ: {sem})")
        summary_lines.append(f"- Ngưỡng cảnh báo quy định: {thresh}")
        summary_lines.append(f"- KẾT LUẬN CUỐI CÙNG: {'BỊ CẢNH BÁO HỌC VỤ' if is_warned else 'KHÔNG BỊ CẢNH BÁO HỌC VỤ'}")

    elif rule_type == "scholarship":
        disq = rule_fact.get("disqualified")
        tier = rule_fact.get("tier")
        if disq:
            summary_lines.append("- Điều kiện: KHÔNG ĐỦ ĐIỀU KIỆN (do không đạt tiêu chuẩn về tín chỉ hoặc kỷ luật/ĐRL)")
            summary_lines.append("- KẾT LUẬN CUỐI CÙNG: KHÔNG ĐẠT HỌC BỔNG")
        else:
            summary_lines.append(f"- Xếp loại học bổng: {tier}")
            summary_lines.append(f"- KẾT LUẬN CUỐI CÙNG: ĐẠT HỌC BỔNG LOẠI {tier}")

    summary_text = "\n".join(summary_lines)
    explanation = rule_fact.get("explanation", "").strip()
    full_text = f"{summary_text}\n\nChi tiết căn cứ quy chế:\n{explanation}\n(Nguồn: {rule_fact.get('reference', 'Quy chế TDTU')})"

    return {
        "text": full_text,
        "metadata": {
            "source": rule_fact.get("reference", "Academic Rule Engine"),
            # Điều/Khoản đã nằm trong `source` (reference của từng luật); không gán cứng ở đây
            "article": "",
            "clause": "Công thức và kết quả tính điểm học vụ",
            "chunk_id": chunk_id,
            "chunk_type": "rule_engine",
        },
        "score": 1.0,
        "chunk_id": chunk_id,
    }


def _numbers_in(text: str) -> List[float]:
    values: List[float] = []
    for m in _NUMBER_RE.findall(text):
        try:
            values.append(float(m.replace(",", ".")))
        except ValueError:
            continue
    return values


def _anchor_numbers(rule_fact: Dict) -> Dict[str, float]:
    anchors: Dict[str, float] = {}
    keys = list(_NUMERIC_ANCHOR_KEYS)
    if rule_fact.get("rule_type") in _DERIVED_TOTAL_CREDITS_RULES:
        keys.append("total_credits")
    for key in keys:
        val = rule_fact.get(key)
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            anchors[key] = float(val)
    return anchors


def check_boolean_verdict(answer: str, fact: Dict) -> Tuple[bool, Optional[str]]:
    """Kiểm tra hướng kết luận theo logic boolean (ngữ nghĩa), không so chuỗi cứng.

    Returns:
        (is_correct, reason_if_wrong)
    """
    a = answer.lower()
    rule_type = fact.get("rule_type", "")

    if rule_type == "graduation_downgrade":
        expected_downgrade = bool(fact.get("is_downgraded"))

        # Kiểm tra phát biểu "KHÔNG bị hạ bậc"
        said_not_downgraded = bool(re.search(
            r"(không|chưa)\s+(bị\s+)?hạ(\s+1)?\s+bậc|không\s+hạ|giữ\s+nguyên|vẫn\s+(được\s+)?(công\s+nhận|cấp\s+bằng|giữ)\s+(loại|hạng)",
            a
        ))

        # Kiểm tra phát biểu khẳng định "BỊ hạ bậc" (loại trừ trường hợp giả định / phủ định)
        downgrade_matches = list(re.finditer(
            r"(bị\s+hạ(\s+1)?\s+bậc|hạ\s+xuống\s+(loại|hạng)|giảm\s+đi\s+một\s+mức)",
            a
        ))
        said_downgraded = False
        for m in downgrade_matches:
            prefix = a[max(0, m.start() - 25):m.start()]
            if not re.search(r"(không|chưa|nếu|khi|trường hợp)\s*$", prefix):
                said_downgraded = True
                break

        if expected_downgrade:
            if said_not_downgraded and not said_downgraded:
                return False, "Rule Engine kết luận BỊ hạ bậc nhưng câu trả lời nói KHÔNG bị hạ bậc."
        else:
            if said_downgraded and not said_not_downgraded:
                return False, "Rule Engine kết luận KHÔNG bị hạ bậc nhưng câu trả lời nói BỊ hạ bậc."

        return True, None

    elif rule_type == "academic_warning" and "is_warned" in fact:
        if "Nếu đây là học kỳ đầu tiên" in fact.get("explanation", ""):
            return True, None  # Chưa rõ học kỳ -> chấp nhận diễn giải cả 2 nhánh

        expected_warned = bool(fact["is_warned"])
        said_not_warned = bool(re.search(r"(không|chưa)\s+(bị\s+)?cảnh\s+báo", a))
        warned_matches = list(re.finditer(r"bị\s+cảnh\s+báo", a))
        said_warned = False
        for m in warned_matches:
            prefix = a[max(0, m.start() - 20):m.start()]
            if not re.search(r"(không|chưa|nếu|khi)\s*$", prefix):
                said_warned = True
                break

        if expected_warned:
            if said_not_warned and not said_warned:
                return False, "Rule Engine kết luận BỊ cảnh báo nhưng câu trả lời không nêu điều đó."
        else:
            if said_warned and not said_not_warned:
                return False, "Rule Engine kết luận KHÔNG bị cảnh báo nhưng câu trả lời không nêu rõ."

        return True, None

    elif rule_type == "scholarship":
        disqualified = bool(fact.get("disqualified"))
        said_not_eligible = bool(re.search(r"(không|chưa)\s+(đủ|đạt|được)\s+(điều\s+kiện|tiêu\s+chuẩn|nhận|học\s+bổng)", a))
        said_eligible = bool(re.search(r"(được|đạt)\s+(nhận\s+)?học\s+bổng", a)) and not said_not_eligible

        if disqualified and said_eligible and not said_not_eligible:
            return False, "Rule Engine kết luận KHÔNG đủ điều kiện học bổng nhưng câu trả lời không nêu rõ."
        if not disqualified and fact.get("matched"):
            tier = str(fact.get("tier") or "").lower()
            if tier and tier not in a:
                return False, f"Rule Engine xếp loại học bổng '{fact.get('tier')}' nhưng câu trả lời không nêu."

        return True, None

    elif rule_type == "gpa_calculation":
        rank = str(fact.get("rank_10") or "")
        parts = [p.strip().lower() for p in rank.split("/") if p.strip()]
        if parts and not any(p in a for p in parts):
            return False, f"Rule Engine xếp loại học lực '{rank}' nhưng câu trả lời không nêu."
        return True, None

    elif rule_type == "grade_conversion":
        letter = fact.get("letter")
        # So như một từ riêng: "A" không được khớp với "A+" hay chữ A trong từ khác
        if letter and not re.search(rf"(?<![\w+]){re.escape(letter)}(?![\w+])", answer):
            return False, f"Điểm chữ đúng là '{letter}' nhưng câu trả lời không nêu."
        return True, None

    elif rule_type == "drl_classification":
        cls = str(fact.get("classification") or "").lower()
        if cls and cls not in a:
            return False, f"Xếp loại rèn luyện đúng là '{fact.get('classification')}' nhưng câu trả lời không nêu."
        return True, None

    return True, None


def _number_problems(answer: str, rule_fact: Dict) -> List[str]:
    """Các số liệu mốc của Rule Engine không xuất hiện (kể cả dạng tương đương) trong câu trả lời."""
    problems: List[str] = []
    answer_numbers = _numbers_in(answer)
    rule_type = rule_fact.get("rule_type", "")

    for key, expected in _anchor_numbers(rule_fact).items():
        if any(abs(n - expected) <= _NUMBER_TOLERANCE for n in answer_numbers):
            continue

        # Chấp nhận diễn đạt tương đương cho graduation_downgrade
        # (nêu giới hạn theo số tín chỉ, ví dụ "tối đa 7.0 tín chỉ", thay cho tỷ lệ %).
        if rule_type == "graduation_downgrade" and key in ("actual_percent", "threshold_percent"):
            limit_credits = rule_fact.get("limit_credits", 0.0)
            if limit_credits and any(abs(n - limit_credits) <= _NUMBER_TOLERANCE for n in answer_numbers):
                continue
            if key == "actual_percent" and any(abs(n - 5.0) <= _NUMBER_TOLERANCE for n in answer_numbers) and "không" in answer.lower():
                continue

        problems.append(f"Thiếu hoặc sai số liệu '{key}' (đúng là {expected:g}).")
    return problems


def verify_rule_answer(answer: str, rule_fact: Dict) -> List[str]:
    """Đối chiếu câu trả lời của LLM với facts. Trả về danh sách vấn đề (rỗng = hợp lệ).

    Chấp nhận các cách diễn đạt tương đương (ví dụ: 7.0 tín chỉ, 5% thay cho 2.86).
    """
    problems = _number_problems(answer, rule_fact)
    is_verdict_ok, verdict_problem = check_boolean_verdict(answer, rule_fact)
    if not is_verdict_ok and verdict_problem:
        problems.append(verdict_problem)
    return problems


def build_fact_line(rule_fact: Dict) -> str:
    """Một dòng số liệu ngắn gọn để nối vào câu trả lời khi kết luận đúng nhưng thiếu số."""
    rule_type = rule_fact.get("rule_type", "")
    if rule_type == "graduation_downgrade":
        return (
            f"Tỷ lệ học lại thực tế: {rule_fact.get('retake_credits', 0):g}/{rule_fact.get('total_credits', 0):g}"
            f" = {rule_fact.get('actual_percent', 0)}% (ngưỡng {rule_fact.get('threshold_percent', 5.0):g}%)."
        )
    if rule_type == "academic_warning" and rule_fact.get("gpa") is not None:
        return f"Điểm xét cảnh báo: {rule_fact.get('gpa')} (ngưỡng {rule_fact.get('threshold_gpa')})."
    if rule_type == "gpa_calculation" and rule_fact.get("gpa_10") is not None:
        line = f"Điểm trung bình: {rule_fact.get('gpa_10')} (hệ 10)"
        if rule_fact.get("gpa4") is not None:
            line += f", {rule_fact.get('gpa4')} (hệ 4)"
        return line + "."
    return ""


@dataclass
class GuardResult:
    """Kết quả Rule Guard.

    action:
      - "keep"   : giữ nguyên câu trả lời của LLM.
      - "append" : kết luận đúng nhưng thiếu số liệu -> nối `addition` (1 dòng) vào cuối.
      - "replace": kết luận sai -> thay toàn bộ bằng `answer` (kết quả tất định).
    """
    action: str
    answer: str
    problems: List[str] = field(default_factory=list)
    addition: str = ""


def apply_rule_guard(answer: str, rule_fact: Dict) -> GuardResult:
    """Kiểm tra im lặng (Silent Check): chỉ can thiệp khi LLM sai kết luận."""
    is_verdict_ok, verdict_problem = check_boolean_verdict(answer, rule_fact)

    if not is_verdict_ok:
        logger.warning("Rule Guard: LLM sai kết luận (%s) -> thay thế bằng kết quả tất định", verdict_problem)
        return GuardResult(
            action="replace",
            answer=rule_fact.get("explanation", "").strip(),
            problems=[verdict_problem] if verdict_problem else [],
        )

    number_problems = _number_problems(answer, rule_fact)
    if number_problems:
        fact_line = build_fact_line(rule_fact)
        logger.info("Rule Guard: kết luận đúng, thiếu số liệu (%s)", number_problems)
        if fact_line and fact_line not in answer:
            addition = "\n\n" + fact_line
            return GuardResult("append", answer.rstrip() + addition, number_problems, addition)

    return GuardResult("keep", answer, number_problems)
