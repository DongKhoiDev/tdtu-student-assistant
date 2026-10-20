"""Unit tests cho scripts/audit_qa_labels.py (không cần dữ liệu thật)."""

import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from scripts.audit_qa_labels import (
    Reference,
    check_answer,
    check_rule_conflicts,
    cited_articles,
    extract_numbers,
    is_grounded,
)

RULES = {
    "academic_warning": {"semester_gpa_thresholds": {"a": 2.0, "b": 2.5, "c": 3.0}},
    "graduation": {
        "reference": "2021_Quy chế tổ chức và quản lý đào tạo.pdf, Điều 31 (Bảng 4)",
        "downgrade_conditions": {"max_retake_credit_percent": 5.0, "safe_penalties": ["khiển trách"]},
        "classification": [{"name": "Giỏi", "gpa10_min": 8.0, "gpa10_max": 8.99}],
    },
}
DOC = "2021_Quy chế tổ chức và quản lý đào tạo.pdf"
CHUNKS = [
    {
        "chunk_id": "qc_dieu17",
        "source": DOC,
        "text": "Điều 17. Cảnh báo kết quả học tập. điểm trung bình chung học kỳ đạt dưới 2,00 đối với "
                "học kỳ đầu; đạt dưới 2,50 đối với các học kỳ tiếp theo hoặc dưới 3,00 đối với 2 học kỳ liên tiếp.",
        "metadata": {"article": "Điều 17. Cảnh báo kết quả học tập"},
    },
    {
        "chunk_id": "qc_dieu31",
        "source": DOC,
        "text": "Điều 31. Hạng tốt nghiệp bị giảm một bậc nếu bị kỷ luật từ mức cảnh cáo trở lên hoặc "
                "học lại vượt quá 5% tổng số tín chỉ. Giỏi từ 8,00 đến cận 9,00.",
        "metadata": {"article": "Điều 31. Công nhận tốt nghiệp"},
    },
]


def _row(answer, article="Điều 17", gold=("qc_dieu17",), category="hoc_vu"):
    return {"id": "q1", "category": category, "question": "?", "answer": answer,
            "source": DOC, "article": article, "gold_chunk_ids": list(gold)}


class TestExtraction(unittest.TestCase):

    def test_numbers_skip_structure_years_and_quoted_names(self):
        text = ("Theo Điều 17 văn bản '2021_Quy chế 2025 - 2026.pdf', năm 2024: dưới 2,50; "
                "vượt quá 5% tổng 140 tín chỉ; khoản 3; 1. mục đầu")
        self.assertEqual(extract_numbers(text), [2.5, 5.0, 140.0])

    def test_cited_articles_ignore_quoted_doc_names(self):
        self.assertEqual(cited_articles("Theo Điều 9 của văn bản 'Điều 99 giả.pdf'"), {"9"})

    def test_upper_bound_equivalence(self):
        doc = {90.0, 9.0}
        self.assertTrue(is_grounded(89.0, doc))   # "đến dưới 90"
        self.assertTrue(is_grounded(8.99, doc))   # "đến cận 9,00"
        self.assertFalse(is_grounded(1.2, doc))


class TestChecks(unittest.TestCase):

    def setUp(self):
        self.ref = Reference(CHUNKS, RULES)

    def checks(self, row):
        return {i.check for i in check_answer(row, self.ref)}

    def test_correct_answer_has_no_issue(self):
        ok = ("Theo Điều 17, sinh viên bị cảnh báo khi điểm trung bình chung học kỳ dưới 2,00 ở học kỳ đầu, "
              "dưới 2,50 ở các học kỳ tiếp theo hoặc dưới 3,00 với 2 học kỳ liên tiếp.")
        self.assertEqual(self.checks(_row(ok)), set())

    def test_wrong_warning_thresholds_flagged(self):
        bad = "Theo Điều 17, bị cảnh báo khi điểm trung bình học kỳ dưới 1,00 ở học kỳ đầu hoặc dưới 1,20 các học kỳ sau."
        found = self.checks(_row(bad))
        self.assertIn("rule_conflict", found)
        self.assertIn("ungrounded_number", found)

    def test_wrong_downgrade_article_flagged(self):
        bad = "Theo Điều 28: hạng tốt nghiệp bị giảm một bậc nếu học lại vượt quá 5% tổng số tín chỉ."
        found = self.checks(_row(bad, article="Điều 31", gold=("qc_dieu31",)))
        self.assertIn("rule_conflict", found)
        self.assertIn("citation_mismatch", found)
        self.assertIn("article_not_in_doc", found)

    def test_downgrade_wrong_percent(self):
        issues = check_rule_conflicts("Theo Điều 31, bị hạ một bậc nếu học lại vượt quá 10% tín chỉ.", RULES)
        self.assertTrue(any("10.0" in i.detail for i in issues), [i.detail for i in issues])

    def test_refusal_mismatch(self):
        refusal = "Xin lỗi, tôi không tìm thấy thông tin này trong quy chế."
        self.assertIn("refusal_mismatch", self.checks(_row(refusal, category="hoc_vu")))
        self.assertEqual(self.checks(_row(refusal, category="out_of_domain")), set())


if __name__ == "__main__":
    unittest.main()
