# -*- coding: utf-8 -*-
"""Chuẩn hóa lời văn đáp án nháp để sinh viên không thấy các từ nói về hệ thống nội bộ ("kho", "chunk"...).

Chỉ sửa trường `answer` trong data/raw_question_drafts*.json; `note` (ghi chú cho người duyệt) giữ nguyên.
Chạy:  python scripts/polish_draft_answers.py
"""

from __future__ import annotations

import glob
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# (mẫu, thay thế) — áp dụng theo thứ tự, câu dài trước
RULES = [
    (r"Quy chế trong kho không quy định chi tiết nội dung này\.\s*", ""),
    (r"Quy chế trong kho không nêu", "Quy chế hiện hành không nêu"),
    (r"Quy chế trong kho không có", "Quy chế hiện hành không có"),
    (r"Quy chế trong kho không", "Quy chế hiện hành không"),
    (r"Kho quy chế không nêu", "Quy chế hiện hành không nêu"),
    (r"Kho quy chế không", "Quy chế hiện hành không"),
    (r"Quy chế trong kho(?!\w)", "Quy chế hiện hành"),
    (r"Kho không có", "Quy chế hiện hành không có"),
    (r"Kho không nêu", "Quy chế hiện hành không nêu"),
    (r"Kho không", "Quy chế hiện hành không"),
    (r"kho không nêu", "quy chế hiện hành không nêu"),
    (r"kho không có", "quy chế hiện hành không có"),
    (r"kho không", "quy chế hiện hành không"),
    (r"không có trong kho(?!\w)", "chưa có trong quy chế hiện hành"),
    (r"có trong kho(?!\w)", "có trong quy chế hiện hành"),
    (r"trong kho(?!\w)", "trong quy chế hiện hành"),
]


def polish(text: str) -> str:
    for pat, rep in RULES:
        text = re.sub(pat, rep, text)
    return re.sub(r"\s{2,}", " ", text).strip()


def main() -> int:
    changed = 0
    for path in sorted(glob.glob(str(ROOT / "data/raw_question_drafts*.json"))):
        data = json.load(open(path, encoding="utf-8"))
        dirty = False
        for d in data:
            new = polish(d.get("answer", ""))
            if new != d.get("answer", ""):
                d["answer"] = new
                dirty = True
                changed += 1
        if dirty:
            json.dump(data, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    left = []
    for path in sorted(glob.glob(str(ROOT / "data/raw_question_drafts*.json"))):
        for d in json.load(open(path, encoding="utf-8")):
            if re.search(r"\bkho\b|chunk", d.get("answer", ""), re.I):
                left.append(d["id"])
    print(f"Đã sửa {changed} đáp án. Còn nhắc 'kho/chunk': {left}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
