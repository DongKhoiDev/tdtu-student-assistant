# -*- coding: utf-8 -*-
"""Gộp đáp án nháp (data/raw_question_drafts*.json) vào data/raw_question_review.csv để người duyệt điền review_status.

Mỗi dòng: draft_answer, gold_chunk_ids_suggest, evidence (chunk_id: "trích dẫn nguyên văn"), type_suggest (loại sau khi soạn),
status_suggest (gợi ý ok/sửa/bỏ), reviewer_note (ghi chú của người soạn). Cột review_status để trống cho người duyệt.
Chạy:  python scripts/merge_drafts_into_review.py   (nên chạy scripts/verify_drafts.py trước)
"""

from __future__ import annotations

import csv
import glob
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def main() -> int:
    drafts = {}
    for path in sorted(glob.glob(str(DATA / "raw_question_drafts*.json"))):
        for d in json.load(open(path, encoding="utf-8")):
            # file *_redirect.json cố ý thay thế các câu "bỏ" bằng đáp án chuyển hướng nên không cảnh báo
            if d["id"] in drafts and "redirect" not in path:
                print(f"[cảnh báo] trùng id {d['id']} ở {Path(path).name}, giữ bản sau")
            drafts[d["id"]] = d

    cands = json.load(open(DATA / "raw_question_candidates.json", encoding="utf-8"))
    missing = [c["id"] for c in cands if c["id"] not in drafts]
    if missing:
        print(f"[thông tin] {len(missing)} câu chưa có nháp (không đưa vào CSV duyệt; dùng --all để đưa vào)")
    if "--all" not in sys.argv:
        cands = [c for c in cands if c["id"] in drafts]

    out = DATA / "raw_question_review.csv"
    header = ["id", "question", "parts", "type_suggest", "status_suggest", "rule_intent", "top1_score", "top_sources",
              "draft_answer", "gold_chunk_ids_suggest", "evidence", "review_status", "reviewer_note"]
    stats = Counter()
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        for c in cands:
            d = drafts.get(c["id"], {})
            srcs = " | ".join(f"{r['source'][:38]} {r['article'][:28]} {r['clause']}".strip() for r in c["retrieved"])
            ev = d.get("evidence", [])
            gold = sorted({e["chunk_id"] for e in ev})
            ev_text = "\n".join(f'{e["chunk_id"]}: "{e["quote"]}"' for e in ev)
            stats[(d.get("type", "?"), d.get("status_suggest", "?"))] += 1
            w.writerow([c["id"], c["question"], c["parts"], d.get("type", ""), d.get("status_suggest", ""), c["rule_intent"] or "",
                        c["top1_score"], srcs, d.get("answer", ""), "; ".join(gold), ev_text, "", d.get("note", "")])
    for k, v in sorted(stats.items()):
        print(k, v)
    print(f"Đã ghi {out}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
