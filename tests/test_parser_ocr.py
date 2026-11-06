"""Parser: PDF scan phải dùng kết quả OCR hoặc báo lỗi rõ ràng, không được âm thầm bỏ qua.

Dùng PDF thật trong data/raw: QĐ1276 (1 trang scan) và thông báo hạ bậc (có lớp chữ).
"""

import json
import logging
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.data_pipeline.parser import ScannedPdfError, parse_pdf, process_all_pdfs

RAW = PROJECT_ROOT / "data" / "raw"
SCANNED = RAW / "QĐ1276_Sửa đổi, bổ sung QĐ số 1830.pdf"
TEXT_PDF = RAW / "thongbao_phuong an ha bac tot nghiep_VE.pdf"
CONFIG = str(PROJECT_ROOT / "configs" / "config.yaml")
OCR_TEXT = (
    "QUYẾT ĐỊNH\nSửa đổi, bổ sung một số điều của Quy chế tổ chức và quản lý đào tạo trình độ đại học\n"
    "Điều 1. Sửa đổi, bổ sung một số điều như sau:\n"
    "2. Sửa đổi điều kiện xét công nhận tốt nghiệp tại khoản 2 Điều 31 thành có chứng chỉ giáo dục quốc phòng "
    "và hoàn thành các môn học giáo dục thể chất theo quy định của Trường.\n"
)


