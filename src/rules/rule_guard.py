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
    "gpa_10", "gpa4", "threshold_gpa", "actual_percent", "threshold_percent", "new_gpa",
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

    understood = rule_fact.get("understood") or {}
    if understood.get("missing"):
        # Thiếu tham số quyết định: KHÔNG đưa kết luận cuối hay số tính từ giả định (ví dụ "4/0 tín chỉ = 0%"),
        # chỉ đưa kết luận có điều kiện để LLM trả lời theo từng trường hợp và hỏi lại.
        return _context(rule_fact, chunk_id, "\n".join(
            ["[KẾT QUẢ TÍNH TOÁN CÓ ĐIỀU KIỆN TỪ QUY CHẾ TDTU - CHƯA ĐỦ DỮ LIỆU ĐỂ KẾT LUẬN CHẮC CHẮN]",
             _understood_line(understood),
             "- [THAM SỐ CHƯA CHẮC CHẮN] Còn thiếu: " + "; ".join(understood["missing"] + understood.get("ambiguous", [])) + "."]
            + [f"- {line}" for line in _conditional_lines(rule_fact)]
            + ["- YÊU CẦU: KHÔNG khẳng định một kết luận duy nhất. Trình bày kết quả theo từng trường hợp ở trên, "
               "rồi hỏi lại em thông tin còn thiếu."]
        ), include_explanation=(rule_type == "gpa_calculation"))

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

    elif rule_type == "gpa_projection":
        summary_lines.append(f"- ĐTBTL mới sau khi thêm môn: {rule_fact.get('new_gpa'):.2f} (xếp loại học lực {rule_fact.get('rank_10')})")
        summary_lines.append(f"- ĐTBTL cao nhất có thể đạt nếu môn mới được 10 điểm: {rule_fact.get('max_gpa'):.2f}")
        if rule_fact.get("target") is not None:
            tgt = rule_fact["target"]
            if rule_fact.get("reaches_target"):
                summary_lines.append(f"- KẾT LUẬN CUỐI CÙNG: ĐẠT mục tiêu {tgt:g} (ĐTBTL mới {rule_fact['new_gpa']:.2f})")
            elif rule_fact.get("target_feasible"):
                summary_lines.append(f"- KẾT LUẬN CUỐI CÙNG: CHƯA ĐẠT mục tiêu {tgt:g}; cần điểm môn mới tối thiểu {rule_fact.get('required_grade'):.2f}")
            else:
                summary_lines.append(f"- KẾT LUẬN CUỐI CÙNG: CHƯA ĐẠT mục tiêu {tgt:g} và KHÔNG THỂ đạt chỉ bằng môn này (dù được 10 điểm cũng chỉ {rule_fact.get('max_gpa'):.2f})")

    elif rule_type == "scholarship":
        disq = rule_fact.get("disqualified")
        tier = rule_fact.get("tier")
        if disq:
            summary_lines.append("- Điều kiện: KHÔNG ĐỦ ĐIỀU KIỆN (do không đạt tiêu chuẩn về tín chỉ hoặc kỷ luật/ĐRL)")
            summary_lines.append("- KẾT LUẬN CUỐI CÙNG: KHÔNG ĐẠT HỌC BỔNG")
        elif not tier:
            # Không vi phạm điều kiện chung nhưng ĐTB/ĐRL chưa chạm ngưỡng của loại nào (matched=False)
            summary_lines.append("- Điều kiện: ĐTB hoặc điểm rèn luyện chưa đạt ngưỡng tối thiểu của bất kỳ loại học bổng nào")
            summary_lines.append("- KẾT LUẬN CUỐI CÙNG: KHÔNG ĐẠT HỌC BỔNG")
        else:
            summary_lines.append(f"- Xếp loại học bổng: {tier}")
            summary_lines.append(f"- KẾT LUẬN CUỐI CÙNG: ĐẠT HỌC BỔNG LOẠI {tier}")

    if understood:
        summary_lines.append(_understood_line(understood))
        if understood.get("ambiguous"):
            # Đủ tham số nhưng có số chưa dùng: kết luận chỉ đúng nếu hệ thống hiểu đúng câu hỏi
            summary_lines = [l.replace("KẾT LUẬN CUỐI CÙNG", "KẾT LUẬN TẠM TÍNH (theo cách hiểu ở trên)") for l in summary_lines]
            summary_lines.append(
                "- [THAM SỐ CHƯA CHẮC CHẮN] " + "; ".join(understood["ambiguous"])
                + ". Nêu rõ cách hệ thống đã hiểu câu hỏi và đề nghị em xác nhận lại."
            )

    return _context(rule_fact, chunk_id, "\n".join(summary_lines))


def _understood_line(understood: Dict) -> str:
    return "- Hệ thống hiểu: " + "; ".join(f"{i['label']}: {i['value']}" for i in understood.get("items", []))


def _fmt_vn(v) -> str:
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v).replace(".", ",")


