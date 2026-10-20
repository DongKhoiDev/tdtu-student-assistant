# -*- coding: utf-8 -*-
"""OCR các PDF quy chế dạng scan (không có lớp chữ) bằng Tesseract, chạy trên máy local.

Đầu ra: data/processed/ocr/<tên PDF bỏ đuôi>.json, đúng định dạng src/data_pipeline/parser.py đọc:
    {"source": "<tên PDF>", "engine": "...", "created": "...",
     "pages": [{"page": 1, "text": "...", "mean_conf": 91.2, "rotation": 90}, ...]}

Chỉ OCR những trang parser coi là "scan" (ít chữ VÀ có ảnh nhúng), nên chạy lại nhiều lần vẫn an toàn.
Trang có độ tin cậy trung bình thấp được liệt kê cuối báo cáo: cần mở PDF đối chiếu tay.

Cài đặt (một lần):
    winget install --id UB-Mannheim.TesseractOCR -e
    pip install pytesseract pymupdf
    # gói tiếng Việt (tessdata_best): đặt vie.traineddata + osd.traineddata vào tools/tessdata/

Chạy:
    python scripts/ocr_scanned_pdfs.py                      # mọi PDF scan trong data/raw
    python scripts/ocr_scanned_pdfs.py --only QĐ1276        # chỉ file có tên chứa chuỗi này
    python scripts/ocr_scanned_pdfs.py --force --dpi 400    # OCR lại, độ phân giải cao hơn
    python scripts/ocr_scanned_pdfs.py --list               # chỉ liệt kê, không OCR
"""

from __future__ import annotations

import argparse
import datetime
import io
import json
import os
import re
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor, wait
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))   # để import src.* khi chạy trực tiếp: python scripts/ocr_scanned_pdfs.py
RAW_DIR = ROOT / "data" / "raw"
OUT_DIR = ROOT / "data" / "processed" / "ocr"
TESSDATA_DIR = ROOT / "tools" / "tessdata"
DEFAULT_LANG = "vie"
LOW_CONF = 70.0
MAX_PIXELS = 25_000_000   # một số bản scan có khổ trang gấp ~4 lần A4: render nguyên 300 DPI sẽ hết bộ nhớ

_TESSERACT_CANDIDATES = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
)


def find_tesseract() -> str:
    """Đường dẫn tesseract: biến môi trường TESSERACT_CMD, PATH, rồi các vị trí cài mặc định trên Windows."""
    for candidate in (os.environ.get("TESSERACT_CMD"), shutil.which("tesseract"), *_TESSERACT_CANDIDATES):
        if candidate and Path(candidate).exists():
            return str(candidate)
    raise SystemExit(
        "Không tìm thấy Tesseract. Cài bằng: winget install --id UB-Mannheim.TesseractOCR -e "
        "(hoặc đặt biến môi trường TESSERACT_CMD)."
    )


def _use_tessdata(tessdata: Optional[Path]) -> None:
    """Trỏ Tesseract tới thư mục dữ liệu ngôn ngữ riêng của dự án (không cần quyền ghi vào Program Files)."""
    if tessdata and Path(tessdata).is_dir():
        os.environ["TESSDATA_PREFIX"] = str(tessdata)


# --------------------------------------------------------------------------- #
# Worker (chạy trong tiến trình con: chỉ import thư viện nhẹ ở cấp module)
# --------------------------------------------------------------------------- #

def _ocr_page(args: Tuple[str, int, str, int, int, str, Optional[str], int]) -> Tuple[int, Dict]:
    try:
        return _ocr_page_unsafe(args)
    except Exception as e:   # không để một trang lỗi làm sập cả tiến trình; báo lỗi rõ ở cuối
        return args[1], {"page": args[1], "text": "", "mean_conf": 0.0, "rotation": 0,
                         "error": f"{type(e).__name__}: {str(e)[:200]}"}


