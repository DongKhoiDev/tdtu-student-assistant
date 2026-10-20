# -*- coding: utf-8 -*-
"""Áp dụng các đề xuất đã duyệt trong audit/corrections_draft.csv vào bộ dữ liệu TDTU-Student-QA.

Cột `review_status` do người duyệt điền:
  ok / đồng ý / x   → áp dụng `corrected_answer` (người duyệt có thể đã chỉnh trực tiếp cột này),
                      cùng `article_suggest`, `source_suggest`, `gold_chunk_ids_suggest` (nếu có giá trị)
  sửa               → như ok: dùng nội dung đã được người duyệt chỉnh trong `corrected_answer`
  bỏ                → xoá các câu hỏi của nhóm này khỏi bộ dữ liệu
  (trống / khác)    → bỏ qua

Mặc định chỉ CHẠY THỬ (in ra thay đổi, không ghi gì). Thêm --apply để ghi:
  - Sao lưu nguyên trạng các file vào data/processed/qa/backup/<thời điểm>/ trước khi ghi.
  - Ghi nhật ký thay đổi vào data/processed/qa/audit/changelog_<thời điểm>.jsonl.
  - An toàn: nếu câu trả lời hiện tại trong dữ liệu khác `old_answer` của CSV (CSV đã cũ), dừng lại.

Chạy:
    python scripts/apply_qa_corrections.py            # chạy thử
    python scripts/apply_qa_corrections.py --apply    # ghi thật
"""

from __future__ import annotations

import argparse
import csv
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]
QA_DIR = ROOT / "data" / "processed" / "qa"
DATA_FILES = ["tdtu_student_qa_1500.jsonl", "train.jsonl", "valid.jsonl", "test_manual.jsonl"]

_APPLY = {"ok", "đồng ý", "dong y", "x", "✓", "sửa", "sua", "đã sửa"}
_DROP = {"bỏ", "bo", "xoá", "xóa", "drop"}


def _status(value: str) -> str:
    v = (value or "").strip().lower()
    if v in _APPLY:
        return "apply"
    if v in _DROP:
        return "drop"
    return "skip"


def _read_jsonl(path: Path) -> List[Dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _write_jsonl(path: Path, rows: List[Dict]) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def load_decisions(csv_path: Path) -> Tuple[Dict[str, Dict], Dict[str, str], List[str]]:
    """Trả về (id câu hỏi → bản sửa, id câu hỏi → group_id bị bỏ, cảnh báo)."""
    updates: Dict[str, Dict] = {}
    drops: Dict[str, str] = {}
    warnings: List[str] = []
    with open(csv_path, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            status = _status(row.get("review_status", ""))
            ids = [i for i in (row.get("question_ids") or "").split(";") if i]
            if status == "skip":
                continue
            if not ids:
                warnings.append(f"{row['group_id']}: không có question_ids")
                continue
            if status == "drop":
                for qid in ids:
                    drops[qid] = row["group_id"]
                continue
            answer = (row.get("corrected_answer") or "").strip()
            if not answer:
                warnings.append(f"{row['group_id']}: review_status = '{row['review_status']}' nhưng corrected_answer trống, bỏ qua")
                continue
            patch = {"answer": answer}
            if (row.get("article_suggest") or "").strip():
                patch["article"] = row["article_suggest"].strip()
            if (row.get("source_suggest") or "").strip():
                patch["source"] = row["source_suggest"].strip()
            gold = [g for g in (row.get("gold_chunk_ids_suggest") or "").split(";") if g.strip()]
            if gold:
                patch["gold_chunk_ids"] = gold
            for qid in ids:
                updates[qid] = {"group_id": row["group_id"], "old_answer": row.get("old_answer", ""), "patch": patch}
    return updates, drops, warnings


def plan_changes(updates: Dict[str, Dict], drops: Dict[str, str], qa_dir: Path) -> Tuple[Dict[str, List[Dict]], List[Dict], List[str]]:
    """Tính dữ liệu mới cho từng file. Không ghi gì."""
    new_data: Dict[str, List[Dict]] = {}
    changelog: List[Dict] = []
    errors: List[str] = []
    for name in DATA_FILES:
        path = qa_dir / name
        if not path.exists():
            continue
        out = []
        for r in _read_jsonl(path):
            qid = r["id"]
            if qid in drops:
                changelog.append({"file": name, "id": qid, "group_id": drops[qid], "action": "drop", "old": r})
                continue
            if qid in updates:
                u = updates[qid]
                if u["old_answer"] and r["answer"] != u["old_answer"]:
                    errors.append(f"{name}:{qid} ({u['group_id']}): câu trả lời hiện tại khác old_answer trong CSV, CSV đã cũ?")
                    out.append(r)
                    continue
                changed = {k: (r.get(k), v) for k, v in u["patch"].items() if r.get(k) != v}
                if changed:
                    r = {**r, **u["patch"]}
                    changelog.append({"file": name, "id": qid, "group_id": u["group_id"], "action": "update",
                                      "fields": {k: {"old": o, "new": n} for k, (o, n) in changed.items()}})
            out.append(r)
        new_data[name] = out
    return new_data, changelog, errors


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Áp dụng corrections_draft.csv đã duyệt vào dữ liệu QA")
    parser.add_argument("--csv", type=Path, default=QA_DIR / "audit" / "corrections_draft.csv")
    parser.add_argument("--qa-dir", type=Path, default=QA_DIR)
    parser.add_argument("--apply", action="store_true", help="Ghi thật (mặc định chỉ chạy thử)")
    args = parser.parse_args(argv)

    updates, drops, warnings = load_decisions(args.csv)
    for w in warnings:
        print("CẢNH BÁO:", w)
    groups_upd = sorted({u["group_id"] for u in updates.values()})
    groups_drop = sorted(set(drops.values()))
    print(f"Duyệt: áp dụng {len(groups_upd)} nhóm ({len(updates)} câu hỏi) {groups_upd}; "
          f"bỏ {len(groups_drop)} nhóm ({len(drops)} câu hỏi) {groups_drop}")
    if not updates and not drops:
        print("Không có dòng nào được duyệt (review_status trống). Không thay đổi gì.")
        return 0

    new_data, changelog, errors = plan_changes(updates, drops, args.qa_dir)
    for e in errors:
        print("LỖI:", e)
    if errors:
        print("Dừng lại, không ghi gì.")
        return 1

    by_file: Dict[str, Dict[str, int]] = {}
    for c in changelog:
        by_file.setdefault(c["file"], {"update": 0, "drop": 0})[c["action"]] += 1
    for name, n in by_file.items():
        print(f"  {name}: sửa {n['update']}, xoá {n['drop']}")

    if not args.apply:
        print("Chạy thử xong. Thêm --apply để ghi.")
        return 0

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_dir = args.qa_dir / "backup" / stamp
    backup_dir.mkdir(parents=True, exist_ok=False)
    for name in new_data:
        shutil.copy2(args.qa_dir / name, backup_dir / name)
    for name, rows in new_data.items():
        _write_jsonl(args.qa_dir / name, rows)
    log_path = args.qa_dir / "audit" / f"changelog_{stamp}.jsonl"
    _write_jsonl(log_path, changelog)
    print(f"Đã ghi. Bản gốc: {backup_dir}\nNhật ký: {log_path}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