def _conditional_lines(rule_fact: Dict) -> List[str]:
    """Kết luận theo từng trường hợp khi còn thiếu tham số (không dựa vào giả định)."""
    rule_type = rule_fact.get("rule_type", "")
    params = rule_fact.get("input_params", {})
    lines: List[str] = []

    if rule_type == "graduation_downgrade":
        retake, total, gpa = params.get("retake_credits"), params.get("total_credits"), params.get("gpa")
        max_pct = float(rule_fact.get("threshold_percent", 5.0))
        initial = rule_fact.get("initial_rank")
        if gpa is not None and initial:
            lines.append(f"Xếp loại tốt nghiệp theo ĐTBTL {_fmt_vn(gpa)}: {initial}.")
            if initial not in ("Giỏi", "Xuất sắc"):
                lines.append(f"Loại {initial} không thuộc diện bị hạ bậc (Khoản 6 Điều 31 chỉ áp dụng cho loại Giỏi, Xuất sắc).")
        else:
            lines.append("Chưa biết ĐTBTL: chỉ sinh viên xếp loại Giỏi (từ 8,00 đến cận 9,00) hoặc Xuất sắc (từ 9,00) mới có thể bị hạ bậc.")
        if rule_fact.get("penalty_downgrade"):
            lines.append(f"Kỷ luật mức {params.get('penalty')} (từ cảnh cáo trở lên): BỊ hạ 1 bậc, bất kể tỷ lệ học lại.")
        if retake and not total:
            need = retake * 100.0 / max_pct
            lines.append(
                f"Học lại {_fmt_vn(retake)} tín chỉ: KHÔNG vượt {max_pct:g}% nếu tổng tín chỉ CTĐT từ {_fmt_vn(round(need, 1))} trở lên; "
                f"VƯỢT {max_pct:g}% (bị hạ 1 bậc nếu đang là loại Giỏi/Xuất sắc) nếu CTĐT dưới {_fmt_vn(round(need, 1))} tín chỉ."
            )
        elif retake is None:
            limit = f" (tức tối đa {_fmt_vn(round(total * max_pct / 100, 1))} tín chỉ)" if total else ""
            lines.append(f"Chưa biết số tín chỉ học lại: không bị hạ vì lý do học lại nếu số tín chỉ học lại không vượt {max_pct:g}% tổng tín chỉ CTĐT{limit}.")
    elif rule_type == "academic_warning":
        gpa = params.get("gpa")
        if gpa is not None:
            first = "BỊ" if gpa < 2.0 else "KHÔNG bị"
            later = "BỊ" if gpa < 2.5 else "KHÔNG bị"
            lines.append(f"Nếu là học kỳ đầu của khóa học (ngưỡng 2,00): {first} cảnh báo với ĐTBHK {_fmt_vn(gpa)}.")
            lines.append(f"Nếu là các học kỳ tiếp theo (ngưỡng 2,50): {later} cảnh báo với ĐTBHK {_fmt_vn(gpa)}.")
    elif rule_type == "scholarship":
        from src.rules.rule_engine import _load_rules
        sch = _load_rules().get("scholarship", {})
        tiers = "; ".join(
            f"{t['name']}: ĐTB ≥ {_fmt_vn(t['conditions']['gpa_min'])} và ĐRL ≥ {t['conditions']['drl_min']}"
            for t in sch.get("tiers", [])
        )
        min_tc = sch.get("general_conditions", {}).get("min_semester_credits", 14)
        lines.append(f"Điều kiện từng loại học bổng: {tiers}.")
        lines.append(f"Điều kiện chung: đăng ký tối thiểu {min_tc} tín chỉ trong học kỳ chính, không có điểm F, không bị kỷ luật trong học kỳ xét.")
    elif rule_type == "gpa_calculation":
        lo, hi = rule_fact.get("gpa_10_range", [None, None])
        if lo is not None:
            lines.append(f"ĐTBHK nằm trong khoảng {_fmt_vn(lo)} đến {_fmt_vn(hi)}; xếp loại {rule_fact.get('rank_10', '').replace('/', ' hoặc ')} tùy điểm số cụ thể.")
    return lines


def _context(rule_fact: Dict, chunk_id: str, summary_text: str, include_explanation: bool = True) -> Dict:
    explanation = rule_fact.get("explanation", "").strip() if include_explanation else ""
    full_text = summary_text
    if explanation:
        full_text += f"\n\nChi tiết căn cứ quy chế:\n{explanation}"
    full_text += f"\n(Nguồn: {rule_fact.get('reference', 'Quy chế TDTU')})"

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


# Cụm hỏi lại/nhắc lại câu hỏi ("có bị hạ bậc hay không", "liệu có bị cảnh báo không"): KHÔNG phải khẳng định kết luận.
_QUESTION_FORM = re.compile(
    r"(?:có|liệu)\s+(?:bị\s+)?(?:hạ(?:\s+1)?\s+bậc|cảnh\s+báo|bị\s+cảnh\s+báo)[^.\n:;]{0,25}?(?:hay\s+(?:không|chưa)|không\s*\?|không\s+ạ)"
)
_CONCLUSION_MARK = re.compile(r"kết\s+luận")


