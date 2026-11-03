# -*- coding: utf-8 -*-
"""Công tắc ablation của pipeline, cấu hình L0..L5 của run_eval và thống kê (bootstrap, McNemar)."""

import logging
from unittest import mock

import pytest

from src.core import generation, pipeline
from src.evaluation import run_eval, stats

Q_DOWNGRADE = "Em tích lũy 140 tín chỉ, GPA 8.65, bị khiển trách, học lại 4 tín chỉ. Em có bị hạ bậc tốt nghiệp không?"
WRONG = "Em bị hạ bậc xuống loại Khá."


@pytest.fixture(autouse=True)
def _quiet():
    logging.disable(logging.CRITICAL)
    yield
    logging.disable(logging.NOTSET)


def _ask(options=None, question=Q_DOWNGRADE, answer=WRONG, use_rag=False, retrieve=None):
    with mock.patch.object(generation, "generate_answer", return_value=answer) as gen, \
         mock.patch("src.core.debug_logger.log_interaction"), \
         mock.patch.object(pipeline, "retrieve_context", return_value=[] if retrieve is None else retrieve) as ret:
        res = pipeline.rag_pipeline(question, use_rag=use_rag, options=options)
    return res, gen, ret


def test_mac_dinh_la_he_thong_day_du():
    res, _, _ = _ask()
    assert res["options"] == pipeline.ABLATION_DEFAULTS
    assert res["guard"]["action"] == "replace"                 # Guard sửa kết luận sai
    assert "KHÔNG BỊ HẠ BẬC" in res["answer"]


def test_tat_guard_giu_nguyen_cau_tra_loi_sai_cua_llm():
    res, _, _ = _ask({"guard": False})
    assert res["answer"] == WRONG and res["guard"] is None
    assert res["rule_type"] == "graduation_downgrade"           # Rule Engine vẫn chạy


def test_tat_rule_engine_khong_con_facts_va_guard():
    res, gen, _ = _ask({"rule_engine": False})
    assert res["rule_type"] is None and res["guard"] is None and res["answer"] == WRONG
    contexts = gen.call_args.kwargs["contexts"]
    assert not any(c.get("metadata", {}).get("chunk_type") == "rule_engine" for c in contexts or [])


def test_hybrid_va_rerank_duoc_truyen_xuong_truy_xuat():
    _, _, ret = _ask({"hybrid": False, "rerank": True}, question="Điều kiện tốt nghiệp là gì?", answer="x", use_rag=True)
    kwargs = ret.call_args.kwargs
    assert kwargs["use_hybrid"] is False and kwargs["use_rerank"] is True
    _, _, ret = _ask(None, question="Điều kiện tốt nghiệp là gì?", answer="x", use_rag=True)
    assert ret.call_args.kwargs["use_hybrid"] is None and ret.call_args.kwargs["use_rerank"] is None   # theo config


def test_cac_muc_ablation_tang_dan_thanh_phan():
    levels = [run_eval.resolve_config(f"L{i}") for i in range(8)]
    assert levels[0]["use_rag"] is False and levels[0]["options"]["rule_engine"] is False
    on = [sum(bool(v) for v in c["options"].values()) for c in levels]
    # L2 +hybrid, L3 +rerank, L4 +rule engine, L5 +guard, L6 +grader +topic_rules, L7 +reflection
    assert on[0] == 0 and on[1] == 0 and on[2:] == [1, 2, 3, 4, 6, 7]
    assert levels[5]["options"] == {"hybrid": True, "rerank": True, "rule_engine": True, "guard": True,
                                    "grader": False, "reflection": False, "topic_rules": False}
    assert levels[7]["options"] == {k: True for k in levels[7]["options"]}
    assert set(levels[0]["options"]) == set(pipeline.ABLATION_DEFAULTS)    # mọi mức ghi đủ công tắc
    ft = run_eval.resolve_config("L3-ft")
    assert ft["use_finetuned"] is True and ft["options"] == levels[3]["options"]
    # A/B/C/D là hệ thống đầy đủ như L5 (có reranker), không phụ thuộc rerank trong config.yaml
    for name in "ABCD":
        assert run_eval.resolve_config(name)["options"] == levels[5]["options"]
    with pytest.raises(ValueError):
        run_eval.resolve_config("L9")


# ---------------------------------------------------------------- thống kê

def test_bootstrap_ci_hop_ly_va_lap_lai_duoc():
    vals = [1.0] * 30 + [0.0] * 10
    m, lo, hi = stats.bootstrap_ci(vals)
    assert m == 0.75 and lo < m < hi and 0.55 < lo and hi < 0.95
    assert stats.bootstrap_ci(vals) == (m, lo, hi)                   # seed cố định
    assert stats.bootstrap_ci([]) is None
    wide = stats.bootstrap_ci([1.0, 0.0, 1.0, 0.0])
    narrow = stats.bootstrap_ci([1.0, 0.0] * 50)
    assert (wide[2] - wide[1]) > (narrow[2] - narrow[1])             # mẫu nhỏ → khoảng rộng hơn


def test_so_sanh_cap_chi_tinh_tren_cau_chung():
    a = {f"q{i}": 0.0 for i in range(40)}
    b = {f"q{i}": 1.0 for i in range(40)}
    b["chi_b"] = 1.0
    res = stats.paired_bootstrap_diff(a, b)
    assert res["n"] == 40 and res["mean_diff"] == 1.0 and res["p_value"] < 0.01 and res["ci_low"] > 0.9
    same = stats.paired_bootstrap_diff(a, dict(a))
    assert same["mean_diff"] == 0.0 and same["p_value"] == 1.0
    assert stats.paired_bootstrap_diff({}, {"x": 1.0}) is None


def test_mcnemar_chinh_xac():
    a = {f"q{i}": i < 5 for i in range(20)}                          # A đúng 5 câu đầu
    b = {f"q{i}": i >= 0 and i < 18 for i in range(20)}              # B đúng 18 câu đầu
    res = stats.mcnemar_exact(a, b)
    assert (res["only_a"], res["only_b"]) == (0, 13) and res["p_value"] == pytest.approx(2 / 2 ** 13)
    assert stats.mcnemar_exact(a, a)["p_value"] == 1.0
