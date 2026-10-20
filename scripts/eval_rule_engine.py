# -*- coding: utf-8 -*-
"""Đo độ chính xác của Rule Engine trên bộ câu hỏi tests/data/rule_engine_cases.jsonl.

Mỗi câu có đáp án TÍNH TAY theo quy chế (không lấy từ output của engine):
  expect_rule_type      loại intent mong đợi (null = không phải câu hỏi tính toán)
  expect_params         tham số phải trích được (so sánh từng khoá, số có sai số 0.011)
  expect_absent_params  tham số KHÔNG được xuất hiện (ví dụ penalty khi câu nói "không bị kỷ luật")
  expect_result         kết quả phải tính ra (kết luận, xếp loại, tỷ lệ...)
  xfail                 giới hạn đã biết, chưa hỗ trợ (vẫn chạy và báo nếu bất ngờ đúng)

Chạy:
    python scripts/eval_rule_engine.py            # bảng tổng hợp + danh sách câu sai
    python scripts/eval_rule_engine.py --json out.json
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.backend.rule_engine import detect_calculation_intent, evaluate  # noqa: E402

CASES_FILE = ROOT / "tests" / "data" / "rule_engine_cases.jsonl"
TOL = 0.011


def load_cases(path: Path = CASES_FILE) -> List[Dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _same(expected: Any, actual: Any) -> bool:
    if isinstance(expected, bool) or isinstance(actual, bool):
        return expected is actual
    if isinstance(expected, (int, float)) and isinstance(actual, (int, float)):
        return abs(float(expected) - float(actual)) <= TOL
    if isinstance(expected, list) and isinstance(actual, (list, tuple)):
        return len(expected) == len(actual) and all(_same(e, a) for e, a in zip(expected, actual))
    return expected == actual


def run_case(case: Dict) -> Dict:
    """Chấm một câu. Trả về {"id", "ok", "intent_ok", "params_ok", "result_ok", "errors"}."""
    errors: List[str] = []
    intent = detect_calculation_intent(case["question"])
    rule_type = intent["rule_type"] if intent else None
    expected_type = case.get("expect_rule_type")

    intent_ok = rule_type == expected_type
    if not intent_ok:
        errors.append(f"rule_type: cần {expected_type}, nhận {rule_type}")

    params_ok = result_ok = intent_ok
    if intent_ok and expected_type is not None:
        params = intent.get("params", {})
        for key, exp in case.get("expect_params", {}).items():
            if not _same(exp, params.get(key)):
                params_ok = False
                errors.append(f"params.{key}: cần {exp}, nhận {params.get(key)}")
        for key in case.get("expect_absent_params", []):
            if key in params:
                params_ok = False
                errors.append(f"params.{key}: không được có, nhận {params[key]}")

        result = evaluate(intent) or {}
        for key, exp in case.get("expect_result", {}).items():
            if not _same(exp, result.get(key)):
                result_ok = False
                errors.append(f"result.{key}: cần {exp}, nhận {result.get(key)}")

    return {
        "id": case["id"],
        "category": case.get("category", ""),
        "xfail": bool(case.get("xfail")),
        "ok": not errors,
        "intent_ok": intent_ok,
        "params_ok": params_ok,
        "result_ok": result_ok,
        "errors": errors,
        "question": case["question"],
    }


def run_all(cases: List[Dict] | None = None) -> List[Dict]:
    logging.disable(logging.CRITICAL)
    try:
        return [run_case(c) for c in (cases or load_cases())]
    finally:
        logging.disable(logging.NOTSET)


def summarize(results: List[Dict]) -> Dict:
    scored = [r for r in results if not r["xfail"]]
    by_cat: Dict[str, List[Dict]] = defaultdict(list)
    for r in scored:
        by_cat[r["category"]].append(r)

    def rate(rows, key):
        return round(sum(r[key] for r in rows) / len(rows), 4) if rows else None

    return {
        "n_cases": len(results),
        "n_scored": len(scored),
        "n_xfail": len(results) - len(scored),
        "intent_accuracy": rate(scored, "intent_ok"),
        "param_accuracy": rate(scored, "params_ok"),
        "result_accuracy": rate(scored, "result_ok"),
        "all_correct": rate(scored, "ok"),
        "by_category": {c: {"n": len(rows), "all_correct": rate(rows, "ok")} for c, rows in sorted(by_cat.items())},
        "failures": [r for r in scored if not r["ok"]],
        "xfail_unexpected_pass": [r["id"] for r in results if r["xfail"] and r["ok"]],
    }


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Đo độ chính xác Rule Engine")
    parser.add_argument("--json", type=Path, help="Ghi kết quả chi tiết ra file JSON")
    parser.add_argument("--cases", type=Path, default=CASES_FILE,
                        help="File câu hỏi (mặc định bộ phát triển; tests/data/rule_engine_holdout.jsonl là bộ kiểm tra độc lập)")
    args = parser.parse_args(argv)

    results = run_all(load_cases(args.cases))
    s = summarize(results)
    pct = lambda v: "-" if v is None else f"{v:.1%}"  # noqa: E731
    print(f"Rule Engine: {s['n_scored']} câu chấm điểm (+{s['n_xfail']} giới hạn đã biết)")
    print(f"  Nhận diện intent: {pct(s['intent_accuracy'])} | Trích tham số: {pct(s['param_accuracy'])} | "
          f"Kết luận: {pct(s['result_accuracy'])} | Đúng hoàn toàn: {pct(s['all_correct'])}")
    for cat, v in s["by_category"].items():
        print(f"  - {cat:22s} {v['n']:3d} câu  {pct(v['all_correct'])}")
    if s["failures"]:
        print("\nCâu sai:")
        for r in s["failures"]:
            print(f"  [{r['id']}] {r['question']}\n      " + "\n      ".join(r["errors"]))
    if s["xfail_unexpected_pass"]:
        print("\nGiới hạn đã biết nhưng nay đã đúng (bỏ cờ xfail):", s["xfail_unexpected_pass"])
    if args.json:
        args.json.write_text(json.dumps({"summary": {k: v for k, v in s.items() if k != "failures"},
                                         "results": results}, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0 if not s["failures"] else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
