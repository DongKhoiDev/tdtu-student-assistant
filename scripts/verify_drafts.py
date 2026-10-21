# -*- coding: utf-8 -*-
"""Kiểm tra mọi trích dẫn trong data/raw_question_drafts*.json có xuất hiện NGUYÊN VĂN trong chunk được ghi.

So khớp sau khi gộp mọi khoảng trắng; lệch ký tự nào cũng báo lỗi.
Chạy: python scripts/verify_drafts.py
"""

from __future__ import annotations

import glob
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _n(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def main() -> int:
    chunks = json.load(open(ROOT / "data/processed/chunks.json", encoding="utf-8"))
    chunks = chunks if isinstance(chunks, list) else chunks.get("chunks", chunks)
    by_id = {(c.get("chunk_id") or c["metadata"].get("chunk_id")): _n(c["text"]) for c in chunks}

    bad = total = answered = 0
    for path in sorted(glob.glob(str(ROOT / "data/raw_question_drafts*.json"))):
        for d in json.load(open(path, encoding="utf-8")):
            if d.get("answer"):
                answered += 1
                # Đáp án loại "thủ tục" (chuyển hướng: theo dõi Cổng thông tin sinh viên / liên hệ phòng ban) không cần trích dẫn
                if not d.get("evidence") and d.get("type") != "thủ tục":
                    print(f"[{d['id']}] có đáp án nhưng thiếu trích dẫn")
                    bad += 1
            for ev in d.get("evidence", []):
                total += 1
                text = by_id.get(ev["chunk_id"])
                if text is None:
                    print(f"[{d['id']}] không có chunk {ev['chunk_id']}")
                    bad += 1
                elif _n(ev["quote"]) not in text:
                    print(f"[{d['id']}] trích dẫn KHÔNG khớp nguyên văn trong {ev['chunk_id']}: {ev['quote'][:80]}")
                    bad += 1
    print(f"{answered} đáp án, {total} trích dẫn, {bad} lỗi")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