def _verdict_text(answer: str) -> str:
    """Phần câu trả lời dùng để xác định hướng kết luận.

    Bỏ các cụm nhắc lại câu hỏi; nếu câu trả lời có mục "Kết luận" thì chỉ xét phần từ mục kết luận CUỐI CÙNG trở đi
    (các đoạn phân tích phía trước thường chứa cả "không bị hạ bậc" lẫn "bị hạ bậc" ở dạng điều kiện/nhắc lại).
    """
    a = _QUESTION_FORM.sub(" ", answer.lower())
    marks = list(_CONCLUSION_MARK.finditer(a))
    if marks:
        tail = a[marks[-1].start():]
        # Chỉ dùng phần kết luận nếu nó thực sự chứa một phát biểu về hạ bậc / cảnh báo; nếu không dùng toàn văn.
        if re.search(r"hạ(\s+1)?\s+bậc|cảnh\s+báo|giảm\s+đi\s+một\s+mức|hạ\s+xuống", tail):
            return tail
    return a


def check_boolean_verdict(answer: str, fact: Dict) -> Tuple[bool, Optional[str]]:
    """Kiểm tra hướng kết luận theo logic boolean (ngữ nghĩa), không so chuỗi cứng.

    Returns:
        (is_correct, reason_if_wrong)
    """
    a = _verdict_text(answer) if fact.get("rule_type") in ("graduation_downgrade", "academic_warning") else answer.lower()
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
        # matched=False: không vi phạm điều kiện chung nhưng ĐTB/ĐRL chưa chạm ngưỡng loại nào -> cũng là KHÔNG được học bổng
        disqualified = bool(fact.get("disqualified")) or fact.get("matched") is False
        said_not_eligible = bool(re.search(r"(không|chưa)\s+(đủ|đạt|được)\s+(điều\s+kiện|tiêu\s+chuẩn|nhận|học\s+bổng)", a))
        said_eligible = bool(re.search(r"(được|đạt)\s+(nhận\s+)?học\s+bổng", a)) and not said_not_eligible

        if disqualified and said_eligible and not said_not_eligible:
            return False, "Rule Engine kết luận KHÔNG đủ điều kiện học bổng nhưng câu trả lời không nêu rõ."
        if not disqualified and fact.get("matched"):
            tier = str(fact.get("tier") or "").lower()
            if tier and tier not in a:
                return False, f"Rule Engine xếp loại học bổng '{fact.get('tier')}' nhưng câu trả lời không nêu."

        return True, None

    elif rule_type == "gpa_projection" and "reaches_target" in fact:
        expected = bool(fact["reaches_target"])
        target = float(fact["target"])

        def _claims(scope: str):
            neg = bool(re.search(r"(không|chưa)\s+(thể\s+|đủ\s+)?(đạt|đủ|kéo|nâng|lên|vượt|tới|đến)", scope))
            pos = False
            for m in re.finditer(r"(kéo|nâng|đưa|tăng|lên|đạt|vượt)[^.\n]{0,40}?(?:trên|từ|đạt|đến|tới|lên)\s*(?:mức\s*)?(\d+(?:[.,]\d+)?)", scope):
                val = float(m.group(2).replace(",", "."))
                if val >= target - 0.005 and not re.search(r"(không|chưa|nếu|khi)\s*$", scope[max(0, m.start() - 25):m.start()]):
                    pos = True
                    break
            return pos, neg

        marks = list(_CONCLUSION_MARK.finditer(a))
        pos, neg = _claims(a[marks[-1].start():]) if marks else (False, False)
        if not pos and not neg:
            pos, neg = _claims(a)
        if expected and neg and not pos:
            return False, "Rule Engine kết luận ĐẠT mục tiêu nhưng câu trả lời nói CHƯA đạt."
        if not expected and pos and not neg:
            return False, "Rule Engine kết luận CHƯA đạt mục tiêu nhưng câu trả lời nói đạt."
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
    if rule_type == "gpa_projection" and rule_fact.get("new_gpa") is not None:
        line = f"ĐTBTL mới: {rule_fact['new_gpa']:.2f}"
        if rule_fact.get("target") is not None:
            line += f" ({'đạt' if rule_fact.get('reaches_target') else 'chưa đạt'} mục tiêu {rule_fact['target']:g})"
        return line + "."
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
    """Kiểm tra im lặng (Silent Check): chỉ can thiệp khi LLM sai kết luận.

    Khi Rule Engine KHÔNG chắc chắn về tham số (rule_fact["confident"] is False) thì không ép kết luận:
    kết quả tất định lúc đó dựa trên giả định, nên chỉ ghi log để LLM trả lời có điều kiện và hỏi lại.
    """
    is_verdict_ok, verdict_problem = check_boolean_verdict(answer, rule_fact)

    if rule_fact.get("confident") is False:
        problems = [verdict_problem] if verdict_problem else []
        if problems:
            logger.info("Rule Guard: tham số chưa chắc chắn → không ép kết luận (%s)", problems)
        return GuardResult("keep", answer, problems)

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
