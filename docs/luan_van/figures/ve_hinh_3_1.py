# -*- coding: utf-8 -*-
"""Vẽ Hình 3.1: phân bố loại câu hỏi (tập kiểm thử độc lập và tập phát triển) và thành phần dữ liệu tinh chỉnh RAFT.

Chạy: python docs/luan_van/figures/ve_hinh_3_1.py
Số liệu khớp tuyệt đối với Bảng 3.8 và Bảng 3.11 trong Chương 3.
Thiết kế đúng tỉ lệ khổ A4 (width ~15 cm) và xuất 600 DPI để không bị mờ khi in/xuất PDF.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OUT = Path(__file__).resolve().parent

plt.rcParams["font.family"] = "Times New Roman"
plt.rcParams["svg.fonttype"] = "none"


def main():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.6, 3.7), gridspec_kw={"width_ratios": [1.08, 1.0]})

    # --- Panel (a): Phân bố loại câu hỏi (Bảng 3.8) ---
    cats = ["Tra cứu", "Tính\ntoán", "Thủ tục", "Ngoài\nphạm vi", "Mơ hồ"]
    test_real = np.array([45, 2, 20, 6, 2])
    test_calc = np.array([0, 40, 0, 0, 0])
    dev_real = np.array([32, 2, 15, 8, 3])

    x = np.arange(len(cats), dtype=float)
    w = 0.37

    ax1.bar(x - w / 2, test_real, width=w, label="Kiểm thử — câu thật (75)", color="#1f4e79", edgecolor="white", linewidth=0.6)
    ax1.bar(x - w / 2, test_calc, width=w, bottom=test_real, label="Kiểm thử — tính toán (40)", color="#5b9bd5", hatch="///", edgecolor="white", linewidth=0.6)
    ax1.bar(x + w / 2, dev_real, width=w, label="Tập phát triển (60)", color="#2e7d6b", edgecolor="white", linewidth=0.6)

    for xi, tot in zip(x - w / 2, test_real + test_calc):
        ax1.text(xi, tot + 1.0, str(int(tot)), ha="center", va="bottom", fontsize=9.2, fontweight="bold", color="#1f4e79")
    for xi, val in zip(x + w / 2, dev_real):
        ax1.text(xi, val + 1.0, str(int(val)), ha="center", va="bottom", fontsize=9.2, color="#2e7d6b")

    ax1.set_title("(a) Phân bố loại câu hỏi đánh giá", fontsize=10.8, fontweight="bold", pad=8)
    ax1.set_xticks(x)
    ax1.set_xticklabels(cats, fontsize=9.2)
    ax1.set_ylabel("Số lượng câu hỏi", fontsize=9.8)
    ax1.set_ylim(0, 56)
    ax1.tick_params(axis="y", labelsize=9.2)
    ax1.grid(axis="y", linestyle=":", linewidth=0.7, color="#cccccc")
    ax1.set_axisbelow(True)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="#cccccc", fontsize=8.2)

    # --- Panel (b): Thành phần dữ liệu tinh chỉnh RAFT (Bảng 3.11) ---
    raft_cats = [
        "Đáp án\nmột phần",
        "Đáp án\nđầy đủ",
        "Không căn cứ\n(từ chối)",
        "Chỉ nhiễu\n(từ chối)",
    ]
    train_vals = np.array([291, 106, 51, 19])
    val_vals = np.array([37, 11, 7, 1])
    y = np.arange(len(raft_cats), dtype=float)
    h = 0.56

    ax2.barh(y, train_vals, height=h, label="Huấn luyện (467)", color="#1f4e79", edgecolor="white", linewidth=0.6)
    ax2.barh(y, val_vals, height=h, left=train_vals, label="Validation (56)", color="#d9822b", edgecolor="white", linewidth=0.6)

    total_raft = int(np.sum(train_vals + val_vals))
    for yi, tr, va in zip(y, train_vals, val_vals):
        tot = int(tr + va)
        pct = tot / total_raft * 100.0
        ax2.text(tot + 6, yi, f"{tot} ({pct:.1f}%)".replace(".", ","), va="center", ha="left", fontsize=9.0, color="#222222")

    ax2.set_title("(b) Thành phần dữ liệu RAFT (523 mẫu)", fontsize=10.8, fontweight="bold", pad=8)
    ax2.set_yticks(y)
    ax2.set_yticklabels(raft_cats, fontsize=9.0)
    ax2.invert_yaxis()
    ax2.set_xlabel("Số lượng mẫu", fontsize=9.8)
    ax2.set_xlim(0, 465)
    ax2.tick_params(axis="x", labelsize=9.2)
    ax2.grid(axis="x", linestyle=":", linewidth=0.7, color="#cccccc")
    ax2.set_axisbelow(True)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#cccccc", fontsize=8.4)

    ax2.text(
        195, 2.35,
        "Tổng mẫu từ chối: 78/523 (14,9%)\n(giới hạn ≤ 15% trên tập phát triển)",
        fontsize=8.2, style="italic", color="#444444",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#f8f9fa", edgecolor="#cccccc", linewidth=0.7),
    )

    fig.tight_layout(w_pad=1.6)
    fig.savefig(OUT / "hinh_3_1.png", dpi=600)
    fig.savefig(OUT / "hinh_3_1.svg")
    plt.close(fig)
    print("Đã vẽ 600 DPI: hinh_3_1.png, hinh_3_1.svg")


if __name__ == "__main__":
    main()
