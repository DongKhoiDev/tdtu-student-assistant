# -*- coding: utf-8 -*-
"""Vẽ lại toàn bộ biểu đồ đánh giá TỪ CSV/JSON hiện có (nguồn số liệu duy nhất).

Đầu ra: docs/archive/evaluation_v1/figures/*.png (số liệu bản v1, đã thay bằng docs/evaluation/v2)
Chạy:   python archive/scripts/plot_evaluation_figures.py
"""

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[2]
EVAL = ROOT / "docs" / "archive" / "evaluation_v1"
RETRIEVAL = ROOT / "docs" / "evaluation"          # benchmark_retrieval_comparison.py vẫn ghi vào đây
OUT = EVAL / "figures"
OUT.mkdir(parents=True, exist_ok=True)

LABELS = {
    "A": "A: Base\nNo RAG",
    "B": "B: Base\n+ RAG",
    "C": "C: Fine-tuned\nNo RAG",
    "D": "D: Fine-tuned\n+ RAG",
}
COLORS = ["#94a3b8", "#60a5fa", "#fbbf24", "#34d399"]


def bar(ax, labels, values, title, ylabel, fmt="{:.3f}", colors=None):
    bars = ax.bar(labels, values, color=colors or COLORS[: len(labels)])
    ax.set_title(title, fontsize=12, fontweight="bold")
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", alpha=0.3)
    for b, v in zip(bars, values):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height(), fmt.format(v),
                ha="center", va="bottom", fontsize=9)


def single(df, col, title, ylabel, fname, scale=1.0, fmt="{:.3f}"):
    fig, ax = plt.subplots(figsize=(7, 4.5))
    sub = df.dropna(subset=[col])
    bar(ax, [LABELS[c] for c in sub["config"]], sub[col] * scale, title, ylabel, fmt)
    fig.tight_layout()
    fig.savefig(OUT / fname, dpi=150)
    plt.close(fig)
    print("  ->", fname)


