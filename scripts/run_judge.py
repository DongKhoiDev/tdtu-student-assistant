# -*- coding: utf-8 -*-
"""Chấm kết quả thô bằng LLM-as-judge, xuất mẫu chấm tay và tính κ.

Ví dụ:
  python scripts/run_judge.py --raw data/eval/raw_results_v2_a100.jsonl --out data/eval/judged_v2_a100.jsonl \
      --backend openai --base-url http://localhost:8001 --model Qwen/Qwen2.5-32B-Instruct-AWQ
  python scripts/run_judge.py --raw ... --export-human data/eval/human_sheet.csv --n-human 50
  python scripts/run_judge.py --raw ... --out ... --kappa data/eval/human_sheet.csv
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.evaluation import judge  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--raw", required=True)
    ap.add_argument("--out", default="")
    ap.add_argument("--backend", choices=["ollama", "openai"], default="ollama")
    ap.add_argument("--model", default="qwen2.5:32b")
    ap.add_argument("--base-url", default="http://localhost:11434")
    ap.add_argument("--export-human", default="", help="xuất CSV cho người chấm tay rồi dừng")
    ap.add_argument("--n-human", type=int, default=50)
    ap.add_argument("--kappa", default="", help="CSV người đã chấm: tính κ giữa người và judge từ file --out")
    args = ap.parse_args()

    records = judge.load_raw(Path(args.raw))
    if args.export_human:
        n = judge.export_human_sheet(records, Path(args.export_human), args.n_human)
        print(f"Đã xuất {n} dòng cho người chấm: {args.export_human}")
        return 0

    out_path = Path(args.out)
    if args.kappa:
        judged = [json.loads(l) for l in open(out_path, encoding="utf-8") if l.strip()]
        print(json.dumps(judge.agreement(judged, Path(args.kappa)), ensure_ascii=False, indent=1))
        return 0

    gen = (judge.ollama_generate(args.model, args.base_url) if args.backend == "ollama"
           else judge.openai_compatible_generate(args.base_url, args.model))
    done = set()
    if out_path.exists():
        done = {(j["question_id"], j["config"]) for j in (json.loads(l) for l in open(out_path, encoding="utf-8") if l.strip()) if j.get("judge_ok")}
    todo = [r for r in records if not r.get("error") and (r["question_id"], r["config"]) not in done]
    print(f"Chấm {len(todo)} câu (đã có {len(done)}).", flush=True)
    with open(out_path, "a", encoding="utf-8") as f:
        for i, r in enumerate(todo, 1):
            j = judge.judge_record(r, gen)
            f.write(json.dumps(j, ensure_ascii=False) + "\n")
            f.flush()
            print(f"[{i}/{len(todo)}] {r['config']} {r['question_id']}: " + (f"đúng={j['correctness']} trung thực={j['faithfulness']}" if j["judge_ok"] else "KHÔNG PARSE ĐƯỢC"), flush=True)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
