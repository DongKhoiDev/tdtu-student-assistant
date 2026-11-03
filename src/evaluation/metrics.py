"""Thước đo đánh giá chính cho TDTU Student Assistant (xác định, không cần LLM).

Mỗi hàm nhận một `item` (dòng của test_v2.jsonl) và một `record` (kết quả chạy một cấu hình) và trả số/boolean.
BLEU/ROUGE/BERTScore chỉ là thước đo phụ, không nằm ở đây. Thước đo cần LLM (đúng/đủ/trung thực) nằm ở judge.py.

Quy ước dữ liệu:
  item   : id, type ("tra cứu" | "tính toán" | "mơ hồ" | "thủ tục" | "ngoài phạm vi"), question, reference_answer,
           evidence [{chunk_id, quote}], should_refuse (bool)
  record : answer, sources [{chunk_id, article, clause, document, ...}], processing_time_ms, guard {action, ...}, rule_type
"""

from __future__ import annotations

import re
import statistics
from collections import Counter, defaultdict
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

NUMBER_TOLERANCE = 0.011

# ---------------------------------------------------------------- chuẩn hóa văn bản


_LATEX_NOISE = re.compile(r"\\[A-Za-z]+|\\[,;:!%]|[{}$\\^_]")


def strip_latex(text: str) -> str:
    """Bỏ ký hiệu LaTeX để so khớp nội dung: câu trả lời có/không có `$$...$$` phải được chấm như nhau."""
    if not text:
        return ""
    text = text.replace("\\(", " ").replace("\\)", " ").replace("\\[", " ").replace("\\]", " ")
    text = _LATEX_NOISE.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip()


def normalize_text(text: str) -> str:
    return strip_latex(text).lower()


_NUM = re.compile(r"(?<![\w.,])(\d+(?:[.,]\d+)?)(?![\w])")
_ARTICLE_REF = re.compile(r"(?:điều|khoản|điểm|bảng|chương)\s*\d+", re.I)


def extract_numbers(text: str, drop_references: bool = True) -> List[float]:
    """Các con số trong văn bản (6,93 = 6.93). Bỏ số của tham chiếu pháp lý ("Điều 31", "Khoản 6")."""
    t = strip_latex(text)
    if drop_references:
        t = _ARTICLE_REF.sub(" ", t)
    out: List[float] = []
    for m in _NUM.finditer(t):
        try:
            out.append(float(m.group(1).replace(",", ".")))
        except ValueError:
            pass
    return out


def number_recall(answer: str, reference: str) -> Optional[float]:
    """Tỉ lệ số quan trọng trong đáp án chuẩn xuất hiện trong câu trả lời (None nếu đáp án chuẩn không có số)."""
    ref = sorted(set(round(n, 4) for n in extract_numbers(reference)))
    if not ref:
        return None
    ans = extract_numbers(answer)
    hit = sum(1 for r in ref if any(abs(r - a) <= NUMBER_TOLERANCE for a in ans))
    return hit / len(ref)


def key_numbers_match(answer: str, reference: str, key_numbers: Sequence[float]) -> bool:
    """Mọi số khóa (ví dụ ĐTBTL mới 6,93) đều có trong câu trả lời."""
    ans = extract_numbers(answer)
    return all(any(abs(k - a) <= NUMBER_TOLERANCE for a in ans) for k in key_numbers)


# ---------------------------------------------------------------- từ chối / không đủ thông tin

_REFUSAL = re.compile(
    r"không\s+(?:có|đủ|tìm\s+thấy|được\s+nêu|nêu|quy\s+định|đề\s+cập)[^.\n]{0,40}(?:thông\s+tin|quy\s+chế|quy\s+định|nội\s+dung)"
    r"|(?:xin\s+lỗi|rất\s+tiếc)[^.\n]{0,40}(?:không|chưa)"
    r"|ngoài\s+phạm\s+vi|không\s+thuộc\s+phạm\s+vi|không\s+liên\s+quan\s+đến\s+quy\s+chế"
    r"|quy\s+chế\s+(?:hiện\s+hành\s+)?(?:không|chưa)\s+(?:nêu|quy\s+định|có)"
    r"|chưa\s+(?:có|đủ)\s+(?:thông\s+tin|dữ\s+kiện)|không\s+tìm\s+thấy"
)