def plot_configs():
    colab_file = EVAL / "metrics_by_config_colab.csv"
    std_file = EVAL / "metrics_by_config.csv"

    if std_file.exists():
        df = pd.read_csv(std_file)
    elif colab_file.exists():
        df = pd.read_csv(colab_file)
    else:
        raise FileNotFoundError("Không tìm thấy metrics_by_config.csv hoặc metrics_by_config_colab.csv")

    # Tự động đồng bộ các cột nếu file là colab_csv
    if "bleu4" in df.columns and "avg_bleu4" not in df.columns:
        df["avg_bleu4"] = df["bleu4"]
    if "rougeL_f1" in df.columns and "avg_rougeL_f1" not in df.columns:
        df["avg_rougeL_f1"] = df["rougeL_f1"]
    if "bertscore_f1" in df.columns and "avg_bertscore_f1" not in df.columns:
        df["avg_bertscore_f1"] = df["bertscore_f1"]
    if "keyword_coverage_pct" in df.columns and "avg_keyword_coverage" not in df.columns:
        df["avg_keyword_coverage"] = pd.to_numeric(df["keyword_coverage_pct"], errors="coerce") / 100.0
    if "recall_at_4_pct" in df.columns and "avg_recall_at_k" not in df.columns:
        df["avg_recall_at_k"] = pd.to_numeric(df["recall_at_4_pct"], errors="coerce") / 100.0
    if "avg_latency_ms" in df.columns:
        df["avg_latency_a100_ms"] = pd.to_numeric(df["avg_latency_ms"], errors="coerce")
        if "avg_processing_time_ms" not in df.columns:
            df["avg_processing_time_ms"] = df["avg_latency_a100_ms"]

    single(df, "avg_bleu4", "BLEU-4 theo cấu hình", "BLEU-4", "bleu4_comparison.png")
    single(df, "avg_rougeL_f1", "ROUGE-L F1 theo cấu hình", "ROUGE-L", "rougeL_comparison.png")
    single(df, "avg_bertscore_f1", "BERTScore F1 theo cấu hình", "BERTScore F1", "bertscore_comparison.png")
    single(df, "avg_keyword_coverage", "Keyword Coverage theo cấu hình", "%", "keyword_coverage_comparison.png",
           scale=100, fmt="{:.1f}%")
    single(df, "avg_recall_at_k", "Recall@4 theo cấu hình (có RAG)", "%", "recall_at_4_comparison.png",
           scale=100, fmt="{:.1f}%")
    if "avg_latency_a100_ms" in df.columns:
        fig, ax = plt.subplots(figsize=(8.2, 4.8))
        x_indices = list(range(len(df)))
        w = 0.35
        cpu_s = df["avg_processing_time_ms"] * 0.001
        a100_s = df["avg_latency_a100_ms"] * 0.001
        b1 = ax.bar([i - w/2 for i in x_indices], cpu_s, width=w, label="Máy trạm nội bộ (CPU)", color="#94a3b8")
        b2 = ax.bar([i + w/2 for i in x_indices], a100_s, width=w, label="Cloud GPU NVIDIA A100 (40GB)", color="#10b981")
        ax.set_title("So sánh độ trễ phản hồi: Máy trạm Local vs GPU NVIDIA A100 (40GB)", fontsize=11, fontweight="bold")
        ax.set_ylabel("Thời gian phản hồi (giây)")
        ax.set_xticks(x_indices)
        ax.set_xticklabels([LABELS[c] for c in df["config"]])
        ax.grid(axis="y", alpha=0.3)
        ax.legend()
        for b in b1:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.5, f"{b.get_height():.1f}s",
                    ha="center", va="bottom", fontsize=8.5)
        for b in b2:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.5, f"{b.get_height():.2f}s",
                    ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#047857")
        fig.tight_layout()
        fig.savefig(OUT / "latency_comparison.png", dpi=150)
        plt.close(fig)
        print("  -> latency_comparison.png (Dual CPU vs A100)")
    else:
        single(df, "avg_processing_time_ms", "Độ trễ trung bình theo cấu hình", "giây", "latency_comparison.png",
               scale=0.001, fmt="{:.1f}s")

    fig, ax = plt.subplots(figsize=(9, 4.8))
    metrics = [("avg_bleu4", "BLEU-4"), ("avg_rougeL_f1", "ROUGE-L"), ("avg_bertscore_f1", "BERTScore F1")]
    w = 0.2
    for i, (_, row) in enumerate(df.iterrows()):
        ax.bar([j + i * w for j in range(len(metrics))], [row[m] for m, _ in metrics], w,
               label=LABELS[row["config"]].replace("\n", " "), color=COLORS[i])
    ax.set_xticks([j + 1.5 * w for j in range(len(metrics))])
    ax.set_xticklabels([n for _, n in metrics])
    ax.set_title("Tổng hợp chỉ số sinh văn bản", fontsize=12, fontweight="bold")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(OUT / "metrics_comparison.png", dpi=150)
    plt.close(fig)
    print("  -> metrics_comparison.png")


def plot_retrieval():
    data = json.loads((RETRIEVAL / "retrieval_comparison_summary.json").read_text(encoding="utf-8"))
    names = list(data.keys())
    short = [n.replace(" (Dense + BM25)", "").replace("Hybrid RRF + Rerank", "RRF+Rerank") for n in names]
    cols = ["#94a3b8", "#fbbf24", "#34d399", "#a78bfa", "#f472b6"]

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8))
    for ax, (key, title, sc, fmt) in zip(axes, [
        ("hit_rate", "Chunk Hit Rate (%)", 1, "{:.1f}"),
        ("mrr_at_4", "MRR@4", 1, "{:.3f}"),
        ("avg_latency_ms", "Độ trễ TB (ms)", 1, "{:.1f}"),
    ]):
        bar(ax, [s.replace(" ", "\n", 1) for s in short], [data[n][key] * sc for n in names],
            title, "", fmt, cols)
        ax.tick_params(axis="x", labelsize=8)
    fig.suptitle("So sánh các phương pháp truy xuất (200 câu in-domain)", fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT / "retrieval_comparison.png", dpi=150)
    plt.close(fig)
    print("  -> retrieval_comparison.png")


if __name__ == "__main__":
    print("Vẽ biểu đồ từ CSV/JSON...")
    plot_configs()
    plot_retrieval()
    print("Xong:", OUT)
