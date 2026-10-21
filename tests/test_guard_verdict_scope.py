# -*- coding: utf-8 -*-
"""Rule Guard: cụm nhắc lại câu hỏi ("có bị hạ bậc hay không") không được coi là khẳng định kết luận."""

import pytest

from src.rules.rule_engine import detect_calculation_intent, evaluate
from src.rules.rule_guard import apply_rule_guard, check_boolean_verdict

# Câu trả lời thật của qwen2.5:7b (đã chạy ngày 21/10): nói "vượt ngưỡng" nhưng kết luận sai "KHÔNG BỊ HẠ BẬC".
WRONG_ANSWER = r"""**Kết luận:** KHÔNG BỊ HẠ BẬC TỐT NGHIỆP.

**Căn cứ:**
2. **Tỷ lệ học lại**: $$\text{Tỷ lệ} = \frac{8}{155} \times 100\% = 5.16\%$$
   Ngưỡng tối đa cho phép để không bị hạ bậc là 5%, và em đã vượt quá ngưỡng này (5.16%).

3. Tuy nhiên, kết luận cuối cùng về việc có bị hạ bậc hay không phụ thuộc vào các điều kiện khác.

**Kết luận:** Mặc dù tỷ lệ học lại vượt quá ngưỡng, nhưng với ĐTBTL vẫn ở mức Giỏi, nên em KHÔNG BỊ HẠ BẬC TỐT NGHIỆP."""

QUESTION = "Điểm trung bình tích lũy của em là 8,2, tổng 155 tín chỉ, em từng học lại 8 tín chỉ. Em có bị hạ bậc tốt nghiệp không?"


@pytest.fixture(scope="module")
def downgraded_fact():
    fact = evaluate(detect_calculation_intent(QUESTION))
    assert fact["is_downgraded"] is True and fact["confident"] is True
    return fact


def test_bat_duoc_cau_tra_loi_sai_dang_co_cum_hay_khong(downgraded_fact):
    ok, reason = check_boolean_verdict(WRONG_ANSWER, downgraded_fact)
    assert ok is False and "BỊ hạ bậc" in reason
    assert apply_rule_guard(WRONG_ANSWER, downgraded_fact).action == "replace"


def test_cau_tra_loi_dung_co_cum_nhac_lai_cau_hoi(downgraded_fact):
    answer = ("Em hỏi có bị hạ bậc hay không: tỷ lệ học lại 5,16% vượt ngưỡng 5% nên "
              "**Kết luận:** em BỊ HẠ BẬC từ Giỏi xuống Khá.")
    assert check_boolean_verdict(answer, downgraded_fact) == (True, None)


def test_khong_bi_ha_bac_dung_van_duoc_giu():
    fact = evaluate(detect_calculation_intent(
        "Điểm trung bình tích lũy 8,2, tổng 155 tín chỉ, học lại 4 tín chỉ. Em có bị hạ bậc không?"))
    assert fact["is_downgraded"] is False
    answer = "Câu hỏi: có bị hạ bậc hay không? **Kết luận:** em KHÔNG BỊ HẠ BẬC, vẫn được bằng Giỏi."
    assert check_boolean_verdict(answer, fact) == (True, None)
    wrong = "Có bị hạ bậc hay không thì em bị hạ bậc xuống loại Khá vì học lại quá nhiều. **Kết luận:** em BỊ HẠ BẬC."
    assert check_boolean_verdict(wrong, fact)[0] is False


def test_canh_bao_hoc_vu_cum_hay_khong():
    fact = evaluate(detect_calculation_intent("Học kỳ 2 năm nhất em được ĐTBHK 1.5, em có bị cảnh báo học vụ không?"))
    assert fact["is_warned"] is True
    wrong = "Em hỏi có bị cảnh báo hay không. **Kết luận:** em KHÔNG bị cảnh báo học vụ."
    assert check_boolean_verdict(wrong, fact)[0] is False
    right = "Em hỏi có bị cảnh báo hay không. **Kết luận:** em BỊ cảnh báo học vụ."
    assert check_boolean_verdict(right, fact) == (True, None)
