# -*- coding: utf-8 -*-
import json

from src.evaluation import error_analysis as ea


def _rec(qid, cfg, typ, ans, sources, gold=("doc_dieu31_khoan6",), **kw):
    r = {"question_id": qid, "config": cfg, "type": typ, "question": "Em có ĐTBTL 8,1 thì sao?", "reference_answer": "5%",
         "evidence": [{"chunk_id": g, "quote": "x"} for g in gold], "should_refuse": False, "answer": ans,
         "sources": [{"chunk_id": s} for s in sources], "rule_type": None, "guard": None}
    r.update(kw)
    return r


def test_phan_loai_truy_xuat_truot():
    assert ea.classify_retrieval_miss(_rec("q", "B", "tra cứu", "", ["doc_dieu31_khoan6_p2"])) is None   # chunk con vẫn tính trúng
    assert ea.classify_retrieval_miss(_rec("q", "B", "tra cứu", "", ["doc_dieu31_khoan2"])) == "đúng Điều, sai Khoản/đoạn"
    assert ea.classify_retrieval_miss(_rec("q", "B", "tra cứu", "", ["doc_dieu27_khoan4"])) == "đúng văn bản, sai Điều"
    assert ea.classify_retrieval_miss(_rec("q", "B", "tra cứu", "", ["other_dieu31_khoan6"])) == "sai văn bản"
    assert ea.classify_retrieval_miss(_rec("q", "B", "tra cứu", "", ["rule_engine_scholarship"])).startswith("không truy xuất")
    assert ea.classify_retrieval_miss(_rec("q", "B", "tra cứu", "", ["x"], gold=())) is None             # không có chunk chuẩn


def test_dau_hieu_loi_va_so_ngoai_ngu_canh():
    chunks = {"doc_dieu31_khoan6": "vượt quá 5% tổng số tín chỉ, Quy chế 2021"}
    r = _rec("q", "D", "tra cứu", "Theo Điều 31: vượt 5% hoặc 40% thì hạ bậc 学籍; ĐTB None", ["doc_dieu31_khoan6"])
    f = ea.answer_flags(r, chunks)
    assert f["cjk"] and f["none_leak"] and not f["no_article_cited"] and not f["rule_on_non_calc"]
    assert f["foreign_number"] and ea.foreign_numbers(r, chunks) == [40.0]                 # 5 có trong ngữ cảnh, 8,1 trong câu hỏi
    calc = ea.answer_flags(_rec("q", "B", "tính toán", "6,93", [], rule_type="gpa_projection"), chunks)
    assert "no_article_cited" not in calc and "rule_on_non_calc" not in calc and "foreign_number" not in calc


def test_ho_so_du_lieu_finetune():
    def s(user, ans):
        return {"messages": [{"role": "user", "content": user}, {"role": "assistant", "content": ans}]}
    p = ea.finetune_profile([s("KẾT QUẢ ĐÃ TÍNH: ...", "x"), s("hỏi", "**Kết luận:** a\n**Số liệu:** 5%\n**Căn cứ:** Điều 31"),
                             s("hỏi", "**Kết luận:** b\n**Căn cứ:** Quy chế ĐRL")])
    assert p == {"calc": 1, "lookup": 2, "lookup_with_so_lieu": 1, "lookup_with_article": 1}


def test_bao_cao_chi_ghi_question_id(tmp_path):
    rows = [{"_meta": {"label": "t"}}]
    for cfg, ans in (("B", "Điều 31: 5%"), ("D", "Không rõ")):
        rows.append(_rec("q1", cfg, "tra cứu", ans, ["doc_dieu31_khoan6"]))
        rows.append(_rec("q2", cfg, "tra cứu", ans, ["doc_dieu27_khoan4"]))
    raw = tmp_path / "raw.jsonl"
    raw.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")
    judged = tmp_path / "j.jsonl"
    judged.write_text("\n".join(json.dumps({"question_id": q, "config": c, "judge_ok": True, "correctness": 4 if c == "B" else 1})
                                for q in ("q1", "q2") for c in "BD"), encoding="utf-8")
    chunks = tmp_path / "chunks.json"
    chunks.write_text(json.dumps([{"chunk_id": "doc_dieu31_khoan6", "text": "5%"}]), encoding="utf-8")
    out = tmp_path / "ea.md"
    assert ea.main(["--raw", str(raw), "--judged", str(judged), "--chunks", str(chunks),
                    "--finetune", str(tmp_path / "none.jsonl"), "--out", str(out)]) == 0
    md = out.read_text(encoding="utf-8")
    assert "`q1`" in md and "đúng văn bản, sai Điều" in md and "1/2" in md       # q2 trượt; 1/2 câu D không nêu Điều
    assert "ĐTBTL 8,1" not in md                                                   # không chép nội dung câu hỏi
