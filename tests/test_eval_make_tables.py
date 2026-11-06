# -*- coding: utf-8 -*-
import json

from src.evaluation import make_tables, run_eval


def _rec(qid, cfg, typ, ans, ref, **kw):
    r = {"question_id": qid, "config": cfg, "type": typ, "question": "?", "reference_answer": ref,
         "evidence": [{"chunk_id": "d_dieu31_khoan6", "quote": "x"}] if typ == "tra cứu" else [],
         "should_refuse": typ == "ngoài phạm vi", "answer": ans,
         "sources": [{"chunk_id": "d_dieu31_khoan6"}] if cfg in ("B", "D") else [],
         "processing_time_ms": 1000 if cfg in ("A", "C") else 2000, "rule_type": None, "guard": None}
    r.update(kw)
    return r


def test_bao_cao_tu_dong(tmp_path):
    rows = [
        {"_meta": {"created": "2026-10-21", "label": "test", "mode": "in-process", "git_commit": "abc", "hardware": {"gpu": ["A100"]}}},
        _rec("q1", "B", "tra cứu", "Theo Điều 31 ngưỡng 5%", "Điều 31 ngưỡng 5%"),
        _rec("q1", "A", "tra cứu", "Không rõ", "Điều 31 ngưỡng 5%"),
        _rec("q2", "B", "ngoài phạm vi", "Nội dung này ngoài phạm vi quy chế.", ""),
        _rec("q3", "B", "tính toán", "6,93", "6,93", rule_type="gpa_projection", guard={"action": "replace"}),
        _rec("q4", "B", "tra cứu", "", "x", error="timeout"),
    ]
    raw = tmp_path / "raw.jsonl"
    raw.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")
    judged = tmp_path / "j.jsonl"
    judged.write_text(json.dumps({"question_id": "q1", "config": "B", "judge_ok": True, "correctness": 5, "faithfulness": 4,
                                  "completeness": 3, "hallucination": False, "should_refuse_ok": None}) + "\n", encoding="utf-8")
    out = tmp_path / "out"
    assert make_tables.main(["--raw", str(raw), "--judged", str(judged), "--out", str(out)]) == 0
    md = (out / "results_v2.md").read_text(encoding="utf-8")
    assert "A100" in md and "B · Mô hình nền + RAG" in md and "Từ chối đúng" in md
    assert "timeout" not in md and "B: 1" in md          # lỗi được đếm riêng
    summary = json.loads((out / "evaluation_summary_v2.json").read_text(encoding="utf-8"))
    assert summary["by_config"]["B"]["guard_actions"]["replace"] == 1
    assert summary["by_config"]["B"]["refusal_correct_rate"] == 1.0
    assert summary["judge"]["B"]["correctness"] == 5.0
    assert (out / "metrics_by_config.csv").exists() and (out / "judge_by_config.csv").exists()


def test_run_eval_chay_tiep_bo_qua_cau_da_xong(tmp_path):
    p = tmp_path / "raw.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in [
        {"_meta": {}}, {"question_id": "q1", "config": "B", "answer": "ok"},
        {"question_id": "q2", "config": "B", "answer": "", "error": "boom"}]), encoding="utf-8")
    assert run_eval.load_done(p) == {("q1", "B")}        # câu lỗi được chạy lại


def test_cau_hinh_khop_ma_tran_pipeline():
    from src.core.pipeline import CONFIG_MATRIX
    for name, conf in run_eval.CONFIGS.items():
        assert CONFIG_MATRIX[(conf["use_rag"], conf["use_finetuned"])] == name


def test_bang_ablation_khoang_tin_cay_va_so_sanh_cap(tmp_path):
    rows = [{"_meta": {"created": "x", "hardware": {}}}]
    for i in range(12):
        ref = f"Ngưỡng là {i + 5}%"
        for cfg, right in (("L0", False), ("L1", i % 2 == 0), ("L2", True), ("A", False), ("B", True)):
            rows.append(_rec(f"q{i}", cfg, "tra cứu", ref if right else "không rõ", ref))
    raw = tmp_path / "raw.jsonl"
    raw.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")
    out = tmp_path / "out"
    assert make_tables.main(["--raw", str(raw), "--out", str(out)]) == 0
    md = (out / "results_v2.md").read_text(encoding="utf-8")
    assert "## 5. Nghiên cứu cắt bỏ" in md and "L2 · + Truy xuất lai (BM25)" in md
    assert "## 6. Khoảng tin cậy 95%" in md and "## 7. So sánh cặp" in md
    assert "L0 → L1" in md and "L1 → L2" in md and "A → B" in md
    assert "+100.0 điểm %" in md or "+100.0" in md            # A → B: 0% → 100% trên cùng 12 câu
