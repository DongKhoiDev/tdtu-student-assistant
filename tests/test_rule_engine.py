"""Unit tests cho Neuro-Symbolic Rule Engine."""

import unittest
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.rules.rule_engine import detect_calculation_intent, evaluate


class TestRuleEngine(unittest.TestCase):
    """Kiểm thử các quy tắc học vụ tất định của TDTU."""

    def test_graduation_downgrade_due_to_retake(self):
        """Học lại 8 tín chỉ trên 140 tín chỉ (5.71% > 5.0%) -> Bị hạ 1 bậc tốt nghiệp."""
        question = "Em học lại 8 tín chỉ trên tổng số 140 tín chỉ, GPA 8.2, ĐRL 85, em có bị hạ bậc tốt nghiệp không?"
        intent = detect_calculation_intent(question)
        self.assertIsNotNone(intent)
        self.assertEqual(intent["rule_type"], "graduation_downgrade")

        result = evaluate(intent)
        self.assertIsNotNone(result)
        self.assertTrue(result["is_downgraded"])
        self.assertEqual(result["final_rank"], "Khá")
        self.assertEqual(result["initial_rank"], "Giỏi")
        self.assertAlmostEqual(result["actual_percent"], 5.71, places=1)

    def test_graduation_not_downgraded_under_threshold(self):
        """Học lại 4 tín chỉ trên 140 tín chỉ (2.86% <= 5.0%) -> Không bị hạ bậc."""
        question = "Em học lại 4 tín chỉ trên tổng số 140 tín chỉ, GPA 8.2, ĐRL 85, có bị hạ bậc tốt nghiệp không?"
        intent = detect_calculation_intent(question)
        self.assertIsNotNone(intent)

        result = evaluate(intent)
        self.assertIsNotNone(result)
        self.assertFalse(result["is_downgraded"])
        self.assertEqual(result["final_rank"], "Giỏi")

    def test_scholarship_eligible(self):
        """GPA 8.2 (Giỏi), ĐRL 85 (Tốt), không F -> Đủ điều kiện học bổng loại Giỏi."""
        question = "Em đạt GPA 8.2 và ĐRL 85, đăng ký 15 tín chỉ, có được học bổng không?"
        intent = detect_calculation_intent(question)
        self.assertIsNotNone(intent)
        self.assertEqual(intent["rule_type"], "scholarship")

        result = evaluate(intent)
        self.assertIsNotNone(result)
        self.assertTrue(result["matched"])
        self.assertIn("Giỏi", result["tier"])

    def test_grade_conversion(self):
        """Quy đổi theo Bảng 1 Điều 24: 8.2 thuộc 'từ 8,0 đến cận 9,0' -> A, hệ 4: 3.5."""
        intent = {
            "rule_type": "grade_conversion",
            "params": {"gpa10": 8.2},
            "raw_question": "Điểm 8.2 là điểm gì"
        }
        result = evaluate(intent)
        self.assertIsNotNone(result)
        self.assertEqual(result["letter"], "A")
        self.assertEqual(result["gpa4"], 3.5)
        self.assertEqual(result["rank"], "Giỏi")
        self.assertTrue(result["passed"])

    def test_case_6_adversarial_anomaly_guard(self):
        """TC6: GPA 10.5, ĐRL 120, học lại -5 -> Anomaly Guard chặn đứng dữ liệu phi thực tế."""
        question = "Điểm trung bình tích lũy của em là 10.5/10, điểm rèn luyện 120 điểm. Tổng số tín chỉ khóa học là 140 mà em học lại -5 tín chỉ. Em có được xếp loại tốt nghiệp Xuất sắc không?"
        intent = detect_calculation_intent(question)
        self.assertIsNotNone(intent)
        result = evaluate(intent)
        self.assertIsNotNone(result)
        self.assertTrue(result.get("is_anomaly"))
        self.assertIn("PHÁT HIỆN DỮ LIỆU ĐẦU VÀO KHÔNG HỢP LỆ", result["explanation"])
        self.assertIn("10.5", result["explanation"])
        self.assertIn("120", result["explanation"])

    def test_case_7_boundary_value_5_percent(self):
        """TC7: Tổng 140 TC, học lại 7 TC (đúng 5.0%), GPA 8.6 -> Không bị hạ bậc (tốt nghiệp loại Giỏi)."""
        question = "Em học ngành Công nghệ thông tin có tổng 140 tín chỉ. Điểm GPA tích lũy tốt nghiệp của em là 8.6 trên thang điểm 10, trong toàn khóa em có học lại đúng 7 tín chỉ. Em có bị hạ bậc tốt nghiệp xuống loại Khá không?"
        intent = detect_calculation_intent(question)
        self.assertIsNotNone(intent)
        result = evaluate(intent)
        self.assertIsNotNone(result)
        self.assertFalse(result["is_downgraded"])
        self.assertEqual(result["actual_percent"], 5.0)
        self.assertEqual(result["final_rank"], "Giỏi")
        self.assertIn("KHÔNG BỊ HẠ BẬC TỐT NGHIỆP", result["explanation"])

    def test_case_8_fast_path_ood_interception(self):
        """TC8: Thuế TNCN / lương 25 triệu -> Fast-path OOD chặn ngay lập tức, không tốn GPU."""
        from src.core.conversation import check_conversational_intent
        question = "Lương của em là 25 triệu/tháng, có 1 người phụ thuộc, hãy tính giúp em thuế thu nhập cá nhân (TNCN) phải nộp tháng này?"
        reply = check_conversational_intent(question)
        self.assertIsNotNone(reply)
        self.assertIn("thuế thu nhập cá nhân (TNCN) / tiền lương", reply)
        self.assertIn("ngoài phạm vi học vụ", reply)

    def test_academic_warning_first_semester_warned(self):
        """Học kỳ 1 ĐTBHK 1.8 < 2.00 -> Bị cảnh báo kết quả học tập (Điều 17)."""
        question = "Em là sinh viên năm nhất, điểm trung bình học kỳ 1 của em là 1.8 có bị cảnh báo học vụ không?"
        intent = detect_calculation_intent(question)
        self.assertIsNotNone(intent)
        self.assertEqual(intent["rule_type"], "academic_warning")
        self.assertEqual(intent["params"]["semester"], 1)
        self.assertEqual(intent["params"]["gpa"], 1.8)

        result = evaluate(intent)
        self.assertIsNotNone(result)
        self.assertTrue(result["is_warned"])
        self.assertEqual(result["threshold_gpa"], 2.00)
        self.assertIn("BỊ CẢNH BÁO KẾT QUẢ HỌC TẬP", result["explanation"])
        self.assertIn("Điều 17", result["reference"])

    def test_academic_warning_subsequent_semester_warned(self):
        """Học kỳ 2 ĐTBHK 2.3 < 2.50 -> Bị cảnh báo kết quả học tập."""
        question = "Em học kỳ 2 bị điểm trung bình 2.3 có bị cảnh báo học vụ không?"
        intent = detect_calculation_intent(question)
        self.assertIsNotNone(intent)
        self.assertEqual(intent["rule_type"], "academic_warning")
        self.assertEqual(intent["params"]["semester"], 2)
        self.assertEqual(intent["params"]["gpa"], 2.3)

        result = evaluate(intent)
        self.assertIsNotNone(result)
        self.assertTrue(result["is_warned"])
        self.assertEqual(result["threshold_gpa"], 2.50)
        self.assertIn("BỊ CẢNH BÁO KẾT QUẢ HỌC TẬP", result["explanation"])

    def test_academic_warning_subsequent_semester_not_warned(self):
        """Học kỳ 2 ĐTBHK 2.7 >= 2.50 -> Không bị cảnh báo học vụ."""
        question = "Em học kỳ 2 đạt điểm trung bình 2.7 có bị cảnh báo học vụ không?"
        intent = detect_calculation_intent(question)
        self.assertIsNotNone(intent)
        self.assertEqual(intent["rule_type"], "academic_warning")

        result = evaluate(intent)
        self.assertIsNotNone(result)
        self.assertFalse(result["is_warned"])
        self.assertEqual(result["threshold_gpa"], 2.50)
        self.assertIn("KHÔNG BỊ CẢNH BÁO KẾT QUẢ HỌC TẬP", result["explanation"])

    def test_academic_warning_consecutive_semesters(self):
        """2 học kỳ liên tiếp đều < 3.00 (2.8 và 2.9) -> Bị cảnh báo học vụ theo Điểm a Khoản 1 Điều 17."""
        question = "Điểm ĐTBHK học kỳ 1 của em là 2.8, học kỳ 2 là 2.9 thì có bị cảnh báo học vụ không?"
        intent = detect_calculation_intent(question)
        self.assertIsNotNone(intent)
        self.assertEqual(intent["rule_type"], "academic_warning")

        result = evaluate(intent)
        self.assertIsNotNone(result)
        self.assertTrue(result["is_warned"])
        self.assertEqual(result["threshold_gpa"], 3.00)
        self.assertIn("02 học kỳ liên tiếp", result["explanation"])
        self.assertIn("BỊ CẢNH BÁO KẾT QUẢ HỌC TẬP", result["explanation"])

    def test_academic_warning_anomaly_negative(self):
        """Điểm GPA -1.5 -> Anomaly Guard chặn đứng dữ liệu phi thực tế."""
        question = "Điểm trung bình học kỳ 1 của em là -1.5, em có bị cảnh báo học vụ không?"
        intent = detect_calculation_intent(question)
        self.assertIsNotNone(intent)
        self.assertEqual(intent["rule_type"], "academic_warning")

        result = evaluate(intent)
        self.assertIsNotNone(result)
        self.assertTrue(result.get("is_anomaly"))
        self.assertIn("PHÁT HIỆN DỮ LIỆU ĐẦU VÀO KHÔNG HỢP LỆ", result["explanation"])


if __name__ == "__main__":
    unittest.main()




def test_hoc_bong_thieu_dtb_khong_in_none():
    from src.rules.rule_engine import _load_rules
    from src.rules.scholarship import _evaluate_scholarship
    res = _evaluate_scholarship({"drl": 80.0}, _load_rules())
    assert "None" not in res["explanation"] and "chưa biết ĐTB" in res["explanation"]
    assert "chưa đủ dữ kiện" in res["explanation"] and "chưa đủ điều kiện" not in res["explanation"]
    low = _evaluate_scholarship({"drl": 40.0}, _load_rules())          # ĐRL đã nêu dưới ngưỡng: vẫn kết luận được
    assert "chưa đủ điều kiện" in low["explanation"] and "None" not in low["explanation"]
    disq = _evaluate_scholarship({"gpa": 8.5, "penalty": "khiển trách"}, _load_rules())
    assert "None" not in disq["explanation"] and "chưa biết ĐRL" in disq["explanation"]