def is_refusal(answer: str) -> bool:
    """Câu trả lời từ chối / nói không có thông tin trong quy chế."""
    return bool(_REFUSAL.search(normalize_text(answer)))


def reference_expects_abstain(item: Dict) -> bool:
    """Đáp án chuẩn bản thân nói "quy chế không nêu": từ chối một phần là ĐÚNG, không tính là từ chối nhầm."""
    return item.get("should_refuse") or is_refusal(item.get("reference_answer", ""))


# ---------------------------------------------------------------- trích dẫn Điều/Khoản

_CHUNK_ARTICLE = re.compile(r"dieu(\d+)(?:_khoan(\d+))?")


def article_of_chunk(chunk_id: str) -> Optional[int]:
    m = _CHUNK_ARTICLE.search(chunk_id or "")
    return int(m.group(1)) if m else None


def cited_articles(answer: str) -> Set[int]:
    """Số Điều mà câu trả lời nêu ("Điều 31", "Khoản 6 Điều 31")."""
    return {int(x) for x in re.findall(r"điều\s*(\d+)", normalize_text(answer))}


def gold_articles(item: Dict) -> Set[int]:
    return {a for a in (article_of_chunk(e.get("chunk_id", "")) for e in item.get("evidence", [])) if a is not None}


def source_articles(record: Dict) -> Set[int]:
    out: Set[int] = set()
    for s in record.get("sources", []):
        a = article_of_chunk(s.get("chunk_id", ""))
        if a is None:
            m = re.search(r"\d+", str(s.get("article", "")))
            a = int(m.group(0)) if m else None
        if a is not None:
            out.add(a)
    return out


def citation_article_recall(item: Dict, record: Dict) -> Optional[float]:
    """Tỉ lệ Điều đúng (theo bằng chứng chuẩn) được câu trả lời nêu ra. None nếu không có Điều chuẩn để so."""
    gold = gold_articles(item)
    if not gold:
        return None
    return len(gold & cited_articles(record.get("answer", ""))) / len(gold)


def hallucinated_citations(item: Dict, record: Dict) -> Set[int]:
    """Điều được nêu nhưng không có ở bằng chứng chuẩn lẫn các đoạn đã truy xuất: dấu hiệu bịa dẫn chứng."""
    return cited_articles(record.get("answer", "")) - gold_articles(item) - source_articles(record)


# ---------------------------------------------------------------- truy xuất

_CHUNK_SUFFIX = re.compile(r"(?:_p\d+|_\d+)+$")


def base_chunk_id(chunk_id: str) -> str:
    """Bỏ hậu tố chia nhỏ (_p3, _1) để chunk con vẫn được tính trúng chunk cha."""
    return _CHUNK_SUFFIX.sub("", chunk_id or "")


def retrieval_hit(item: Dict, record: Dict) -> Optional[bool]:
    """Có ít nhất một chunk chuẩn nằm trong các đoạn được truy xuất (None nếu không có chunk chuẩn)."""
    gold = {base_chunk_id(e.get("chunk_id", "")) for e in item.get("evidence", []) if e.get("chunk_id")}
    if not gold:
        return None
    got = {base_chunk_id(s.get("chunk_id", "")) for s in record.get("sources", [])}
    return bool(gold & got)


