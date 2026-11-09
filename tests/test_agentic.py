# -*- coding: utf-8 -*-
"""Doc Grader, viết lại truy vấn, tự kiểm tra (src/core/agentic.py) và cách pipeline dùng chúng (mức L6/L7)."""

import json
import logging
from unittest import mock

import pytest

from src.core import agentic, generation, pipeline
from src.core.prompts import build_chat_messages
from src.evaluation import make_tables, metrics

Q_LOOKUP = "Sinh viên được đăng ký tối đa bao nhiêu tín chỉ mỗi học kỳ?"
Q_DOWNGRADE = "Em tích lũy 140 tín chỉ, GPA 8.65, bị khiển trách, học lại 4 tín chỉ. Em có bị hạ bậc tốt nghiệp không?"


@pytest.fixture(autouse=True)
def _quiet():
    logging.disable(logging.CRITICAL)
    yield
    logging.disable(logging.NOTSET)


def _ctx(cid: str, text: str = "nội dung") -> dict:
    return {"text": f"{text} {cid}", "chunk_id": cid, "score": 0.5,
            "metadata": {"source": "Quy chế đào tạo", "article": f"Điều {cid}", "chunk_id": cid}}


def _grader_json(labels, coverage="full", missing=""):
    return json.dumps({"docs": [{"id": i, "label": l} for i, l in enumerate(labels, 1)],
                       "coverage": coverage, "missing": missing})


def _fake_llm(grader=(), rewrite="", reflection=""):
    """LLM giả: trả lời theo system prompt của từng bước; các lượt chấm lần lượt lấy từ `grader`."""
    grades = iter(grader)
    calls = []

    def call(system, user, max_tokens=512):
        calls.append(system)
        if system == agentic.GRADER_SYSTEM:
            return next(grades, "")
        if system == agentic.REWRITE_SYSTEM:
            return rewrite
        if system == agentic.REFLECTION_SYSTEM:
            return reflection
        return ""
    call.calls = calls
    return call


# ---------------------------------------------------------------- đọc JSON và quyết định bằng code

def test_doc_json_cua_grader_chiu_loi():
    raw = "```json\n" + _grader_json(["relevant", "partial"]) + "\n```"
    assert agentic.parse_grader_output(raw, 3) == (["relevant", "partial", "irrelevant"], "full", "")   # đoạn 3 bị bỏ sót
    raw = '<think>...</think>{"docs": [{"id": 2, "label": "Relevant"}, {"id": 9, "label": "relevant"}]}'
    assert agentic.parse_grader_output(raw, 2) == (["irrelevant", "relevant"], "full", "")              # coverage tự suy
    for bad in ("", "không phải JSON", '{"docs": "x"}', '{"docs": [{"id": 1, "label": "maybe"}]}'):
        assert agentic.parse_grader_output(bad, 2) is None


def test_quyet_dinh_bang_code():
    assert agentic.decide_verdict(["partial", "relevant", "irrelevant"], "full") == ("CORRECT", [1, 0])
    assert agentic.decide_verdict(["relevant"], "partial")[0] == "AMBIGUOUS"
    assert agentic.decide_verdict(["partial", "irrelevant"], "partial") == ("AMBIGUOUS", [0])
    assert agentic.decide_verdict(["partial"], "none")[0] == "INCORRECT"
    assert agentic.decide_verdict(["irrelevant"] * 3, "none") == ("INCORRECT", [])


def test_giu_toi_da_va_luon_con_it_nhat_mot_doan():
    cands = [_ctx(str(i)) for i in range(8)]
    assert [c["chunk_id"] for c in agentic.select_contexts(cands, [5, 1, 2, 3], max_keep=2)] == ["5", "1"]
    assert agentic.select_contexts(cands, [], max_keep=5) == [cands[0]]
    long = [_ctx("a", "x" * 5000), _ctx("b", "y" * 5000), _ctx("c")]
    assert [c["chunk_id"] for c in agentic.select_contexts(long, [0, 1, 2], budget_chars=6000)] == ["a", "c"]


def test_grade_documents_va_json_hong():
    cands = [_ctx(str(i)) for i in range(7)]
    g = agentic.grade_documents(Q_LOOKUP, cands, _fake_llm([_grader_json(["irrelevant", "partial", "relevant"])]))
    assert g.verdict == "CORRECT" and [c["chunk_id"] for c in g.contexts] == ["0", "1", "2"]   # 3 đoạn đầu luôn giữ
    assert g.log()["kept"] == ["0", "1", "2"] and g.log()["candidates"] == [str(i) for i in range(7)]
    labels = ["irrelevant"] * 5 + ["relevant", "partial"]
    g = agentic.grade_documents(Q_LOOKUP, cands, _fake_llm([_grader_json(labels)]))
    assert [c["chunk_id"] for c in g.contexts] == ["0", "1", "2", "5", "6"]   # grader chỉ thêm đoạn xếp thấp
    g = agentic.grade_documents(Q_LOOKUP, cands, _fake_llm(["lỗi"]), max_keep=4)
    assert g.verdict == "UNVERIFIED" and [c["chunk_id"] for c in g.contexts] == ["0", "1", "2", "3"]  # theo thứ hạng rerank
    assert agentic.grade_documents(Q_LOOKUP, [], _fake_llm()).verdict == "INCORRECT"


