# -*- coding: utf-8 -*-
"""Dựng data/eval/test_v2.jsonl từ ứng viên đã duyệt (data/test_v2_candidates.csv) và các đáp án nháp.

`key_numbers` = kết quả số cuối cùng cần có trong câu trả lời (để chấm đúng số liệu); [] = câu phụ thuộc giả định
nên không chấm số. Dữ liệu chứa câu hỏi thật chưa ẩn danh hoàn toàn: nằm trong data/ (gitignore), không commit.
Chạy: python scripts/build_test_v2.py
"""

import csv
import glob
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

KEY_NUMBERS = {
    "R082": [6.93],     # (147×6,89 + 5×8,0)/152
    "R745": [7.75],     # 5% × 155
    "R615": [7.25],     # 5% × 145
    "R452": [7.58],     # ước tính cuối khóa nếu giữ điểm 8,0 (theo giả định đã nêu)
    "R027": [], "R413": [], "R305": [], "R475": [], "R498": [],
}


def main() -> int:
    drafts = {}
    for f in sorted(glob.glob(str(ROOT / "data/raw_question_drafts*.json"))):
        for d in json.load(open(f, encoding="utf-8")):
            drafts[d["id"]] = d
    rows = list(csv.DictReader(open(ROOT / "data/test_v2_candidates.csv", encoding="utf-8-sig")))
    out_dir = ROOT / "data/eval"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = []
    for r in rows:
        d = drafts[r["id"]]
        item = {
            "id": "rq_" + r["id"], "source": "diễn đàn sinh viên (đã ẩn danh cơ bản)", "group": r["group"], "type": r["type"],
            "question": r["question"], "reference_answer": d.get("answer", ""), "evidence": d.get("evidence", []),
            "should_refuse": d.get("type") == "ngoài phạm vi", "reviewed_by_user": bool(d.get("reviewed")),
            "reviewer_note": d.get("note", ""),
        }
        if r["id"] in KEY_NUMBERS:
            item["key_numbers"] = KEY_NUMBERS[r["id"]]
        out.append(item)
    path = out_dir / "test_v2.jsonl"
    with open(path, "w", encoding="utf-8") as f:
        for o in out:
            f.write(json.dumps(o, ensure_ascii=False) + "\n")
    print(f"{len(out)} câu -> {path}; loại: {dict(Counter(o['type'] for o in out))}; đã duyệt: {sum(o['reviewed_by_user'] for o in out)}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
