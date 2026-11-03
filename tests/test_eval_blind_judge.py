# -*- coding: utf-8 -*-
import json

from src.evaluation import blind_judge


def _rec(qid, cfg, ans):
    return {"question_id": qid, "config": cfg, "type": "tra cứu", "question": f"Câu {qid}?", "reference_answer": "5%",
            "evidence": [{"chunk_id": "d_dieu31", "quote": "5%"}], "should_refuse": False, "answer": ans}


def test_xuat_goi_khong_lo_cau_hinh_va_ghep_lai(tmp_path):
    records = [_rec(f"q{i}", cfg, f"trả lời {cfg} {i}") for i in range(6) for cfg in ("B", "D")]
    pairs = [(r["question_id"], r["config"]) for r in records]
    out, key = tmp_path / "goi", tmp_path / "khoa" / "key.jsonl"
    n = blind_judge.export_package(records, pairs, out, key, repeats=3)
    assert n == 15
    items = [json.loads(l) for l in open(out / "items.jsonl", encoding="utf-8")]
    blob = (out / "items.jsonl").read_text(encoding="utf-8")
    assert '"config"' not in blob and "question_id" not in blob and (out / "rubric.md").exists()
    assert len({i["item_id"] for i in items}) == 15

    # Phiên chấm: lượt của B được 5 điểm, của D được 2; một lượt bỏ trống
    k = {x["item_id"]: x for x in map(json.loads, open(key, encoding="utf-8"))}
    lines = []
    for it in items[:-1]:
        s = 5 if k[it["item_id"]]["config"] == "B" else 2
        lines.append(json.dumps({"item_id": it["item_id"], "correctness": s, "faithfulness": s, "completeness": s,
                                 "should_refuse_ok": None, "hallucination": False, "comment": "x"}))
    res = tmp_path / "results.jsonl"
    res.write_text("\n".join(lines), encoding="utf-8")
    judged, stab = blind_judge.import_results(res, key)
    assert len(judged) == 12 and stab["missing"] == 1
    ok = [j for j in judged if j["judge_ok"]]
    assert all(j["correctness"] == (5 if j["config"] == "B" else 2) for j in ok)
    assert stab["exact_correctness"] in (1.0, None)


def test_rubric_v2_kem_kho_quy_che_va_giu_truong_moi(tmp_path):
    import pytest
    records = [_rec("q1", "B", "Theo Điều 31: 5%"), _rec("q2", "D", "Không rõ")]
    pairs = [("q1", "B"), ("q2", "D")]
    chunks = [{"chunk_id": "d_dieu31_khoan6", "source": "2021_Quy chế đào tạo.pdf", "text": "vượt quá 5% tổng số tín chỉ",
               "metadata": "{'article': 'Điều 31. Xét tốt nghiệp', 'clause': 'Khoản 6'}"},
              {"chunk_id": "x_fixed_0001", "source": "Hướng dẫn học bổng.pdf", "text": "ĐRL từ 65", "metadata": {}}]
    with pytest.raises(ValueError):
        blind_judge.export_package(records, pairs, tmp_path / "x", tmp_path / "k.jsonl", rubric="v2")
    out, key = tmp_path / "goi", tmp_path / "k.jsonl"
    blind_judge.export_package(records, pairs, out, key, repeats=0, rubric="v2", chunks=chunks)
    assert "quy_che/" in (out / "rubric.md").read_text(encoding="utf-8")
    files = sorted(p.name for p in (out / "quy_che").iterdir())
    assert "INDEX.md" in files and len(files) == 3
    doc = next((out / "quy_che").glob("2021*.md")).read_text(encoding="utf-8")
    assert "## [d_dieu31_khoan6] Điều 31. Xét tốt nghiệp · Khoản 6" in doc and "vượt quá 5%" in doc

    items = [json.loads(l) for l in open(out / "items.jsonl", encoding="utf-8")]
    res = tmp_path / "r.jsonl"
    res.write_text("\n".join(json.dumps({"item_id": i["item_id"], "correctness": 4, "faithfulness": 5, "completeness": 4,
                                         "should_refuse_ok": None, "hallucination": False, "reference_issue": True,
                                         "checked": ["d_dieu31_khoan6"], "comment": "x"}) for i in items), encoding="utf-8")
    judged, _ = blind_judge.import_results(res, key)
    assert all(j["reference_issue"] is True and j["checked"] == ["d_dieu31_khoan6"] for j in judged)
