# -*- coding: utf-8 -*-
import csv
import json

from src.evaluation import judge

REC = {"question_id": "rq_R001", "config": "D", "type": "tính toán", "question": "Hỏi?", "reference_answer": "6,93",
       "evidence": [{"chunk_id": "x_dieu27", "quote": "trọng số là số tín chỉ"}], "should_refuse": False,
       "answer": "$$ \\frac{1052.83}{152} \\approx 6.93 $$"}


def test_prompt_khong_chua_latex_va_co_du_thanh_phan():
    msgs = judge.build_judge_messages(REC)
    user = msgs[1]["content"]
    assert msgs[0]["role"] == "system" and "correctness" in msgs[0]["content"]
    assert "6,93" in user and "trọng số là số tín chỉ" in user and "\\frac" not in user and "6.93" in user


def test_parse_json_sach_va_co_rao():
    ok = '{"correctness": 5, "faithfulness": 4, "completeness": 3, "should_refuse_ok": null, "hallucination": false, "comment": "ổn"}'
    assert judge.parse_judge_output(ok)["faithfulness"] == 4
    fenced = "Đây là kết quả:\n```json\n" + ok + "\n```"
    assert judge.parse_judge_output(fenced)["correctness"] == 5


def test_parse_ep_mien_gia_tri_va_tu_choi_json_hong():
    out = judge.parse_judge_output('{"correctness": 9, "faithfulness": 0, "completeness": 2.6}')
    assert (out["correctness"], out["faithfulness"], out["completeness"]) == (5, 1, 3)
    assert judge.parse_judge_output('{"correctness": 3}') is None
    assert judge.parse_judge_output("không có json") is None
    assert judge.parse_judge_output("") is None


def test_judge_record_thu_lai_khi_parse_loi():
    calls = []

    def gen(messages):
        calls.append(1)
        return "oops" if len(calls) == 1 else '{"correctness":4,"faithfulness":5,"completeness":4,"hallucination":false}'

    res = judge.judge_record(REC, gen)
    assert res["judge_ok"] and res["correctness"] == 4 and len(calls) == 2
    bad = judge.judge_record(REC, lambda m: "luôn hỏng", retries=1)
    assert bad["judge_ok"] is False


def test_xuat_mau_va_kappa(tmp_path):
    recs = [{**REC, "question_id": f"q{i}", "answer": "a"} for i in range(10)]
    sheet = tmp_path / "h.csv"
    assert judge.export_human_sheet(recs, sheet, n=6, seed=1) == 6
    rows = list(csv.DictReader(open(sheet, encoding="utf-8-sig")))
    assert len(rows) == 6 and rows[0]["correctness"] == ""
    # người chấm trùng judge → κ = 1
    judged = [{"question_id": r["question_id"], "config": r["config"], "judge_ok": True, "correctness": 5, "faithfulness": 4, "completeness": 3} for r in rows]
    judged[0]["correctness"] = 1          # để có phương sai
    with open(sheet, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        for i, r in enumerate(rows):
            r.update(correctness=1 if i == 0 else 5, faithfulness=4 if i % 2 else 5, completeness=3)
            judged[i]["faithfulness"] = int(r["faithfulness"])
            w.writerow(r)
    ag = judge.agreement(judged, sheet)
    assert ag["n"] == 6 and ag["kappa_correctness"] == 1.0 and ag["exact_faithfulness"] == 1.0
