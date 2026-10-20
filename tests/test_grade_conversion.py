"""Thang quy đổi điểm (Rule Engine) phải khớp Bảng 1 Điều 24 Quy chế tổ chức và quản lý đào tạo 2021.

Bảng 1 được đọc trực tiếp từ data/processed/chunks.json để test tự phát hiện khi
academic_rules.yaml lệch khỏi văn bản gốc.
"""

import json
import re
import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.backend.rule_engine import _load_rules as load_rules, evaluate
from src.backend.rule_guard import check_boolean_verdict

TABLE1_CHUNK = "2021_Quy_ch_t_ch_c_v_qu_n_l_o_t_o_dieu24_khoan1"


def _convert(score):
    return evaluate({"rule_type": "grade_conversion", "params": {"gpa10": score}, "raw_question": ""})


def _table1_rows():
    """Các dòng 'từ X đến (cận) Y <chữ> <hệ 4>' của Bảng 1 trong chunk gốc."""
    chunks = json.loads((PROJECT_ROOT / "data" / "processed" / "chunks.json").read_text(encoding="utf-8"))
    text = next(c["text"] for c in chunks if c["chunk_id"] == TABLE1_CHUNK)
    text = re.sub(r"\s+", " ", text)
    rows = re.findall(r"từ (\d+,\d) đến (?:cận )?(\d+,\d) ([A-F]\+?) (\d(?:\.\d)?)", text)
    return [(float(lo.replace(",", ".")), float(hi.replace(",", ".")), letter, float(g4)) for lo, hi, letter, g4 in rows]


class TestScaleMatchesTable1(unittest.TestCase):

    def test_yaml_scale_equals_table1(self):
        table = _table1_rows()
        self.assertEqual(len(table), 8, table)
        scale = load_rules()["grade_conversion"]["scale"]
        got = sorted((e["gpa10_min"], e["gpa10_max"], e["letter"], e["gpa4"]) for e in scale)
        self.assertEqual(got, sorted(table))

    def test_scale_covers_0_to_10_without_gaps(self):
        scale = sorted(load_rules()["grade_conversion"]["scale"], key=lambda e: e["gpa10_min"])
        self.assertEqual(scale[0]["gpa10_min"], 0.0)
        self.assertEqual(scale[-1]["gpa10_max"], 10.0)
        for lower, upper in zip(scale, scale[1:]):
            self.assertEqual(lower["gpa10_max"], upper["gpa10_min"])

    def test_pass_mark_is_5(self):
        for e in load_rules()["grade_conversion"]["scale"]:
            self.assertEqual(e["passed"], e["gpa10_min"] >= 5.0, e)


class TestConversion(unittest.TestCase):

    def test_boundaries(self):
        cases = {
            10.0: ("A+", 4.0), 9.0: ("A+", 4.0), 8.9: ("A", 3.5), 8.0: ("A", 3.5),
            7.9: ("B", 3.0), 7.0: ("B", 3.0), 6.0: ("C+", 2.5), 5.9: ("C", 2.0),
            5.0: ("C", 2.0), 4.9: ("D+", 1.5), 4.0: ("D+", 1.5), 3.0: ("D", 1.0),
            2.9: ("F", 0.0), 0.0: ("F", 0.0),
        }
        for score, (letter, gpa4) in cases.items():
            with self.subTest(score=score):
                r = _convert(score)
                self.assertEqual((r["letter"], r["gpa4"]), (letter, gpa4))

    def test_pass_fail(self):
        self.assertTrue(_convert(5.0)["passed"])
        self.assertFalse(_convert(4.9)["passed"])
        self.assertIn("Không đạt", _convert(4.9)["explanation"])

    def test_rounds_half_up_to_one_decimal(self):
        r = _convert(8.95)        # làm tròn 9,0 -> A+ (không rơi vào khe giữa 8,9 và 9,0)
        self.assertEqual((r["gpa10"], r["letter"]), (9.0, "A+"))
        self.assertEqual(_convert(4.95)["letter"], "C")   # 5,0 -> đạt
        self.assertEqual(_convert(4.94)["letter"], "D+")

    def test_out_of_range_is_anomaly(self):
        r = _convert(10.5)
        self.assertTrue(r["is_anomaly"])
        self.assertNotIn("letter", r)


class TestGuardLetterMatch(unittest.TestCase):

    def test_a_plus_is_not_a(self):
        fact = _convert(8.2)  # A
        ok, _ = check_boolean_verdict("Điểm 8.2 tương ứng điểm chữ A+.", fact)
        self.assertFalse(ok)
        ok, _ = check_boolean_verdict("Điểm 8.2 tương ứng điểm chữ A, hệ 4 là 3.5.", fact)
        self.assertTrue(ok)


if __name__ == "__main__":
    unittest.main()
