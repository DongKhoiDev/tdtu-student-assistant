# -*- coding: utf-8 -*-
"""Rule Engine: ĐTB tích lũy sau khi thêm môn mới (gpa_projection)."""

import pytest

from src.rules.rule_engine import detect_calculation_intent, evaluate
from src.rules.rule_guard import apply_rule_guard, build_rule_context, check_boolean_verdict

Q_R082 = ("tổng tín tích lũy ngành em là 153, hiện tại em đang tích lũy được 147 tín chỉ, điểm trung bình tích lũy là 6.89, "
          "em vừa thực hiện xong môn TSNN và được 8.0, môn này là 5 tín chỉ. Em còn môn 2 tín chỉ nữa chưa học. "
          "Cho em hỏi, điểm tsnn em lên 8.0 như vậy có kéo nổi điểm tích lũy của em lên 7. không ạ")


@pytest.fixture(scope="module")
def fact():
    intent = detect_calculation_intent(Q_R082)
    assert intent["rule_type"] == "gpa_projection"
    return evaluate(intent)


def test_trich_tham_so():
    p = detect_calculation_intent(Q_R082)["params"]
    assert (p["current_gpa"], p["current_credits"], p["new_credits"], p["new_grade"], p["target"]) == (6.89, 147, 5, 8.0, 7.0)
    assert p["program_credits"] == 153 and p["remaining_credits"] == 2


def test_tinh_dung_va_khong_dat_muc_tieu(fact):
    # (147×6,89 + 5×8) / 152 = 1052,83 / 152 = 6,9265 → 6,93
    assert fact["new_gpa"] == 6.93
    assert fact["reaches_target"] is False
    assert fact["target_feasible"] is False          # cần ≈ 10,08 điểm > 10
    assert fact["required_grade"] > 10
    assert fact["max_gpa"] == 6.99


def test_dat_muc_tieu_va_diem_can_co():
    fact = evaluate(detect_calculation_intent(
        "GPA tích lũy của em là 7.0 với 100 tín chỉ tích lũy, nếu kỳ này em học 20 tín chỉ được 9.0 thì có kéo lên 7.2 không?"))
    assert fact["new_gpa"] == 7.33 and fact["reaches_target"] is True
    fact = evaluate(detect_calculation_intent(
        "GPA tích lũy của em là 7.0 với 100 tín chỉ tích lũy, nếu kỳ này em học 20 tín chỉ được 9.0 thì có kéo lên 7.5 không?"))
    assert fact["reaches_target"] is False and fact["target_feasible"] is True
    assert fact["required_grade"] == pytest.approx(10.0, abs=0.01) or fact["required_grade"] < 10


def test_khong_mat_thong_tin_nen_confident(fact):
    assert fact["understood"]["confident"] is True and fact["understood"]["ambiguous"] == []


def test_khong_kich_hoat_khi_thieu_du_kien():
    assert detect_calculation_intent("Em tích lũy được 100 tín chỉ, điểm trung bình tích lũy 7.0, muốn lên 8 thì sao?") is None


def test_du_lieu_phi_ly():
    fact = evaluate(detect_calculation_intent(
        "Em tích lũy được 60 tín chỉ, ĐTBTL 7.5. Kỳ này em học 15 tín chỉ và đạt 11.0"))
    assert fact["is_anomaly"] is True


def test_guard_bat_cau_tra_loi_noi_len_tren_7(fact):
    # Câu trả lời thật của mô hình: mở đầu "nâng lên mức trên 7" dù ĐTBTL mới chỉ 6,93
    wrong = ("**Kết luận:** Điểm TSNN đạt 8.0 sẽ giúp nâng cao điểm trung bình tích lũy từ 6.89 lên mức trên 7.\n"
             "Tính: 1013.83 / 152 ≈ 6.93")
    assert check_boolean_verdict(wrong, fact)[0] is False
    assert apply_rule_guard(wrong, fact).action == "replace"


def test_guard_chap_nhan_cau_tra_loi_dung(fact):
    right = "**Kết luận:** Chưa đạt: ĐTBTL mới khoảng 6,93 nên em chưa thể kéo lên 7 chỉ bằng môn này."
    assert check_boolean_verdict(right, fact) == (True, None)
    assert apply_rule_guard(right, fact).action in ("keep", "append")


def test_ngu_canh_co_ket_luan_va_cong_thuc_latex(fact):
    ctx = build_rule_context(fact)["text"]
    assert "CHƯA ĐẠT mục tiêu 7" in ctx and "6.93" in ctx
    assert "$$" in fact["explanation"] and "\\frac" in fact["explanation"]