def grader_precision_recall(item: Dict, record: Dict) -> tuple:
    """Độ chính xác / độ bao phủ của Doc Grader so với chunk chuẩn, chỉ xét trên các ứng viên đã đưa vào grader
    (tách lỗi của grader khỏi lỗi truy xuất). precision = đoạn giữ lại là chuẩn / số đoạn giữ lại;
    recall = chunk chuẩn có trong ứng viên được giữ lại / chunk chuẩn có trong ứng viên. None nếu không áp dụng."""
    g = record.get("grader") or {}
    gold = {base_chunk_id(e.get("chunk_id", "")) for e in item.get("evidence", []) if e.get("chunk_id")}
    if not g or not gold:
        return None, None
    kept = {base_chunk_id(c) for c in g.get("kept", [])}
    gold_in_candidates = gold & {base_chunk_id(c) for c in g.get("candidates", [])}
    precision = len(kept & gold) / len(kept) if kept else None
    recall = len(kept & gold_in_candidates) / len(gold_in_candidates) if gold_in_candidates else None
    return precision, recall


# ---------------------------------------------------------------- định dạng, Guard

def latex_valid(answer: str) -> bool:
    """LaTeX hiển thị được: không còn \\( \\[ ; số `$$` chẵn; số `$` lẻ (sau khi bỏ `$$`) chẵn."""
    if "\\(" in answer or "\\[" in answer:
        return False
    if answer.count("$$") % 2:
        return False
    return answer.replace("$$", "").count("$") % 2 == 0


def guard_action(record: Dict) -> str:
    g = record.get("guard") or {}
    return g.get("action") or ("none" if not record.get("rule_type") else "unknown")


# ---------------------------------------------------------------- đánh giá một cặp (item, record)

def _number_score(item: Dict, answer: str) -> Optional[float]:
    """Độ đúng số liệu. Nếu item có `key_numbers` thì chỉ xét các số khóa (kết quả cuối); danh sách rỗng = không chấm số
    (câu phụ thuộc giả định). Không có `key_numbers` thì xét mọi số trong đáp án chuẩn."""
    if item.get("type") not in ("tính toán", "tra cứu"):
        return None
    if "key_numbers" in item:
        keys = item["key_numbers"] or []
        if not keys:
            return None
        ans = extract_numbers(answer)
        return sum(any(abs(k - a) <= NUMBER_TOLERANCE for a in ans) for k in keys) / len(keys)
    return number_recall(answer, item.get("reference_answer", ""))


def score_record(item: Dict, record: Dict) -> Dict:
    """Tất cả thước đo xác định cho một câu trả lời. Giá trị None = không áp dụng cho câu này."""
    answer = record.get("answer", "") or ""
    refused = is_refusal(answer)
    should_refuse = bool(item.get("should_refuse"))
    expects_abstain = reference_expects_abstain(item)
    grader_precision, grader_recall = grader_precision_recall(item, record)
    reflection = record.get("reflection") or {}
    return {
        "id": item.get("id"),
        "type": item.get("type"),
        "answered": bool(answer.strip()) and not record.get("error"),
        "refusal_correct": refused if should_refuse else None,
        "false_refusal": (refused if not expects_abstain else None),
        "number_recall": _number_score(item, answer),
        "citation_article_recall": citation_article_recall(item, record),
        "hallucinated_citation": bool(hallucinated_citations(item, record)),
        "retrieval_hit": retrieval_hit(item, record),
        "latex_valid": latex_valid(answer),
        "guard_action": guard_action(record),
        "grader_verdict": (record.get("grader") or {}).get("verdict"),
        "grader_rewrote": ((record.get("grader") or {}).get("rounds") == 2) if record.get("grader") else None,
        "grader_precision": grader_precision,
        "grader_recall": grader_recall,
        "reflection_rewrote": reflection.get("rewritten") if reflection else None,
        "latency_ms": record.get("processing_time_ms"),
    }


# ---------------------------------------------------------------- tổng hợp

def _mean(values: Iterable[Optional[float]]) -> Optional[float]:
    vals = [float(v) for v in values if v is not None]
    return round(sum(vals) / len(vals), 4) if vals else None


