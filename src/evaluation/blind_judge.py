"""Chấm mù bằng một phiên Claude riêng (không cần API key): xuất gói chấm, ghép kết quả về định dạng judged_*.jsonl.

Gói chấm chỉ có rubric (đúng SYSTEM_PROMPT của judge Qwen để so sánh công bằng) và nội dung từng lượt chấm dưới mã
ngẫu nhiên J001, J002…; không có tên cấu hình, không có điểm người chấm. Bảng khóa (mã → câu hỏi, cấu hình) ghi ra
chỗ khác, phiên chấm không được đọc. Một số lượt được lặp lại dưới mã khác để đo độ ổn định của chính judge.
"""

from __future__ import annotations

import argparse
import ast
import json
import random
import re
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from src.evaluation import judge, metrics

RUBRICS = {"v1": judge.SYSTEM_PROMPT, "v2": judge.SYSTEM_PROMPT_CORPUS}
_EXTRA_FIELDS = ("reference_issue", "checked")   # trường chỉ có ở rubric v2, giữ nguyên khi ghép

README = """# Gói chấm mù

Chấm từng dòng trong `items.jsonl` theo rubric ở `rubric.md`. Mỗi dòng là một lượt chấm độc lập.

Quy tắc:
- Chỉ đọc `rubric.md`, `items.jsonl` và (nếu có) thư mục `quy_che/` trong thư mục này. Không mở file nào khác của repo.
- Chấm mỗi lượt chỉ dựa trên nội dung của chính lượt đó; không so sánh giữa các lượt, không đoán lượt nào do hệ thống nào sinh ra.
- Ghi kết quả vào `results.jsonl`, mỗi dòng một đối tượng JSON có `item_id` và đúng các trường mà `rubric.md` yêu cầu.
- Đủ một dòng cho mỗi item_id, không bỏ sót, không tính thống kê.
"""


def _slug(name: str) -> str:
    return re.sub(r"[^\w]+", "_", Path(name).stem, flags=re.UNICODE).strip("_")[:80]


def write_corpus(chunks: Sequence[Dict], out_dir: Path) -> int:
    """Toàn văn quy chế cho judge tra cứu: mỗi văn bản một file Markdown, mỗi đoạn kèm [chunk_id] và Điều/Khoản."""
    by_doc: Dict[str, List[Dict]] = defaultdict(list)
    for c in chunks:
        by_doc[c.get("source", "khac")].append(c)
    out_dir.mkdir(parents=True, exist_ok=True)
    index = []
    for source, items in by_doc.items():
        lines = [f"# {source}", ""]
        for c in items:
            meta = c.get("metadata") or {}
            if isinstance(meta, str):
                try:
                    meta = ast.literal_eval(meta)
                except (ValueError, SyntaxError):
                    meta = {}
            where = " · ".join(x for x in (meta.get("article", ""), meta.get("clause", "")) if x)
            lines += [f"## [{c['chunk_id']}]" + (f" {where}" if where else ""), "", c.get("text", "").strip(), ""]
        fname = _slug(source) + ".md"
        (out_dir / fname).write_text("\n".join(lines), encoding="utf-8")
        index.append(f"- `{fname}`: {source} ({len(items)} đoạn)")
    (out_dir / "INDEX.md").write_text("# Danh sách văn bản\n\n" + "\n".join(sorted(index)) + "\n", encoding="utf-8")
    return len(by_doc)


def export_package(records: Sequence[Dict], pairs: Sequence[Tuple[str, str]], out_dir: Path, key_path: Path,
                   repeats: int = 10, seed: int = 7, rubric: str = "v1",
                   chunks: Optional[Sequence[Dict]] = None) -> int:
    """Xuất gói chấm cho các cặp (question_id, config); trả về số lượt chấm (kể cả lượt lặp).
    Rubric v2 cần `chunks` để kèm thư mục `quy_che/` (giống nhau cho mọi lượt nên không lộ cấu hình)."""
    if rubric == "v2" and not chunks:
        raise ValueError("rubric v2 cần kho quy chế (chunks)")
    by_key = {(r["question_id"], r["config"]): r for r in records}
    picked = [by_key[p] for p in pairs if p in by_key]
    rng = random.Random(seed)
    slots: List[Tuple[Dict, Optional[int]]] = [(r, None) for r in picked]
    slots += [(picked[i], i) for i in rng.sample(range(len(picked)), min(repeats, len(picked)))]
    rng.shuffle(slots)

    out_dir.mkdir(parents=True, exist_ok=True)
    key_path.parent.mkdir(parents=True, exist_ok=True)
    (out_dir / "rubric.md").write_text(RUBRICS[rubric] + "\n", encoding="utf-8")
    (out_dir / "README.md").write_text(README, encoding="utf-8")
    if chunks:
        write_corpus(chunks, out_dir / "quy_che")
    with open(out_dir / "items.jsonl", "w", encoding="utf-8") as fi, open(key_path, "w", encoding="utf-8") as fk:
        for n, (rec, repeat_of) in enumerate(slots, 1):
            item_id = f"J{n:03d}"
            user = judge.build_judge_messages(rec)[1]["content"]
            fi.write(json.dumps({"item_id": item_id, "prompt": user}, ensure_ascii=False) + "\n")
            fk.write(json.dumps({"item_id": item_id, "question_id": rec["question_id"], "config": rec["config"],
                                 "is_repeat": repeat_of is not None}, ensure_ascii=False) + "\n")
    return len(slots)


