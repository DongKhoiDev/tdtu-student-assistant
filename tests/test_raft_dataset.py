# -*- coding: utf-8 -*-
from scripts.build_raft_dataset import check_draft

CTX = {"a_dieu10_khoan2": "Sinh viên được đăng ký\n tối đa 25 tín chỉ trong một học kỳ chính."}


def test_trich_nguyen_van_bo_qua_khoang_trang():
    d = {"status": "full", "answer": "x", "quotes": [{"chunk_id": "a_dieu10_khoan2", "quote": "đăng ký tối đa 25 tín chỉ"}]}
    assert check_draft(d, CTX) == []


def test_trich_sai_so_bi_loai():
    d = {"status": "full", "answer": "x", "quotes": [{"chunk_id": "a_dieu10_khoan2", "quote": "tối đa 30 tín chỉ"}]}
    assert check_draft(d, CTX) == ["trích không nguyên văn a_dieu10_khoan2"]


def test_trich_doan_ngoai_ngu_canh_bi_loai():
    d = {"status": "partial", "answer": "x", "quotes": [{"chunk_id": "khac", "quote": "25 tín chỉ"}]}
    assert check_draft(d, CTX) == ["trích đoạn ngoài ngữ cảnh khac"]


def test_tra_loi_duoc_phai_co_trich_dan():
    assert check_draft({"status": "full", "answer": "x", "quotes": []}, CTX) == ["thiếu trích dẫn"]


def test_tu_choi_khong_can_trich_dan():
    assert check_draft({"status": "none", "answer": "Xin lỗi, tôi không tìm thấy thông tin này trong quy chế."}, CTX) == []
