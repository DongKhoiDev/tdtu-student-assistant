# -*- coding: utf-8 -*-
"""Vẽ Hình 6.1: sơ đồ triển khai ứng dụng minh họa cho Chương 6.

Chạy: python docs/luan_van/figures/ve_hinh_6_1.py
Cùng phong cách với ve_luu_do.py (Times New Roman, PNG 300 dpi + SVG).
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = Path(__file__).resolve().parent
plt.rcParams["font.family"] = "Times New Roman"
plt.rcParams["svg.fonttype"] = "none"

FILL = "#f2f2f2"
FILL_LLM = "#dde8f3"
FILL_DATA = "#f8f4e8"
FILL_GROUP = "#fafafa"
LINE = "#222222"
SUB = "#666666"
FS = 9.5


def box(ax, cx, cy, w, h, text, fill=FILL, dashed=False, bold_first=True):
    ls = (0, (4, 3)) if dashed else "-"
    ax.add_patch(
        FancyBboxPatch(
            (cx - w / 2, cy - h / 2),
            w,
            h,
            boxstyle="round,pad=0,rounding_size=0.07",
            fc=fill,
            ec=LINE,
            lw=1.0,
            ls=ls,
        )
    )
    lines = text.split("\n")
    if bold_first and len(lines) > 1:
        gap = 0.21
        top = cy + gap * (len(lines) - 1) / 2
        ax.text(cx, top, lines[0], ha="center", va="center", fontsize=FS, fontweight="bold")
        for i, ln in enumerate(lines[1:], 1):
            ax.text(cx, top - gap * i, ln, ha="center", va="center", fontsize=FS - 1.1)
    else:
        ax.text(cx, cy, text, ha="center", va="center", fontsize=FS, fontweight="bold", linespacing=1.2)


def group_frame(ax, x0, y0, w, h, title):
    ax.add_patch(
        FancyBboxPatch(
            (x0, y0),
            w,
            h,
            boxstyle="round,pad=0,rounding_size=0.09",
            fc=FILL_GROUP,
            ec="#888888",
            lw=0.9,
            ls=(0, (5, 3)),
            zorder=0,
        )
    )
    ax.text(x0 + 0.14, y0 + h - 0.18, title, ha="left", va="top", fontsize=8.8, style="italic", color="#444444")


def arrow(ax, p1, p2, both=True, dashed=False, label=None, lx=None, ly=None, ha="center"):
    style = "<|-|>,head_length=0.45,head_width=0.2" if both else "-|>,head_length=0.45,head_width=0.2"
    ls = (0, (4, 3)) if dashed else "-"
    ax.annotate(
        "",
        xy=p2,
        xytext=p1,
        arrowprops=dict(arrowstyle=style, lw=1.0, color=LINE, shrinkA=0, shrinkB=0, ls=ls),
    )
    if label:
        tx = (p1[0] + p2[0]) / 2 if lx is None else lx
        ty = (p1[1] + p2[1]) / 2 if ly is None else ly
        ax.text(tx, ty, label, ha=ha, va="center", fontsize=8.2, style="italic", color="#333333",
                bbox=dict(fc="#ffffff", ec="none", pad=1.2))


def main():
    W, H = 9.6, 5.2
    fig, ax = plt.subplots(figsize=(W, H))
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")
    fig.subplots_adjust(0, 0, 1, 1)

    # Nhóm 1: Máy người dùng (trái)
    group_frame(ax, 0.15, 0.75, 2.35, 4.25, "Máy cục bộ (trình duyệt & giao diện)")
    box(ax, 1.32, 3.85, 1.95, 0.78, "Trình duyệt người dùng\nhỏi đáp, xem nguồn PDF\nchọn cấu hình L0–L7", fill="#ffffff")
    box(ax, 1.32, 2.05, 1.95, 1.05, "Giao diện web\nReact 19 · TypeScript · Vite\ncổng 3000\nchọn địa chỉ Backend")
    arrow(ax, (1.32, 3.46), (1.32, 2.58), both=True, label="HTTP", lx=1.72, ly=3.02)

    # Nhóm 2: Máy chủ ứng dụng (giữa)
    group_frame(ax, 3.35, 0.75, 2.75, 4.25, "Máy chủ (cục bộ hoặc Google Colab)")
    box(ax, 4.72, 3.85, 2.35, 0.90, "Cổng kết nối\n• Cục bộ: localhost:8000\n• Colab: đường hầm cloudflared\n  (HTTPS công khai)", fill="#ffffff")
    box(ax, 4.72, 2.05, 2.35, 1.35, "Máy chủ ứng dụng FastAPI\n/api/ask · /api/ask/stream (SSE)\n/api/health · /api/documents\nquy trình xử lý Chương 4\n(mô-đun luật, xếp hạng lại, tự k.tra)")
    arrow(ax, (4.72, 3.40), (4.72, 2.73), both=True)

    # Mũi tên hai chiều nối Giao diện web <-> Cổng kết nối
    ax.plot([2.92, 2.92], [2.05, 3.85], color=LINE, lw=1.0)
    arrow(ax, (2.92, 3.85), (3.54, 3.85), both=False)
    arrow(ax, (2.92, 2.05), (2.30, 2.05), both=False)
    ax.text(2.92, 2.95, "HTTP / SSE\n(JSON)", ha="center", va="center", fontsize=8.2, style="italic",
            bbox=dict(fc="#ffffff", ec="none", pad=1.5))

    # Nhóm 3: Mô hình & Dữ liệu (phải)
    group_frame(ax, 6.70, 0.75, 2.75, 4.25, "Mô hình ngôn ngữ & Kho dữ liệu")
    box(ax, 8.08, 4.05, 2.35, 0.85, "Máy chủ mô hình Ollama\nQwen2.5-7B gốc & RAFT (Q4_K_M)\ncửa sổ ngữ cảnh 8.192 token", fill=FILL_LLM)
    box(ax, 8.08, 3.00, 2.35, 0.72, "Cơ sở dữ liệu vector ChromaDB\n953 đoạn · vietnamese-bi-encoder", fill=FILL_DATA)
    box(ax, 8.08, 2.05, 2.35, 0.65, "Chỉ mục từ khóa BM25\n953 đoạn (truy xuất lai RRF)", fill=FILL_DATA)
    box(ax, 8.08, 1.18, 2.35, 0.62, "Kho văn bản PDF gốc\n32 văn bản (345 trang)", fill=FILL_DATA)

    # Nối FastAPI <-> 4 thành phần bên phải
    bus_x = 6.38
    arrow(ax, (bus_x, 2.05), (5.90, 2.05), both=False)
    ax.plot([bus_x, bus_x], [1.18, 4.05], color=LINE, lw=1.0)
    for yy in (4.05, 3.00, 2.05, 1.18):
        arrow(ax, (bus_x, yy), (6.90, yy), both=False)

    # Chú giải dưới cùng
    legend_items = [
        (FILL, "Thành phần ứng dụng"),
        (FILL_LLM, "Mô hình ngôn ngữ cục bộ"),
        (FILL_DATA, "Chỉ mục và kho dữ liệu"),
    ]
    lx = 0.25
    for fc, txt in legend_items:
        ax.add_patch(FancyBboxPatch((lx, 0.24), 0.26, 0.16, boxstyle="square,pad=0", fc=fc, ec=LINE, lw=0.8))
        ax.text(lx + 0.34, 0.32, txt, ha="left", va="center", fontsize=8.8)
        lx += 2.65

    for ext in ("png", "svg"):
        fig.savefig(OUT / f"hinh_6_1.{ext}", dpi=300)
    plt.close(fig)
    print("Đã vẽ: hinh_6_1.png, hinh_6_1.svg")


if __name__ == "__main__":
    main()
