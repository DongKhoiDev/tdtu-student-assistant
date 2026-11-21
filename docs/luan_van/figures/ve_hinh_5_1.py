# -*- coding: utf-8 -*-
"""Vẽ Hình 5.1: biểu đồ đường nghiên cứu cắt bỏ L0–L7 kèm khoảng tin cậy 95% (bootstrap 5.000 lần).

Chạy: python docs/luan_van/figures/ve_hinh_5_1.py
Số liệu tính trực tiếp từ data/eval/raw_results_test_v3_qwen2.5_7b.jsonl bằng src/evaluation/make_tables.py.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OUT = Path(__file__).resolve().parent
REPO = OUT.parents[2]
sys.path.insert(0, str(REPO))

from src.evaluation import make_tables as mt, metrics, stats

plt.rcParams["font.family"] = "Times New Roman"
plt.rcParams["svg.fonttype"] = "none"


def main():
    raw_path = REPO / "data" / "eval" / "raw_results_test_v3_qwen2.5_7b.jsonl"
    _, recs = mt.split_meta(mt.read_jsonl(raw_path))
    scores = mt.score_all(recs)
    by_cfg = metrics.group_by(scores, "config")

    levels = [f"L{i}" for i in range(8)]
    xlabels = [
        "L0\nChỉ LLM",
        "L1\n+Dày",
        "L2\n+Lai",
        "L3\n+Xếp lại",
        "L4\n+Luật",
        "L5\n+K.chứng",
        "L6\n+Đ.giá",
        "L7\n+Tự k.tra",
    ]
    x = np.arange(len(levels), dtype=float)

    series = [
        ("retrieval_hit", "Recall theo đoạn chuẩn", "#1f4e79", "o", "-", -0.10),
        ("citation_article_recall", "Độ chính xác trích dẫn", "#2e7d6b", "s", "--", 0.00),
        ("number_recall", "Độ chính xác dữ kiện then chốt", "#b54728", "^", "-", 0.10),
    ]

    fig, ax = plt.subplots(figsize=(7.4, 4.4))

    for key, label, color, marker, ls, dx in series:
        means, lo_err, hi_err = [], [], []
        for c in levels:
            vals = list(mt._qvals(by_cfg[c], key).values())
            m, lo, hi = stats.bootstrap_ci(vals)
            means.append(m * 100.0)
            lo_err.append(max(0.0, (m - lo) * 100.0))
            hi_err.append(max(0.0, (hi - m) * 100.0))

        ax.errorbar(
            x + dx,
            means,
            yerr=[lo_err, hi_err],
            label=label,
            color=color,
            marker=marker,
            linestyle=ls,
            linewidth=1.7,
            markersize=5.5,
            capsize=3.0,
            elinewidth=1.0,
            alpha=0.95,
        )

    ax.set_xticks(x)
    ax.set_xticklabels(xlabels, fontsize=9.5)
    ax.set_ylabel("Tỉ lệ (%)", fontsize=10.5)
    ax.set_ylim(-3, 98)
    ax.set_yticks(range(0, 101, 20))
    ax.tick_params(axis="y", labelsize=9.5)
    ax.grid(axis="y", linestyle=":", linewidth=0.7, color="#bbbbbb")
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    ax.legend(
        loc="upper left",
        frameon=True,
        facecolor="#ffffff",
        edgecolor="#cccccc",
        fontsize=9.5,
    )

    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(OUT / f"hinh_5_1.{ext}", dpi=300)
    plt.close(fig)
    print("Đã vẽ: hinh_5_1.png, hinh_5_1.svg")


if __name__ == "__main__":
    main()