def test_trich_doan_cho_grader():
    text = "Điều 9. Đăng ký học. " + "a " * 300 + "khối lượng tối đa 25 tín chỉ " + "b " * 300
    ex = agentic.excerpt(text, "tối đa bao nhiêu tín chỉ", size=300)
    assert ex.startswith("Điều 9.") and "tín chỉ" in ex and ex.endswith("…[đã cắt bớt]") and len(ex) < 400
    assert agentic.excerpt("ngắn", "x") == "ngắn"


def test_viet_lai_truy_van():
    llm = _fake_llm(rewrite='Truy vấn: "khối lượng học tập tối đa mỗi học kỳ"\nGiải thích...')
    assert agentic.rewrite_query(Q_LOOKUP, "", llm) == "khối lượng học tập tối đa mỗi học kỳ"
    assert agentic.rewrite_query(Q_LOOKUP, "", _fake_llm(rewrite="")) is None
    assert agentic.rewrite_query(Q_LOOKUP, "", _fake_llm(rewrite=Q_LOOKUP)) is None


def test_tu_kiem_tra_doc_json():
    assert agentic.reflect("q", [_ctx("1")], "nháp", _fake_llm(reflection='{"passed": false, "critique": "Sai số tín chỉ"}')) \
        == {"passed": False, "critique": "Sai số tín chỉ", "error": False}
    assert agentic.reflect("q", [], "nháp", _fake_llm(reflection='{"passed": "false", "critique": "x"}'))["passed"] is False
    assert agentic.reflect("q", [], "nháp", _fake_llm(reflection="???")) == {"passed": True, "critique": "", "error": True}
    echo = json.dumps({"passed": False, "critique": agentic.REFLECTION_PLACEHOLDER}, ensure_ascii=False)
    assert agentic.reflect("q", [], "nháp", _fake_llm(reflection=echo))["passed"] is True   # chép câu mẫu → đạt


def test_quy_tac_theo_chu_de_chi_khi_bat():
    ctx = [_ctx("1")]
    on = build_chat_messages(Q_DOWNGRADE, ctx, use_rag=True, topic_rules=True)[0]["content"]
    assert "CHỦ ĐỀ TỐT NGHIỆP" in on and "**Căn cứ:**" in on and "HỌC BỔNG" not in on
    assert "CHỦ ĐỀ" not in build_chat_messages(Q_DOWNGRADE, ctx, use_rag=True)[0]["content"]
    assert "CHỦ ĐỀ" not in build_chat_messages(Q_DOWNGRADE, None, use_rag=False, topic_rules=True)[0]["content"]


# ---------------------------------------------------------------- trong pipeline

def _ask(question, options, llm, retrieve, regenerate="", answer="Tối đa 30 tín chỉ."):
    with mock.patch.object(generation, "generate_answer", return_value=answer) as gen, \
         mock.patch("src.core.debug_logger.log_interaction"), \
         mock.patch.object(pipeline, "retrieve_context", side_effect=retrieve) as ret, \
         mock.patch.object(agentic, "make_llm", return_value=llm), \
         mock.patch.object(pipeline, "_regenerate", return_value=regenerate) as regen:
        res = pipeline.rag_pipeline(question, use_rag=True, options=options)
    return res, gen, ret, regen


def test_grader_tat_mac_dinh_khong_goi_llm_phu():
    llm = _fake_llm()
    res, gen, ret, _ = _ask(Q_LOOKUP, None, llm, lambda **kw: [_ctx(str(i)) for i in range(5)])
    assert res["grader"] is None and res["reflection"] is None and llm.calls == []
    assert gen.call_args.kwargs["topic_rules"] is False


def test_grader_loc_doan_va_viet_lai_truy_van_khi_thieu_can_cu():
    first = [_ctx(f"a{i}") for i in range(15)]
    second = [_ctx(f"b{i}") for i in range(15)]
    llm = _fake_llm(grader=[_grader_json(["irrelevant"] * 15, "none"),
                            _grader_json(["relevant", "irrelevant", "partial"])],
                    rewrite="khối lượng học tập tối đa")
    res, gen, ret, _ = _ask(Q_LOOKUP, {"grader": True}, llm,
                            lambda query, **kw: first if query == Q_LOOKUP else second)
    assert [c.kwargs["top_k"] for c in ret.call_args_list] == [agentic.GRADER_DEPTH] * 2
    assert ret.call_args_list[1].kwargs["query"] == "khối lượng học tập tối đa"
    g = res["grader"]
    assert (g["rounds"], g["first_verdict"], g["verdict"]) == (2, "INCORRECT", "CORRECT")
    assert g["kept"] == ["b0", "b1", "b2"] and g["rewritten_query"] == "khối lượng học tập tối đa"
    assert [c["chunk_id"] for c in gen.call_args.kwargs["contexts"]] == ["b0", "b1", "b2"]


