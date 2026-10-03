"""Unit tests cho Neuro-Symbolic Rule Engine."""

import unittest
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.backend.rule_engine import detect_calculation_intent, evaluate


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
        """Quy đổi điểm hệ 10 sang chữ và hệ 4 theo thang điểm TDTU (8.2 -> B+, hệ 4: 3.0)."""
        intent = {
            "rule_type": "grade_conversion",
            "params": {"gpa10": 8.2},
            "raw_question": "Điểm 8.2 là điểm gì"
        }
        result = evaluate(intent)
        self.assertIsNotNone(result)
        self.assertEqual(result["letter"], "B+")
        self.assertEqual(result["gpa4"], 3.5)


if __name__ == "__main__":
    unittest.main()
