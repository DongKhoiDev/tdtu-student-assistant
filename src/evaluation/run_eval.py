"""Chạy bộ test (test_v2.jsonl) qua 4 cấu hình A/B/C/D và ghi kết quả thô ra JSONL, có thể chạy tiếp (resume).

Dòng đầu của file kết quả là bản ghi `_meta` (phần cứng, commit, hash bộ test, model, tham số) để mọi bảng/hình sau này
truy được về đúng lần chạy.

Hai chế độ:
  - Trong tiến trình (mặc định): gọi thẳng pipeline; cần Ollama + vector store trên máy chạy.
  - Qua HTTP (--base-url http://host:8000): gọi /api/ask của một backend đang chạy (ví dụ backend trên Colab A100).

Ví dụ:
  python scripts/run_eval.py --test data/test_v2.jsonl --configs B D --out data/eval/raw_results_v2_local.jsonl
  python scripts/run_eval.py --base-url https://xxxx.ngrok.app --configs A B C D --out data/eval/raw_results_v2_a100.jsonl
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import platform
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

ROOT = Path(__file__).resolve().parents[2]

# Hệ thống trước khi có bước agentic, ghi rõ từng công tắc thay vì theo configs/config.yaml (ở đó rerank đang tắt để
# demo chạy nhanh), nên A/B/C/D và mức L5 của ablation luôn là cùng một hệ thống.
_AGENTIC_OFF = {"grader": False, "reflection": False, "topic_rules": False}
_FULL = {"hybrid": True, "rerank": True, "rule_engine": True, "guard": True, **_AGENTIC_OFF}

CONFIGS = {
    "A": {"use_rag": False, "use_finetuned": False, "options": _FULL, "description": "Base, No RAG"},
    "B": {"use_rag": True, "use_finetuned": False, "options": _FULL, "description": "Base, RAG"},
    "C": {"use_rag": False, "use_finetuned": True, "options": _FULL, "description": "Fine-tuned, No RAG"},
    "D": {"use_rag": True, "use_finetuned": True, "options": _FULL, "description": "Fine-tuned, RAG (đầy đủ)"},
}


# Ablation study: bóc dần từng thành phần của hệ thống đầy đủ (mô hình base; thêm hậu tố "-ft" để dùng bản fine-tuned).
# Rule Engine / Guard tắt hẳn ở các mức thấp để L0 là LLM thuần (khác cấu hình A, vốn vẫn có Rule Engine).
_OFF = {"hybrid": False, "rerank": False, "rule_engine": False, "guard": False, **_AGENTIC_OFF}
ABLATIONS = {
    "L0": {"use_rag": False, "options": {**_OFF}, "description": "LLM thuần (không RAG, không Rule Engine, không Guard)"},
    "L1": {"use_rag": True, "options": {**_OFF}, "description": "+ RAG dense (embedding)"},
    "L2": {"use_rag": True, "options": {**_OFF, "hybrid": True}, "description": "+ Hybrid (dense + BM25, RRF)"},
    "L3": {"use_rag": True, "options": {**_OFF, "hybrid": True, "rerank": True}, "description": "+ Reranker"},
    "L4": {"use_rag": True, "options": {**_OFF, "hybrid": True, "rerank": True, "rule_engine": True}, "description": "+ Rule Engine (số liệu tính sẵn trong prompt)"},
    "L5": {"use_rag": True, "options": {**_FULL}, "description": "+ Rule Guard (trước khi có agentic)"},
    "L6": {"use_rag": True, "options": {**_FULL, "grader": True, "topic_rules": True},
           "description": "+ Doc Grader, viết lại truy vấn, quy tắc theo chủ đề"},
    "L7": {"use_rag": True, "options": {**_FULL, "grader": True, "topic_rules": True, "reflection": True},
           "description": "+ Tự kiểm tra câu tra cứu (hệ thống đề xuất)"},
}


def resolve_config(name: str) -> Dict[str, Any]:
    """"B" → cấu hình A/B/C/D; "L3" / "L3-ft" → mức ablation (base / fine-tuned)."""
    if name in CONFIGS:
        return {**CONFIGS[name], "options": {**CONFIGS[name]["options"]}}
    base, _, suffix = name.partition("-")
    if base in ABLATIONS and suffix in ("", "ft"):
        c = ABLATIONS[base]
        return {"use_rag": c["use_rag"], "use_finetuned": suffix == "ft", "options": c["options"],
                "description": c["description"] + (" · fine-tuned" if suffix == "ft" else "")}
    raise ValueError(f"cấu hình không hợp lệ: {name}")


def load_test(path: Path) -> List[Dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def load_done(path: Path) -> Set[Tuple[str, str]]:
    """Các cặp (id câu, cấu hình) đã có kết quả hợp lệ (không lỗi) để chạy tiếp."""
    done: Set[Tuple[str, str]] = set()
    if not path.exists():
        return done
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            r = json.loads(line)
            if "_meta" in r or r.get("error"):
                continue
            done.add((r["question_id"], r["config"]))
    return done


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def _run(cmd: List[str]) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=10, cwd=ROOT).stdout.strip()
    except Exception:
        return ""


def hardware_info() -> Dict[str, Any]:
    info: Dict[str, Any] = {"platform": platform.platform(), "python": platform.python_version(), "cpu": platform.processor()}
    gpu = _run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"])
    if gpu:
        info["gpu"] = gpu.splitlines()
    try:
        import psutil
        info["ram_gb"] = round(psutil.virtual_memory().total / 1e9, 1)
    except Exception:
        pass
    return info


def build_meta(args, test_paths: List[Path], cfg: Dict) -> Dict[str, Any]:
    return {
        "_meta": {
            "created": datetime.now().isoformat(timespec="seconds"),
            "test_file": " + ".join(p.name for p in test_paths),
            "test_sha256": "+".join(_sha256(p) for p in test_paths),
            "git_commit": _run(["git", "rev-parse", "--short", "HEAD"]),
            "git_dirty": bool(_run(["git", "status", "--porcelain", "--untracked-files=no"])),
            "mode": f"http:{args.base_url}" if args.base_url else "in-process",
            "configs": args.configs,
            "top_k": args.top_k,
            "temperature": args.temperature,
            "ollama_model": cfg.get("model", {}).get("ollama_model"),
            "ollama_finetuned_model": cfg.get("model", {}).get("ollama_finetuned_model"),
            "ollama_num_ctx": cfg.get("model", {}).get("ollama_num_ctx"),
            "max_new_tokens": cfg.get("model", {}).get("max_new_tokens"),
            "hardware": hardware_info(),
            "label": args.label,
        }
    }


def _trim_sources(sources: Iterable[Dict]) -> List[Dict]:
    keep = ("chunk_id", "document", "article", "clause", "relevance_score", "page")
    return [{k: s.get(k) for k in keep} for s in sources or []]


def ask_in_process(question: str, conf: Dict, args) -> Dict:
    from src.core.pipeline import rag_pipeline
    return rag_pipeline(
        question=question, use_rag=conf["use_rag"], use_finetuned=conf["use_finetuned"],
        top_k=args.top_k, temperature=args.temperature, options=conf.get("options"),
    )


def ask_http(question: str, conf: Dict, args) -> Dict:
    import requests
    resp = requests.post(
        args.base_url.rstrip("/") + "/api/ask",
        json={"question": question, "use_rag": conf["use_rag"], "use_finetuned": conf["use_finetuned"],
              "top_k": args.top_k, "temperature": args.temperature, "options": conf.get("options")},
        timeout=args.timeout,
    )
    resp.raise_for_status()
    return resp.json()


def evaluate_one(item: Dict, config: str, args) -> Dict:
    conf = resolve_config(config)
    rec: Dict[str, Any] = {
        "question_id": item["id"], "config": config, "config_description": conf["description"], "options": conf.get("options"),
        "group": item.get("group"), "type": item.get("type"), "question": item["question"],
        "reference_answer": item.get("reference_answer", ""), "evidence": item.get("evidence", []),
        "should_refuse": item.get("should_refuse", False),
    }
    if "key_numbers" in item:
        rec["key_numbers"] = item["key_numbers"]
    t0 = time.time()
    try:
        out = (ask_http if args.base_url else ask_in_process)(item["question"], conf, args)
        rec.update({
            "answer": out.get("answer", ""),
            "sources": _trim_sources(out.get("sources")),
            "processing_time_ms": out.get("processing_time_ms"),
            "timings_ms": out.get("timings_ms"),
            "model_used": out.get("model_used"),
            "rule_type": out.get("rule_type"),
            "guard": out.get("guard"),
            "grader": out.get("grader"),
            "reflection": out.get("reflection"),
            "understood": out.get("understood"),
            "wall_time_ms": int((time.time() - t0) * 1000),
        })
    except Exception as e:  # ghi lỗi để chạy lại sau, không làm dừng cả lượt đo
        rec.update({"answer": "", "error": f"{type(e).__name__}: {e}", "wall_time_ms": int((time.time() - t0) * 1000)})
    return rec


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--test", nargs="+", default=[str(ROOT / "data/eval/test_v2.jsonl")],
                    help="một hoặc nhiều file JSONL (ví dụ test_v2.jsonl test_v2_calc.jsonl)")
    ap.add_argument("--configs", nargs="+", default=["A", "B", "C", "D"],
                    help="A B C D và/hoặc mức ablation L0..L7 (thêm -ft để dùng model fine-tuned, ví dụ L3-ft)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--base-url", default="")
    ap.add_argument("--top-k", type=int, default=5)
    ap.add_argument("--temperature", type=float, default=0.3)
    ap.add_argument("--limit", type=int, default=0, help="chỉ chạy N câu đầu (thử nhanh)")
    ap.add_argument("--types", nargs="*", help="chỉ chạy các loại câu này")
    ap.add_argument("--warmup", type=int, default=1, help="số câu khởi động (không ghi) trước khi đo độ trễ")
    ap.add_argument("--timeout", type=int, default=600)
    ap.add_argument("--label", default="", help="nhãn lần chạy (ví dụ a100-fp16, gtx1650-q4)")
    args = ap.parse_args(argv)
    for c in args.configs:
        resolve_config(c)        # báo lỗi sớm nếu gõ sai tên

    logging.disable(logging.CRITICAL)
    sys.path.insert(0, str(ROOT))
    from src.common.io_utils import load_config

    test_paths = [Path(p) for p in args.test]
    items = [i for p in test_paths for i in load_test(p)]
    if args.types:
        items = [i for i in items if i.get("type") in args.types]
    if args.limit:
        items = items[: args.limit]

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    done = load_done(out_path)
    if not out_path.exists() or out_path.stat().st_size == 0:
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(json.dumps(build_meta(args, test_paths, load_config(str(ROOT / "configs/config.yaml"))), ensure_ascii=False) + "\n")

    todo = [(it, c) for c in args.configs for it in items if (it["id"], c) not in done]
    print(f"{len(items)} câu × {len(args.configs)} cấu hình; đã có {len(done)}; còn {len(todo)} lượt chạy.", flush=True)

    if todo and args.warmup > 0:
        for _ in range(args.warmup):
            evaluate_one({"id": "warmup", "question": "Điểm trung bình tích lũy tối thiểu để tốt nghiệp là bao nhiêu?"}, todo[0][1], args)

    with open(out_path, "a", encoding="utf-8") as f:
        for n, (item, config) in enumerate(todo, 1):
            rec = evaluate_one(item, config, args)
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            status = "LỖI " + rec["error"][:60] if rec.get("error") else f"{rec.get('processing_time_ms')} ms"
            print(f"[{n}/{len(todo)}] {config} {item['id']}: {status}", flush=True)
    print("Xong:", out_path)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
