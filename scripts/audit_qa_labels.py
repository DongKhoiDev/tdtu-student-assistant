# -*- coding: utf-8 -*-
"""Soát nhãn bộ dữ liệu TDTU-Student-QA so với văn bản quy chế gốc (chunks.json)
và các ngưỡng đã chuẩn hoá trong configs/academic_rules.yaml.

Bộ dữ liệu sinh từ khuôn mẫu nên 1500 câu hỏi chỉ dùng vài chục câu trả lời khác nhau.
Báo cáo vì vậy GOM THEO CÂU TRẢ LỜI DUY NHẤT để người duyệt chỉ cần đọc mỗi câu trả lời một lần.

Các kiểm tra:
  rule_conflict       (cao)  Số liệu mâu thuẫn với academic_rules.yaml (ví dụ ngưỡng cảnh báo học vụ).
  article_not_in_doc  (cao)  Câu trả lời trích "Điều N" không tồn tại trong văn bản nguồn.
  ungrounded_number   (cao)  Con số (thập phân, %, ≥ 10) không xuất hiện ở bất kỳ đâu trong văn bản nguồn.
  citation_mismatch   (TB)   Điều trích trong câu trả lời khác trường `article` / gold chunk.
  gold_chunk_missing  (TB)   gold_chunk_ids không có trong chunks.json.
  refusal_mismatch    (TB)   Câu từ chối nhưng không thuộc out_of_domain (hoặc ngược lại).
  low_support         (thấp) Ít từ nội dung của câu trả lời xuất hiện trong gold chunk.
  split_leakage       (thấp) Cùng một câu trả lời xuất hiện ở nhiều tập train/valid/test.

Chạy:
    python scripts/audit_qa_labels.py
Kết quả:
    data/processed/qa/audit/audit_by_answer.csv   (mỗi dòng = 1 câu trả lời duy nhất, để duyệt)
    data/processed/qa/audit/audit_issues.csv      (mỗi dòng = 1 vấn đề)
    data/processed/qa/audit/audit_summary.md
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set

import yaml

ROOT = Path(__file__).resolve().parents[1]
QA_DIR = ROOT / "data" / "processed" / "qa"
CHUNKS_FILE = ROOT / "data" / "processed" / "chunks.json"
RULES_FILE = ROOT / "configs" / "academic_rules.yaml"
SPLIT_FILES = {"train": "train.jsonl", "valid": "valid.jsonl", "test": "test_manual.jsonl"}

SEVERITY = {
    "rule_conflict": "cao",
    "article_not_in_doc": "cao",
    "ungrounded_number": "cao",
    "citation_mismatch": "trung bình",
    "gold_chunk_missing": "trung bình",
    "refusal_mismatch": "trung bình",
    "low_support": "thấp",
    "split_leakage": "thấp",
}
_SEVERITY_ORDER = {"cao": 0, "trung bình": 1, "thấp": 2}

REFUSAL_RE = re.compile(r"xin lỗi,?\s*tôi không tìm thấy", re.I)
ARTICLE_RE = re.compile(r"Điều\s+(\d+)", re.I)
QUOTED_RE = re.compile(r"'[^']*'|\"[^\"]*\"")
NUMBER_RE = re.compile(r"(?<![\w.,])(\d+(?:[.,]\d+)?)(\s*%)?")
# Số đứng sau các từ này là số hiệu điều khoản / năm / mục, không phải số liệu
_STRUCTURAL_PREFIX_RE = re.compile(
    r"(điều|khoản|điểm|mục|chương|phụ lục|bảng|năm|số|qđ|quyết định|thông tư|nghị định)\s*$", re.I
)
_WORD_RE = re.compile(r"[^\W\d_]+", re.UNICODE)
_STOPWORDS = {
    "và", "của", "các", "được", "là", "có", "cho", "theo", "trong", "với", "khi", "nếu", "thì",
    "này", "đó", "để", "từ", "đến", "một", "những", "về", "tại", "hoặc", "không", "sinh", "viên",
    "quy", "định", "văn", "bản", "căn", "cứ", "nêu", "rõ", "điều", "khoản", "cần", "liên", "hệ",
    "phòng", "thực", "hiện", "đúng", "thủ", "tục", "trường", "học", "pdf",
}


@dataclass
class Issue:
    check: str
    detail: str

    @property
    def severity(self) -> str:
        return SEVERITY[self.check]


# --------------------------------------------------------------------------- #
# Trích xuất
# --------------------------------------------------------------------------- #

def _to_float(token: str) -> Optional[float]:
    try:
        return float(token.replace(",", "."))
    except ValueError:
        return None


def extract_numbers(text: str) -> List[float]:
    """Các con số mang tính số liệu: số thập phân, phần trăm, hoặc số nguyên ≥ 10.

    Bỏ qua tên văn bản trong ngoặc, số hiệu Điều/Khoản/năm và số thứ tự danh sách.
    """
    text = QUOTED_RE.sub(" ", text)
    values: List[float] = []
    for m in NUMBER_RE.finditer(text):
        token, pct = m.group(1), m.group(2)
        if _STRUCTURAL_PREFIX_RE.search(text[max(0, m.start() - 20):m.start()]):
            continue
        is_decimal = bool(re.search(r"[.,]\d", token))
        value = _to_float(token)
        if value is None:
            continue
        if 1900 <= value <= 2100 and not is_decimal:
            continue  # năm
        if is_decimal or pct or value >= 10:
            values.append(value)
    return values


def is_grounded(value: float, doc_numbers: Set[float]) -> bool:
    """Số có trong văn bản, kể cả cách viết cận trên tương đương:
    "80 - 89 điểm" ứng với "từ 80 đến dưới 90"; "8.99" ứng với "đến cận 9,00"."""
    candidates = {round(value, 2), round(value + 1, 2), round(value + 0.01, 2), round(value + 0.1, 2)}
    return bool(candidates & doc_numbers)


def cited_articles(text: str) -> Set[str]:
    return set(ARTICLE_RE.findall(QUOTED_RE.sub(" ", text)))


def content_words(text: str) -> Set[str]:
    return {w for w in (t.lower() for t in _WORD_RE.findall(text)) if len(w) > 1 and w not in _STOPWORDS}


# --------------------------------------------------------------------------- #
# Ngữ liệu tham chiếu
# --------------------------------------------------------------------------- #

class Reference:
    """Chỉ mục văn bản nguồn: số liệu và số hiệu Điều có trong từng văn bản."""

    def __init__(self, chunks: List[Dict], rules: Dict):
        self.chunks = {c["chunk_id"]: c for c in chunks}
        self.doc_numbers: Dict[str, Set[float]] = defaultdict(set)
        self.doc_articles: Dict[str, Set[str]] = defaultdict(set)
        self.number_docs: Dict[float, Set[str]] = defaultdict(set)
        for c in chunks:
            doc = c.get("source", "")
            text = c.get("text", "")
            for v in _all_numbers(text):
                self.doc_numbers[doc].add(round(v, 2))
                self.number_docs[round(v, 2)].add(doc)
            self.doc_articles[doc].update(ARTICLE_RE.findall(text))
            art = (c.get("metadata") or {}).get("article", "") or ""
            self.doc_articles[doc].update(ARTICLE_RE.findall(art))
        self.rules = rules

    def chunk_article(self, chunk_id: str) -> Set[str]:
        c = self.chunks.get(chunk_id)
        if not c:
            return set()
        art = (c.get("metadata") or {}).get("article", "") or ""
        found = set(ARTICLE_RE.findall(art))
        m = re.search(r"dieu(\d+)", chunk_id)
        if m:
            found.add(m.group(1))
        return found


def _all_numbers(text: str) -> Iterable[float]:
    for m in NUMBER_RE.finditer(text):
        v = _to_float(m.group(1))
        if v is not None:
            yield v


# --------------------------------------------------------------------------- #
# Các kiểm tra
# --------------------------------------------------------------------------- #

def check_rule_conflicts(answer: str, rules: Dict) -> List[Issue]:
    """Đối chiếu các chủ đề đã chuẩn hoá trong academic_rules.yaml."""
    issues: List[Issue] = []
    a = answer.lower()
    nums = set(round(v, 2) for v in extract_numbers(answer))

    # Cảnh báo kết quả học tập (Điều 17)
    if "cảnh báo" in a and re.search(r"điểm trung bình|đtb", a):
        thr = rules.get("academic_warning", {}).get("semester_gpa_thresholds", {})
        expected = {round(float(v), 2) for v in thr.values()}
        wrong = sorted(n for n in nums if n < 10 and n not in expected)
        if wrong and not (nums & expected):
            issues.append(Issue(
                "rule_conflict",
                f"Ngưỡng cảnh báo học vụ {wrong} khác quy chế TDTU {sorted(expected)} "
                f"(ĐTBHK thang 10, Khoản 1 Điều 17).",
            ))

    # Hạ bậc tốt nghiệp (Khoản 6 Điều 31)
    if re.search(r"hạ\s+(một|1)?\s*bậc|giảm\s+(một|1)\s+bậc", a):
        cond = rules.get("graduation", {}).get("downgrade_conditions", {})
        max_pct = float(cond.get("max_retake_credit_percent", 5.0))
        pcts = [round(v, 2) for v in _percentages(answer)]
        if pcts and max_pct not in pcts:
            issues.append(Issue("rule_conflict", f"Ngưỡng học lại {pcts}% khác quy chế ({max_pct:g}%)."))
        arts = cited_articles(answer)
        ref_art = set(ARTICLE_RE.findall(rules.get("graduation", {}).get("reference", "")))
        if arts and ref_art and not (arts & ref_art):
            issues.append(Issue(
                "rule_conflict",
                f"Hạ bậc tốt nghiệp trích Điều {sorted(arts)}, quy chế là Điều {sorted(ref_art)}.",
            ))
        for p in cond.get("safe_penalties", []):
            if re.search(rf"{p}[^.]*\b(bị\s+)?(hạ|giảm)", a) and not re.search(rf"{p}[^.]*không", a):
                issues.append(Issue("rule_conflict", f"Mức kỷ luật '{p}' được nêu là gây hạ bậc (quy chế: không)."))

    # Xếp loại tốt nghiệp / học lực theo thang 10
    for tier in rules.get("graduation", {}).get("classification", []):
        name = tier["name"].lower()
        # (?!\s+khá): "Trung bình khá" không phải loại "Trung bình"
        m = re.search(rf"(loại\s+)?{name}(?!\s+khá)\s*(:|\(|từ|khi|nếu|đạt|≥|>=)?\s*[^.\n]{{0,25}}?(\d+[.,]\d+)", a)
        if m and "rèn luyện" not in a[max(0, m.start() - 30):m.end()]:
            v = _to_float(m.group(3))
            if v is not None and v <= 4.0:
                continue  # thang 4: không đối chiếu ở đây
            if v is not None and v <= 10 and abs(v - float(tier["gpa10_min"])) > 0.011 \
                    and not (float(tier["gpa10_min"]) <= v <= float(tier["gpa10_max"])):
                issues.append(Issue(
                    "rule_conflict",
                    f"Mốc xếp loại '{tier['name']}' = {v:g} khác quy chế "
                    f"({tier['gpa10_min']}–{tier['gpa10_max']} thang 10).",
                ))
    return issues


def _percentages(text: str) -> List[float]:
    text = QUOTED_RE.sub(" ", text)
    return [v for v in (_to_float(m.group(1)) for m in NUMBER_RE.finditer(text) if m.group(2)) if v is not None]


def check_answer(row: Dict, ref: Reference) -> List[Issue]:
    answer = row["answer"]
    category = row.get("category", "")
    source = row.get("source", "")
    is_refusal = bool(REFUSAL_RE.search(answer))
    issues: List[Issue] = []

    # Từ chối
    if is_refusal and category != "out_of_domain":
        issues.append(Issue("refusal_mismatch", f"Câu trả lời từ chối nhưng category = '{category}'."))
    if not is_refusal and category == "out_of_domain":
        issues.append(Issue("refusal_mismatch", "Câu hỏi ngoài phạm vi nhưng câu trả lời không từ chối."))
    if is_refusal or source in ("", "N/A"):
        return issues

    # gold chunks
    gold = row.get("gold_chunk_ids") or []
    missing = [g for g in gold if g not in ref.chunks]
    if missing:
        issues.append(Issue("gold_chunk_missing", f"Không có trong chunks.json: {missing}"))

    # Điều được trích
    arts = cited_articles(answer)
    doc_arts = ref.doc_articles.get(source, set())
    if doc_arts:
        not_in_doc = sorted(arts - doc_arts, key=int)
        if not_in_doc:
            issues.append(Issue("article_not_in_doc", f"Điều {not_in_doc} không có trong '{source}'."))

    label_arts = set(ARTICLE_RE.findall(row.get("article", "") or ""))
    for g in gold:
        label_arts |= ref.chunk_article(g)
    if arts and label_arts and not (arts & label_arts):
        issues.append(Issue(
            "citation_mismatch",
            f"Câu trả lời trích Điều {sorted(arts, key=int)}, nhãn article/gold là Điều {sorted(label_arts, key=int)}.",
        ))

    # Số liệu không có trong văn bản nguồn
    doc_nums = ref.doc_numbers.get(source, set())
    if doc_nums:
        ungrounded = sorted(
            v for v in {round(v, 2) for v in extract_numbers(answer)}
            if not is_grounded(v, doc_nums)
        )
        if ungrounded:
            elsewhere = sorted({d for v in ungrounded for d in ref.number_docs.get(v, set())} - {source})
            hint = (f" Có xuất hiện trong: {elsewhere[:3]}" if elsewhere
                    else " Không có trong văn bản nào của kho dữ liệu.")
            issues.append(Issue(
                "ungrounded_number",
                f"Số liệu {[f'{v:g}' for v in ungrounded]} không xuất hiện trong '{source}'.{hint}",
            ))

    # Mâu thuẫn với academic_rules.yaml
    issues.extend(check_rule_conflicts(answer, ref.rules))

    # Mức độ được gold chunk hỗ trợ
    gold_text = " ".join(ref.chunks[g]["text"] for g in gold if g in ref.chunks)
    if gold_text:
        words = content_words(answer)
        if words:
            support = len(words & content_words(gold_text)) / len(words)
            if support < 0.4:
                issues.append(Issue("low_support", f"Chỉ {support:.0%} từ nội dung của câu trả lời có trong gold chunk."))
    return issues


# --------------------------------------------------------------------------- #
# Chạy
# --------------------------------------------------------------------------- #

def _read_jsonl(path: Path) -> List[Dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def run(qa_file: Path, out_dir: Path) -> Dict:
    rows = _read_jsonl(qa_file)
    chunks = json.loads(CHUNKS_FILE.read_text(encoding="utf-8"))
    rules = yaml.safe_load(RULES_FILE.read_text(encoding="utf-8"))
    ref = Reference(chunks, rules)

    split_of: Dict[str, str] = {}
    for split, name in SPLIT_FILES.items():
        path = QA_DIR / name
        if path.exists():
            for r in _read_jsonl(path):
                split_of[r["id"]] = split

    groups: Dict[str, List[Dict]] = defaultdict(list)
    for r in rows:
        groups[r["answer"]].append(r)

    out_dir.mkdir(parents=True, exist_ok=True)
    by_answer_rows, issue_rows = [], []
    check_counter: Counter = Counter()

    for gi, (answer, members) in enumerate(groups.items(), 1):
        first = members[0]
        issues = check_answer(first, ref)
        splits = Counter(split_of.get(m["id"], "?") for m in members)
        if len([s for s in splits if s != "?"]) > 1:
            issues.append(Issue("split_leakage", f"Dùng chung ở các tập: {dict(splits)}"))

        group_id = f"A{gi:03d}"
        severity = min((i.severity for i in issues), key=_SEVERITY_ORDER.get, default="")
        for i in issues:
            check_counter[i.check] += 1
            issue_rows.append({
                "group_id": group_id, "severity": i.severity, "check": i.check, "detail": i.detail,
                "n_questions": len(members), "category": first.get("category", ""),
                "source": first.get("source", ""), "article_label": first.get("article", ""),
                "answer": answer,
            })
        by_answer_rows.append({
            "group_id": group_id,
            "max_severity": severity,
            "checks": ";".join(sorted({i.check for i in issues})),
            "details": " | ".join(i.detail for i in issues if i.check != "split_leakage"),
            "n_questions": len(members),
            "splits": json.dumps(dict(splits), ensure_ascii=False),
            "category": first.get("category", ""),
            "source": first.get("source", ""),
            "article_label": first.get("article", ""),
            "gold_chunk_ids": ";".join(first.get("gold_chunk_ids") or []),
            "example_question": first["question"],
            "question_ids": ";".join(m["id"] for m in members),
            "answer": answer,
            "review_status": "",   # người duyệt điền: ok / sửa / bỏ
            "corrected_answer": "",
            "reviewer_note": "",
        })

    by_answer_rows.sort(key=lambda r: (_SEVERITY_ORDER.get(r["max_severity"], 3), r["group_id"]))
    issue_rows.sort(key=lambda r: (_SEVERITY_ORDER[r["severity"]], r["group_id"]))

    _write_csv(out_dir / "audit_by_answer.csv", by_answer_rows)
    _write_csv(out_dir / "audit_issues.csv", issue_rows)

    summary = {
        "n_questions": len(rows),
        "n_unique_answers": len(groups),
        "n_flagged_answers": sum(1 for r in by_answer_rows if r["max_severity"] in ("cao", "trung bình")),
        "by_severity": Counter(r["max_severity"] or "không" for r in by_answer_rows),
        "by_check": check_counter,
        "leaked_test": sum(1 for a, ms in groups.items()
                           if {"train", "test"} <= {split_of.get(m["id"]) for m in ms}),
        "n_test_answers": sum(1 for a, ms in groups.items()
                              if "test" in {split_of.get(m["id"]) for m in ms}),
    }
    (out_dir / "audit_summary.md").write_text(_summary_md(summary, by_answer_rows), encoding="utf-8")
    return summary


def _write_csv(path: Path, rows: List[Dict]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    # utf-8-sig để Excel mở đúng tiếng Việt
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def _summary_md(s: Dict, by_answer: List[Dict]) -> str:
    lines = [
        "# Báo cáo soát nhãn TDTU-Student-QA",
        "",
        f"- Số câu hỏi: **{s['n_questions']}**; số câu trả lời khác nhau: **{s['n_unique_answers']}**",
        f"- Câu trả lời bị gắn cờ mức cao/trung bình: **{s['n_flagged_answers']}**",
        f"- Rò rỉ dữ liệu: **{s['leaked_test']}/{s['n_test_answers']}** câu trả lời của tập test cũng có trong tập train",
        "",
        "## Theo mức độ (mức cao nhất của mỗi câu trả lời)",
        "",
        "| Mức | Số câu trả lời |",
        "|---|---|",
    ]
    for sev in ("cao", "trung bình", "thấp", "không"):
        lines.append(f"| {sev} | {s['by_severity'].get(sev, 0)} |")
    lines += ["", "## Theo loại kiểm tra", "", "| Kiểm tra | Mức | Số câu trả lời |", "|---|---|---|"]
    for check, n in sorted(s["by_check"].items(), key=lambda kv: (_SEVERITY_ORDER[SEVERITY[kv[0]]], -kv[1])):
        lines.append(f"| `{check}` | {SEVERITY[check]} | {n} |")
    lines += ["", "## Cần duyệt (mức cao)", ""]
    for r in by_answer:
        if r["max_severity"] != "cao":
            continue
        lines.append(f"### {r['group_id']} · {r['category']} · {r['n_questions']} câu hỏi")
        lines.append(f"- Nguồn: {r['source']} · nhãn: {r['article_label']}")
        lines.append(f"- Vấn đề: {r['details']}")
        lines.append(f"- Ví dụ câu hỏi: {r['example_question']}")
        lines.append(f"- Câu trả lời: {r['answer']}")
        lines.append("")
    lines += [
        "## Cách duyệt",
        "Mở `audit_by_answer.csv` (Excel), với mỗi dòng điền `review_status` = `ok` / `sửa` / `bỏ`,",
        "nếu `sửa` thì ghi câu trả lời đúng vào `corrected_answer` (đối chiếu PDF).",
        "Cờ do script sinh ra chỉ là NGHI VẤN: số liệu hoặc Điều có thể đúng nhưng nằm ở văn bản khác.",
    ]
    return "\n".join(lines) + "\n"


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--qa-file", type=Path, default=QA_DIR / "tdtu_student_qa_1500.jsonl")
    parser.add_argument("--out-dir", type=Path, default=QA_DIR / "audit")
    args = parser.parse_args(argv)
    summary = run(args.qa_file, args.out_dir)
    print(f"Câu hỏi: {summary['n_questions']} | câu trả lời khác nhau: {summary['n_unique_answers']} "
          f"| gắn cờ cao/TB: {summary['n_flagged_answers']}")
    print("Theo kiểm tra:", dict(summary["by_check"]))
    print(f"Rò rỉ test→train: {summary['leaked_test']}/{summary['n_test_answers']}")
    print(f"Báo cáo: {args.out_dir}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
