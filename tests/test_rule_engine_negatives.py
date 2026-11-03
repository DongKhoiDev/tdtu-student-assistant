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
    # Số là ngưỡng quy định người hỏi trích lại, không phải điểm của họ
    "Cho em hỏi khóa luận tốt nghiệp có bắt buộc với bạn có GPA>7.0 không ạ?",
    "Muốn tốt nghiệp loại giỏi ngoài GPA phải đạt 8.0 thì cần thêm điều kiện gì nữa ạ?",
    "Bị cảnh báo học vụ rồi thì điểm trung bình phải từ 5 trở lên mới hết đúng không ạ?",
    # Điểm bị trừ không phải ĐRL; mức kỷ luật bị phủ định không phải đã bị kỷ luật
    "Bị trừ 5drl có ảnh hưởng xét học bổng không ạ, em đọc thấy chỉ cần drl>65 và không bị kỷ luật từ khiển trách trở lên",
    "Năm ngoái em bị -5 đrl vì vắng sinh hoạt công dân, năm nay vắng nữa thì có bị hạ bằng không ạ?",
    # Chỉ nhắc tốt nghiệp kèm ĐTBTL: câu tư vấn/tra cứu, luật hạ bậc không tính được gì
    "Điểm GPA 6.99 có được làm tròn thành 7.0 khi xét tốt nghiệp không mọi người?",
    "Em năm 3 GPA hiện tại 7.88 thì năm 4 kéo lên tốt nghiệp loại giỏi nổi không ạ?",
    "Em còn 106 TC nữa để tốt nghiệp thì mỗi kì phải học bao nhiêu điểm ạ?",
]

POSITIVES = [
    ("Điểm trung bình tích lũy 8.95 thì tốt nghiệp loại gì ạ?", "graduation_downgrade"),
    ("Em học lại 8 tín chỉ trên tổng 140 tín chỉ, GPA 8.5 có bị hạ bậc không?", "graduation_downgrade"),
    ("GPA 8.5 và bị cảnh cáo thì có bị hạ bằng tốt nghiệp không ạ?", "graduation_downgrade"),
    ("Đrl 100, gpa 8.2 thì có được học bổng không ạ?", "scholarship"),
]


@pytest.mark.parametrize("question", NEGATIVES)
def test_khong_kich_hoat_khi_thieu_du_kien(question):
    assert detect_calculation_intent(question) is None


@pytest.mark.parametrize("question,rule_type", POSITIVES)
def test_van_kich_hoat_khi_co_du_kien(question, rule_type):
    intent = detect_calculation_intent(question)
    assert intent and intent["rule_type"] == rule_type
