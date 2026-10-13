# -*- coding: utf-8 -*-
"""Benchmark đối sánh chuyên sâu 3 phương pháp Retrieval: Dense vs BM25 vs Hybrid (RRF).

Chạy trên toàn bộ 225 câu hỏi của tập Test chuẩn hóa (test_manual.jsonl).
Đo lường 5 chỉ số retrieval học thuật:
1. Chunk Hit Rate (%)
2. Recall@4 (%)
3. MRR@4 (Mean Reciprocal Rank)
4. Article Hit Rate (% tìm đúng Điều/Khoản)
5. Document Hit Rate (% tìm đúng văn bản gốc)
"""

import json
import csv
import re
import sys
import time
from pathlib import Path
from collections import defaultdict

# UTF-8 output
sys.stdout.reconfigure(encoding="utf-8")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.backend.rag_core import retrieve_context
from src.data_pipeline.bm25_retriever import get_bm25_retriever

def run_benchmark():
    print("=" * 80)
    print("🚀 BẮT ĐẦU CHẠY BENCHMARK ĐỐI SÁNH: DENSE vs BM25 vs HYBRID SEARCH (RRF)")
    print("=" * 80)

    # 1. Load test set
    test_file = PROJECT_ROOT / "data" / "processed" / "qa" / "test_manual.jsonl"
    with open(test_file, "r", encoding="utf-8") as f:
        test_items = [json.loads(line) for line in f if line.strip()]

    # Filter in-domain items (200 questions)
    eval_items = [it for it in test_items if it.get("category") != "out_of_domain" and it.get("gold_chunk_ids")]
    print(f"Tổng số câu hỏi kiểm thử: {len(test_items)} (Trong đó in-domain có nhãn: {len(eval_items)})")

    # 2. Load chunk dictionary for document lookup
    chunks_file = PROJECT_ROOT / "data" / "processed" / "chunks.json"
    with open(chunks_file, "r", encoding="utf-8") as f:
        chunks_dict = {c["chunk_id"]: c for c in json.load(f)}

    # Warmup / singleton init
    print("Đang khởi tạo Embedding Model và BM25 index...")
    bm25 = get_bm25_retriever()
    _ = retrieve_context("warmup", top_k=2, use_hybrid=True)
    print("✅ Đã nạp xong models vào bộ nhớ!\n")

    def extract_dieu(cid):
        m = re.search(r'dieu(\d+)', cid)
        return m.group(1) if m else None

    # Prepare modes to evaluate
    MODES = [
        {"name": "Dense-only (Vector)", "hybrid": False, "bm25_only": False},
        {"name": "Sparse-only (BM25)", "hybrid": False, "bm25_only": True},
        {"name": "Hybrid RRF (Dense + BM25)", "hybrid": True, "bm25_only": False},
        {"name": "Hybrid RRF + Rerank (bge-m3)", "hybrid": True, "bm25_only": False,
         "rerank": "BAAI/bge-reranker-v2-m3"},
        {"name": "Hybrid RRF + Rerank (PhoRanker)", "hybrid": True, "bm25_only": False,
         "rerank": "itdainb/PhoRanker"},
    ]
    only = [a for a in sys.argv[1:] if not a.startswith("-")]
    if only:  # ví dụ: python benchmark_retrieval_comparison.py bge Dense
        MODES = [m for m in MODES if any(o.lower() in m["name"].lower() for o in only)]

    all_results = []
    summary_metrics = {}

    for mode in MODES:
        mode_name = mode["name"]
        print(f"--> Đang đánh giá chế độ: {mode_name}...", end="", flush=True)
        t_start = time.time()

        hits = 0
        recalls = []
        mrrs = []
        article_hits = 0
        doc_hits = 0
        cat_stats = defaultdict(lambda: {"hits": 0, "total": 0, "recalls": [], "doc_hits": 0})

        for idx, item in enumerate(eval_items):
            query = item["question"]
            gold = set(item.get("gold_chunk_ids", []))
            cat = item.get("category", "unknown")

            if mode["bm25_only"]:
                retrieved = bm25.retrieve(query, top_k=4)
            else:
                retrieved = retrieve_context(
                    query, top_k=4, use_hybrid=mode["hybrid"],
                    use_rerank=bool(mode.get("rerank")),
                    reranker_name=mode.get("rerank"),
                )

            ret_ids = [c["chunk_id"] for c in retrieved]

            # 1. Hit Rate
            is_hit = bool(gold & set(ret_ids))
            if is_hit:
                hits += 1
                cat_stats[cat]["hits"] += 1

            # 2. Recall@4
            recall = len(gold & set(ret_ids)) / len(gold) if gold else 0.0
            recalls.append(recall)
            cat_stats[cat]["recalls"].append(recall)

            # 3. MRR@4
            mrr = 0.0
            for rank, rid in enumerate(ret_ids, 1):
                if rid in gold:
                    mrr = 1.0 / rank
                    break
            mrrs.append(mrr)

            # 4. Article Hit
            gold_dieus = set(extract_dieu(cid) for cid in gold if extract_dieu(cid))
            ret_dieus = set(extract_dieu(cid) for cid in ret_ids if extract_dieu(cid))
            is_art_hit = bool(gold_dieus & ret_dieus) or is_hit
            if is_art_hit:
                article_hits += 1

            # 5. Document Hit
            gold_docs = set(chunks_dict[cid].get("source") for cid in gold if cid in chunks_dict)
            ret_docs = set(chunks_dict[cid].get("source") for cid in ret_ids if cid in chunks_dict)
            is_doc_hit = bool(gold_docs & ret_docs)
            if is_doc_hit:
                doc_hits += 1
                cat_stats[cat]["doc_hits"] += 1

            cat_stats[cat]["total"] += 1

            all_results.append({
                "question_id": item["id"],
                "category": cat,
                "mode": mode_name,
                "question": query,
                "gold_chunk_ids": list(gold),
                "returned_chunk_ids": ret_ids,
                "is_hit": is_hit,
                "recall_at_4": round(recall, 4),
                "mrr_at_4": round(mrr, 4),
                "article_hit": is_art_hit,
                "document_hit": is_doc_hit,
            })

        t_elapsed = time.time() - t_start
        total_q = len(eval_items)

        hit_rate = hits / total_q * 100
        avg_recall = sum(recalls) / total_q * 100
        avg_mrr = sum(mrrs) / total_q
        art_hit_rate = article_hits / total_q * 100
        doc_hit_rate = doc_hits / total_q * 100
        avg_latency = (t_elapsed / total_q) * 1000

        print(f" Xong ({t_elapsed:.1f}s | {avg_latency:.1f}ms/câu)")

        summary_metrics[mode_name] = {
            "hit_rate": hit_rate,
            "recall_at_4": avg_recall,
            "mrr_at_4": avg_mrr,
            "article_hit_rate": art_hit_rate,
            "document_hit_rate": doc_hit_rate,
            "avg_latency_ms": avg_latency,
            "cat_stats": {
                c: {
                    "hit_rate": cat_stats[c]["hits"] / cat_stats[c]["total"] * 100,
                    "doc_hit_rate": cat_stats[c]["doc_hits"] / cat_stats[c]["total"] * 100,
                    "avg_recall": sum(cat_stats[c]["recalls"]) / cat_stats[c]["total"] * 100,
                    "total": cat_stats[c]["total"]
                } for c in sorted(cat_stats)
            }
        }

    # Save detailed CSV
    csv_path = PROJECT_ROOT / "docs" / "evaluation" / "retrieval_comparison_hybrid.csv"
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        fieldnames = ["question_id", "category", "mode", "question", "gold_chunk_ids", "returned_chunk_ids", 
                      "is_hit", "recall_at_4", "mrr_at_4", "article_hit", "document_hit"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_results)
    print(f"\n✅ Đã lưu kết quả chi tiết từng câu hỏi vào: {csv_path}")

    # Save JSON summary
    json_path = PROJECT_ROOT / "docs" / "evaluation" / "retrieval_comparison_summary.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(summary_metrics, f, ensure_ascii=False, indent=2)
    print(f"✅ Đã lưu tóm tắt thống kê vào: {json_path}")

    # Print summary table
    print("\n" + "=" * 90)
    print("📊 BẢNG TỔNG HỢP HIỆU NĂNG RETRIEVAL: DENSE vs BM25 vs HYBRID SEARCH")
    print("=" * 90)
    print(f"{'Phương pháp':<28} | {'Chunk Hit Rate':<15} | {'Recall@4':<12} | {'MRR@4':<10} | {'Doc Hit Rate':<14} | {'Độ trễ TB':<10}")
    print("-" * 90)
    for mode_name, m in summary_metrics.items():
        print(f"{mode_name:<28} | {m['hit_rate']:>13.2f}% | {m['recall_at_4']:>10.2f}% | {m['mrr_at_4']:>10.4f} | {m['document_hit_rate']:>12.2f}% | {m['avg_latency_ms']:>8.1f}ms")
    print("=" * 90)

    # Print Category comparison
    print("\n📊 SO SÁNH CHUNK HIT RATE THEO TỪNG CATEGORY:")
    print("-" * 90)
    categories = sorted(list(next(iter(summary_metrics.values()))["cat_stats"].keys()))
    header = f"{'Category':<15} | " + " | ".join(f"{m[:18]:<18}" for m in summary_metrics)
    print(header)
    print("-" * 90)
    for cat in categories:
        row = f"{cat:<15} | "
        cols = []
        for m in summary_metrics:
            rate = summary_metrics[m]["cat_stats"][cat]["hit_rate"]
            cols.append(f"{rate:>16.1f}%")
        row += " | ".join(cols)
        print(row)
    print("=" * 90)

if __name__ == "__main__":
    run_benchmark()
