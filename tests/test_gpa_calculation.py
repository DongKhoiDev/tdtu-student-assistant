"""Tính ĐTBHK (Khoản 4 Điều 27) và xếp loại học lực (Bảng 3 Điều 26) của Rule Engine.

Bảng 3 được đọc trực tiếp từ data/processed/chunks.json để phát hiện khi academic_rules.yaml lệch văn bản gốc.
"""

import json
import re
import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.backend.rule_engine import _load_rules as load_rules, detect_calculation_intent, evaluate
from src.backend.rule_guard import check_boolean_verdict

TABLE3_CHUNK = "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu26_khoan3"


def _gpa(*courses):
    """courses: (tín chỉ, điểm) với điểm là số hoặc chữ."""
    params = {"courses": [{"course": f"Môn {i}", "credits": tc, "grade": str(g)} for i, (tc, g) in enumerate(courses, 1)]}
    return evaluate({"rule_type": "gpa_calculation", "params": params, "raw_question": ""})


class TestTable3MatchesSource(unittest.TestCase):

    def test_yaml_tiers_equal_table3(self):
        chunks = json.loads((PROJECT_ROOT / "data" / "processed" / "chunks.json").read_text(encoding="utf-8"))
        text = re.sub(r"\s+", " ", next(c["text"] for c in chunks if c["chunk_id"] == TABLE3_CHUNK))
        rows = re.findall(r"\d (Xuất sắc|Giỏi|Khá|Trung bình khá|Trung bình|Yếu) Từ (\d+,\d+) đến (?:cận )?(\d+,\d+)", text)
        expected = {name: (float(lo.replace(",", ".")), float(hi.replace(",", "."))) for name, lo, hi in rows}
        kem = re.search(r"Kém Dưới (\d+,\d+)", text)
        expected["Kém"] = (0.0, float(kem.group(1).replace(",", ".")))
        tiers = {t["name"]: (t["min"], t["max"]) for t in load_rules()["academic_classification"]["tiers"]}
        self.assertEqual(len(expected), 7, expected)
        self.assertEqual(tiers, expected)


class TestExactNumericGrades(unittest.TestCase):

    def test_weighted_average_and_rank(self):
        r = _gpa((3, 8.5), (2, 7), (3, 9))          # 66,5 / 8 = 8,3125
        self.assertEqual(r["gpa_10"], 8.31)
        self.assertEqual(r["rank_10"], "Giỏi")
        self.assertTrue(r["rank_determined"])
        self.assertEqual(r["gpa4_ref"], 3.56)        # (3×3,5 + 2×3,0 + 3×4)/8

    def test_rounds_half_up_two_decimals(self):
        r = _gpa((4, 8.0), (3, 8.0), (1, 8.2))       # 64,2 / 8 = 8,025 → 8,03
        self.assertEqual(r["gpa_10"], 8.03)

    def test_all_table3_tiers(self):
        cases = {9.5: "Xuất sắc", 8.0: "Giỏi", 7.9: "Khá", 6.5: "Trung bình khá",
                 5.0: "Trung bình", 4.5: "Yếu", 3.5: "Kém", 10: "Xuất sắc"}
        for score, rank in cases.items():
            with self.subTest(score=score):
                self.assertEqual(_gpa((3, score))["rank_10"], rank)

    def test_warning_thresholds_from_rules(self):
        self.assertTrue(_gpa((3, 1.5))["is_warned"])
        self.assertFalse(_gpa((3, 2.5))["is_warned"])
        r = _gpa((3, 2.2))                            # giữa 2,00 và 2,50: tùy học kỳ đầu hay sau
        self.assertTrue(r["is_warned"])
        self.assertIn("học kỳ đầu", r["explanation"])

    def test_out_of_range_score_is_anomaly(self):
        self.assertTrue(_gpa((3, 11), (2, 8))["is_anomaly"])


class TestLetterGrades(unittest.TestCase):

    def test_letters_give_a_range_not_a_point(self):
        r = _gpa((3, "A"), (2, "B"), (3, "A+"))
        self.assertIsNone(r["gpa_10"])
        self.assertEqual(r["gpa_10_range"], [8.13, 9.06])   # [65/8, 72,5/8]
        self.assertFalse(r["rank_determined"])
        self.assertEqual(r["rank_10"], "Giỏi/Xuất sắc")
        self.assertIn("chưa xác định chính xác", r["explanation"])

    def test_letters_within_one_tier_are_determined(self):
        r = _gpa((3, "A"), (3, "A"))
        self.assertEqual(r["gpa_10_range"], [8.0, 8.9])
        self.assertEqual(r["rank_10"], "Giỏi")
        self.assertTrue(r["rank_determined"])

    def test_old_scale_letter_b_plus_is_rejected(self):
        r = _gpa((3, "B+"), (3, 8.0))
        self.assertEqual(r["total_credits"], 3)
        self.assertIn("không có trong Bảng 1", r["explanation"])

    def test_special_grades(self):
        r = _gpa((3, "V"), (3, 8.0))                 # V tính như 0
        self.assertEqual(r["gpa_10"], 4.0)
        r = _gpa((3, "R"), (3, 8.0))                 # R không tính vào ĐTB
        self.assertEqual((r["gpa_10"], r["total_credits"]), (8.0, 3))


class TestPipelineIntegration(unittest.TestCase):

    def test_question_with_letters(self):
        q = "Em học Toán 3 tín điểm A, Lý 2 tín điểm B, Hóa 3 tín điểm A+, tính điểm trung bình học kỳ giúp em"
        r = evaluate(detect_calculation_intent(q))
        self.assertEqual(r["rank_10"], "Giỏi/Xuất sắc")

    def test_guard_accepts_either_rank_when_undetermined(self):
        r = _gpa((3, "A"), (2, "B"), (3, "A+"))
        ok, _ = check_boolean_verdict("ĐTBHK của em trong khoảng 8,13 đến 9,06, xếp loại Giỏi hoặc Xuất sắc.", r)
        self.assertTrue(ok)
        ok, _ = check_boolean_verdict("ĐTBHK của em xếp loại Khá.", r)
        self.assertFalse(ok)


if __name__ == "__main__":
    unittest.main()
