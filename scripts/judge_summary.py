# -*- coding: utf-8 -*-
"""Bảng tóm tắt chấm mù (judged_*.jsonl từ scripts/blind_judge.py import): điểm trung bình theo cấu hình và nhóm câu,
so sánh cặp với một cấu hình tham chiếu (sign test hai phía, khoảng tin cậy bootstrap theo câu).

    python scripts/judge_summary.py --judged data/eval/judged_test_v3.jsonl --ref L7 --out docs/evaluation/test_v3/judge_summary.md
"""

import argparse
import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

CRITERIA = ("correctness", "faithfulness", "completeness")


def load(path: Path):
    by = defaultdict(dict)
    for line in open(path, encoding="utf-8"):
        if line.strip():
            j = json.loads(line)
            if j.get("judge_ok"):
                by[j["config"]][j["question_id"]] = j
    return by


def group_of(qid: str) -> str:
    return "tính toán" if qid.startswith("calc_") else "câu hỏi thật"


def fmt(x: float, d: int = 2) -> str:
    return f"{x:.{d}f}".replace(".", ",")


def summary_rows(by, configs, group=None):
    rows = []
    for c in configs:
        rs = [r for q, r in by[c].items() if group is None or group_of(q) == group]
        if not rs:
            continue
        n = len(rs)
        refuse = [r for r in rs if r.get("should_refuse_ok") is not None]
        rows.append([c, str(n)] + [fmt(sum(r[k] for r in rs) / n) for k in CRITERIA]
                    + [f"{round(100 * sum(bool(r.get('hallucination')) for r in rs) / n)}%",
                       f"{round(100 * sum(r['correctness'] >= 4 for r in rs) / n)}%",
                       f"{sum(bool(r['should_refuse_ok']) for r in refuse)}/{len(refuse)}"])
    return rows


def paired(by, ref, other, seed=1, n_boot=5000):
    qs = sorted(set(by[ref]) & set(by[other]))
    ds = [by[other][q]["correctness"] - by[ref][q]["correctness"] for q in qs]
    win, loss = sum(d > 0 for d in ds), sum(d < 0 for d in ds)
    n, k = win + loss, min(win, loss)
    p = min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0
    rng = random.Random(seed)
    boots = sorted(sum(rng.choice(ds) for _ in ds) / len(ds) for _ in range(n_boot))
    lo, hi = boots[int(0.025 * n_boot)], boots[int(0.975 * n_boot) - 1]
    hal = sum(int(bool(by[other][q].get("hallucination"))) - int(bool(by[ref][q].get("hallucination"))) for q in qs) / len(qs)
    return [f"{ref} → {other}", str(len(qs)), f"{win} / {len(qs) - n} / {loss}", f"{'+' if sum(ds) >= 0 else ''}{fmt(sum(ds) / len(ds))}",
            f"[{fmt(lo)}; {fmt(hi)}]", fmt(p, 4), f"{'+' if hal >= 0 else ''}{fmt(100 * hal, 1)} điểm %"]


def table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    return out + ["| " + " | ".join(r) + " |" for r in rows]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--judged", required=True)
    ap.add_argument("--ref", required=True, help="cấu hình tham chiếu cho so sánh cặp")
    ap.add_argument("--configs", nargs="*", help="thứ tự cấu hình (mặc định: theo file)")
    ap.add_argument("--stability", default="", help='chuỗi JSON độ ổn định in ra khi chạy "blind_judge.py import"')
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)

    by = load(Path(args.judged))
    configs = args.configs or list(by)
    head = ["Cấu hình", "Số câu", "Đúng", "Trung thực", "Đầy đủ", "Bịa thông tin", "Đúng ≥ 4", "Từ chối phù hợp"]
    out = [f"# Chấm mù bằng LLM làm giám khảo (sinh tự động bởi `scripts/judge_summary.py`)", "",
           f"Nguồn: `{args.judged}` (không commit). Thang 1–5; \"Bịa thông tin\", \"Đúng ≥ 4\" là tỉ lệ câu; "
           "\"Từ chối phù hợp\" chỉ tính các câu giám khảo xác định là cần từ chối.", ""]
    for title, group in (("Tất cả câu", None), ("Câu hỏi thật của sinh viên", "câu hỏi thật"), ("Câu tính toán", "tính toán")):
        out += [f"## {title}", ""] + table(head, summary_rows(by, configs, group)) + [""]
    out += [f"## So sánh cặp với {args.ref} (điểm \"đúng\", cùng câu hỏi)", ""]
    out += table(["So sánh", "Số câu", "Hơn / bằng / kém", "Hiệu TB", "KTC 95% (bootstrap)", "p (sign test)", "Hiệu tỉ lệ bịa"],
                 [paired(by, args.ref, c) for c in configs if c != args.ref]) + [""]
    if args.stability:
        s = json.loads(args.stability)
        out += ["## Độ ổn định của giám khảo (lượt gốc so với lượt chấm lặp, cùng mã ẩn khác)", "",
                f"{s['n_repeats']} lượt lặp: κ có trọng số — đúng {fmt(s['kappa_correctness'])}, trung thực {fmt(s['kappa_faithfulness'])}, "
                f"đầy đủ {fmt(s['kappa_completeness'])}; trùng khớp tuyệt đối — đúng {round(100 * s['exact_correctness'])}%, "
                f"trung thực {round(100 * s['exact_faithfulness'])}%, đầy đủ {round(100 * s['exact_completeness'])}%.", ""]
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"Đã ghi {args.out}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
