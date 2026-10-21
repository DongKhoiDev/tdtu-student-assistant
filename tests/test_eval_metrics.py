# -*- coding: utf-8 -*-
import pytest

from src.evaluation import metrics as m

BS = "\\"


def test_latex_khong_lam_lech_so_lieu():
    plain = "ĐTBTL mới khoảng 6,93, chưa đạt 7."
    latex = f"$$ {BS}text{{ĐTBTL}} = {BS}frac{{1052.83}}{{152}} {BS}approx 6.93 $$ chưa đạt 7."
    assert 6.93 in m.extract_numbers(plain) and 6.93 in m.extract_numbers(latex)
    assert m.number_recall(latex, "ĐTBTL mới là 6,93") == 1.0
    assert m.number_recall("kết quả khoảng 6,5", "ĐTBTL mới là 6,93") == 0.0


def test_bo_so_cua_tham_chieu_phap_ly():
    assert m.extract_numbers("Theo Điều 31 Khoản 6, ngưỡng 5%") == [5.0]
    assert m.number_recall("ngưỡng 5%", "Điều 31 Khoản 6 quy định ngưỡng 5%") == 1.0
    assert m.number_recall("bất kỳ", "Không có số nào") is None


@pytest.mark.parametrize("text,expected", [
    ("Quy chế hiện hành không nêu thời hạn gia hạn học phí.", True),
    ("Xin lỗi, tôi không tìm thấy thông tin này trong quy chế.", True),
    ("Nội dung này nằm ngoài phạm vi quy chế đào tạo.", True),
    ("Em BỊ HẠ BẬC từ Giỏi xuống Khá vì học lại 5,16%.", False),
    ("Điểm thi được công bố tối đa 15 ngày.", False),
])
def test_nhan_dien_tu_choi(text, expected):
    assert m.is_refusal(text) is expected


def test_phan_biet_tu_choi_dung_va_nham():
    refuse_item = {"should_refuse": True, "reference_answer": "", "type": "ngoài phạm vi"}
    normal_item = {"should_refuse": False, "reference_answer": "Điểm công bố trong 15 ngày.", "type": "tra cứu"}
    abstain_item = {"should_refuse": False, "reference_answer": "Quy chế hiện hành không nêu số lần gia hạn.", "type": "tra cứu"}
    refusal = {"answer": "Quy chế không nêu nội dung này."}
    s = m.score_record(refuse_item, refusal)
    assert s["refusal_correct"] is True
    assert m.score_record(normal_item, refusal)["false_refusal"] is True        # từ chối nhầm câu có đáp án
    assert m.score_record(abstain_item, refusal)["false_refusal"] is None      # đáp án chuẩn cũng "không nêu" → không phạt


def test_trich_dan_dieu():
    item = {"evidence": [{"chunk_id": "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu31_khoan6"}, {"chunk_id": "x_dieu15"}]}
    rec = {"answer": "Theo Khoản 6 Điều 31 và Điều 99", "sources": [{"chunk_id": "a_dieu15_khoan2"}]}
    assert m.gold_articles(item) == {31, 15}
    assert m.citation_article_recall(item, rec) == 0.5
    assert m.hallucinated_citations(item, rec) == {99}
    assert m.citation_article_recall({"evidence": []}, rec) is None


def test_truy_xuat_tinh_trung_chunk_con():
    item = {"evidence": [{"chunk_id": "doc_dieu25_khoan2"}]}
    assert m.retrieval_hit(item, {"sources": [{"chunk_id": "doc_dieu25_khoan2_p3"}]}) is True
    assert m.retrieval_hit(item, {"sources": [{"chunk_id": "doc_dieu24_khoan1"}]}) is False
    assert m.retrieval_hit({"evidence": []}, {"sources": []}) is None


def test_latex_valid():
    assert m.latex_valid("Công thức $$x$$ và $y$") is True
    assert m.latex_valid(f"Công thức {BS}(x{BS})") is False
    assert m.latex_valid("Mở mà không đóng $$ x") is False


def test_tong_hop_va_guard():
    items = [{"id": "1", "type": "tính toán", "reference_answer": "6,93", "evidence": []},
             {"id": "2", "type": "tính toán", "reference_answer": "7,8", "evidence": []}]
    recs = [{"answer": "ĐTBTL 6.93", "processing_time_ms": 1000, "rule_type": "gpa_projection", "guard": {"action": "keep"}},
            {"answer": "sai", "processing_time_ms": 3000, "rule_type": "gpa_projection", "guard": {"action": "replace"}}]
    scores = [m.score_record(i, r) for i, r in zip(items, recs)]
    s = m.summarize(scores)
    assert s["n"] == 2 and s["number_recall"] == 0.5
    assert s["guard_actions"] == {"keep": 1, "replace": 1} and s["guard_intervention_rate"] == 0.5
    assert s["latency_p50_ms"] == 3000 or s["latency_p50_ms"] == 1000


def test_kappa():
    assert m.cohen_kappa([1, 1, 0, 0], [1, 1, 0, 0]) == 1.0
    assert m.cohen_kappa([1, 1, 0, 0], [0, 0, 1, 1]) == -1.0
    assert m.cohen_kappa([], []) is None
    assert m.weighted_kappa([1, 3, 5, 4], [1, 3, 5, 4]) == 1.0
    assert m.weighted_kappa([1, 5], [5, 1]) < 0
