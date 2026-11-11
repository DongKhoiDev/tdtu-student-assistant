# -*- coding: utf-8 -*-
"""Bước 2–3 của tập tinh chỉnh RAFT (docs/ke_hoach.md mục 3b).

  batches   cắt data/finetune/raft/contexts.jsonl thành các lô cho người soạn đáp án (AI), mỗi câu kèm đúng
            5 đoạn ngữ cảnh mà mô hình sẽ thấy lúc chạy thật (và phần kết quả tính của Rule Engine nếu có).
  assemble  đọc đáp án đã soạn (data/finetune/raft/drafts/*.json), đối chiếu trích dẫn nguyên văn với đoạn
            được trích, dựng mẫu huấn luyện theo đúng prompt của hệ thống rồi chia train/validation theo câu hỏi.

Hai loại mẫu (theo ý tưởng RAFT):
  - "có đoạn đúng": ngữ cảnh là 5 đoạn truy xuất thật (gồm cả đoạn nhiễu), đích là đáp án đã soạn.
  - "chỉ đoạn nhiễu": với một phần câu trả lời được, thay ngữ cảnh bằng 5 đoạn truy xuất cho một câu hỏi khác
    không chung văn bản nguồn nào với các đoạn được dùng; đích là câu từ chối chuẩn của system prompt.
Mẫu được dựng bằng src.core.prompts.build_chat_messages (topic_rules=True, cùng giới hạn token như lúc chạy)
nên định dạng khớp cấu hình L7.

Đáp án soạn (mỗi lô một file JSON là danh sách):
  {"id", "status": "full" | "partial" | "none", "answer", "used": [chunk_id...], "quotes": [{"chunk_id", "quote"}]}
  full = tài liệu đủ trả lời; partial = trả lời được một phần, nói rõ phần quy chế không nêu;
  none = tài liệu không có thông tin (đích là câu từ chối, có thể kèm gợi ý nơi hỏi).
Chạy:
  python scripts/build_raft_dataset.py batches --size 40
  python scripts/build_raft_dataset.py assemble
"""

import argparse
import glob
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

SEED = 20261110
N_PROMPT = 5
NEGATIVE_RATE = 0.2
MAX_REFUSAL = 0.15   # lần 1 dùng 0.3: mô hình từ chối nhầm 46% câu trên dev, nên giảm còn 0.15 (bản chính thức r15)
VALID_SIZE = 80
REFUSAL = "Xin lỗi, tôi không tìm thấy thông tin này trong quy chế."


def read_jsonl(path: Path):
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


def squash(s: str) -> str:
    return re.sub(r"\s+", "", s or "")


def _passage(c: dict) -> str:
    m = c.get("metadata", {})
    head = " | ".join(x for x in (f"Nguồn: {m.get('source', '')}", m.get("article", ""), m.get("clause", ""),
                                   f"ID: {c.get('chunk_id', '')}") if x and x != "Nguồn: ")
    return f"[{head}]\n{(c.get('text') or '').strip()}"