def _ocr_page_unsafe(args: Tuple[str, int, str, int, int, str, Optional[str], int]) -> Tuple[int, Dict]:
    pdf_path, page_no, tesseract_cmd, dpi, psm, lang, tessdata, max_pixels = args
    os.environ["OMP_THREAD_LIMIT"] = "1"   # mỗi tiến trình 1 luồng, tránh tranh CPU giữa các trang
    import pymupdf
    import pytesseract
    from PIL import Image

    pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
    _use_tessdata(Path(tessdata) if tessdata else None)
    cfg = f"--oem 1 --psm {psm}"

    with pymupdf.open(pdf_path) as doc:
        page = doc[page_no - 1]
        scale = dpi / 72.0
        pixels = (page.rect.width * scale) * (page.rect.height * scale)
        if pixels > max_pixels:   # khổ trang quá lớn (gấp ~4 lần A4): giảm tỉ lệ để khỏi hết bộ nhớ
            scale *= (max_pixels / pixels) ** 0.5
        pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), colorspace=pymupdf.csGRAY)
        img = Image.open(io.BytesIO(pix.tobytes("png"))).convert("L")

    rotation = 0
    try:   # góc cần xoay để chữ nằm ngang (nhiều bản scan bị quay 90°)
        osd = pytesseract.image_to_osd(img, config="--psm 0 -c min_characters_to_try=20")
        rotation = int(re.search(r"Rotate: (\d+)", osd).group(1))
    except Exception:
        pass
    if rotation:
        img = img.rotate(-rotation, expand=True)   # PIL xoay ngược chiều kim đồng hồ

    data = pytesseract.image_to_data(img, lang=lang, config=cfg, output_type=pytesseract.Output.DICT)
    words, confs, lines = [], [], {}
    for i, word in enumerate(data["text"]):
        if not word.strip():
            continue
        conf = float(data["conf"][i])
        if conf >= 0:
            confs.append(conf)
        key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
        lines.setdefault(key, []).append(word)
        words.append(word)
    # ghép lại theo dòng để giữ cấu trúc "Điều N." / "1." / "a)" mà parser cần
    text = "\n".join(" ".join(ws) for _, ws in sorted(lines.items()))
    mean_conf = round(sum(confs) / len(confs), 1) if confs else 0.0
    return page_no, {"page": page_no, "text": text.strip(), "mean_conf": mean_conf, "rotation": rotation}


# --------------------------------------------------------------------------- #
# Điều phối
# --------------------------------------------------------------------------- #

def scanned_pages(pdf: Path) -> Tuple[List[int], int]:
    """Các trang scan của PDF (cùng tiêu chí với parser)."""
    from pypdf import PdfReader
    from src.data_pipeline.parser import MIN_PAGE_CHARS, _page_has_images

    reader = PdfReader(str(pdf))
    pages = [
        i for i, page in enumerate(reader.pages, 1)
        if len((page.extract_text() or "").strip()) < MIN_PAGE_CHARS and _page_has_images(page)
    ]
    return pages, len(reader.pages)


def _run_jobs(jobs: List[tuple], workers: int, timeout_s: float) -> Dict[int, Dict]:
    """Chạy các trang song song với thời hạn cứng. Quá hạn thì dừng hẳn các tiến trình con và báo lỗi
    (tránh treo vô hạn khi một tiến trình con kẹt)."""
    pool = ProcessPoolExecutor(max_workers=max(1, min(workers, len(jobs))), max_tasks_per_child=10)
    try:
        futures = {pool.submit(_ocr_page, job): job[1] for job in jobs}
        done, pending = wait(futures, timeout=timeout_s)
        if pending:
            for proc in list(getattr(pool, "_processes", {}).values()):
                proc.terminate()
            stuck = sorted(futures[f] for f in pending)
            raise RuntimeError(f"quá {timeout_s:.0f}s, còn {len(pending)}/{len(jobs)} trang chưa xong (trang {stuck[:6]})")
        results: Dict[int, Dict] = {}
        for fut in done:
            try:
                page_no, record = fut.result()
            except Exception as e:   # tiến trình con chết bất thường (hết bộ nhớ, ...)
                raise RuntimeError(f"tiến trình OCR chết: {type(e).__name__}: {str(e)[:150]}") from e
            results[page_no] = record
        return results
    finally:
        pool.shutdown(wait=False, cancel_futures=True)