class TestParserOcr(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        logging.disable(logging.CRITICAL)

    @classmethod
    def tearDownClass(cls):
        logging.disable(logging.NOTSET)

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.raw = self.tmp / "raw"
        self.ocr = self.tmp / "ocr"
        self.raw.mkdir()
        self.ocr.mkdir()
        shutil.copy(SCANNED, self.raw / SCANNED.name)
        shutil.copy(TEXT_PDF, self.raw / TEXT_PDF.name)
        self.out = self.tmp / "chunks.json"

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _write_ocr(self, text=OCR_TEXT, conf=90.0, **extra):
        page = {"page": 1, "text": text, "mean_conf": conf, **extra}
        payload = {"source": SCANNED.name, "engine": "test", "pages": [page]}
        (self.ocr / f"{SCANNED.stem}.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

    def test_scanned_without_ocr_raises(self):
        with self.assertRaises(ScannedPdfError) as ctx:
            parse_pdf(str(self.raw / SCANNED.name), ocr_dir=self.ocr)
        self.assertEqual(ctx.exception.missing_pages, [1])
        self.assertIn("05_ocr_scanned_pdfs", str(ctx.exception))

    def test_scanned_with_ocr_uses_sidecar(self):
        self._write_ocr()
        text = parse_pdf(str(self.raw / SCANNED.name), ocr_dir=self.ocr)
        self.assertIn("hoàn thành các môn học giáo dục thể chất", text)

    def test_low_confidence_page_is_skipped_and_reported(self):
        self._write_ocr(conf=55.0)
        chunks = process_all_pdfs(str(self.raw), str(self.out), CONFIG, ocr_dir=str(self.ocr), allow_missing=True)
        # trang OCR kém không vào kho; PDF scan này không còn trang nào nên bị coi là lỗi, không phải thành công im lặng
        self.assertEqual({c["source"] for c in chunks}, {TEXT_PDF.name})
        report = json.loads((self.tmp / "ocr_skipped_pages.json").read_text(encoding="utf-8"))
        self.assertEqual(report, [{"source": SCANNED.name, "page": 1, "mean_conf": 55.0}])

    def test_low_confidence_page_stops_pipeline_by_default(self):
        self._write_ocr(conf=55.0)
        with self.assertRaises(RuntimeError):
            process_all_pdfs(str(self.raw), str(self.out), CONFIG, ocr_dir=str(self.ocr))
        self.assertFalse(self.out.exists())

    def test_verified_page_bypasses_confidence_threshold(self):
        self._write_ocr(conf=55.0, verified=True)
        text = parse_pdf(str(self.raw / SCANNED.name), ocr_dir=self.ocr)
        self.assertIn("giáo dục thể chất", text)

    def test_threshold_is_configurable(self):
        self._write_ocr(conf=55.0)
        text = parse_pdf(str(self.raw / SCANNED.name), ocr_dir=self.ocr, min_ocr_conf=50.0)
        self.assertIn("giáo dục thể chất", text)

    def test_page_missing_from_ocr_file_is_an_error(self):
        """File OCR có nhưng thiếu trang: phải báo lỗi, không được coi là trang trống."""
        payload = {"source": SCANNED.name, "pages": [{"page": 7, "text": OCR_TEXT, "mean_conf": 95.0}]}
        (self.ocr / f"{SCANNED.stem}.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        with self.assertRaises(ScannedPdfError):
            parse_pdf(str(self.raw / SCANNED.name), ocr_dir=self.ocr)

    def test_blank_page_after_ocr_is_fine(self):
        self._write_ocr(text="", conf=0.0)
        with self.assertRaises(RuntimeError):      # PDF không còn chữ nào: lỗi ở cấp pipeline
            process_all_pdfs(str(self.raw), str(self.out), CONFIG, ocr_dir=str(self.ocr))

    def test_text_pdf_does_not_need_ocr(self):
        text = parse_pdf(str(self.raw / TEXT_PDF.name), ocr_dir=self.ocr)
        self.assertIn("5%", text)

    def test_pipeline_stops_and_does_not_write_when_ocr_missing(self):
        with self.assertRaises(RuntimeError) as ctx:
            process_all_pdfs(str(self.raw), str(self.out), CONFIG, ocr_dir=str(self.ocr))
        self.assertIn(SCANNED.name, str(ctx.exception))
        self.assertFalse(self.out.exists())

    def test_allow_missing_writes_text_pdfs_only(self):
        chunks = process_all_pdfs(str(self.raw), str(self.out), CONFIG, ocr_dir=str(self.ocr), allow_missing=True)
        self.assertTrue(self.out.exists())
        self.assertEqual({c["source"] for c in chunks}, {TEXT_PDF.name})

    def test_pipeline_with_ocr_marks_chunks(self):
        self._write_ocr()
        chunks = process_all_pdfs(str(self.raw), str(self.out), CONFIG, ocr_dir=str(self.ocr))
        ocr_chunks = [c for c in chunks if c["source"] == SCANNED.name]
        self.assertTrue(ocr_chunks)
        self.assertTrue(all(c["metadata"].get("text_source") == "ocr" for c in ocr_chunks))
        self.assertTrue(all("text_source" not in c["metadata"] for c in chunks if c["source"] == TEXT_PDF.name))

    def test_override_replaces_text_layer(self):
        """Trang có lớp chữ nhưng bảng bị trích sai: bản ghi "override" thay cho lớp chữ."""
        payload = {"source": TEXT_PDF.name, "engine": "thủ công",
                   "pages": [{"page": 1, "text": "Bảng viết lại: vi phạm lần 1 bị nhắc nhở.", "override": True}]}
        (self.ocr / f"{TEXT_PDF.stem}.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        text = parse_pdf(str(self.raw / TEXT_PDF.name), ocr_dir=self.ocr)
        self.assertIn("vi phạm lần 1 bị nhắc nhở", text)
        self.assertNotIn("5%", text)

    def test_text_pdf_chunks_unchanged_by_ocr_support(self):
        """Chunk của PDF có chữ phải giống hệt chunks.json đang dùng (gold_chunk_ids của QA dựa vào id này)."""
        (self.raw / SCANNED.name).unlink()
        chunks = process_all_pdfs(str(self.raw), str(self.out), CONFIG, ocr_dir=str(self.ocr))
        current = json.loads((PROJECT_ROOT / "data" / "processed" / "chunks.json").read_text(encoding="utf-8"))
        expected = {c["chunk_id"]: c["text"] for c in current if c["source"] == TEXT_PDF.name}
        self.assertEqual({c["chunk_id"]: c["text"] for c in chunks}, expected)


if __name__ == "__main__":
    unittest.main()