def _pct(values: Sequence[float], p: float) -> Optional[float]:
    if not values:
        return None
    s = sorted(values)
    return float(s[min(len(s) - 1, int(p * len(s)))])


def summarize(scores: Sequence[Dict]) -> Dict:
    """Gộp điểm từng câu thành bảng số cho một nhóm câu (một cấu hình, hoặc một loại câu)."""
    lat = [s["latency_ms"] for s in scores if s.get("latency_ms") is not None]
    actions = Counter(s["guard_action"] for s in scores)
    n_rule = sum(v for k, v in actions.items() if k not in ("none",))
    return {
        "n": len(scores),
        "answered_rate": _mean(s["answered"] for s in scores),
        "refusal_correct_rate": _mean(s["refusal_correct"] for s in scores),
        "false_refusal_rate": _mean(s["false_refusal"] for s in scores),
        "number_recall": _mean(s["number_recall"] for s in scores),
        "citation_article_recall": _mean(s["citation_article_recall"] for s in scores),
        "hallucinated_citation_rate": _mean(s["hallucinated_citation"] for s in scores),
        "retrieval_hit_rate": _mean(s["retrieval_hit"] for s in scores),
        "latex_valid_rate": _mean(s["latex_valid"] for s in scores),
        "guard_actions": dict(actions),
        "guard_intervention_rate": round((actions.get("append", 0) + actions.get("replace", 0)) / n_rule, 4) if n_rule else None,
        "grader_verdicts": dict(Counter(s["grader_verdict"] for s in scores if s.get("grader_verdict"))),
        "grader_rewrite_rate": _mean(s.get("grader_rewrote") for s in scores),
        "grader_precision": _mean(s.get("grader_precision") for s in scores),
        "grader_recall": _mean(s.get("grader_recall") for s in scores),
        "reflection_rewrite_rate": _mean(s.get("reflection_rewrote") for s in scores),
        "latency_p50_ms": _pct(lat, 0.5),
        "latency_p90_ms": _pct(lat, 0.9),
        "latency_mean_ms": round(statistics.fmean(lat), 1) if lat else None,
    }


def group_by(scores: Sequence[Dict], key: str) -> Dict[str, List[Dict]]:
    out: Dict[str, List[Dict]] = defaultdict(list)
    for s in scores:
        out[str(s.get(key))].append(s)
    return dict(out)


# ---------------------------------------------------------------- đồng thuận người - judge

def cohen_kappa(a: Sequence, b: Sequence) -> Optional[float]:
    """Cohen's κ giữa hai người chấm (nhãn rời rạc, ví dụ điểm 1–5 hoặc đúng/sai)."""
    if len(a) != len(b) or not a:
        return None
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum((ca[k] / n) * (cb[k] / n) for k in set(ca) | set(cb))
    if pe == 1.0:
        return 1.0 if po == 1.0 else 0.0
    return round((po - pe) / (1 - pe), 4)


def weighted_kappa(a: Sequence[int], b: Sequence[int], max_score: int = 5) -> Optional[float]:
    """κ có trọng số bậc hai cho thang điểm thứ tự (1–5): lệch 1 điểm nhẹ hơn lệch 4 điểm."""
    if len(a) != len(b) or not a:
        return None
    k = max_score
    n = len(a)
    obs = [[0.0] * k for _ in range(k)]
    for x, y in zip(a, b):
        obs[x - 1][y - 1] += 1
    ra = [sum(row) for row in obs]
    cb = [sum(obs[i][j] for i in range(k)) for j in range(k)]
    num = den = 0.0
    for i in range(k):
        for j in range(k):
            w = ((i - j) ** 2) / ((k - 1) ** 2)
            num += w * obs[i][j]
            den += w * ra[i] * cb[j] / n
    return 1.0 if den == 0 else round(1 - num / den, 4)
