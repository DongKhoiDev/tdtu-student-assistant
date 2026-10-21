# -*- coding: utf-8 -*-
"""Xuất danh sách ứng viên cho bộ test_v2 (câu hỏi thật của sinh viên) ra data/test_v2_candidates.csv để duyệt.

Danh sách id do người soạn chọn tay, rải đều các chủ đề và loại câu (tra cứu / tính toán / mơ hồ / thủ tục / ngoài phạm vi),
đã loại các câu trùng ý trong cùng một bài đăng. Người duyệt điền cột `keep` (x = giữ) và sửa `draft_answer` nếu cần.
Chạy:  python scripts/export_test_v2_candidates.py
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

GROUPS = {
    "bảo lưu / học phí": "R186 R227 R194 R207",
    "cấm thi / điểm đặc biệt": "R133 R130 R152 R140 R132 R142 R126 R307",
    "hạ bậc / xếp loại tốt nghiệp": "R018 R447 R615 R718 R313 R611 R426",
    "làm tròn / điểm trung bình": "R023 R311 R316 R071",
    "cảnh báo học vụ / thôi học": "R034 R415 R655 R649",
    "điểm rèn luyện": "R108 R270 R276 R277 R269 R284",
    "chuyển ngành / ngành 2 / chuyển trường": "R740 R749 R800",
    "thời gian đào tạo / điều kiện tốt nghiệp": "R955 R663 R443 R042 R242 R310 R017",
    "phúc khảo": "R898 R465",
    "học bổng": "R843 R315",
    "tập sự nghề nghiệp": "R098 R075",
    "MOS / tiếng Anh": "R229 R005",
    "hoãn thi": "R044 R151",
    "kỷ luật": "R564",
    "tính toán": "R082 R027 R413 R745 R452 R305 R475 R498",
    "mơ hồ (thiếu dữ kiện)": "R029 R113",
    "thủ tục (chuyển hướng)": "R020 R025 R230 R238 R815 R838 R241 R004",
    "ngoài phạm vi (nên từ chối)": "R008 R149 R286 R111",
}


def main() -> int:
    rows = {}
    with open(DATA / "raw_question_review.csv", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            rows[r["id"]] = r
    out = DATA / "test_v2_candidates.csv"
    n = 0
    missing = []
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "group", "type", "question", "draft_answer", "evidence", "status_suggest", "reviewer_note", "keep"])
        for group, ids in GROUPS.items():
            for i in ids.split():
                r = rows.get(i)
                if not r:
                    missing.append(i)
                    continue
                w.writerow([i, group, r["type_suggest"], r["question"], r["draft_answer"], r["evidence"], r["status_suggest"], r["reviewer_note"], ""])
                n += 1
    print(f"Đã ghi {n} ứng viên vào {out}")
    if missing:
        print("Không thấy trong CSV duyệt:", missing)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