def test_grader_du_can_cu_thi_khong_viet_lai():
    llm = _fake_llm(grader=[_grader_json(["relevant"])])
    res, _, ret, _ = _ask(Q_LOOKUP, {"grader": True}, llm, lambda **kw: [_ctx("x")])
    assert ret.call_count == 1 and res["grader"]["rounds"] == 1 and agentic.REWRITE_SYSTEM not in llm.calls


def test_chua_chac_chan_thi_khong_viet_lai():
    llm = _fake_llm(grader=[_grader_json(["partial", "irrelevant"], "partial")])
    res, _, ret, _ = _ask(Q_LOOKUP, {"grader": True}, llm, lambda **kw: [_ctx("x"), _ctx("y")])
    assert res["grader"]["verdict"] == "AMBIGUOUS" and ret.call_count == 1 and agentic.REWRITE_SYSTEM not in llm.calls


def test_tu_kiem_tra_sua_cau_tra_cuu():
    llm = _fake_llm(reflection='{"passed": false, "critique": "Tài liệu ghi 25 tín chỉ"}')
    res, _, _, regen = _ask(Q_LOOKUP, {"reflection": True}, llm, lambda **kw: [_ctx("1")],
                            regenerate="Tối đa 25 tín chỉ.")
    assert res["answer"] == "Tối đa 25 tín chỉ."
    assert res["reflection"]["rewritten"] is True and res["reflection"]["draft"] == "Tối đa 30 tín chỉ."
    msgs = regen.call_args.args[2]
    assert msgs[-2] == {"role": "assistant", "content": "Tối đa 30 tín chỉ."} and "25 tín chỉ" in msgs[-1]["content"]


def test_tu_kiem_tra_dat_thi_giu_ban_nhap():
    llm = _fake_llm(reflection='{"passed": true, "critique": "Hợp lệ"}')
    res, _, _, regen = _ask(Q_LOOKUP, {"reflection": True}, llm, lambda **kw: [_ctx("1")])
    assert res["answer"] == "Tối đa 30 tín chỉ." and res["reflection"]["rewritten"] is False and not regen.called


def test_ban_nhap_tu_choi_thi_khong_tu_kiem_tra():
    llm = _fake_llm(reflection='{"passed": false, "critique": "Tài liệu có câu trả lời"}')
    refusal = "Xin lỗi, tôi không tìm thấy thông tin này trong quy chế."
    res, _, _, regen = _ask(Q_LOOKUP, {"reflection": True}, llm, lambda **kw: [_ctx("1")], answer=refusal)
    assert res["answer"] == refusal and res["reflection"] is None and not regen.called and llm.calls == []


def test_cau_tinh_toan_khong_tu_kiem_tra():
    llm = _fake_llm(reflection='{"passed": false, "critique": "x"}')
    res, _, _, _ = _ask(Q_DOWNGRADE, {"reflection": True}, llm, lambda **kw: [_ctx("1")], answer="Em bị hạ bậc.")
    assert res["reflection"] is None and res["guard"]["action"] == "replace"   # Rule Guard lo phần này


# ---------------------------------------------------------------- thước đo và bảng

def test_do_chinh_xac_va_bao_phu_cua_grader():
    item = {"evidence": [{"chunk_id": "doc_dieu9_khoan1"}, {"chunk_id": "doc_dieu12"}]}
    rec = {"grader": {"candidates": ["doc_dieu9_khoan1_p2", "doc_dieu3", "doc_dieu4"],
                      "kept": ["doc_dieu9_khoan1_p2", "doc_dieu3"]}}
    assert metrics.grader_precision_recall(item, rec) == (0.5, 1.0)    # doc_dieu12 không có trong ứng viên → không tính
    assert metrics.grader_precision_recall(item, {}) == (None, None)
    assert metrics.grader_precision_recall({"evidence": []}, rec) == (None, None)


def test_bang_ablation_co_muc_l6_l7_va_doc_grader():
    def rec(cfg, grader=None, reflection=None):
        return {"question_id": "q1", "config": cfg, "type": "tra cứu", "answer": "x", "sources": [],
                "evidence": [{"chunk_id": "doc_dieu9"}], "processing_time_ms": 100, "grader": grader, "reflection": reflection}
    g = {"verdict": "CORRECT", "rounds": 1, "candidates": ["doc_dieu9", "doc_dieu3"], "kept": ["doc_dieu9"]}
    md, summary = make_tables.build_report([rec("L5"), rec("L6", g), rec("L7", g, {"rewritten": True})], [])
    assert "L7 · + Tự kiểm chứng (đề xuất)" in md and "### Bộ đánh giá truy xuất và tự kiểm chứng" in md
    assert summary["by_config"]["L6"]["grader_precision"] == 1.0
    assert summary["by_config"]["L7"]["reflection_rewrite_rate"] == 1.0
    assert summary["by_config"]["L5"]["grader_verdicts"] == {}
