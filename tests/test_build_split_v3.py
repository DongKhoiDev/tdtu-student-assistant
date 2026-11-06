# -*- coding: utf-8 -*-
"""Tách bộ test v3 / dev (scripts/build_split_v3.py): ẩn danh, gộp câu trùng, lấy mẫu phân tầng (dữ liệu giả)."""

import importlib.util
import random
from pathlib import Path

import pytest

_spec = importlib.util.spec_from_file_location("build_split_v3", Path(__file__).resolve().parents[1] / "scripts/build_split_v3.py")
b = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b)


def test_an_danh_theo_quy_tac():
    q, flags = b.anonymize("Mình là Trần Văn A, sđt 0912345678, mail a.b@gmail.com, xem https://fb.com/x ạ")
    assert "Trần" not in q and "0912345678" not in q and "gmail" not in q and "https" not in q
    assert "[tên]" in q and "[sđt]" in q and "[email]" in q and "[link]" in q
    assert b.anonymize("MSSV em 521H0123 bị khóa")[0] == "MSSV em [mssv] bị khóa"


def test_an_danh_khong_bat_nham():
    for text in ("Em là sinh viên năm 3, GPA 7.94999999 có làm tròn không?",
                 "Học phí 12000000 đồng một học kỳ phải không ạ?",
                 "Điểm TOEIC 550 có được miễn Anh văn không ạ?"):
        q, flags = b.anonymize(text)
        assert q == text and flags == []
    assert b.anonymize("Cô Nguyễn Thị Hoa dạy môn này có khó không")[1] == ["kiểm tra tên"]


def test_gop_cau_gan_trung():
    qs = {"a": "cho em hỏi điều kiện xét học bổng là gì ạ", "b": "cho em hỏi điều kiện xét học bổng là gì vậy ạ",
          "c": "bảo lưu kết quả học tập cần giấy tờ gì"}
    g = {k: b.grams(v) for k, v in qs.items()}
    assert b.cluster(list(qs), g) == [["a", "b"], ["c"]]


def test_lay_mau_phan_tang_dung_so_luong_va_lap_lai_duoc():
    items = [{"id": f"q{i}", "type": t, "top_doc": "x"} for i, t in enumerate(["tra cứu"] * 30 + ["tính toán"] * 5)]
    quota = {"tra cứu": 10, "tính toán": 3}
    a = b.stratified(items, quota, random.Random(1))
    assert [x["type"] for x in a].count("tính toán") == 3 and len(a) == 13
    assert a == b.stratified(items, quota, random.Random(1))
    with pytest.raises(ValueError):
        b.stratified(items, {"tính toán": 6}, random.Random(1))


def test_build_bo_cau_test_v2_gan_trung_va_cau_bi_bo(monkeypatch):
    monkeypatch.setattr(b, "TEST_QUOTA", {"tra cứu": 2})
    monkeypatch.setattr(b, "DEV_QUOTA", {"tra cứu": 2})
    questions = ["điều kiện nhận học bổng khuyến khích học tập là gì", "bảo lưu kết quả cần nộp giấy tờ nào",
                 "muốn chuyển ngành thì làm thủ tục ra sao", "điểm rèn luyện bao nhiêu thì xếp loại tốt",
                 "lỡ hạn đăng ký học phần có xin bổ sung được không", "chứng chỉ IELTS mấy chấm được miễn tiếng Anh",
                 "phúc khảo bài thi cuối kỳ nộp đơn ở đâu"]
    pool = [{"id": f"R{i}", "question": q, "suggested_type": "tra cứu",
             "retrieved": "[{'source': 'Quy chế.pdf'}]"} for i, q in enumerate(questions)]
    pool.append({"id": "R99", "question": "điều kiện nhận học bổng khuyến khích học tập là gì vậy ạ",
                 "suggested_type": "tra cứu", "retrieved": ""})
    test, dev, stats = b.build(pool, test_v2_ids={"R0"}, dropped={"R1"}, drafts={"R2": {"answer": "nháp", "evidence": []}})
    used = {r["id"].split("_", 1)[1] for r in test + dev}
    assert stats["near_test_v2"] == ["R99"] and not used & {"R0", "R1", "R99"}
    assert len(test) == 2 and len(dev) == 2 and not {r["id"][3:] for r in test} & {r["id"][4:] for r in dev}
    assert all(r["reviewed_by_user"] is False and r["id"].startswith(("t3_", "dev_")) for r in test + dev)