def import_results(results_path: Path, key_path: Path) -> Tuple[List[Dict], Dict]:
    """Ghép kết quả theo bảng khóa. Trả về (judged ở định dạng judge_record, thống kê độ ổn định giữa lượt gốc và lượt lặp)."""
    key = {k["item_id"]: k for k in map(json.loads, open(key_path, encoding="utf-8"))}
    parsed: Dict[str, Optional[Dict]] = {}
    for line in open(results_path, encoding="utf-8"):
        if line.strip():
            obj = json.loads(line)
            p = judge.parse_judge_output(json.dumps(obj, ensure_ascii=False))
            if p:
                p.update({k: obj[k] for k in _EXTRA_FIELDS if k in obj})
            parsed[obj.get("item_id")] = p
    judged, firsts, repeats = [], {}, {}
    for item_id, k in key.items():
        p = parsed.get(item_id)
        pair = (k["question_id"], k["config"])
        (repeats if k["is_repeat"] else firsts)[pair] = p
        if not k["is_repeat"]:
            row = {"question_id": pair[0], "config": pair[1]}
            judged.append({**row, **p, "judge_ok": True} if p else {**row, "judge_ok": False})
    both = [(firsts[p], repeats[p]) for p in repeats if firsts.get(p) and repeats.get(p)]
    stability = {"n_repeats": len(both), "missing": sum(1 for i in key if not parsed.get(i))}
    for c in judge.CRITERIA:
        a, b = [x[c] for x, _ in both], [y[c] for _, y in both]
        stability[f"kappa_{c}"] = metrics.weighted_kappa(a, b) if both else None
        stability[f"exact_{c}"] = round(sum(x == y for x, y in zip(a, b)) / len(both), 4) if both else None
    return judged, stability


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    ex = sub.add_parser("export", help="xuất gói chấm mù")
    ex.add_argument("--raw", nargs="+", required=True)
    ex.add_argument("--pairs-from", required=True, help="CSV có cột question_id, config (ví dụ human_sheet.csv) hoặc 'all'")
    ex.add_argument("--out", required=True, help="thư mục gói chấm (phiên chấm đọc ở đây)")
    ex.add_argument("--key", required=True, help="bảng khóa, đặt NGOÀI thư mục gói chấm")
    ex.add_argument("--repeats", type=int, default=10)
    ex.add_argument("--rubric", choices=sorted(RUBRICS), default="v1")
    ex.add_argument("--chunks", default="data/processed/chunks.json", help="kho quy chế (chỉ dùng với rubric v2)")
    im = sub.add_parser("import", help="ghép kết quả thành judged_*.jsonl")
    im.add_argument("--results", required=True)
    im.add_argument("--key", required=True)
    im.add_argument("--out", required=True)
    im.add_argument("--kappa", default="", help="CSV người đã chấm: in κ người–judge")
    args = ap.parse_args(argv)

    if args.cmd == "export":
        records = [r for p in args.raw for r in judge.load_raw(Path(p))]
        if args.pairs_from == "all":
            pairs = [(r["question_id"], r["config"]) for r in records if not r.get("error")]
        else:
            import csv
            with open(args.pairs_from, encoding="utf-8-sig", newline="") as f:
                pairs = [(row["question_id"], row["config"]) for row in csv.DictReader(f)]
        chunks = None
        if args.rubric == "v2":
            with open(args.chunks, encoding="utf-8") as f:
                chunks = json.load(f)
        n = export_package(records, pairs, Path(args.out), Path(args.key), args.repeats, rubric=args.rubric, chunks=chunks)
        print(f"Đã xuất {n} lượt chấm vào {args.out}; bảng khóa: {args.key}")
        return 0

    judged, stability = import_results(Path(args.results), Path(args.key))
    Path(args.out).write_text("".join(json.dumps(j, ensure_ascii=False) + "\n" for j in judged), encoding="utf-8")
    print(f"Đã ghi {args.out} ({sum(j['judge_ok'] for j in judged)}/{len(judged)} lượt hợp lệ)")
    print("Độ ổn định (lượt gốc vs lượt lặp):", json.dumps(stability, ensure_ascii=False))
    if args.kappa:
        print("κ người–judge:", json.dumps(judge.agreement(judged, Path(args.kappa)), ensure_ascii=False))
    return 0