def ocr_pdf(pdf: Path, pages: List[int], out_dir: Path, *, tesseract_cmd: str, dpi: int, psm: int, lang: str,
            tessdata: Optional[Path], max_pixels: int = MAX_PIXELS, workers: int = 4, page_timeout: float = 90.0) -> Dict:
    jobs = [(str(pdf), p, tesseract_cmd, dpi, psm, lang, str(tessdata) if tessdata else None, max_pixels)
            for p in pages]
    rounds = -(-len(jobs) // max(1, workers))
    results = _run_jobs(jobs, workers, timeout_s=60 + page_timeout * rounds)
    failed = {p: r["error"] for p, r in results.items() if r.get("error")}
    if failed:   # KHÔNG ghi file: thiếu trang mà không báo còn nguy hiểm hơn là chưa có OCR
        first = next(iter(failed))
        raise RuntimeError(f"{len(failed)}/{len(pages)} trang lỗi, ví dụ trang {first}: {failed[first]}")
    import pytesseract
    pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
    payload = {
        "source": pdf.name,
        "engine": f"tesseract {pytesseract.get_tesseract_version()} {lang} psm{psm} dpi{dpi}",
        "created": datetime.datetime.now().isoformat(timespec="seconds"),
        "pages": [results[p] for p in sorted(results)],
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{pdf.stem}.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    return payload


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--raw-dir", type=Path, default=RAW_DIR)
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR)
    parser.add_argument("--only", help="Chỉ xử lý PDF có tên chứa chuỗi này")
    parser.add_argument("--force", action="store_true", help="OCR lại cả file đã có kết quả")
    parser.add_argument("--list", action="store_true", help="Chỉ liệt kê PDF/trang cần OCR")
    parser.add_argument("--dpi", type=int, default=300)
    parser.add_argument("--psm", type=int, default=3, help="Chế độ phân tích bố cục của Tesseract (3 = tự động)")
    parser.add_argument("--max-pixels", type=int, default=MAX_PIXELS, help="Giới hạn số điểm ảnh khi render một trang")
    parser.add_argument("--lang", default=DEFAULT_LANG)
    parser.add_argument("--workers", type=int, default=max(1, min(8, (os.cpu_count() or 2) - 2)))
    parser.add_argument("--page-timeout", type=float, default=90.0, help="Giây tối đa cho mỗi lượt trang song song")
    parser.add_argument("--low-conf", type=float, default=LOW_CONF)
    args = parser.parse_args(argv)

    tesseract_cmd = find_tesseract()
    tessdata = TESSDATA_DIR if TESSDATA_DIR.is_dir() else None
    _use_tessdata(tessdata)
    if not args.list:
        langs = os.popen(f'"{tesseract_cmd}" --list-langs').read()
        if args.lang not in langs.split():
            raise SystemExit(f"Tesseract chưa có gói ngôn ngữ '{args.lang}'. Đặt {args.lang}.traineddata vào {TESSDATA_DIR}.")

    todo: Dict[Path, List[int]] = {}
    for pdf in sorted(args.raw_dir.glob("*.pdf")):
        if args.only and args.only.lower() not in pdf.name.lower():
            continue
        pages, total = scanned_pages(pdf)
        if not pages:
            continue
        done = (args.out_dir / f"{pdf.stem}.json").exists() and not args.force
        print(f"{len(pages):3d}/{total:<3d} trang scan | {'(đã có)' if done else '        '} {pdf.name}")
        if not done:
            todo[pdf] = pages
    n_pages = sum(len(p) for p in todo.values())
    print(f"\n{len(todo)} PDF cần OCR, {n_pages} trang, {args.workers} tiến trình")
    if args.list or not todo:
        return 0

    import time
    started = time.time()
    payloads: Dict[str, Dict] = {}
    errors: Dict[str, str] = {}
    for pdf, pages in todo.items():
        t0 = time.time()
        print(f"→ {pdf.name} ({len(pages)} trang)...", flush=True)
        try:
            payloads[pdf.name] = ocr_pdf(pdf, pages, args.out_dir, tesseract_cmd=tesseract_cmd, dpi=args.dpi,
                                         psm=args.psm, lang=args.lang, tessdata=tessdata, max_pixels=args.max_pixels,
                                         workers=args.workers, page_timeout=args.page_timeout)
        except RuntimeError as e:
            errors[pdf.name] = str(e)
            print(f"✗ {pdf.name}: {e}", flush=True)
            continue
        conf = [p["mean_conf"] for p in payloads[pdf.name]["pages"]]
        print(f"✓ {pdf.name}: {len(pages)} trang, conf TB {sum(conf) / len(conf):.1f}, {time.time() - t0:.0f}s", flush=True)

    done_pages = sum(len(p["pages"]) for p in payloads.values())
    print(f"\nXong {done_pages}/{n_pages} trang trong {time.time() - started:.0f}s → {args.out_dir}")
    low = [(name, p["page"], p["mean_conf"]) for name, pl in payloads.items() for p in pl["pages"]
           if p["mean_conf"] < args.low_conf]
    empty = [(name, p["page"]) for name, pl in payloads.items() for p in pl["pages"] if len(p["text"].strip()) < 10]
    if low:
        print(f"\nTrang có độ tin cậy < {args.low_conf:g} (cần đối chiếu tay với PDF):")
        for name, page, conf in sorted(low, key=lambda x: x[2]):
            print(f"  {conf:5.1f}  tr.{page:<3d} {name}")
    if empty:
        print("\nTrang không đọc được chữ nào:", empty)
    if errors:
        print(f"\n{len(errors)} PDF LỖI, chưa có kết quả OCR: {list(errors)}")
        return 1
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