def cmd_batches(args) -> int:
    rows = read_jsonl(args.raft / "contexts.jsonl")
    out = args.raft / "batches"
    out.mkdir(parents=True, exist_ok=True)
    for b in range(0, len(rows), args.size):
        items = []
        for r in rows[b:b + args.size]:
            parts = ([_passage(r["rule_context"])] if r.get("rule_context") else []) + [_passage(c) for c in r["contexts"][:N_PROMPT]]
            items.append({"id": r["id"], "question": r["question"], "has_rule_result": bool(r.get("rule_context")),
                          "context": "\n\n".join(parts)})
        name = out / f"b{b // args.size + 1:02d}.json"
        json.dump(items, open(name, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(rows)} câu -> {(len(rows) + args.size - 1) // args.size} lô trong {out}")
    return 0


def check_draft(d: dict, ctx_by_id: dict) -> list:
    """Danh sách lỗi của một đáp án soạn (rỗng = hợp lệ)."""
    errs = []
    if d.get("status") not in ("full", "partial", "none"):
        errs.append("status")
    if not (d.get("answer") or "").strip():
        errs.append("answer rỗng")
    for q in d.get("quotes", []):
        text = ctx_by_id.get(q.get("chunk_id"))
        if text is None:
            errs.append(f"trích đoạn ngoài ngữ cảnh {q.get('chunk_id')}")
        elif squash(q.get("quote")) not in squash(text):
            errs.append(f"trích không nguyên văn {q.get('chunk_id')}")
    if d.get("status") in ("full", "partial") and not d.get("quotes"):
        errs.append("thiếu trích dẫn")
    return errs


def _messages(question, contexts, budget):
    from src.core.prompts import build_chat_messages
    return build_chat_messages(question=question, contexts=contexts, use_rag=True, max_prompt_tokens=budget, topic_rules=True)


def _doc(c: dict) -> str:
    return c.get("metadata", {}).get("source", "")


def cmd_assemble(args) -> int:
    from src.common.io_utils import load_config
    from src.core.generation import _prompt_token_budget
    cfg = load_config(str(ROOT / "configs/config.yaml"))
    budget = _prompt_token_budget(cfg, int(cfg["model"].get("max_new_tokens", 1024)))

    rows = {r["id"]: r for r in read_jsonl(args.raft / "contexts.jsonl")}
    drafts = {}
    for f in sorted(glob.glob(str(args.raft / "drafts" / "*.json"))):
        for d in json.load(open(f, encoding="utf-8")):
            drafts[d["id"]] = d
    rng = random.Random(SEED)
    ok, bad = [], Counter()
    for qid, d in drafts.items():
        r = rows.get(qid)
        if r is None:
            bad["không có ngữ cảnh"] += 1
            continue
        if d.get("rule_misparsed"):
            # Rule Engine hiểu sai số liệu của câu hỏi: không dạy mô hình bám theo kết quả sai
            bad["Rule Engine hiểu sai"] += 1
            continue
        prompt_ctx = ([r["rule_context"]] if r.get("rule_context") else []) + r["contexts"][:N_PROMPT]
        errs = check_draft(d, {c["chunk_id"]: c["text"] for c in prompt_ctx})
        if errs:
            for e in errs:
                bad[re.sub(r" \S+_\S+$", "", e)] += 1   # bỏ chunk_id để gộp theo loại lỗi
            continue
        ok.append((r, d, prompt_ctx))

    ids = sorted(r["id"] for r, _, _ in ok)
    rng.shuffle(ids)
    valid_ids = set(ids[:args.valid])
    samples = {"train": [], "valid": []}
    kinds = Counter()
    for r, d, prompt_ctx in ok:
        split = "valid" if r["id"] in valid_ids else "train"
        msgs = _messages(r["question"], prompt_ctx, budget)
        # Prompt dài bị cắt bớt đoạn cuối: bỏ mẫu nếu đoạn được trích dẫn đã bị cắt (đáp án sẽ dựa vào đoạn mô hình không thấy)
        if any(f"ID: {q['chunk_id']}" not in msgs[-1]["content"] for q in d.get("quotes", []) if q["chunk_id"]):
            bad["đoạn được trích bị cắt do vượt ngân sách token"] += 1
            continue
        samples[split].append({"id": f"raft_{r['id']}", "kind": f"gold_{d['status']}",
                               "messages": msgs + [{"role": "assistant", "content": d["answer"].strip()}]})
        kinds[f"gold_{d['status']}"] += 1
        # Mẫu chỉ đoạn nhiễu: chỉ cho câu trả lời được, không có Rule Engine, theo tỉ lệ cố định
        if d["status"] == "none" or r.get("rule_context") or rng.random() >= args.negative_rate:
            continue
        used_docs = {_doc(c) for c in prompt_ctx if c["chunk_id"] in set(d.get("used", []))} or {_doc(prompt_ctx[0])}
        donors = [o for o, _, _ in ok if o["id"] != r["id"] and (o["id"] in valid_ids) == (split == "valid")
                  and not ({_doc(c) for c in o["contexts"][:N_PROMPT]} & used_docs)]
        if not donors:
            continue
        donor = rng.choice(donors)
        samples[split].append({"id": f"raft_{r['id']}_neg", "kind": "distractor_only",
                               "messages": _messages(r["question"], donor["contexts"][:N_PROMPT], budget) + [{"role": "assistant", "content": REFUSAL}]})
        kinds["distractor_only"] += 1

    # Câu hỏi thật trên diễn đàn có nhiều câu ngoài quy chế: giới hạn tỉ lệ mẫu từ chối để mô hình không học từ chối quá mức
    for split, rows_out in samples.items():
        refusals = [x for x in rows_out if x["kind"] in ("gold_none", "distractor_only")]
        others = len(rows_out) - len(refusals)
        cap = int(args.max_refusal * others / (1 - args.max_refusal))
        if len(refusals) > cap:
            keep = set(map(id, rng.sample(refusals, cap)))
            dropped = Counter(x["kind"] for x in refusals if id(x) not in keep)
            rows_out[:] = [x for x in rows_out if x["kind"] not in ("gold_none", "distractor_only") or id(x) in keep]
            for k, v in dropped.items():
                kinds[k] -= v
    for split, rows_out in samples.items():
        rng.shuffle(rows_out)
        with open(args.raft / f"{split}.jsonl", "w", encoding="utf-8") as f:
            f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in rows_out)
    print(json.dumps({"drafts": len(drafts), "valid_drafts": len(ok), "rejected": dict(bad), "samples": dict(kinds),
                      "train": len(samples["train"]), "valid": len(samples["valid"])}, ensure_ascii=False, indent=1))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["batches", "assemble"])
    ap.add_argument("--raft", type=Path, default=ROOT / "data/finetune/raft")
    ap.add_argument("--size", type=int, default=40)
    ap.add_argument("--valid", type=int, default=VALID_SIZE)
    ap.add_argument("--negative-rate", type=float, default=NEGATIVE_RATE)
    ap.add_argument("--max-refusal", type=float, default=MAX_REFUSAL, help="tỉ lệ tối đa mẫu có đích là từ chối")
    args = ap.parse_args(argv)
    return cmd_batches(args) if args.cmd == "batches" else cmd_assemble(args)


if __name__ == "__main__":
    raise SystemExit(main())
