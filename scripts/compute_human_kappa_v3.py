# -*- coding: utf-8 -*-
"""Tính độ đồng thuận Cohen's kappa cho hai người chấm độc lập và giữa người chấm với LLM-as-a-Judge trên tập kiểm thử v3.

Cách chạy sau khi 2 người chấm điền xong:
    python scripts/compute_human_kappa_v3.py
hoặc chỉ 1 người chấm (tính trước độ đồng thuận Người chấm 1 vs LLM-as-a-Judge):
    python scripts/compute_human_kappa_v3.py --rater1 data/eval/human_kappa_test_v3_rater1.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path
from statistics import mean
from typing import Optional

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.evaluation.metrics import weighted_kappa  # noqa: E402


def cohen_kappa_binary(a: list[int], b: list[int]) -> Optional[float]:
    if len(a) != len(b) or not a:
        return None
    n = len(a)
    agree = sum(x == y for x, y in zip(a, b))
    p_o = agree / n
    p_a1 = sum(a) / n
    p_b1 = sum(b) / n
    p_e = p_a1 * p_b1 + (1 - p_a1) * (1 - p_b1)
    if p_e == 1.0:
        return 1.0
    return round((p_o - p_e) / (1.0 - p_e), 4)


def load_rater_csv(path: Path) -> dict[str, dict]:
    out = {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            item_id = row["item_id"].strip()
            c = row["tinh_dung_1_5"].strip()
            fa = row["tinh_trung_thuc_1_5"].strip()
            co = row["tinh_day_du_1_5"].strip()
            ha = row["co_bia_0_1"].strip()
            if not (c and fa and co):
                continue
            out[item_id] = {
                "correctness": int(c),
                "faithfulness": int(fa),
                "completeness": int(co),
                "hallucination": int(ha) if ha in ("0", "1") else None,
            }
    return out


def spearman_rho(a: list[float], b: list[float]) -> Optional[float]:
    if len(a) != len(b) or len(a) < 2:
        return None
    def _ranks(vals: list[float]) -> list[float]:
        order = sorted((v, idx) for idx, v in enumerate(vals))
        ranks = [0.0] * len(vals)
        i = 0
        while i < len(vals):
            j = i
            while j + 1 < len(vals) and order[j + 1][0] == order[i][0]:
                j += 1
            avg = (i + j) / 2.0 + 1.0
            for k in range(i, j + 1):
                ranks[order[k][1]] = avg
            i = j + 1
        return ranks
    ra, rb = _ranks(a), _ranks(b)
    ma, mb = mean(ra), mean(rb)
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    den = math.sqrt(sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb))
    return round(num / den, 4) if den else 0.0


def compare_pair(name: str, map_a: dict[str, dict], map_b: dict[str, dict]) -> dict:
    common = sorted(set(map_a) & set(map_b))
    res = {"pair": name, "n": len(common)}
    if not common:
        return res
    for crit in ("correctness", "faithfulness", "completeness"):
        a = [map_a[i][crit] for i in common]
        b = [map_b[i][crit] for i in common]
        res[f"kappa_{crit}"] = weighted_kappa([int(round(x)) for x in a], [int(round(x)) for x in b], max_score=5)
        res[f"rho_{crit}"] = spearman_rho([float(x) for x in a], [float(x) for x in b])
        res[f"exact_{crit}"] = round(sum(int(round(x)) == int(round(y)) for x, y in zip(a, b)) / len(common), 4)
        res[f"within1_{crit}"] = round(sum(abs(x - y) <= 1.0 for x, y in zip(a, b)) / len(common), 4)
    common_h = [i for i in common if map_a[i].get("hallucination") is not None and map_b[i].get("hallucination") is not None]
    if common_h:
        ha = [map_a[i]["hallucination"] for i in common_h]
        hb = [map_b[i]["hallucination"] for i in common_h]
        res["kappa_hallucination"] = cohen_kappa_binary(ha, hb)
        res["exact_hallucination"] = round(sum(x == y for x, y in zip(ha, hb)) / len(common_h), 4)
    return res


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--rater1", default="data/eval/human_kappa_test_v3_rater1.csv")
    ap.add_argument("--rater2", default="data/eval/human_kappa_test_v3_rater2.csv")
    ap.add_argument("--key", default="data/eval/human_kappa_test_v3_key.json")
    ap.add_argument("--judged", default="data/eval/judged_test_v3.jsonl")
    ap.add_argument("--out", default="docs/evaluation/test_v3/human_kappa_summary.md")
    args = ap.parse_args()

    key_data = json.load(open(ROOT / args.key, encoding="utf-8"))
    key_map = {it["item_id"]: (it["question_id"], it["config"]) for it in key_data["items"]}

    # Nạp điểm LLM-as-a-Judge theo item_id
    judge_raw = {}
    with open(ROOT / args.judged, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                obj = json.loads(line)
                judge_raw[(obj["question_id"], obj["config"])] = obj
    judge_map = {}
    for item_id, pair in key_map.items():
        if pair in judge_raw:
            j = judge_raw[pair]
            judge_map[item_id] = {
                "correctness": int(j["correctness"]),
                "faithfulness": int(j["faithfulness"]),
                "completeness": int(j["completeness"]),
                "hallucination": 1 if j.get("hallucination") else 0,
            }

    r1_path = ROOT / args.rater1
    r2_path = ROOT / args.rater2
    r1 = load_rater_csv(r1_path) if r1_path.exists() else {}
    r2 = load_rater_csv(r2_path) if r2_path.exists() else {}

    if not r1 and not r2:
        print("Chưa có lượt chấm nào trong rater1.csv hoặc rater2.csv.")
        print("Hãy điền cột tinh_dung_1_5, tinh_trung_thuc_1_5, tinh_day_du_1_5 (1–5) và co_bia_0_1 (0/1) rồi chạy lại.")
        return 0

    comparisons = []
    if r1 and r2:
        comparisons.append(compare_pair("Người chấm 1 vs Người chấm 2 (Inter-annotator)", r1, r2))
    if r1:
        comparisons.append(compare_pair("Người chấm 1 vs LLM-as-a-Judge", r1, judge_map))
    if r2:
        comparisons.append(compare_pair("Người chấm 2 vs LLM-as-a-Judge", r2, judge_map))
    if r1 and r2:
        # Đồng thuận trung bình (làm tròn gần nhất) cho các câu cả 2 người chấm đều chấm
        consensus = {}
        for i in sorted(set(r1) & set(r2)):
            consensus[i] = {
                "correctness": (r1[i]["correctness"] + r2[i]["correctness"]) / 2.0,
                "faithfulness": (r1[i]["faithfulness"] + r2[i]["faithfulness"]) / 2.0,
                "completeness": (r1[i]["completeness"] + r2[i]["completeness"]) / 2.0,
                "hallucination": 1 if (r1[i]["hallucination"] or 0) + (r2[i]["hallucination"] or 0) >= 1 else 0,
            }
        comparisons.append(compare_pair("Trung bình 2 người chấm vs LLM-as-a-Judge", consensus, judge_map))

    lines = [
        "# Độ đồng thuận người chấm và LLM-as-a-Judge trên tập kiểm thử độc lập v3",
        "",
        "Thước đo: Cohen's κ có trọng số bậc hai (quadratic weighted κ) và tương quan hạng Spearman ρ cho thang 1–5; Cohen's κ không trọng số cho nhãn nhị phân nội dung bịa (0/1).",
        "",
        "| Cặp so sánh | n | κ Tính đúng | κ Tính trung thực | κ Tính đầy đủ | κ Nội dung bịa | Trùng khớp (±1) Tính đúng | Spearman ρ (Đúng / Trung thực / Đầy đủ) |",
        "|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for c in comparisons:
        def fmt(v):
            return "–" if v is None else f"{v:.2f}".replace(".", ",")
        w1 = "–" if c.get("within1_correctness") is None else f"{c['within1_correctness']*100:.1f}%".replace(".", ",")
        rho_str = f"{fmt(c.get('rho_correctness'))} / {fmt(c.get('rho_faithfulness'))} / {fmt(c.get('rho_completeness'))}"
        lines.append(
            f"| {c['pair']} | {c['n']} | {fmt(c.get('kappa_correctness'))} | "
            f"{fmt(c.get('kappa_faithfulness'))} | {fmt(c.get('kappa_completeness'))} | "
            f"{fmt(c.get('kappa_hallucination'))} | {w1} | {rho_str} |"
        )

    report = "\n".join(lines) + "\n"
    out_path = ROOT / args.out
    out_path.write_text(report, encoding="utf-8")
    print(report)
    print(f"Đã lưu báo cáo tại: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
