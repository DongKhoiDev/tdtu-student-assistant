# -*- coding: utf-8 -*-
"""Generate all four publication-grade English vector figures (600 DPI PNG + SVG)
for the journal manuscript from locked experimental logs.

Run: python docs/paper/figures/generate_paper_figures.py
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon
import numpy as np

OUT = Path(__file__).resolve().parent
REPO = OUT.parents[2]
sys.path.insert(0, str(REPO))

from src.evaluation import make_tables as mt, metrics, stats  # noqa: E402

plt.rcParams["font.family"] = "Times New Roman"
plt.rcParams["svg.fonttype"] = "none"


def make_fig1_dataset_raft():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.6, 3.65), gridspec_kw={"width_ratios": [1.08, 1.0]})

    # Panel (a): Evaluation split distribution
    cats = ["Lookup", "Calc.", "Procedural", "Out-of-\nscope", "Ambiguous"]
    test_real = np.array([45, 2, 20, 6, 2])
    test_calc = np.array([0, 40, 0, 0, 0])
    dev_real = np.array([32, 2, 15, 8, 3])
    x = np.arange(len(cats), dtype=float)
    w = 0.37

    ax1.bar(x - w / 2, test_real, width=w, label="Held-out test — real (75)", color="#1f4e79", edgecolor="white", linewidth=0.6)
    ax1.bar(x - w / 2, test_calc, width=w, bottom=test_real, label="Held-out test — calc. (40)", color="#6ca6d8", edgecolor="white", linewidth=0.6)
    ax1.bar(x + w / 2, dev_real, width=w, label="Development set (60)", color="#2e7d6b", edgecolor="white", linewidth=0.6)

    for xi, tot in zip(x - w / 2, test_real + test_calc):
        ax1.text(xi, tot + 1.0, str(int(tot)), ha="center", va="bottom", fontsize=9.0, fontweight="bold", color="#1f4e79")
    for xi, val in zip(x + w / 2, dev_real):
        ax1.text(xi, val + 1.0, str(int(val)), ha="center", va="bottom", fontsize=9.0, color="#2e7d6b")

    ax1.set_title("(a) Evaluation Question Distribution", fontsize=10.6, fontweight="bold", pad=8)
    ax1.set_xticks(x)
    ax1.set_xticklabels(cats, fontsize=9.0)
    ax1.set_ylabel("Number of questions", fontsize=9.8)
    ax1.set_ylim(0, 56)
    ax1.tick_params(axis="y", labelsize=9.0)
    ax1.grid(axis="y", linestyle=":", linewidth=0.7, color="#cccccc")
    ax1.set_axisbelow(True)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="#cccccc", fontsize=8.0)

    # Panel (b): RAFT fine-tuning dataset composition
    raft_cats = [
        "Partial\nanswer",
        "Complete\nanswer",
        "Insufficient\n(refusal)",
        "Distractor-only\n(refusal)",
    ]
    train_vals = np.array([291, 106, 51, 19])
    val_vals = np.array([37, 11, 7, 1])
    y = np.arange(len(raft_cats), dtype=float)
    h = 0.56

    ax2.barh(y, train_vals, height=h, label="Train (467)", color="#1f4e79", edgecolor="white", linewidth=0.6)
    ax2.barh(y, val_vals, height=h, left=train_vals, label="Validation (56)", color="#d9822b", edgecolor="white", linewidth=0.6)

    total_raft = int(np.sum(train_vals + val_vals))
    for yi, tr, va in zip(y, train_vals, val_vals):
        tot = int(tr + va)
        pct = tot / total_raft * 100.0
        ax2.text(tot + 6, yi, f"{tot} ({pct:.1f}%)", va="center", ha="left", fontsize=8.8, color="#222222")

    ax2.set_title("(b) RAFT Training Corpus (523 Samples)", fontsize=10.6, fontweight="bold", pad=8)
    ax2.set_yticks(y)
    ax2.set_yticklabels(raft_cats, fontsize=8.8)
    ax2.invert_yaxis()
    ax2.set_xlabel("Number of samples", fontsize=9.8)
    ax2.set_xlim(0, 465)
    ax2.tick_params(axis="x", labelsize=9.0)
    ax2.grid(axis="x", linestyle=":", linewidth=0.7, color="#cccccc")
    ax2.set_axisbelow(True)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#cccccc", fontsize=8.3)

    ax2.text(
        165, 2.35,
        "Total refusal targets: 78/523 (14.9%)\n(capped at ≤ 15% on dev set)",
        fontsize=7.9, style="italic", color="#444444",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#f8f9fa", edgecolor="#cccccc", linewidth=0.7),
    )

    fig.tight_layout(w_pad=1.6)
    fig.savefig(OUT / "fig1_dataset_raft.png", dpi=600)
    fig.savefig(OUT / "fig1_dataset_raft.svg")
    fig.savefig(OUT / "fig1_dataset_raft.pdf")
    plt.close(fig)
    print("Generated fig1_dataset_raft.{png,svg,pdf}")


def make_fig2_architecture():
    FILL = "#f2f2f2"
    FILL_LLM = "#dde8f3"
    FILL_DEC = "#ffffff"
    LINE = "#222222"
    TAG = "#555555"
    FS = 10.0

    W, H = 7.4, 12.6
    fig, ax = plt.subplots(figsize=(W, H))
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis("off")
    fig.subplots_adjust(0, 0, 1, 1)
    nodes = {}

    def node(key, cx, cy, w, h, text, kind="proc", tag=None, fill=None, bold_first=True):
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
                ax.text(cx, top - gap * i, ln, ha="center", va="center", fontsize=FS - 1.0)
        else:
            ax.text(cx, cy, text, ha="center", va="center", fontsize=FS - (0.8 if kind == "dec" else 0),
                    fontweight="bold" if kind == "term" else "normal", linespacing=1.15)
        if tag:
            ax.text(cx + w / 2 - 0.06, cy + h / 2 - 0.05, tag, ha="right", va="top", fontsize=8.0,
                    color=TAG, style="italic")
        nodes[key] = (cx, cy, w, h)

    def pt(key, side):
        cx, cy, w, h = nodes[key]
        return {"t": (cx, cy + h / 2), "b": (cx, cy - h / 2), "l": (cx - w / 2, cy), "r": (cx + w / 2, cy)}[side]

    def path(pts, label=None, at=0, dx=0.08, dy=0.0, ha="left"):
        for a, b in zip(pts[:-2], pts[1:-1]):
            ax.plot([a[0], b[0]], [a[1], b[1]], color=LINE, lw=1, solid_capstyle="butt")
        ax.annotate("", xy=pts[-1], xytext=pts[-2],
                    arrowprops=dict(arrowstyle="-|>,head_length=0.5,head_width=0.22", lw=1, color=LINE,
                                    shrinkA=0, shrinkB=0))
        if label:
            x0, y0 = pts[at]
            ax.text(x0 + dx, y0 + dy, label, fontsize=FS - 1.3, ha=ha, va="center", style="italic")

    X, BW = 3.55, 3.95
    y = {"q": 11.65, "rule": 10.85, "anom": 9.9, "hyb": 8.95, "rr": 8.1, "grade": 7.2, "inc": 6.2,
         "prompt": 5.2, "gen": 4.3, "calc": 3.4, "check": 2.38, "post": 1.35, "ans": 0.52}
    y = {k: v + 0.58 for k, v in y.items()}

    node("q", X, y["q"], 2.7, 0.44, "Student Question (Vietnamese)", "term")
    node("rule", X, y["rule"], BW, 0.62,
         "Deterministic Rule Engine\ndetect numeric intent, extract parameters, compute via YAML rules", tag="L4")
    node("anom", X, y["anom"], 2.15, 0.75, "Out-of-range\nparameters?", "dec")
    node("hyb", X, y["hyb"], BW, 0.62,
         "Hybrid Retrieval\nquery expansion + BM25Okapi + dense bi-encoder (RRF, k = 60)", tag="L1–L2")
    node("rr", X, y["rr"], BW, 0.62,
         "Cross-Encoder Reranking\nbge-reranker-v2-m3 + cross-topic filtering (top 15 candidates)", tag="L3")
    node("grade", X, y["grade"], BW, 0.62,
         "CRAG Retrieval Grader\npassage-level JSON grading, 3-tier decision, keep ≤ 5 passages", tag="L6", fill=FILL_LLM)
    node("inc", X, y["inc"], 2.35, 0.78, "Insufficient evidence\n(first pass)?", "dec")
    node("prompt", X, y["prompt"], BW, 0.78,
         "Prompt Construction\nsystem prompt + topic-specific instructions (L6)\n+ rule-engine output + selected passages")
    node("gen", X, y["gen"], BW, 0.62,
         "Answer Generation\n4-bit Qwen2.5-7B-Instruct / QLoRA RAFT (L7-ft)", tag="L0", fill=FILL_LLM)
    node("calc", X, y["calc"], 1.95, 0.72, "Calculation\nquery?", "dec")
    node("guard", 1.6, y["check"], 2.8, 0.78,
         "Rule-Based Output Guard\ncontradiction: replace with rule output\nmissing figure: append computed value", tag="L5")
    node("refl", 5.38, y["check"], 2.8, 0.78,
         "Self-Verification Pass\nfactual flaw: regenerate once\nskipped if draft is a refusal", tag="L7", fill=FILL_LLM)
    node("post", X, y["post"], 2.85, 0.48, "Post-Processing & Citation Formatting", bold_first=False)
    node("ans", X, y["ans"], 3.1, 0.44, "Grounded Answer with Citations", "term")

    node("direct", 6.38, y["anom"], 1.52, 0.64, "Return rule-engine\nvalidation notice\ndirectly", bold_first=False)
    node("rw", 0.78, y["inc"], 1.25, 0.62, "Query\nRewrite", fill=FILL_LLM, bold_first=False)

    seq = ["q", "rule", "anom", "hyb", "rr", "grade", "inc", "prompt", "gen", "calc"]
    for a, b in zip(seq, seq[1:]):
        lab = "No" if a in ("anom", "inc") else None
        path([pt(a, "b"), pt(b, "t")], lab, at=0, dx=0.08, dy=-0.14)
    path([pt("anom", "r"), pt("direct", "l")], "Yes", at=0, dx=0.1, dy=0.12)
    xr = 7.22
    path([pt("direct", "r"), (xr, y["anom"]), (xr, y["ans"]), pt("ans", "r")])
    path([pt("inc", "l"), pt("rw", "r")], "Yes", at=0, dx=-0.1, dy=0.12, ha="right")
    rx, ry = pt("rw", "t")
    path([(rx, ry), (rx, y["hyb"]), pt("hyb", "l")])
    lx, ly = pt("calc", "l")
    path([(lx, ly), (1.6, ly), pt("guard", "t")], "Yes", at=0, dx=-0.1, dy=0.12, ha="right")
    rx2, ry2 = pt("calc", "r")
    path([(rx2, ry2), (5.38, ry2), pt("refl", "t")], "No", at=0, dx=0.1, dy=0.12)
    gx, gy = pt("guard", "b")
    fx, fy = pt("refl", "b")
    mid = (y["check"] - 0.39 + y["post"] + 0.24) / 2
    ax.plot([gx, gx, X], [gy, mid, mid], color=LINE, lw=1)
    ax.plot([fx, fx, X], [fy, mid, mid], color=LINE, lw=1)
    path([(X, mid), pt("post", "t")])
    path([pt("post", "b"), pt("ans", "t")])

    lx0, ly0 = 0.22, 0.40
    for i, (fc, txt) in enumerate([(FILL, "Deterministic programmatic module"), (FILL_LLM, "Local LLM invocation module")]):
        yy = ly0 - i * 0.23
        ax.add_patch(FancyBboxPatch((lx0, yy - 0.065), 0.22, 0.13, boxstyle="square,pad=0", fc=fc, ec=LINE, lw=0.8))
        ax.text(lx0 + 0.30, yy, txt, fontsize=8.4, va="center")
    ax.text(lx0, ly0 + 0.25, "L0–L7: cumulative ablation level introducing each component", fontsize=8.4, va="center",
            color=TAG, style="italic")

    fig.savefig(OUT / "fig2_architecture.png", dpi=600)
    fig.savefig(OUT / "fig2_architecture.svg")
    fig.savefig(OUT / "fig2_architecture.pdf")
    plt.close(fig)
    print("Generated fig2_architecture.{png,svg,pdf}")


def make_fig3_ablation():
    """Plot L0–L7 cumulative ablation with exact 5,000-resample bootstrap 95% CIs
    parsed directly from docs/evaluation/test_v3/qwen2.5_7b/results_v2.md."""
    import re as _re
    res_md = (REPO / "docs" / "evaluation" / "test_v3" / "qwen2.5_7b" / "results_v2.md").read_text(encoding="utf-8")
    sec6 = res_md.split("## 6. Khoảng tin cậy 95%")[1].split("## 7.")[0]

    # Parse rows: | L0 · ... | 34.9% [25.8; 44.2] | 0.0% [0.0; 0.0] | 0.0% [0.0; 0.0] | ... |
    cell_re = _re.compile(r"([0-9.]+)%\s*\[([0-9.]+);\s*([0-9.]+)\]")
    ci_data = {}
    for line in sec6.splitlines():
        if not line.strip().startswith("|"):
            continue
        cols = [c.strip() for c in line.strip().split("|")[1:-1]]
        if not cols or "tinh chỉnh" in cols[0]:
            continue
        m_lvl = _re.match(r"^(L[0-7])\b", cols[0])
        if not m_lvl:
            continue
        lvl = m_lvl.group(1)
        parsed = []
        for c in cols[1:5]:
            mc = cell_re.search(c)
            if mc:
                parsed.append((float(mc.group(1)), float(mc.group(2)), float(mc.group(3))))
        if len(parsed) >= 3:
            # Column order in section 6: Key-fact, Citation, Recall, HallCit
            ci_data[lvl] = {
                "number_recall": parsed[0],
                "citation_article_recall": parsed[1],
                "retrieval_hit": parsed[2],
            }

    levels = [f"L{i}" for i in range(8)]
    xlabels = [
        "L0\nLLM only",
        "L1\n+Dense",
        "L2\n+Hybrid",
        "L3\n+Rerank",
        "L4\n+Rules",
        "L5\n+Guard",
        "L6\n+Grader",
        "L7\n+Self-Verif",
    ]
    x = np.arange(len(levels), dtype=float)
    series = [
        ("retrieval_hit", "Gold-passage recall", "#1f4e79", "o", "-", -0.11),
        ("citation_article_recall", "Citation accuracy", "#2e7d6b", "s", "--", 0.00),
        ("number_recall", "Key-fact accuracy", "#b54728", "^", "-", 0.11),
    ]

    fig, ax = plt.subplots(figsize=(7.5, 4.1))
    for key, label, color, marker, ls, dx in series:
        means, lo_err, hi_err = [], [], []
        for c in levels:
            m, lo, hi = ci_data[c][key]
            means.append(m)
            lo_err.append(max(0.0, m - lo))
            hi_err.append(max(0.0, hi - m))
        ax.errorbar(
            x + dx, means, yerr=[lo_err, hi_err],
            label=label, color=color, marker=marker, linestyle=ls,
            linewidth=1.7, markersize=5.5, capsize=3.0, elinewidth=1.0, alpha=0.95,
        )

    ax.set_xticks(x)
    ax.set_xticklabels(xlabels, fontsize=9.2)
    ax.set_ylabel("Score (%)", fontsize=10.2)
    ax.set_ylim(-3, 98)
    ax.set_yticks(range(0, 101, 20))
    ax.tick_params(axis="y", labelsize=9.2)
    ax.grid(axis="y", linestyle=":", linewidth=0.7, color="#bbbbbb")
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="upper left", frameon=True, facecolor="#ffffff", edgecolor="#cccccc", fontsize=9.2)

    fig.tight_layout()
    fig.savefig(OUT / "fig3_ablation.png", dpi=600)
    fig.savefig(OUT / "fig3_ablation.svg")
    fig.savefig(OUT / "fig3_ablation.pdf")
    plt.close(fig)
    print("Generated fig3_ablation.{png,svg,pdf}")


def make_fig4_judge_raft():
    judged_path = REPO / "data" / "eval" / "judged_test_v3.jsonl"
    rows = [json.loads(line) for line in open(judged_path, encoding="utf-8") if line.strip()]
    by_cfg = {}
    for r in rows:
        by_cfg.setdefault(r["config"], []).append(r)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.8, 3.8), gridspec_kw={"width_ratios": [1.32, 1.0]})

    configs = [
        ("L7@qwen3b", "Qwen2.5\n3B (L7)"),
        ("L7@llama8b", "Llama-3.1\n8B (L7)"),
        ("L7", "Qwen2.5\n7B (L7)"),
        ("L7-ft", "Qwen2.5-7B\nRAFT (L7-ft)"),
    ]
    criteria = [
        ("correctness", "Correctness", "#1f4e79"),
        ("faithfulness", "Faithfulness", "#2e7d6b"),
        ("completeness", "Completeness", "#d9822b"),
    ]
    x = np.arange(len(configs), dtype=float)
    w = 0.26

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
            ax1.text(px, mv + he + 0.08, f"{mv:.2f}", ha="center", va="bottom", fontsize=7.8, color="#222222")

    ax1.set_title("(a) Blind LLM-as-a-Judge Scores at L7 (95% CI)", fontsize=10.3, fontweight="bold", pad=8)
    ax1.set_xticks(x)
    ax1.set_xticklabels([lbl for _, lbl in configs], fontsize=8.7)
    ax1.set_ylabel("Mean score (1–5)", fontsize=9.8)
    ax1.set_ylim(0, 5.25)
    ax1.set_yticks([0, 1, 2, 3, 4, 5])
    ax1.tick_params(axis="y", labelsize=9.0)
    ax1.grid(axis="y", linestyle=":", linewidth=0.7, color="#cccccc")
    ax1.set_axisbelow(True)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(loc="upper left", frameon=True, facecolor="white", edgecolor="#cccccc", fontsize=8.3, ncol=3)

    # Panel (b): RAFT trade-offs
    hall_l7 = sum(1 for r in by_cfg["L7"] if r.get("hallucination")) / len(by_cfg["L7"]) * 100.0
    hall_ft = sum(1 for r in by_cfg["L7-ft"] if r.get("hallucination")) / len(by_cfg["L7-ft"]) * 100.0
    fake_l7, fake_ft = 14 / 115 * 100.0, 5 / 115 * 100.0
    ref_l7, ref_ft = 9 / 99 * 100.0, 22 / 99 * 100.0

    trade_labels = [
        "Fabricated\ncontent (↓)",
        "Hallucinated\ncitations (↓)",
        "False\nrefusal (↓)",
    ]
    v_l7 = [hall_l7, fake_l7, ref_l7]
    v_ft = [hall_ft, fake_ft, ref_ft]
    xt = np.arange(len(trade_labels), dtype=float)
    wt = 0.35

    ax2.bar(xt - wt / 2, v_l7, width=wt, label="L7 (Base)", color="#7f9db9", edgecolor="white", linewidth=0.6)
    ax2.bar(xt + wt / 2, v_ft, width=wt, label="L7-ft (RAFT)", color="#b54728", edgecolor="white", linewidth=0.6)

    for xi, a, b in zip(xt, v_l7, v_ft):
        ax2.text(xi - wt / 2, a + 1.0, f"{a:.1f}%", ha="center", va="bottom", fontsize=8.5, color="#334e68")
        ax2.text(xi + wt / 2, b + 1.0, f"{b:.1f}%", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#9c361a")
        delta = b - a
        sign = "+" if delta > 0 else "−"
        dcol = "#1b7a46" if delta < 0 else "#b54728"
        ax2.text(xi, max(a, b) + 7.2, f"{sign}{abs(delta):.1f} pp", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=dcol)

    ax2.set_title("(b) Faithfulness–Refusal Trade-off (RAFT)", fontsize=10.3, fontweight="bold", pad=8)
    ax2.set_xticks(xt)
    ax2.set_xticklabels(trade_labels, fontsize=8.7)
    ax2.set_ylabel("Rate (%)", fontsize=9.8)
    ax2.set_ylim(0, 62)
    ax2.tick_params(axis="y", labelsize=9.0)
    ax2.grid(axis="y", linestyle=":", linewidth=0.7, color="#cccccc")
    ax2.set_axisbelow(True)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="#cccccc", fontsize=8.4)

    fig.tight_layout(w_pad=1.5)
    fig.savefig(OUT / "fig4_judge_raft.png", dpi=600)
    fig.savefig(OUT / "fig4_judge_raft.svg")
    fig.savefig(OUT / "fig4_judge_raft.pdf")
    plt.close(fig)
    print("Generated fig4_judge_raft.{png,svg,pdf}")


def main():
    make_fig1_dataset_raft()
    make_fig2_architecture()
    make_fig3_ablation()
    make_fig4_judge_raft()


if __name__ == "__main__":
    main()
