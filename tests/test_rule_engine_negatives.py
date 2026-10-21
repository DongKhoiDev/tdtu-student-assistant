# -*- coding: utf-8 -*-
"""Câu hỏi thật của sinh viên KHÔNG chứa dữ kiện tính toán: Rule Engine không được kích hoạt."""

import pytest

from src.rules.rule_engine import detect_calculation_intent

NEGATIVES = [
    "Em học 4 năm rồi, làm lễ tốt nghiệp vào tháng 5 thì cần mang gì ạ?",
    "Cho em hỏi bằng tốt nghiệp bị cảnh cáo thì có ảnh hưởng gì không ạ?",
    "Em năm nay 24 tuổi, kỳ 2 em muốn xin học bổng thì nộp ở đâu ạ?",
    "Lần 3 em đăng ký học phần bị lỗi, nhờ mọi người chỉ giúp em với",
    "Điểm rèn luyện được công bố vào ngày nào vậy ạ, em chưa thấy thông báo",
    "Em bị cảnh báo học vụ 2 lần liên tiếp thì có sao không ạ?",
]


@pytest.mark.parametrize("question", NEGATIVES)
def test_khong_kich_hoat_khi_thieu_du_kien(question):
    assert detect_calculation_intent(question) is None
