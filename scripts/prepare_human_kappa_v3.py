# -*- coding: utf-8 -*-
"""Xuất gói chấm mù 40 lượt trên tập kiểm thử độc lập v3 cho 2 người chấm độc lập.

Mục tiêu (theo chuẩn kiểm định độ đồng thuận Cohen's kappa):
- Chọn phân tầng 40 lượt trả lời (20 từ L7, 20 từ L7-ft) từ tập kiểm thử v3 (115 câu).
- Ẩn hoàn toàn tên cấu hình và điểm LLM-as-a-Judge, xáo trộn bằng hạt giống cố định (20261216),
  gán mã ẩn H01..H40.
- Tạo 2 bảng CSV giống hệt nhau (UTF-8-SIG mở trực tiếp trong Excel) cho Người chấm 1 và Người chấm 2,
  kèm 1 file khóa riêng để scripts/compute_human_kappa_v3.py tính:
    (1) Cohen's kappa giữa hai người chấm (inter-annotator agreement)
    (2) Cohen's kappa giữa người chấm và LLM-as-a-Judge trên chính tập kiểm thử độc lập v3.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RAW_CANDIDATES = [
    ROOT / "data/eval/raw_results_test_v3_qwen2.5_7b.jsonl",
    ROOT.parent / "tdtu-wt-grader/data/eval/raw_results_test_v3_qwen2.5_7b.jsonl",
]


def load_jsonl(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def find_raw_path(explicit: str) -> Path:
    if explicit:
        p = Path(explicit)
        if p.exists():
            return p
        raise FileNotFoundError(f"Không thấy file kết quả thô: {p}")
    for cand in DEFAULT_RAW_CANDIDATES:
        if cand.exists():
            return cand
    raise FileNotFoundError("Không tìm thấy raw_results_test_v3_qwen2.5_7b.jsonl")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--raw", default="", help="Đường dẫn raw_results_test_v3_qwen2.5_7b.jsonl")
    ap.add_argument("--out-dir", default="data/eval", help="Thư mục xuất bảng chấm và bảng khóa")
    ap.add_argument("--seed", type=int, default=20261216)
    args = ap.parse_args()

    raw_path = find_raw_path(args.raw)
    out_dir = ROOT / args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    # Nạp bộ câu hỏi + đáp án tham chiếu (75 thật + 40 tính toán = 115)
    q_meta: dict[str, dict] = {}
    for p in [ROOT / "data/eval/test_v3.jsonl", ROOT / "data/eval/test_v2_calc.jsonl"]:
        for row in load_jsonl(p):
            q_meta[row["id"]] = row

    # Nạp kết quả thô L7 và L7-ft
    raw_by_key: dict[tuple[str, str], dict] = {}
    for row in load_jsonl(raw_path):
        if "config" in row and row["config"] in ("L7", "L7-ft"):
            raw_by_key[(row["question_id"], row["config"])] = row

    # Phân nhóm câu hỏi theo loại (bảo đảm mỗi loại đều có mặt cân đối ở cả L7 và L7-ft)
    by_type: dict[str, list[str]] = defaultdict(list)
    for qid, meta in sorted(q_meta.items()):
        qtype = meta.get("type", "khác")
        if qtype in ("ngoài phạm vi", "mơ hồ"):
            by_type["ngoài phạm vi / mơ hồ"].append(qid)
        else:
            by_type[qtype].append(qid)

    # Phân tầng 40 lượt: mỗi câu xuất hiện tối đa 1 lần (20 L7 + 20 L7-ft)
    # Quotas (tổng 40): tra cứu 18, thủ tục 10, tính toán 8, ngoài phạm vi / mơ hồ 4
    quotas = [
        ("tra cứu", 18),
        ("thủ tục", 10),
        ("tính toán", 8),
        ("ngoài phạm vi / mơ hồ", 4),
    ]

    rng = random.Random(args.seed)
    selected: list[tuple[str, str]] = []
    for qtype, n_need in quotas:
        pool = list(by_type[qtype])
        rng.shuffle(pool)
        picked_qids = pool[:n_need]
        half = len(picked_qids) // 2
        for qid in picked_qids[:half]:
            selected.append((qid, "L7"))
        for qid in picked_qids[half:]:
            selected.append((qid, "L7-ft"))

    rng.shuffle(selected)

    fieldnames = [
        "item_id",
        "loai_cau",
        "cau_hoi",
        "dap_an_tham_chieu",
        "cau_tra_loi_he_thong",
        "tinh_dung_1_5",
        "tinh_trung_thuc_1_5",
        "tinh_day_du_1_5",
        "co_bia_0_1",
        "ghi_chu",
    ]

    rows_out = []
    key_out = []
    for idx, (qid, cfg) in enumerate(selected, 1):
        item_id = f"H{idx:02d}"
        meta = q_meta[qid]
        rec = raw_by_key[(qid, cfg)]
        rows_out.append({
            "item_id": item_id,
            "loai_cau": meta.get("type", ""),
            "cau_hoi": meta.get("question", ""),
            "dap_an_tham_chieu": meta.get("reference_answer", ""),
            "cau_tra_loi_he_thong": rec.get("answer", ""),
            "tinh_dung_1_5": "",
            "tinh_trung_thuc_1_5": "",
            "tinh_day_du_1_5": "",
            "co_bia_0_1": "",
            "ghi_chu": "",
        })
        key_out.append({
            "item_id": item_id,
            "question_id": qid,
            "config": cfg,
            "type": meta.get("type", ""),
        })

    for fname in ["human_kappa_test_v3_rater1.csv", "human_kappa_test_v3_rater2.csv"]:
        out_csv = out_dir / fname
        with open(out_csv, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows_out)

    key_path = out_dir / "human_kappa_test_v3_key.json"
    with open(key_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "seed": args.seed,
                "total_items": len(key_out),
                "raw_source": str(raw_path.name),
                "items": key_out,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    cfg_cnt = Counter(x["config"] for x in key_out)
    type_cnt = Counter(x["type"] for x in key_out)
    print(f"Đã xuất {len(rows_out)} lượt chấm mù vào:")
    print(f"  - {out_dir / 'human_kappa_test_v3_rater1.csv'}")
    print(f"  - {out_dir / 'human_kappa_test_v3_rater2.csv'}")
    print(f"  - {key_path} (bảng khóa — không mở khi chấm)")
    print(f"Phân bố cấu hình: {dict(cfg_cnt)}")
    print(f"Phân bố loại câu: {dict(type_cnt)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
