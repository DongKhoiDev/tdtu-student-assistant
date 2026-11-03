"""Phân tích lỗi đánh giá v2 (P3.6): lỗi do truy xuất hay do sinh câu trả lời, các dạng lỗi lặp lại, Rule Engine kích hoạt nhầm.

Chỉ đọc kết quả thô (+ judged, + chunks.json, + dữ liệu fine-tune), không gõ tay số nào. Đầu ra là Markdown chỉ ghi
`question_id` (không chép nội dung câu hỏi thật của sinh viên vì bộ test chưa ẩn danh hoàn toàn).
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from src.evaluation import metrics
from src.evaluation.make_tables import config_name, item_of, md_table, read_jsonl, split_meta

LOOKUP_TYPES = ("tra cứu", "thủ tục")
NON_CALC_TYPES = ("tra cứu", "thủ tục", "mơ hồ", "ngoài phạm vi")
_CJK = re.compile(r"[一-鿿]")
_NONE_LEAK = re.compile(r"\bNone\b")
_PLACEHOLDER = "THAM SỐ CHƯA"
_CHUNK_PARTS = re.compile(r"(.*?)_dieu(\d+)(?:_khoan(\d+))?")
_FIXED_SUFFIX = re.compile(r"_fixed_\d+$")


# ---------------------------------------------------------------- dạng lỗi trong câu trả lời

def foreign_numbers(record: Dict, chunk_text: Dict[str, str]) -> List[float]:
    """Số trong câu trả lời không có trong câu hỏi lẫn các đoạn đã truy xuất (bỏ qua năm 2000–2030 của tên văn bản)."""
    context = " ".join(chunk_text.get(s.get("chunk_id", ""), "") for s in record.get("sources", []))
    known = metrics.extract_numbers(context + " " + record.get("question", ""))
    return [a for a in metrics.extract_numbers(record.get("answer", "") or "")
            if not 2000 <= a <= 2030 and not any(abs(a - k) <= metrics.NUMBER_TOLERANCE for k in known)]


def answer_flags(record: Dict, chunk_text: Optional[Dict[str, str]] = None) -> Dict[str, bool]:
    """Các dấu hiệu lỗi nhận ra được bằng luật; khóa nào không áp dụng cho loại câu này thì không có trong kết quả.
    `foreign_number` chỉ xét câu tra cứu không qua Rule Engine (số do Rule Engine tính không nằm trong chunk nào)."""
    answer = record.get("answer", "") or ""
    qtype = record.get("type")
    flags = {
        "cjk": bool(_CJK.search(answer)),
        "none_leak": bool(_NONE_LEAK.search(answer)),
        "placeholder_leak": _PLACEHOLDER in answer,
    }
    if qtype in LOOKUP_TYPES:
        flags["no_article_cited"] = not metrics.cited_articles(answer)
    if qtype in NON_CALC_TYPES:
        flags["rule_on_non_calc"] = bool(record.get("rule_type"))
    if chunk_text is not None and qtype == "tra cứu" and not record.get("rule_type") and record.get("sources"):
        flags["foreign_number"] = bool(foreign_numbers(record, chunk_text))
    return flags


# ---------------------------------------------------------------- truy xuất

def chunk_parts(chunk_id: str) -> Tuple[str, Optional[int], Optional[str]]:
    """(văn bản, Điều, Khoản) suy ra từ chunk_id; chunk không gắn Điều thì chỉ có văn bản."""
    base = metrics.base_chunk_id(chunk_id)
    m = _CHUNK_PARTS.match(base)
    if m:
        return m.group(1), int(m.group(2)), m.group(3)
    return _FIXED_SUFFIX.sub("", base), None, None


def classify_retrieval_miss(record: Dict) -> Optional[str]:
    """Loại lỗi khi không truy xuất trúng chunk chuẩn; None nếu trúng hoặc câu không có chunk chuẩn."""
    if metrics.retrieval_hit(item_of(record), record) is not False:
        return None
    gold = [chunk_parts(e["chunk_id"]) for e in record.get("evidence", []) if e.get("chunk_id")]
    got = [chunk_parts(s["chunk_id"]) for s in record.get("sources", []) if not s.get("chunk_id", "").startswith("rule_engine")]
    gold_docs = {g[0] for g in gold}
    gold_articles = {(g[0], g[1]) for g in gold if g[1] is not None}
    if not got:
        return "không truy xuất đoạn nào (chỉ có Rule Engine)"
    if any((g[0], g[1]) in gold_articles for g in got):
        return "đúng Điều, sai Khoản/đoạn"
    if any(g[0] in gold_docs for g in got):
        return "đúng văn bản, sai Điều"
    return "sai văn bản"


# ---------------------------------------------------------------- dữ liệu fine-tune

def finetune_profile(samples: Iterable[Dict]) -> Dict[str, int]:
    """Đặc điểm mẫu train: mẫu tra cứu (không có khối KẾT QUẢ ĐÃ TÍNH) có phần Số liệu / nêu số Điều hay không."""
    out = Counter()
    for s in samples:
        msgs = s.get("messages", [])
        user = next((m["content"] for m in reversed(msgs) if m["role"] == "user"), "")
        answer = next((m["content"] for m in reversed(msgs) if m["role"] == "assistant"), "")
        if "KẾT QUẢ ĐÃ TÍNH" in user:
            out["calc"] += 1
            continue
        out["lookup"] += 1
        out["lookup_with_so_lieu"] += "**Số liệu" in answer
        out["lookup_with_article"] += bool(metrics.cited_articles(answer))
    return dict(out)


# ---------------------------------------------------------------- báo cáo

def _hist(values: Sequence[int]) -> str:
    c = Counter(values)
    return " · ".join(f"{k}: {c.get(k, 0)}" for k in range(1, 6))


def build_report(records: List[Dict], judged: List[Dict], chunk_text: Dict[str, str],
                 finetune: Optional[List[Dict]] = None, configs: Sequence[str] = ("A", "B", "C", "D")) -> str:
    rec = {(r["question_id"], r["config"]): r for r in records}
    jud = {(j["question_id"], j["config"]): j for j in judged if j.get("judge_ok")}
    present = [c for c in configs if any(k[1] == c for k in rec)]
    ref = "B" if "B" in present else present[0]
    qids = sorted({q for q, c in rec if c == ref})
    out = ["# Phân tích lỗi đánh giá v2 (sinh tự động bởi `scripts/analyze_errors.py`)", "",
           "Chỉ ghi `question_id`; nội dung câu hỏi xem trong `data/eval/test_v2*.jsonl` (không commit).", ""]

    # 1. Truy xuất hay sinh câu trả lời
    out += ["## 1. Lỗi do truy xuất hay do sinh câu trả lời (câu tra cứu + thủ tục, điểm judge 'đúng' 1–5)", ""]
    rows = []
    for c in present:
        if c not in ("B", "D"):
            continue
        for hit in (True, False):
            qs = [q for q in qids if rec[(q, c)].get("type") in LOOKUP_TYPES and (q, c) in jud
                  and bool(metrics.retrieval_hit(item_of(rec[(q, c)]), rec[(q, c)])) == hit]
            vals = [jud[(q, c)]["correctness"] for q in qs]
            if not vals:
                continue
            rows.append([config_name(c), "trúng" if hit else "trượt", str(len(vals)), f"{sum(vals) / len(vals):.2f}",
                         _hist(vals), f"{sum(v >= 4 for v in vals)}"])
    out += [md_table(["Cấu hình", "Chunk chuẩn", "Số câu", "TB đúng", "Phân bố điểm 1–5", "Số câu ≥ 4"], rows), ""]

    # 2. Dạng lỗi nhận ra bằng luật
    out += ["## 2. Dạng lỗi nhận ra bằng luật (số câu trả lời)", ""]
    keys = [("cjk", "Lẫn chữ Trung Quốc"), ("none_leak", "Lộ chữ `None`"), ("placeholder_leak", "Lộ `[THAM SỐ CHƯA CHẮC CHẮN]`"),
            ("no_article_cited", "Tra cứu/thủ tục không nêu số Điều"), ("foreign_number", "Tra cứu có số không có trong ngữ cảnh"),
            ("rule_on_non_calc", "Rule Engine kích hoạt ở câu không phải tính toán")]
    flags = {c: [answer_flags(rec[(q, c)], chunk_text) for q in qids if (q, c) in rec] for c in present}
    rows = []
    for k, label in keys:
        cells = []
        for c in present:
            applicable = [f[k] for f in flags[c] if k in f]
            cells.append(f"{sum(applicable)}/{len(applicable)}" if applicable else "–")
        rows.append([label] + cells)
    out += [md_table(["Dạng lỗi"] + [config_name(c) for c in present], rows), ""]

    # 3. B và D từng câu
    if "B" in present and "D" in present:
        out += ["## 3. B và D trên cùng câu hỏi", ""]
        rows = []
        for t in ("tra cứu", "tính toán"):
            win = Counter()
            for q in qids:
                b, d = rec[(q, "B")], rec[(q, "D")]
                if b.get("type") != t:
                    continue
                sb = metrics.score_record(item_of(b), b)["number_recall"]
                sd = metrics.score_record(item_of(d), d)["number_recall"]
                if sb is not None:
                    win["B" if sb > sd else "D" if sd > sb else "="] += 1
                if (q, "B") in jud and (q, "D") in jud:
                    jb, jd = jud[(q, "B")]["correctness"], jud[(q, "D")]["correctness"]
                    win["jB" if jb > jd else "jD" if jd > jb else "j="] += 1
            rows.append([t, str(win["B"]), str(win["D"]), str(win["="]), str(win["jB"]), str(win["jD"]), str(win["j="])])
        out += [md_table(["Loại câu", "Số liệu: B hơn", "D hơn", "Bằng", "Judge: B hơn", "D hơn", "Bằng"], rows), ""]
        worse = [q for q in qids if rec[(q, "B")].get("type") == "tra cứu"
                 and (metrics.score_record(item_of(rec[(q, "B")]), rec[(q, "B")])["number_recall"] or 0)
                 > (metrics.score_record(item_of(rec[(q, "D")]), rec[(q, "D")])["number_recall"] or 0)]
        out += [f"Câu tra cứu B đúng số liệu hơn D ({len(worse)}): " + ", ".join(f"`{q}`" for q in worse), ""]

    # 4. Phân loại lần truy xuất trượt
    miss = defaultdict(list)
    for q in qids:
        k = classify_retrieval_miss(rec[(q, ref)])
        if k:
            miss[k].append(q)
    total = sum(1 for q in qids if metrics.retrieval_hit(item_of(rec[(q, ref)]), rec[(q, ref)]) is not None)
    out += [f"## 4. Truy xuất trượt ({config_name(ref)}): {sum(map(len, miss.values()))}/{total} câu có chunk chuẩn", ""]
    out += [md_table(["Loại", "Số câu", "question_id"],
                     [[k, str(len(v)), ", ".join(f"`{q}`" for q in v)] for k, v in sorted(miss.items(), key=lambda kv: -len(kv[1]))]), ""]

    # 5. Rule Engine kích hoạt nhầm
    false_rule = [q for q in qids if rec[(q, ref)].get("type") in NON_CALC_TYPES and rec[(q, ref)].get("rule_type")]
    if false_rule:
        out += [f"## 5. Rule Engine kích hoạt ở câu không phải tính toán ({len(false_rule)} câu, {config_name(ref)})", ""]
        by_rule = Counter(rec[(q, ref)]["rule_type"] for q in false_rule)
        actions = Counter(metrics.guard_action(rec[(q, ref)]) for q in false_rule)
        out += ["- Loại luật: " + ", ".join(f"{k} {v}" for k, v in by_rule.most_common()),
                "- Hành động Guard: " + ", ".join(f"{k} {v}" for k, v in actions.most_common()),
                "- question_id: " + ", ".join(f"`{q}`" for q in false_rule), ""]

    # 6. Dữ liệu fine-tune
    if finetune:
        p = finetune_profile(finetune)
        out += ["## 6. Đặc điểm dữ liệu fine-tune v2", "",
                f"- Mẫu tra cứu: {p.get('lookup', 0)}; có phần **Số liệu**: {p.get('lookup_with_so_lieu', 0)}; "
                f"nêu số Điều: {p.get('lookup_with_article', 0)}",
                f"- Mẫu tính toán (có khối KẾT QUẢ ĐÃ TÍNH): {p.get('calc', 0)}", ""]
    return "\n".join(out)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--raw", default="data/eval/raw_results_v2_a100.jsonl")
    ap.add_argument("--judged", default="data/eval/judged_v2_a100.jsonl")
    ap.add_argument("--chunks", default="data/processed/chunks.json")
    ap.add_argument("--finetune", default="data/finetune/train_chat.jsonl")
    ap.add_argument("--out", default="docs/evaluation/v2/error_analysis_tables.md")
    args = ap.parse_args(argv)

    _, records = split_meta(read_jsonl(Path(args.raw)))
    judged = read_jsonl(Path(args.judged)) if Path(args.judged).exists() else []
    with open(args.chunks, encoding="utf-8") as f:
        chunk_text = {c["chunk_id"]: c.get("text", "") for c in json.load(f)}
    finetune = read_jsonl(Path(args.finetune)) if Path(args.finetune).exists() else None
    report = build_report(records, judged, chunk_text, finetune)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(report + "\n", encoding="utf-8")
    print(f"Đã ghi {args.out}")
    return 0
