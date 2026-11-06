"""Sinh MỌI bảng số của chương đánh giá từ kết quả thô (raw_results_v2_*.jsonl [+ judged_*.jsonl]).

Không số nào được gõ tay: chạy lại script này khi có lần đo mới. Đầu ra:
  <out>/results_v2.md             bảng Markdown kèm thông tin lần chạy (commit, phần cứng, model, hash bộ test)
  <out>/metrics_by_config.csv     thước đo xác định theo cấu hình
  <out>/metrics_by_type.csv       theo cấu hình × loại câu
  <out>/judge_by_config.csv       điểm judge (nếu có)
  <out>/evaluation_summary_v2.json
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

from src.evaluation import metrics, stats

CONFIG_ORDER = ["A", "B", "C", "D"]
_LEVELS = [f"L{i}" for i in range(8)]
ABLATION_ORDER = _LEVELS + [f"{c}-ft" for c in _LEVELS]
CONFIG_NAME = {"A": "A · Mô hình nền, không RAG", "B": "B · Mô hình nền + RAG", "C": "C · Tinh chỉnh, không RAG", "D": "D · Tinh chỉnh + RAG",
               "L0": "L0 · Chỉ LLM", "L1": "L1 · + Truy xuất dày", "L2": "L2 · + Truy xuất lai (BM25)", "L3": "L3 · + Xếp hạng lại",
               "L4": "L4 · + Mô-đun luật", "L5": "L5 · + Kiểm chứng bằng luật", "L6": "L6 · + Đánh giá truy xuất",
               "L7": "L7 · + Tự kiểm chứng (đề xuất)"}


def config_name(c: str) -> str:
    base, _, suffix = c.partition("-")
    return CONFIG_NAME.get(base, c) + (" · tinh chỉnh" if suffix == "ft" else "")

# (khóa, tiêu đề cột, kiểu hiển thị)
MAIN_COLUMNS = [
    ("n", "Số câu", "int"),
    ("answered_rate", "Có trả lời", "pct"),
    ("number_recall", "Dữ kiện then chốt", "pct"),
    ("citation_article_recall", "Trích dẫn đúng Điều", "pct"),
    ("hallucinated_citation_rate", "Trích dẫn ảo", "pct"),
    ("retrieval_hit_rate", "Recall đoạn chuẩn", "pct"),
    ("refusal_correct_rate", "Từ chối đúng", "pct"),
    ("false_refusal_rate", "Từ chối nhầm", "pct"),
    ("latex_valid_rate", "LaTeX hợp lệ", "pct"),
    ("latency_p50_ms", "p50 (ms)", "int"),
    ("latency_p90_ms", "p90 (ms)", "int"),
]


def read_jsonl(path: Path) -> List[Dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def split_meta(rows: List[Dict]) -> Tuple[List[Dict], List[Dict]]:
    return [r["_meta"] for r in rows if "_meta" in r], [r for r in rows if "_meta" not in r]


def item_of(rec: Dict) -> Dict:
    item = {"id": rec["question_id"], "type": rec.get("type"), "reference_answer": rec.get("reference_answer", ""),
            "evidence": rec.get("evidence", []), "should_refuse": rec.get("should_refuse", False)}
    if "key_numbers" in rec:
        item["key_numbers"] = rec["key_numbers"]
    return item


def score_all(records: Iterable[Dict]) -> List[Dict]:
    out = []
    for r in records:
        s = metrics.score_record(item_of(r), r)
        s["config"] = r["config"]
        out.append(s)
    return out


def _fmt(value, kind: str) -> str:
    if value is None:
        return "–"
    if kind == "pct":
        return f"{value * 100:.1f}%"
    if kind == "int":
        return f"{int(round(value))}"
    return str(value)


def md_table(headers: List[str], rows: List[List[str]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(lines)


def judge_summary(judged: List[Dict]) -> Dict[str, Dict]:
    by_cfg: Dict[str, List[Dict]] = defaultdict(list)
    for j in judged:
        if j.get("judge_ok"):
            by_cfg[j["config"]].append(j)
    out = {}
    for cfg, rows in by_cfg.items():
        def mean(k):
            vals = [r[k] for r in rows if r.get(k) is not None]
            return round(sum(vals) / len(vals), 3) if vals else None
        halluc = [r["hallucination"] for r in rows if r.get("hallucination") is not None]
        refuse = [r["should_refuse_ok"] for r in rows if r.get("should_refuse_ok") is not None]
        out[cfg] = {"n": len(rows), "correctness": mean("correctness"), "faithfulness": mean("faithfulness"),
                    "completeness": mean("completeness"),
                    "hallucination_rate": round(sum(halluc) / len(halluc), 4) if halluc else None,
                    "should_refuse_ok_rate": round(sum(refuse) / len(refuse), 4) if refuse else None}
    return out


CI_METRICS = [("number_recall", "Dữ kiện then chốt"), ("citation_article_recall", "Trích dẫn đúng Điều"),
              ("retrieval_hit", "Recall đoạn chuẩn"), ("hallucinated_citation", "Trích dẫn ảo")]
DIFF_METRICS = [("number_recall", "Dữ kiện then chốt"), ("retrieval_hit", "Recall đoạn chuẩn"),
                ("citation_article_recall", "Trích dẫn đúng Điều"), ("judge_correctness", "Giám khảo LLM: tính đúng (1–5)")]


def _qvals(rows: List[Dict], key: str) -> Dict[str, float]:
    return {r["id"]: float(r[key]) for r in rows if r.get(key) is not None}


def _pairs(present: List[str]) -> List[Tuple[str, str]]:
    wanted = [("A", "B"), ("C", "D"), ("A", "C"), ("B", "D")]
    for suffix in ("", "-ft"):
        chain = [f"{c}{suffix}" for c in _LEVELS]
        wanted += list(zip(chain, chain[1:]))
    wanted.append(("L5", "L5-ft"))
    return [(a, b) for a, b in wanted if a in present and b in present]


def _stats_sections(by_cfg, configs, ablation, judged, summary) -> List[str]:
    out: List[str] = []
    all_cfgs = configs + ablation

    if ablation:
        out.append("\n## 5. Nghiên cứu cắt bỏ: thêm dần từng thành phần\n")
        out.append(md_table(["Cấu hình"] + [h for _, h, _ in MAIN_COLUMNS],
                            [[config_name(c)] + [_fmt(summary["by_config"][c][k], kind) for k, _, kind in MAIN_COLUMNS] for c in ablation]))
        agentic = [c for c in ablation if summary["by_config"][c]["grader_verdicts"]]
        if agentic:
            out.append("\n### Bộ đánh giá truy xuất và tự kiểm chứng\n")
            out.append(md_table(
                ["Cấu hình", "Đủ căn cứ", "Chưa chắc chắn", "Không đủ căn cứ", "Lỗi đầu ra", "Viết lại truy vấn", "Precision (đoạn giữ)",
                 "Recall (đoạn chuẩn)", "Tự kiểm chứng sinh lại"],
                [[config_name(c)] + [str(s["grader_verdicts"].get(v, 0)) for v in ("CORRECT", "AMBIGUOUS", "INCORRECT", "UNVERIFIED")]
                 + [_fmt(s[k], "pct") for k in ("grader_rewrite_rate", "grader_precision", "grader_recall", "reflection_rewrite_rate")]
                 for c in agentic for s in [summary["by_config"][c]]]))
            out.append("\n> Precision / recall so với đoạn chuẩn, chỉ tính trên các ứng viên đã đưa vào bộ đánh giá truy xuất "
                       "(không tính lỗi của bước truy xuất). Lỗi đầu ra = LLM trả JSON không hợp lệ, giữ đoạn theo thứ hạng xếp hạng lại.")

    out.append("\n## 6. Khoảng tin cậy 95% (bootstrap theo câu, 5000 lần)\n")
    rows = []
    for c in all_cfgs:
        row = [config_name(c)]
        for key, _ in CI_METRICS:
            row.append(stats.fmt_ci(stats.bootstrap_ci(list(_qvals(by_cfg[c], key).values()))))
        rows.append(row)
    out.append(md_table(["Cấu hình"] + [lbl for _, lbl in CI_METRICS], rows))
    out.append("\n> Mỗi ô: trung bình [cận dưới; cận trên]. Tập kiểm tra nhỏ nên khoảng tin cậy rộng; chênh lệch nhỏ hơn bề rộng này không kết luận được.")

    judged_q: Dict[str, Dict[str, float]] = {}
    for j in judged or []:
        if j.get("judge_ok"):
            judged_q.setdefault(j["config"], {})[j["question_id"]] = float(j["correctness"])

    pairs = _pairs(all_cfgs)
    if pairs:
        out.append("\n## 7. So sánh cặp giữa các cấu hình (cùng bộ câu hỏi, hiệu = vế sau − vế trước)\n")
        rows = []
        for a, b in pairs:
            for key, label in DIFF_METRICS:
                if key == "judge_correctness":
                    va, vb = judged_q.get(a, {}), judged_q.get(b, {})
                else:
                    va, vb = _qvals(by_cfg[a], key), _qvals(by_cfg[b], key)
                res = stats.paired_bootstrap_diff(va, vb)
                if not res:
                    continue
                sig = "*" if res["p_value"] < 0.05 and (res["ci_low"] > 0 or res["ci_high"] < 0) else ""
                scale = 1 if key == "judge_correctness" else 100
                unit = "" if key == "judge_correctness" else " điểm %"
                rows.append([f"{a} → {b}", label, str(res["n"]),
                             f"{res['mean_diff'] * scale:+.1f}{unit} [{res['ci_low'] * scale:+.1f}; {res['ci_high'] * scale:+.1f}]",
                             f"{res['p_value']:.3f}{sig}"])
        out.append(md_table(["So sánh", "Chỉ số", "Số câu chung", "Hiệu [KTC 95%]", "p"], rows))
        out.append("\n> `*` = p < 0,05 và khoảng tin cậy không chứa 0. Nhiều so sánh cùng lúc nên p chỉ mang tính tham khảo (chưa hiệu chỉnh đa so sánh).")
    return out


def build_report(records: List[Dict], metas: List[Dict], judged: Optional[List[Dict]] = None) -> Tuple[str, Dict]:
    errors = defaultdict(int)
    for r in records:
        if r.get("error"):
            errors[r["config"]] += 1
    scores = score_all(records)
    by_cfg = metrics.group_by(scores, "config")
    configs = [c for c in CONFIG_ORDER if c in by_cfg]
    ablation = [c for c in ABLATION_ORDER if c in by_cfg]

    summary: Dict = {"meta": metas, "errors": dict(errors), "by_config": {}, "by_type": {}, "judge": {}}
    for c in configs + ablation:
        summary["by_config"][c] = metrics.summarize(by_cfg[c])
        for t, rows in metrics.group_by(by_cfg[c], "type").items():
            summary["by_type"].setdefault(c, {})[t] = metrics.summarize(rows)

    md: List[str] = ["# Kết quả đánh giá v2 (sinh tự động bởi `scripts/make_tables.py`)\n"]
    for m in metas:
        hw = m.get("hardware", {})
        md.append(
            f"- **Lần chạy** {m.get('created')} · nhãn `{m.get('label') or '-'}` · chế độ `{m.get('mode')}` · commit `{m.get('git_commit')}`"
            f"{' (có thay đổi chưa commit)' if m.get('git_dirty') else ''}\n"
            f"  - Tập kiểm tra `{m.get('test_file')}` (sha256 `{m.get('test_sha256')}`) · top_k={m.get('top_k')} · temperature={m.get('temperature')}\n"
            f"  - Mô hình: `{m.get('ollama_model')}` / tinh chỉnh `{m.get('ollama_finetuned_model')}` · num_ctx={m.get('ollama_num_ctx')} · max_new_tokens={m.get('max_new_tokens')}\n"
            f"  - Phần cứng: GPU {hw.get('gpu') or 'không'}, RAM {hw.get('ram_gb', '?')} GB, {hw.get('platform', '')}"
        )
    md.append("")

    md.append("## 1. Thước đo xác định theo cấu hình A/B/C/D\n")
    md.append(md_table(["Cấu hình"] + [h for _, h, _ in MAIN_COLUMNS],
                       [[config_name(c)] + [_fmt(summary["by_config"][c][k], kind) for k, _, kind in MAIN_COLUMNS] for c in configs]))
    if errors:
        md.append("\n> Có lỗi khi chạy (không tính vào số câu trả lời hợp lệ): " + ", ".join(f"{c}: {n}" for c, n in sorted(errors.items())))

    md.append("\n## 2. Theo loại câu hỏi\n")
    types = sorted({t for c in configs for t in summary["by_type"].get(c, {})})
    for key, title, kind in (("number_recall", "Độ chính xác dữ kiện then chốt (câu tra cứu/tính toán)", "pct"),
                             ("retrieval_hit_rate", "Recall theo đoạn chuẩn", "pct"),
                             ("refusal_correct_rate", "Từ chối đúng (câu ngoài phạm vi)", "pct"),
                             ("false_refusal_rate", "Từ chối nhầm (câu có đáp án)", "pct")):
        md.append(f"### {title}\n")
        md.append(md_table(["Loại câu"] + [config_name(c).split(" · ")[0] for c in configs],
                           [[t] + [_fmt(summary["by_type"].get(c, {}).get(t, {}).get(key), kind) +
                                   f" (n={summary['by_type'].get(c, {}).get(t, {}).get('n', 0)})" for c in configs] for t in types]))
        md.append("")

    md.append("## 3. Hành động của bước kiểm chứng bằng luật (chỉ câu mô-đun luật kích hoạt)\n")
    md.append(md_table(["Cấu hình", "keep", "append", "replace", "Tỉ lệ can thiệp"],
                       [[config_name(c)] + [str(summary["by_config"][c]["guard_actions"].get(a, 0)) for a in ("keep", "append", "replace")]
                        + [_fmt(summary["by_config"][c]["guard_intervention_rate"], "pct")] for c in configs]))

    if judged:
        summary["judge"] = judge_summary(judged)
        md.append("\n## 4. LLM làm giám khảo (thang 1–5)\n")
        md.append(md_table(["Cấu hình", "Số câu", "Đúng", "Trung thực", "Đầy đủ", "Bịa thông tin", "Từ chối phù hợp"],
                           [[config_name(c), str(j["n"]), str(j["correctness"]), str(j["faithfulness"]), str(j["completeness"]),
                             _fmt(j["hallucination_rate"], "pct"), _fmt(j["should_refuse_ok_rate"], "pct")]
                            for c in configs for j in [summary["judge"].get(c)] if j]))

    md.extend(_stats_sections(by_cfg, configs, ablation, judged, summary))

    md.append("\n---\n*Số liệu trong file này được tính lại từ kết quả thô bằng `src/evaluation/metrics.py`; không chỉnh tay.*\n")
    return "\n".join(md), summary


def write_csv(path: Path, header: List[str], rows: List[List]) -> None:
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--raw", nargs="+", required=True, help="một hoặc nhiều raw_results_v2_*.jsonl")
    ap.add_argument("--judged", nargs="*", default=[], help="judged_*.jsonl (tùy chọn)")
    ap.add_argument("--out", default="docs/evaluation/v2")
    args = ap.parse_args(argv)

    metas: List[Dict] = []
    records: List[Dict] = []
    for p in args.raw:
        m, r = split_meta(read_jsonl(Path(p)))
        metas += m
        records += r
    judged = [j for p in args.judged for j in read_jsonl(Path(p))]

    report, summary = build_report(records, metas, judged)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "results_v2.md").write_text(report, encoding="utf-8")
    (out / "evaluation_summary_v2.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")

    keys = [k for k, _, _ in MAIN_COLUMNS]
    write_csv(out / "metrics_by_config.csv", ["config"] + keys, [[c] + [s.get(k) for k in keys] for c, s in summary["by_config"].items()])
    write_csv(out / "metrics_by_type.csv", ["config", "type"] + keys,
              [[c, t] + [s.get(k) for k in keys] for c, d in summary["by_type"].items() for t, s in d.items()])
    if summary["judge"]:
        jk = ["n", "correctness", "faithfulness", "completeness", "hallucination_rate", "should_refuse_ok_rate"]
        write_csv(out / "judge_by_config.csv", ["config"] + jk, [[c] + [j.get(k) for k in jk] for c, j in summary["judge"].items()])
    print(f"Đã ghi bảng vào {out} từ {len(records)} lượt chạy.")
    return 0
