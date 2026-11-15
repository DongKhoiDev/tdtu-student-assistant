# -*- coding: utf-8 -*-
"""Vẽ Hình 4.1 (kiến trúc hệ thống) và Hình 4.2 (dựng dữ liệu tinh chỉnh) cho Chương 4.

Chạy: python docs/luan_van/figures/ve_luu_do.py
Ra: hinh_4_1.png/.svg, hinh_4_2.png/.svg cùng thư mục (PNG 300 dpi để chèn Word, SVG để sửa).
Nội dung các khối bám theo mã nguồn ở commit 17b5db7 (src/core/pipeline.py, src/core/agentic.py,
scripts/build_raft_dataset.py).
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon

OUT = Path(__file__).resolve().parent
plt.rcParams["font.family"] = "Times New Roman"
plt.rcParams["svg.fonttype"] = "none"   # giữ chữ trong SVG để sửa được

FILL = "#f2f2f2"      # khối xử lý
FILL_LLM = "#dde8f3"  # khối có gọi mô hình ngôn ngữ
FILL_DEC = "#ffffff"
LINE = "#222222"
TAG = "#666666"
FS = 10.5


class Canvas:
    def __init__(self, w, h):
        self.fig, self.ax = plt.subplots(figsize=(w, h))
        self.ax.set_xlim(0, w)
        self.ax.set_ylim(0, h)
        self.ax.axis("off")
        self.fig.subplots_adjust(0, 0, 1, 1)
        self.n = {}

    def node(self, key, cx, cy, w, h, text, kind="proc", tag=None, fill=None, bold_first=True):
        ax = self.ax
        if kind == "dec":
            ax.add_patch(Polygon([(cx, cy + h / 2), (cx + w / 2, cy), (cx, cy - h / 2), (cx - w / 2, cy)],
                                 closed=True, fc=FILL_DEC, ec=LINE, lw=1))
        else:
            style = "round,pad=0,rounding_size=%.2f" % (h / 2 if kind == "term" else 0.06)
            ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h, boxstyle=style,
                                        fc=fill or ("#ffffff" if kind == "term" else FILL), ec=LINE, lw=1))
        lines = text.split("\n")
        if bold_first and kind != "dec" and len(lines) > 1:
            gap = 0.17
            top = cy + gap * (len(lines) - 1) / 2
            ax.text(cx, top, lines[0], ha="center", va="center", fontsize=FS, fontweight="bold")
            for i, ln in enumerate(lines[1:], 1):
                ax.text(cx, top - gap * i, ln, ha="center", va="center", fontsize=FS - 1)
        else:
            ax.text(cx, cy, text, ha="center", va="center", fontsize=FS - (1 if kind == "dec" else 0),
                    fontweight="bold" if kind == "term" else "normal", linespacing=1.15)
        if tag:
            ax.text(cx + w / 2 - 0.06, cy + h / 2 - 0.06, tag, ha="right", va="top", fontsize=8,
                    color=TAG, style="italic")
        self.n[key] = (cx, cy, w, h)

    def p(self, key, side):
        cx, cy, w, h = self.n[key]
        return {"t": (cx, cy + h / 2), "b": (cx, cy - h / 2), "l": (cx - w / 2, cy), "r": (cx + w / 2, cy)}[side]

    def path(self, pts, label=None, at=0, dx=0.08, dy=0.0, ha="left", dashed=False):
        ax = self.ax
        ls = (0, (4, 3)) if dashed else "-"
        for a, b in zip(pts[:-2], pts[1:-1]):
            ax.plot([a[0], b[0]], [a[1], b[1]], color=LINE, lw=1, ls=ls, solid_capstyle="butt")
        ax.annotate("", xy=pts[-1], xytext=pts[-2],
                    arrowprops=dict(arrowstyle="-|>,head_length=0.5,head_width=0.22", lw=1, color=LINE,
                                    shrinkA=0, shrinkB=0, ls=ls))
        if label:
            x, y = pts[at]
            ax.text(x + dx, y + dy, label, fontsize=FS - 1.5, ha=ha, va="center", style="italic")

    def save(self, name):
        for ext in ("png", "svg"):
            self.fig.savefig(OUT / f"{name}.{ext}", dpi=300)
        plt.close(self.fig)


def hinh_4_1():
    W, H = 7.4, 12.8
    c = Canvas(W, H)
    X, BW = 3.55, 3.9          # trục chính, độ rộng khối
    y = {"q": 11.75, "rule": 10.95, "anom": 10.0, "hyb": 9.05, "rr": 8.2, "grade": 7.3, "inc": 6.3,
         "prompt": 5.3, "gen": 4.4, "calc": 3.5, "check": 2.45, "post": 1.4, "ans": 0.55}
    y = {k: v + 0.6 for k, v in y.items()}   # chừa chỗ cho chú giải ở dưới

    c.node("q", X, y["q"], 2.6, 0.45, "Câu hỏi của sinh viên", "term")
    c.node("rule", X, y["rule"], BW, 0.62, "Mô-đun suy luận dựa trên luật\nnhận diện câu tính toán, trích tham số, tính theo quy chế",
           tag="L4")
    c.node("anom", X, y["anom"], 2.1, 0.75, "Dữ liệu đầu vào\nphi lý?", "dec")
    c.node("hyb", X, y["hyb"], BW, 0.62, "Truy xuất lai\nBM25 + vector dày, hợp nhất bằng RRF", tag="L1–L2")
    c.node("rr", X, y["rr"], BW, 0.62, "Xếp hạng lại bằng cross-encoder\nlọc đoạn khác chủ đề, lấy 15 ứng viên", tag="L3")
    c.node("grade", X, y["grade"], BW, 0.62,
           "Bộ đánh giá truy xuất\ngán nhãn từng đoạn, kết luận 3 mức, giữ ≤ 5 đoạn", tag="L6", fill=FILL_LLM)
    c.node("inc", X, y["inc"], 2.3, 0.8, "Không đủ căn cứ\n(lượt đầu)?", "dec")
    c.node("prompt", X, y["prompt"], BW, 0.78,
           "Dựng chỉ dẫn\nchỉ dẫn chung + chỉ dẫn theo chủ đề (L6)\n+ kết quả tính của mô-đun luật + các đoạn đã chọn")
    c.node("gen", X, y["gen"], BW, 0.62, "Sinh câu trả lời\nQwen2.5-7B đã tinh chỉnh (Mục 4.9)", fill=FILL_LLM)
    c.node("calc", X, y["calc"], 1.9, 0.72, "Câu tính toán?", "dec")
    c.node("guard", 1.6, y["check"], 2.75, 0.78,
           "Kiểm chứng kết luận bằng luật\nkết luận sai: thay bằng kết quả tính\nthiếu số liệu: bổ sung", tag="L5")
    c.node("refl", 5.35, y["check"], 2.75, 0.78,
           "Tự kiểm chứng câu trả lời\ncó lỗi: sinh lại một lần\nbỏ qua nếu bản nháp là từ chối", tag="L7", fill=FILL_LLM)
    c.node("post", X, y["post"], 2.6, 0.5, "Hậu xử lý câu trả lời", bold_first=False)
    c.node("ans", X, y["ans"], 3.0, 0.45, "Câu trả lời kèm nguồn", "term")

    # Nhánh tắt: dữ liệu phi lý
    c.node("direct", 6.35, y["anom"], 1.55, 0.62, "Trả lời trực tiếp\nbằng thông báo\ncủa mô-đun luật", bold_first=False)
    # Viết lại truy vấn
    c.node("rw", 0.78, y["inc"], 1.25, 0.62, "Viết lại\ntruy vấn", fill=FILL_LLM, bold_first=False)

    seq = ["q", "rule", "anom", "hyb", "rr", "grade", "inc", "prompt", "gen", "calc"]
    for a, b in zip(seq, seq[1:]):
        lab = "Không" if a in ("anom", "inc") else None
        c.path([c.p(a, "b"), c.p(b, "t")], lab, at=0, dx=0.08, dy=-0.14)
    # Có → trả lời trực tiếp, đi thẳng xuống câu trả lời
    c.path([c.p("anom", "r"), c.p("direct", "l")], "Có", at=0, dx=0.1, dy=0.12)
    xr = 7.2
    c.path([c.p("direct", "r"), (xr, y["anom"]), (xr, y["ans"]), c.p("ans", "r")])
    # Có → viết lại truy vấn → quay lại truy xuất lai
    c.path([c.p("inc", "l"), c.p("rw", "r")], "Có", at=0, dx=-0.1, dy=0.12, ha="right")
    rx, ry = c.p("rw", "t")
    c.path([(rx, ry), (rx, y["hyb"]), c.p("hyb", "l")])
    # Rẽ nhánh kiểm chứng
    lx, ly = c.p("calc", "l")
    c.path([(lx, ly), (1.6, ly), c.p("guard", "t")], "Có", at=0, dx=-0.1, dy=0.12, ha="right")
    rx2, ry2 = c.p("calc", "r")
    c.path([(rx2, ry2), (5.35, ry2), c.p("refl", "t")], "Không", at=0, dx=0.1, dy=0.12)
    gx, gy = c.p("guard", "b")
    fx, fy = c.p("refl", "b")
    mid = (y["check"] - 0.39 + y["post"] + 0.25) / 2
    c.ax.plot([gx, gx, X], [gy, mid, mid], color=LINE, lw=1)
    c.ax.plot([fx, fx, X], [fy, mid, mid], color=LINE, lw=1)
    c.path([(X, mid), c.p("post", "t")])
    c.path([c.p("post", "b"), c.p("ans", "t")])

    # Chú giải
    lx0, ly0 = 0.25, 0.42
    for i, (fc, txt) in enumerate([(FILL, "Khối xử lý bằng chương trình"), (FILL_LLM, "Khối có gọi mô hình ngôn ngữ")]):
        yy = ly0 - i * 0.24
        c.ax.add_patch(FancyBboxPatch((lx0, yy - 0.07), 0.22, 0.14, boxstyle="square,pad=0", fc=fc, ec=LINE, lw=0.8))
        c.ax.text(lx0 + 0.3, yy, txt, fontsize=8.5, va="center")
    c.ax.text(lx0, ly0 + 0.26, "L1–L7: cấu hình nghiên cứu cắt bỏ thêm khối này", fontsize=8.5, va="center",
              color=TAG, style="italic")
    c.save("hinh_4_1")


def hinh_4_2():
    W, H = 7.4, 10.6
    c = Canvas(W, H)
    X, BW = 3.7, 4.3
    c.node("pool", X, 10.1, BW, 0.62, "Kho câu hỏi thật của sinh viên\nđã ẩn danh hóa, đã gộp câu gần trùng lặp")
    c.node("excl", X, 9.15, BW, 0.78,
           "Loại câu dùng cho đánh giá\ncâu thuộc hoặc gần trùng lặp với tập kiểm tra giữ kín,\ntập phát triển, tập thăm dò v2")
    c.node("calcq", 6.55, 8.15, 1.45, 0.62, "Câu tính toán\nsinh từ\nmô-đun luật", bold_first=False)
    c.node("ret", X, 8.15, 3.3, 0.62, "Truy xuất bằng chính hệ thống\n5 đoạn mỗi câu, kèm kết quả tính nếu có")
    c.node("draft", X, 7.05, BW, 0.95,
           "Mô hình lớn soạn đáp án theo khung của hệ thống\nghi mức trả lời được: đủ / một phần / không\n"
           "ghi các đoạn đã dùng và câu trích nguyên văn", fill=FILL_LLM)
    c.node("chk", X, 5.85, 2.5, 0.85, "Câu trích có đúng\nnguyên văn trong đoạn?", "dec")
    c.node("drop", 6.55, 5.85, 1.3, 0.45, "Loại mẫu", bold_first=False)
    c.node("pos", 2.0, 4.6, 3.05, 0.95,
           "Mẫu có đoạn đúng\nngữ cảnh: 5 đoạn truy xuất thật\n(gồm cả đoạn nhiễu)\nđích: đáp án đã soạn")
    c.node("neg", 5.45, 4.6, 3.05, 0.95,
           "Mẫu chỉ có đoạn nhiễu (~20%)\nngữ cảnh: 5 đoạn của câu hỏi khác,\nkhông chung văn bản nguồn\nđích: câu từ chối chuẩn")
    c.node("cap", X, 3.35, BW, 0.62, "Giới hạn tỉ lệ mẫu đích là từ chối\n≤ 15% (lần đầu 30%: từ chối nhầm 45,9% trên tập phát triển)")
    c.node("fmt", X, 2.45, BW, 0.62, "Định dạng bằng hàm dựng chỉ dẫn của hệ thống\ncùng chỉ dẫn theo chủ đề và giới hạn token như cấu hình L7")
    c.node("split", X, 1.6, 2.6, 0.5, "Chia theo câu hỏi", bold_first=False)
    c.node("train", 2.25, 0.6, 2.3, 0.55, "Tập huấn luyện\n467 mẫu", "term")
    c.node("valid", 5.15, 0.6, 2.3, 0.55, "Tập validation\n56 mẫu", "term")

    for a, b in [("pool", "excl"), ("excl", "ret"), ("ret", "draft"), ("draft", "chk"), ("cap", "fmt"), ("fmt", "split")]:
        c.path([c.p(a, "b"), c.p(b, "t")])
    c.path([c.p("calcq", "l"), c.p("ret", "r")])
    c.path([c.p("chk", "r"), c.p("drop", "l")], "Không", at=0, dx=0.1, dy=0.13)
    bx, by = c.p("chk", "b")
    jy = by - 0.18
    c.ax.plot([bx, bx], [by, jy], color=LINE, lw=1)
    c.ax.text(bx + 0.08, by - 0.08, "Có", fontsize=FS - 1.5, style="italic", va="center")
    for k in ("pos", "neg"):
        tx, ty = c.p(k, "t")
        c.ax.plot([bx, tx], [jy, jy], color=LINE, lw=1)
        c.path([(tx, jy), (tx, ty)])
    cy_top = c.p("cap", "t")[1]
    jy2 = cy_top + 0.2
    for k in ("pos", "neg"):
        tx, ty = c.p(k, "b")
        c.ax.plot([tx, tx, X], [ty, jy2, jy2], color=LINE, lw=1)
    c.path([(X, jy2), c.p("cap", "t")])
    sx, sy = c.p("split", "b")
    jy3 = sy - 0.2
    c.ax.plot([sx, sx], [sy, jy3], color=LINE, lw=1)
    for k in ("train", "valid"):
        tx, ty = c.p(k, "t")
        c.ax.plot([sx, tx], [jy3, jy3], color=LINE, lw=1)
        c.path([(tx, jy3), (tx, ty)])
    c.save("hinh_4_2")


if __name__ == "__main__":
    hinh_4_1()
    hinh_4_2()
    print("Đã vẽ:", ", ".join(p.name for p in sorted(OUT.glob("hinh_4_*.*"))))
