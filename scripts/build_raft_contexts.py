# -*- coding: utf-8 -*-
"""Bước 1 của tập tinh chỉnh RAFT (docs/ke_hoach.md mục 3b): chọn câu hỏi thật chưa dùng và lấy ngữ cảnh
bằng chính bộ truy xuất của hệ thống.

Chọn câu (tất định):
1. Từ data/raw_question_candidates.json bỏ: câu của test_v2, câu đã đánh dấu "bỏ" khi rà soát,
   câu của tập kiểm tra v3 và tập phát triển.
2. Bỏ câu gần giống bất kỳ câu nào của test_v2 / test v3 / dev (Jaccard 3-gram ký tự >= 0,5,
   cùng cách đo với scripts/build_split_v3.py), rồi gộp các câu gần trùng nhau (>= 0,7), mỗi cụm giữ một câu.
3. Ẩn danh bằng cùng quy tắc với build_split_v3.py.

Ngữ cảnh mỗi câu: giống cấu hình L5 (truy xuất lai + xếp hạng lại + lọc chéo chủ đề) nhưng lấy 10 đoạn
thay vì 5: 5 đoạn đầu là ngữ cảnh đưa vào prompt như lúc chạy thật, 5 đoạn sau là đoạn nhiễu dự phòng
(dùng cho mẫu "không có đoạn đúng" ở bước ghép). Câu có Rule Engine kích hoạt được ghi kèm phần kết quả tính;
câu bị Rule Engine từ chối tất định (không qua LLM) bị bỏ vì không có gì để học.

Đầu ra (data/ nằm trong .gitignore, không commit câu hỏi thật):
  data/finetune/raft/contexts.jsonl   một dòng / câu: id, question, anon, suggested_type, rule_context, contexts[10]
Chạy (cần vector store đã dựng và GPU cho reranker):
  python scripts/build_raft_contexts.py [--limit N]
"""

import argparse
import csv
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.build_split_v3 import anonymize, cluster, grams, jaccard, load_json_values  # noqa: E402

NEAR_HELD = 0.5
N_CONTEXTS = 10


def select_questions(data: Path):
    """Danh sách câu hỏi dùng cho tinh chỉnh và thống kê các bước lọc."""
    pool = load_json_values(data / "raw_question_candidates.json")
    test_v2 = {json.loads(l)["id"].removeprefix("rq_") for l in open(data / "eval/test_v2.jsonl", encoding="utf-8") if l.strip()}
    review = data / "raw_question_review.csv"
    dropped = {r["id"] for r in csv.DictReader(open(review, encoding="utf-8-sig")) if r.get("status_suggest") == "bỏ"}
    held = set()
    for name in ("test_v3.jsonl", "dev.jsonl"):
        held |= {json.loads(l)["id"].split("_", 1)[1] for l in open(data / "eval" / name, encoding="utf-8") if l.strip()}
    g = {r["id"]: grams(r["question"]) for r in pool}
    held_grams = [g[i] for i in (held | test_v2) if i in g]
    rest = [r["id"] for r in pool if r["id"] not in test_v2 | dropped | held]
    near = {i for i in rest if any(jaccard(g[i], h) >= NEAR_HELD for h in held_grams)}
    free = [i for i in rest if i not in near]
    reps = [c[0] for c in cluster(free, g)]
    by_id = {r["id"]: r for r in pool}
    stats = {"pool": len(pool), "excluded_test_v2": len(test_v2), "excluded_review": len(dropped),
             "excluded_test_v3_dev": len(held), "near_held": len(near), "after_dedup": len(reps)}
    return [by_id[i] for i in reps], stats


def _ctx_record(c):
    meta = c.get("metadata", {})
    return {"chunk_id": c.get("chunk_id", meta.get("chunk_id", "")), "text": c.get("text", ""),
            "metadata": {k: meta.get(k, "") for k in ("source", "article", "clause", "chunk_type", "chunk_id")},
            "score": c.get("score")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(ROOT / "data"))
    ap.add_argument("--out", default=None)
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args(argv)
    data = Path(args.data)
    out = Path(args.out) if args.out else data / "finetune/raft/contexts.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)

    from src.core.pipeline import _detect_rule
    from src.core.query import filter_irrelevant_contexts
    from src.core.retrieval import retrieve_context
    from src.rules.rule_guard import build_rule_context, should_bypass_llm

    rows, stats = select_questions(data)
    print(json.dumps(stats, ensure_ascii=False))
    done = set()
    if out.exists():
        done = {json.loads(l)["id"] for l in open(out, encoding="utf-8") if l.strip()}
    todo = [r for r in rows if r["id"] not in done][: args.limit]
    skipped = 0
    t0 = time.time()
    with open(out, "a", encoding="utf-8") as f:
        for n, r in enumerate(todo, 1):
            question, anon = anonymize(r["question"])
            calc_intent, rule_fact = _detect_rule(question)
            rule_context = None
            if rule_fact and rule_fact.get("explanation"):
                if should_bypass_llm(rule_fact):
                    skipped += 1
                    continue
                rule_context = build_rule_context(rule_fact)
            raw = retrieve_context(query=question, top_k=20, use_hybrid=True, use_rerank=True)
            ctxs = filter_irrelevant_contexts(
                question=question, contexts=raw,
                rule_type=calc_intent.get("rule_type") if (rule_fact and calc_intent) else None,
                max_retrieved=N_CONTEXTS)
            rec = {"id": r["id"], "question": question, "anon": anon, "suggested_type": r.get("suggested_type"),
                   "rule_context": _ctx_record(rule_context) if rule_context else None,
                   "contexts": [_ctx_record(c) for c in ctxs]}
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            if n % 25 == 0:
                print(f"{n}/{len(todo)}  {time.time() - t0:.0f}s", flush=True)
    print(f"xong: {len(todo) - skipped} câu ghi thêm, {skipped} câu Rule Engine từ chối tất định (bỏ)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
