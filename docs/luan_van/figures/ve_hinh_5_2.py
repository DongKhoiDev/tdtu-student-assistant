# -*- coding: utf-8 -*-
"""Vẽ Hình 5.2: so sánh điểm LLM-as-a-Judge ở cấu hình L7 và sự đánh đổi ảo giác / từ chối nhầm của bản tinh chỉnh RAFT.

Chạy: python docs/luan_van/figures/ve_hinh_5_2.py
Số liệu tính trực tiếp từ data/eval/judged_test_v3.jsonl và Bảng 5.14 / 5.15 trong Chương 5.
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OUT = Path(__file__).resolve().parent
REPO = OUT.parents[2]
sys.path.insert(0, str(REPO))

from src.evaluation import stats  # noqa: E402

plt.rcParams["font.family"] = "Times New Roman"
plt.rcParams["svg.fonttype"] = "none"


def main():
    judged_path = REPO / "data" / "eval" / "judged_test_v3.jsonl"
    rows = [json.loads(line) for line in open(judged_path, encoding="utf-8") if line.strip()]
    by_cfg = {}
    for r in rows:
        by_cfg.setdefault(r["config"], []).append(r)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.4, 4.1), gridspec_kw={"width_ratios": [1.35, 1.0]})

    # --- Panel (a): Điểm LLM-as-a-Judge 4 hệ thống L7 (115 câu, kèm KTC 95%) ---
    configs = [
        ("L7@qwen3b", "Qwen2.5-3B\n(L7)"),
        ("L7@llama8b", "Llama-3.1-8B\n(L7)"),
        ("L7", "Qwen2.5-7B\n(L7)"),
        ("L7-ft", "Qwen2.5-7B\n+ RAFT (L7-ft)"),
    ]
    criteria = [
        ("correctness", "Tính đúng", "#1f4e79"),
        ("faithfulness", "Tính trung thực", "#2e7d6b"),
        ("completeness", "Tính đầy đủ", "#d9822b"),
    ]

    x = np.arange(len(configs), dtype=float)
    w = 0.25

    for idx, (ckey, clabel, color) in enumerate(criteria):
        means, lo_e, hi_e = [], [], []
        for cfg_id, _ in configs:
            vals = [float(r[ckey]) for r in by_cfg[cfg_id] if r.get("judge_ok")]
            m, lo, hi = stats.bootstrap_ci(vals)
            means.append(m)
            lo_e.append(max(0.0, m - lo))
            hi_e.append(max(0.0, hi - m))

        pos = x + (idx - 1) * w
        ax1.bar(
            pos, means, width=w, label=clabel, color=color,
            yerr=[lo_e, hi_e], capsize=2.5,
            error_kw={"elinewidth": 0.9, "ecolor": "#333333"},
            edgecolor="white", linewidth=0.5,
        )
        for px, mv, he in zip(pos, means, hi_e):
            ax1.text(px, mv + he + 0.07, f"{mv:.2f}".replace(".", ","), ha="center", va="bottom", fontsize=7.6, color="#222222")

    ax1.set_title("(a) Điểm LLM-as-a-Judge ở L7 (thang 1–5, KTC 95%)", fontsize=10.2, fontweight="bold", pad=8)
    ax1.set_xticks(x)
    ax1.set_xticklabels([lbl for _, lbl in configs], fontsize=8.6)
    ax1.set_ylabel("Điểm trung bình (1–5)", fontsize=9.5)
    ax1.set_ylim(0, 5.15)
    ax1.set_yticks([0, 1, 2, 3, 4, 5])
    ax1.grid(axis="y", linestyle=":", linewidth=0.7, color="#cccccc")
    ax1.set_axisbelow(True)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(loc="upper left", frameon=True, facecolor="white", edgecolor="#cccccc", fontsize=8.2, ncol=3)

    # --- Panel (b): Trade-off L7 vs L7-ft (Bảng 5.14 & 5.15, tính từ tỉ lệ chưa làm tròn) ---
    hall_l7 = sum(1 for r in by_cfg["L7"] if r.get("hallucination")) / len(by_cfg["L7"]) * 100.0
    hall_ft = sum(1 for r in by_cfg["L7-ft"] if r.get("hallucination")) / len(by_cfg["L7-ft"]) * 100.0
    # Trích dẫn ảo: 14/115 (12,17%) -> 5/115 (4,35%); Từ chối nhầm: 9/99 (9,09%) -> 22/99 (22,22%)
    fake_l7, fake_ft = 14 / 115 * 100.0, 5 / 115 * 100.0
    ref_l7, ref_ft = 9 / 99 * 100.0, 22 / 99 * 100.0

    trade_labels = [
        "Nội dung bịa\n(giám khảo, ↓ tốt)",
        "Trích dẫn ảo\n(tự động, ↓ tốt)",
        "Từ chối nhầm\n(tự động, ↓ tốt)",
    ]
    v_l7 = [hall_l7, fake_l7, ref_l7]
    v_ft = [hall_ft, fake_ft, ref_ft]
    xt = np.arange(len(trade_labels), dtype=float)
    wt = 0.34

    ax2.bar(xt - wt / 2, v_l7, width=wt, label="L7 (Qwen2.5-7B gốc)", color="#7f9db9", edgecolor="white", linewidth=0.6)
    ax2.bar(xt + wt / 2, v_ft, width=wt, label="L7-ft (tinh chỉnh RAFT)", color="#b54728", edgecolor="white", linewidth=0.6)

    for xi, a, b in zip(xt, v_l7, v_ft):
        ax2.text(xi - wt / 2, a + 1.0, f"{a:.1f}%".replace(".", ","), ha="center", va="bottom", fontsize=8.3, color="#334e68")
        ax2.text(xi + wt / 2, b + 1.0, f"{b:.1f}%".replace(".", ","), ha="center", va="bottom", fontsize=8.3, fontweight="bold", color="#9c361a")
        delta = b - a
        sign = "+" if delta > 0 else "−"
        dcol = "#1b7a46" if delta < 0 else "#b54728"
        dstr = f"{sign}{abs(delta):.1f} đ%".replace(".", ",")
        ax2.text(xi, max(a, b) + 5.2, dstr, ha="center", va="bottom", fontsize=8.0, fontweight="bold", color=dcol)

    ax2.set_title("(b) Đánh đổi khi tinh chỉnh RAFT (L7 vs L7-ft)", fontsize=10.2, fontweight="bold", pad=8)
    ax2.set_xticks(xt)
    ax2.set_xticklabels(trade_labels, fontsize=8.4)
    ax2.set_ylabel("Tỉ lệ (%)", fontsize=9.5)
    ax2.set_ylim(0, 56)
    ax2.grid(axis="y", linestyle=":", linewidth=0.7, color="#cccccc")
    ax2.set_axisbelow(True)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="#cccccc", fontsize=8.2)

    fig.tight_layout(w_pad=1.8)
    for ext in ("png", "svg"):
        fig.savefig(OUT / f"hinh_5_2.{ext}", dpi=300)
    plt.close(fig)
    print(f"Đã vẽ: hinh_5_2.png, hinh_5_2.svg (hall_l7={hall_l7:.1f}%, hall_ft={hall_ft:.1f}%)")


if __name__ == "__main__":
    main()
