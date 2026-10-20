"""Unit tests cho scripts/apply_qa_corrections.py (chạy trên thư mục tạm, không đụng dữ liệu thật)."""

import csv
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from scripts.apply_qa_corrections import main

OLD = "Theo Điều 9: điểm mới thay thế điểm cũ."
NEW = "Theo Khoản 2 Điều 15: điểm cao nhất là kết quả chính thức."


def _q(qid, answer=OLD, article="Điều 15"):
    return {"id": qid, "category": "hoc_vu", "question": "?", "answer": answer,
            "source": "QC.pdf", "article": article, "gold_chunk_ids": ["old"]}


class TestApplyCorrections(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.qa = Path(self.tmp.name)
        (self.qa / "audit").mkdir()
        self._jsonl("tdtu_student_qa_1500.jsonl", [_q("q1"), _q("q2"), _q("q3", answer="Khác")])
        self._jsonl("train.jsonl", [_q("q1"), _q("q3", answer="Khác")])
        self._jsonl("test_manual.jsonl", [_q("q2")])

    def tearDown(self):
        self.tmp.cleanup()

    def _jsonl(self, name, rows):
        with open(self.qa / name, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")

    def _read(self, name):
        with open(self.qa / name, encoding="utf-8") as f:
            return [json.loads(line) for line in f]

    def _csv(self, rows):
        path = self.qa / "audit" / "corrections_draft.csv"
        fields = ["group_id", "old_answer", "corrected_answer", "article_suggest", "source_suggest",
                  "gold_chunk_ids_suggest", "review_status", "question_ids"]
        with open(path, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            for r in rows:
                w.writerow({k: r.get(k, "") for k in fields})
        return path

    def _run(self, *extra):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["--qa-dir", str(self.qa), "--csv", str(self.qa / "audit" / "corrections_draft.csv"), *extra])
        return code, buf.getvalue()

    def test_blank_status_changes_nothing(self):
        self._csv([{"group_id": "A1", "old_answer": OLD, "corrected_answer": NEW, "question_ids": "q1;q2"}])
        code, out = self._run("--apply")
        self.assertEqual(code, 0)
        self.assertIn("Không có dòng nào được duyệt", out)
        self.assertEqual(self._read("train.jsonl")[0]["answer"], OLD)
        self.assertFalse((self.qa / "backup").exists())

    def test_dry_run_writes_nothing(self):
        self._csv([{"group_id": "A1", "old_answer": OLD, "corrected_answer": NEW, "review_status": "ok",
                    "question_ids": "q1;q2"}])
        code, out = self._run()
        self.assertEqual(code, 0)
        self.assertIn("Chạy thử", out)
        self.assertEqual(self._read("train.jsonl")[0]["answer"], OLD)

    def test_apply_updates_all_splits_and_keeps_backup(self):
        self._csv([{"group_id": "A1", "old_answer": OLD, "corrected_answer": NEW, "review_status": "OK",
                    "gold_chunk_ids_suggest": "c1;c2", "question_ids": "q1;q2"}])
        code, _ = self._run("--apply")
        self.assertEqual(code, 0)
        self.assertEqual(self._read("train.jsonl")[0]["answer"], NEW)
        self.assertEqual(self._read("train.jsonl")[0]["gold_chunk_ids"], ["c1", "c2"])
        self.assertEqual(self._read("test_manual.jsonl")[0]["answer"], NEW)
        self.assertEqual(self._read("train.jsonl")[1]["answer"], "Khác")  # câu không liên quan giữ nguyên
        backups = list((self.qa / "backup").iterdir())
        self.assertEqual(len(backups), 1)
        with open(backups[0] / "train.jsonl", encoding="utf-8") as f:
            self.assertEqual(json.loads(f.readline())["answer"], OLD)
        logs = list((self.qa / "audit").glob("changelog_*.jsonl"))
        self.assertEqual(len(logs), 1)

    def test_drop_removes_questions(self):
        self._csv([{"group_id": "A1", "review_status": "bỏ", "question_ids": "q1;q2"}])
        code, _ = self._run("--apply")
        self.assertEqual(code, 0)
        self.assertEqual([r["id"] for r in self._read("tdtu_student_qa_1500.jsonl")], ["q3"])
        self.assertEqual(self._read("test_manual.jsonl"), [])

    def test_stale_csv_aborts_without_writing(self):
        self._csv([{"group_id": "A1", "old_answer": "câu trả lời khác hẳn", "corrected_answer": NEW,
                    "review_status": "ok", "question_ids": "q1"}])
        code, out = self._run("--apply")
        self.assertEqual(code, 1)
        self.assertIn("CSV đã cũ", out)
        self.assertEqual(self._read("train.jsonl")[0]["answer"], OLD)
        self.assertFalse((self.qa / "backup").exists())


if __name__ == "__main__":
    unittest.main()
