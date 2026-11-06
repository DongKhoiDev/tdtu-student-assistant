"""Logic đọc và cắt file PDF quy chế thành các chunk dữ liệu.

Hỗ trợ 2 chiến lược chunking:
1. Semantic Chunking: Cắt theo cấu trúc Chương/Điều/Khoản (ưu tiên)
2. Fixed-size Chunking: Cắt theo số ký tự với overlap (fallback)

Hàm `smart_chunk()` tự động chọn chiến lược phù hợp.
"""

import json
import logging
import re
from pathlib import Path

from pypdf import PdfReader

from src.common.io_utils import load_config
from src.common.text_utils import clean_pdf_text, normalize_space, stable_text_hash

logger = logging.getLogger(__name__)

# Kết quả OCR cho PDF scan (sinh bởi notebooks/05_ocr_scanned_pdfs.ipynb), mỗi PDF một file
# <tên PDF bỏ đuôi>.json: {"source": "<tên PDF>", "engine": "...", "pages": [{"page": 1, "text": "...", "mean_conf": 91.2}, ...]}
DEFAULT_OCR_DIR = "data/processed/ocr"

# Trang có ít hơn số ký tự này coi như không có lớp chữ (trang trắng, chỉ có số trang...)
MIN_PAGE_CHARS = 10

# Trang OCR có độ tin cậy trung bình (Tesseract, 0-100) dưới ngưỡng này KHÔNG được đưa vào kho tri thức:
# số liệu bị đọc sai (bảng học phí, mức phí...) còn nguy hiểm hơn là thiếu thông tin. Trang bị bỏ được báo cáo;
# sửa tay nội dung trang trong file OCR rồi đặt "verified": true để dùng bất kể điểm.
# Trang CÓ lớp chữ nhưng trích sai (bảng mất vị trí cột) cũng ghi được vào file này với "override": true:
# nội dung đó thay cho lớp chữ của PDF.
MIN_OCR_CONF = 80.0


class ScannedPdfError(ValueError):
    """PDF có trang không trích được chữ và chưa có kết quả OCR tương ứng."""

    def __init__(self, file_name: str, missing_pages: list[int], total_pages: int):
        self.file_name = file_name
        self.missing_pages = missing_pages
        self.total_pages = total_pages
        super().__init__(
            f"'{file_name}': {len(missing_pages)}/{total_pages} trang không có lớp chữ (bản scan) và chưa có OCR "
            f"(trang {missing_pages[:10]}{'…' if len(missing_pages) > 10 else ''}). "
            f"Chạy notebooks/05_ocr_scanned_pdfs.ipynb rồi đặt file JSON vào {DEFAULT_OCR_DIR}/."
        )


def ocr_sidecar_path(pdf_path: Path, ocr_dir: str | Path = DEFAULT_OCR_DIR) -> Path:
    return Path(ocr_dir) / f"{pdf_path.stem}.json"


def load_ocr_records(pdf_path: Path, ocr_dir: str | Path = DEFAULT_OCR_DIR) -> dict[int, dict]:
    """Đọc kết quả OCR của một PDF (nếu có): {số trang (1-indexed): {"text", "mean_conf", "verified", ...}}."""
    path = ocr_sidecar_path(pdf_path, ocr_dir)
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("source") not in (None, pdf_path.name):
        logger.warning(f"File OCR '{path.name}' ghi source='{data.get('source')}', khác '{pdf_path.name}'")
    return {int(p["page"]): p for p in data.get("pages", [])}


def load_ocr_pages(pdf_path: Path, ocr_dir: str | Path = DEFAULT_OCR_DIR) -> dict[int, str]:
    """Như `load_ocr_records` nhưng chỉ lấy text: {số trang: text}."""
    return {page: rec.get("text", "") for page, rec in load_ocr_records(pdf_path, ocr_dir).items()}


# ============================================================
# 1. Trích xuất text từ PDF
# ============================================================

def _resources_have_images(resources, depth: int = 0) -> bool:
    """Có ảnh trong tài nguyên của trang, kể cả ảnh lồng trong Form XObject (máy scan / iText hay bọc ảnh như vậy)."""
    resources = resources.get_object() if hasattr(resources, "get_object") else resources
    xobjects = (resources or {}).get("/XObject") or {}
    xobjects = xobjects.get_object() if hasattr(xobjects, "get_object") else xobjects
    for name in xobjects:
        obj = xobjects[name].get_object()
        subtype = obj.get("/Subtype")
        if subtype == "/Image":
            return True
        if subtype == "/Form" and depth < 3 and _resources_have_images(obj.get("/Resources"), depth + 1):
            return True
    return False


def _page_has_images(page) -> bool:
    """Trang có ảnh nhúng (dấu hiệu của bản scan)."""
    try:
        return _resources_have_images(page.get("/Resources"))
    except Exception:
        return False


def _extract_pages(
    file_path: str,
    ocr_dir: str | Path = DEFAULT_OCR_DIR,
    min_ocr_conf: float = MIN_OCR_CONF,
    skipped: list | None = None,
) -> tuple[list[tuple[int, str]], bool]:
    """Text từng trang (1-indexed, chưa clean); trang không có lớp chữ lấy từ file OCR.

    Trang OCR có `mean_conf` < `min_ocr_conf` (và chưa được đánh dấu "verified") bị bỏ; mỗi trang bị bỏ được
    thêm vào `skipped` dạng {"source", "page", "mean_conf"} để biết kho tri thức đang thiếu gì.
    Trang có bản ghi "override" trong file OCR dùng nội dung bản ghi đó, kể cả khi PDF có lớp chữ.

    Returns:
        (danh sách (trang, text), có dùng OCR hay không)

    Raises:
        FileNotFoundError: Nếu file PDF không tồn tại.
        ScannedPdfError: Nếu có trang không trích được chữ mà không có OCR.
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Không tìm thấy file PDF: {file_path}")

    reader = PdfReader(file_path)
    ocr_records = load_ocr_records(path, ocr_dir)
    pages: list[tuple[int, str]] = []
    missing: list[int] = []
    used_ocr = False

    for i, page in enumerate(reader.pages, 1):
        record = ocr_records.get(i)
        if record is not None and record.get("override"):
            # Lớp chữ của trang trích sai (bảng mất cột): dùng bản viết lại đã đối chiếu với PDF
            pages.append((i, record.get("text", "")))
            continue
        text = page.extract_text() or ""
        if len(text.strip()) < MIN_PAGE_CHARS:
            if not _page_has_images(page):
                # Trang trắng / chỉ có vài ký tự (không phải ảnh scan): giữ như trước
                if text.strip():
                    pages.append((i, text))
                else:
                    logger.warning(f"'{path.name}' trang {i}: trang trống")
                continue
            if record is None:          # chưa OCR trang này (hoặc chưa có file OCR)
                missing.append(i)
                continue
            ocr_text = record.get("text", "")
            if len(ocr_text.strip()) < MIN_PAGE_CHARS:
                # Đã OCR nhưng trang vẫn trống (trang trắng thật): bỏ qua
                logger.info(f"'{path.name}' trang {i}: trống cả khi OCR")
                continue
            conf = float(record.get("mean_conf", 100.0))
            if conf < min_ocr_conf and not record.get("verified"):
                logger.warning(f"'{path.name}' trang {i}: bỏ vì OCR kém (độ tin cậy {conf:.1f} < {min_ocr_conf:g})")
                if skipped is not None:
                    skipped.append({"source": path.name, "page": i, "mean_conf": conf})
                continue
            text, used_ocr = ocr_text, True
        pages.append((i, text))

    if missing:
        raise ScannedPdfError(path.name, missing, len(reader.pages))
    return pages, used_ocr


def parse_pdf(file_path: str, ocr_dir: str | Path = DEFAULT_OCR_DIR, min_ocr_conf: float = MIN_OCR_CONF) -> str:
    """Đọc file PDF và trích xuất toàn bộ văn bản đã làm sạch.

    Dùng pypdf cho trang có lớp chữ; trang scan lấy từ kết quả OCR trong `ocr_dir`.

    Raises:
        FileNotFoundError: Nếu file PDF không tồn tại.
        ScannedPdfError: Nếu PDF là bản scan mà chưa có OCR.
    """
    pages, used_ocr = _extract_pages(file_path, ocr_dir, min_ocr_conf)
    full_text = clean_pdf_text("\n".join(text for _, text in pages))
    logger.info(
        f"Đã trích xuất {len(pages)} trang từ '{Path(file_path).name}' ({len(full_text)} ký tự"
        f"{', có dùng OCR' if used_ocr else ''})"
    )
    return full_text


def parse_pdf_by_page(file_path: str) -> list[dict]:
    """Đọc file PDF và trả về text theo từng trang (kèm metadata page number).

    Hữu ích khi cần giữ thông tin trang cho metadata chunk.

    Args:
        file_path: Đường dẫn tới file PDF.

    Returns:
        List[dict] với keys: page (1-indexed), text.
    """
    raw_pages, _ = _extract_pages(file_path)
    pages: list[dict] = []
    for page_no, text in raw_pages:
        text = clean_pdf_text(text)
        if len(text.strip()) > MIN_PAGE_CHARS:  # Bỏ trang gần như trống
            pages.append({"page": page_no, "text": text})

    logger.info(f"Đã trích xuất {len(pages)} trang từ '{Path(file_path).name}'")
    return pages


# ============================================================
# 2. Chunking Strategies
# ============================================================

# Regex patterns cho cấu trúc văn bản pháp lý Việt Nam
CHAPTER_PATTERN = re.compile(
    r"(?:^|\n)\s*(Chương\s+[IVXLCDM]+[.:]*\s*.+?)(?=\n)",
    re.IGNORECASE | re.MULTILINE,
)
SECTION_PATTERN = re.compile(
    r"(?:^|\n)\s*(Mục\s+[IVXLCDM\d]+[.:]*\s*.+?)(?=\n)",
    re.IGNORECASE | re.MULTILINE,
)
ARTICLE_PATTERN = re.compile(
    r"(?:^|\n)\s*(Điều\s+\d+[.:]*\s*.+?)(?=\n)",
    re.IGNORECASE | re.MULTILINE,
)
CLAUSE_PATTERN = re.compile(
    r"(?:^|\n)\s*(\d+\.\s+.+?)(?=\n\s*\d+\.\s+|\Z)",
    re.DOTALL,
)


def chunk_by_article(
    text: str,
    source_file: str = "unknown",
    max_chunk_size: int = 1200,
    chunk_overlap: int = 150,
) -> list[dict]:
    """Semantic Chunking — Cắt văn bản theo cấu trúc tự nhiên Chương/Mục/Điều/Khoản.

    Chiến lược:
    1. Structural: Tách theo ranh giới Điều luật hoàn chỉnh (Legal Semantic Integrity).
    2. Overlap & Sentence-boundary: Nếu Điều/Mục vượt quá 1.200 ký tự:
       - Thử tách theo từng Khoản.
       - Với các đoạn/Khoản vượt quá 1.200 ký tự, tách theo ranh giới câu hoàn chỉnh (. ! ?)
         với độ overlap 150 ký tự giữa 2 chunk liền kề, giữ tiêu đề Điều làm ngữ cảnh.

    Args:
        text: Toàn bộ text của tài liệu (đã clean).
        source_file: Tên file nguồn (cho metadata).
        max_chunk_size: Ngưỡng kích thước tối đa (1.200 ký tự ~ 250-300 từ tiếng Việt).
        chunk_overlap: Độ overlap (150 ký tự ~ 30-40 từ tiếng Việt).

    Returns:
        List[dict] các chunks với metadata.
    """
    chunks: list[dict] = []
    current_chapter = ""
    current_section = ""

    # Tìm vị trí tất cả các Điều
    article_matches = list(ARTICLE_PATTERN.finditer(text))

    if not article_matches:
        logger.warning(f"Không tìm thấy pattern 'Điều X' trong '{source_file}'. "
                       "Sẽ fallback sang fixed-size chunking.")
        return []

    # Tìm Chương và Mục cho mỗi article
    chapter_matches = list(CHAPTER_PATTERN.finditer(text))
    section_matches = list(SECTION_PATTERN.finditer(text))

    for i, match in enumerate(article_matches):
        # Xác định nội dung Điều: từ match hiện tại đến match tiếp theo
        start = match.start()
        end = article_matches[i + 1].start() if i + 1 < len(article_matches) else len(text)
        article_text = text[start:end].strip()

        # Tìm tiêu đề Điều
        article_title = match.group(1).strip()

        # Tìm Chương chứa Điều này
        for ch_match in reversed(chapter_matches):
            if ch_match.start() <= start:
                current_chapter = ch_match.group(1).strip()
                break

        # Tìm Mục chứa Điều này (nếu có)
        for sec_match in reversed(section_matches):
            if sec_match.start() <= start:
                current_section = sec_match.group(1).strip()
                break

        # Nếu Điều vượt quá max_chunk_size (1.200 ký tự), thực hiện phân tách kèm Overlap
        if len(article_text) > max_chunk_size:
            sub_chunks = _split_long_article(
                article_text=article_text,
                article_title=article_title,
                chapter=current_chapter,
                section=current_section,
                source_file=source_file,
                max_chunk_size=max_chunk_size,
                chunk_overlap=chunk_overlap,
            )
            if sub_chunks:
                chunks.extend(sub_chunks)
                continue

        # Tạo chunk_id từ tiêu đề Điều
        article_num = re.search(r"\d+", article_title)
        article_num_str = article_num.group() if article_num else str(i + 1)
        chunk_id = _make_chunk_id(source_file, f"dieu{article_num_str}")

        chunks.append({
            "chunk_id": chunk_id,
            "text": article_text,
            "source": source_file,
            "page": 0,
            "metadata": {
                "chapter": current_chapter,
                "section": current_section,
                "article": article_title,
                "clause": "",
                "chunk_type": "semantic",
            },
        })

    logger.info(f"Semantic chunking: tạo {len(chunks)} chunks từ '{source_file}'")
    return chunks


def _split_long_article(
    article_text: str,
    article_title: str,
    chapter: str,
    section: str,
    source_file: str,
    max_chunk_size: int = 1200,
    chunk_overlap: int = 150,
) -> list[dict]:
    """Phân tách một Điều dài (>1.200 ký tự) theo Khoản và ranh giới câu kèm overlap 150 ký tự.

    Đảm bảo:
    - Ranh giới câu hoàn chỉnh (. ! ?), không cắt ngang giữa từ.
    - Overlap 150 ký tự (~30-40 từ) tránh mất ngữ cảnh nối giữa 2 đoạn liền kề.
    - Prepend tiêu đề Điều vào đầu mỗi sub-chunk để duy trì Context Integrity.
    """
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    # Cấu hình splitter theo ranh giới câu hoàn chỉnh
    sentence_splitter = RecursiveCharacterTextSplitter(
        chunk_size=max_chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", "! ", "? ", "; ", ", ", " ", ""],
        length_function=len,
    )

    # Thử tách theo các Khoản (pattern: "1. ...", "2. ...")
    clause_splits = re.split(r"(?=\n\s*\d+\.\s+)", article_text)

    sub_chunks: list[dict] = []
    article_num = re.search(r"\d+", article_title)
    article_num_str = article_num.group() if article_num else "0"

    if len(clause_splits) > 1:
        # Tách theo từng Khoản
        for j, clause_text in enumerate(clause_splits):
            clause_text = clause_text.strip()
            if len(clause_text) < 30:
                continue

            clause_num_match = re.match(r"(\d+)\.\s+", clause_text)
            clause_label = f"Khoản {clause_num_match.group(1)}" if clause_num_match else ""
            clause_num = clause_num_match.group(1) if clause_num_match else str(j + 1)

            # Prepend tiêu đề Điều nếu chưa có
            full_clause_text = f"{article_title}\n{clause_text}" if not clause_text.startswith(article_title) else clause_text

            if len(full_clause_text) <= max_chunk_size:
                chunk_id = _make_chunk_id(source_file, f"dieu{article_num_str}_khoan{clause_num}")
                sub_chunks.append({
                    "chunk_id": chunk_id,
                    "text": full_clause_text,
                    "source": source_file,
                    "page": 0,
                    "metadata": {
                        "chapter": chapter,
                        "section": section,
                        "article": article_title,
                        "clause": clause_label,
                        "chunk_type": "semantic",
                    },
                })
            else:
                # Khoản quá dài > 1200 ký tự -> Cắt tiếp theo ranh giới câu với overlap 150
                pieces = sentence_splitter.split_text(full_clause_text)
                for p_idx, piece in enumerate(pieces):
                    chunk_id = _make_chunk_id(source_file, f"dieu{article_num_str}_khoan{clause_num}_p{p_idx+1}")
                    sub_chunks.append({
                        "chunk_id": chunk_id,
                        "text": piece,
                        "source": source_file,
                        "page": 0,
                        "metadata": {
                            "chapter": chapter,
                            "section": section,
                            "article": article_title,
                            "clause": clause_label,
                            "chunk_type": "semantic_overlap",
                        },
                    })
    else:
        # Điều không có Khoản đánh số nhưng dài > 1200 ký tự -> Cắt theo câu với overlap 150
        pieces = sentence_splitter.split_text(article_text)
        for p_idx, piece in enumerate(pieces):
            chunk_id = _make_chunk_id(source_file, f"dieu{article_num_str}_p{p_idx+1}")
            # Đảm bảo có tiêu đề Điều ở đầu chunk
            piece_text = piece if piece.startswith(article_title) else f"{article_title}\n{piece}"
            sub_chunks.append({
                "chunk_id": chunk_id,
                "text": piece_text,
                "source": source_file,
                "page": 0,
                "metadata": {
                    "chapter": chapter,
                    "section": section,
                    "article": article_title,
                    "clause": "",
                    "chunk_type": "semantic_overlap",
                },
            })

    return sub_chunks


def chunk_by_size(
    text: str,
    source_file: str = "unknown",
    chunk_size: int = 1200,
    chunk_overlap: int = 150,
) -> list[dict]:
    """Fixed-size Chunking — Cắt văn bản theo số ký tự cố định và ranh giới câu hoàn chỉnh.

    Dùng RecursiveCharacterTextSplitter để cắt thông minh theo ranh giới câu (. ! ?)
    thay vì cắt giữa từ, giữ overlap 150 ký tự.

    Args:
        text: Toàn bộ text cần cắt.
        source_file: Tên file nguồn (cho metadata).
        chunk_size: Số ký tự tối đa mỗi chunk (1.200 ký tự).
        chunk_overlap: Số ký tự chồng lấp giữa 2 chunks liên tiếp (150 ký tự).

    Returns:
        List[dict] các chunks với metadata.
    """
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", "! ", "? ", "; ", ", ", " ", ""],
        length_function=len,
    )

    texts = splitter.split_text(text)

    chunks: list[dict] = []
    for i, chunk_text in enumerate(texts):
        chunk_text = normalize_space(chunk_text)
        if len(chunk_text) < 30:  # Bỏ chunk quá ngắn
            continue

        chunk_id = _make_chunk_id(source_file, f"fixed_{i:04d}")

        chunks.append({
            "chunk_id": chunk_id,
            "text": chunk_text,
            "source": source_file,
            "page": 0,
            "metadata": {
                "chapter": "",
                "section": "",
                "article": "",
                "clause": "",
                "chunk_type": "fixed_size",
            },
        })

    logger.info(f"Fixed-size chunking: tạo {len(chunks)} chunks từ '{source_file}' "
                f"(chunk_size={chunk_size}, overlap={chunk_overlap})")
    return chunks


def smart_chunk(
    text: str,
    source_file: str = "unknown",
    chunk_size: int = 1200,
    chunk_overlap: int = 150,
    max_article_size: int = 1200,
) -> list[dict]:
    """Hybrid Chunking — Ưu tiên Structural (Chương/Mục/Điều/Khoản), fallback sang Fixed-size.

    Quy trình:
    1. Thử cắt theo cấu trúc Chương/Mục/Điều/Khoản (semantic chunking).
       Nếu Điều > 1.200 ký tự, tự động phân tách theo câu hoàn chỉnh với overlap 150 ký tự.
    2. Nếu không tìm thấy cấu trúc -> fallback sang Fixed-size Chunking (1.200 chars, 150 overlap).
    3. Loại bỏ chunks trùng lặp (dedup bằng SHA-1 hash).
    """
    # Bước 1: Thử semantic chunking
    chunks = chunk_by_article(
        text=text,
        source_file=source_file,
        max_chunk_size=max_article_size,
        chunk_overlap=chunk_overlap,
    )

    if chunks:
        logger.info(f"'{source_file}': Sử dụng Semantic Chunking ({len(chunks)} chunks)")
    else:
        # Bước 2: Fallback sang fixed-size
        logger.info(f"'{source_file}': Không phát hiện cấu trúc Điều/Khoản → Dùng Fixed-size Chunking")
        chunks = chunk_by_size(
            text=text,
            source_file=source_file,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )

    # Bước 3: Dedup
    seen: set[str] = set()
    unique_chunks: list[dict] = []
    for chunk in chunks:
        key = stable_text_hash(chunk["text"])
        if key not in seen:
            seen.add(key)
            unique_chunks.append(chunk)

    removed = len(chunks) - len(unique_chunks)
    if removed > 0:
        logger.info(f"Đã loại bỏ {removed} chunks trùng lặp")

    return unique_chunks


# ============================================================
# 3. Pipeline: Xử lý toàn bộ thư mục PDF
# ============================================================

def process_all_pdfs(
    raw_dir: str = "data/raw",
    output_path: str = "data/processed/chunks.json",
    config_path: str = "configs/config.yaml",
    ocr_dir: str = DEFAULT_OCR_DIR,
    allow_missing: bool = False,
    min_ocr_conf: float = MIN_OCR_CONF,
) -> list[dict]:
    """Xử lý toàn bộ file PDF trong thư mục raw → export chunks.json.

    Args:
        raw_dir: Thư mục chứa file PDF gốc.
        output_path: Đường dẫn output file chunks.json.
        config_path: Đường dẫn file config.yaml.
        ocr_dir: Thư mục chứa kết quả OCR cho các PDF scan.
        allow_missing: True để vẫn ghi chunks.json khi có PDF lỗi / scan chưa OCR
            (mặc định: dừng và KHÔNG ghi, tránh kho tri thức thiếu văn bản mà không ai biết).

    Returns:
        List tất cả chunks từ mọi file PDF.

    Raises:
        RuntimeError: Có PDF không xử lý được và allow_missing=False.
    """
    config = load_config(config_path)
    chunk_size = config.get("rag", {}).get("chunk_size", 512)
    chunk_overlap = config.get("rag", {}).get("chunk_overlap", 50)

    raw_path = Path(raw_dir)
    pdf_files = sorted(raw_path.glob("*.pdf"))

    if not pdf_files:
        logger.warning(f"Không tìm thấy file PDF nào trong '{raw_dir}'")
        return []

    logger.info(f"Tìm thấy {len(pdf_files)} file PDF trong '{raw_dir}'")

    all_chunks: list[dict] = []
    failures: list[str] = []
    skipped_ocr: list[dict] = []   # trang OCR bị bỏ vì độ tin cậy thấp

    for pdf_file in pdf_files:
        logger.info(f"\n{'='*60}")
        logger.info(f"Đang xử lý: {pdf_file.name}")
        logger.info(f"{'='*60}")

        try:
            pages, used_ocr = _extract_pages(str(pdf_file), ocr_dir, min_ocr_conf, skipped_ocr)
            text = clean_pdf_text("\n".join(t for _, t in pages))
            chunks = smart_chunk(
                text=text,
                source_file=pdf_file.name,
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap,
            )
            if not chunks:
                raise ValueError("không tạo được chunk nào")
            if used_ocr:
                for c in chunks:
                    c.setdefault("metadata", {})["text_source"] = "ocr"
            all_chunks.extend(chunks)
            logger.info(f"✅ {pdf_file.name}: {len(chunks)} chunks{' (OCR)' if used_ocr else ''}")
        except Exception as e:
            logger.error(f"❌ Lỗi khi xử lý {pdf_file.name}: {e}")
            failures.append(f"{pdf_file.name}: {e}")
            continue

    if failures:
        summary = f"{len(failures)}/{len(pdf_files)} PDF không xử lý được:\n  - " + "\n  - ".join(failures)
        if not allow_missing:
            raise RuntimeError(summary + f"\nKHÔNG ghi '{output_path}'. Sửa lỗi / chạy OCR, "
                               "hoặc chạy lại với --allow-missing nếu chấp nhận thiếu.")
        logger.warning(summary + "\n(--allow-missing: vẫn ghi chunks.json, kho tri thức THIẾU các văn bản trên)")

    # Gán lại chunk_id unique nếu có trùng
    all_chunks = _ensure_unique_ids(all_chunks)

    # Export
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    # Báo cáo trang OCR bị bỏ (luôn ghi, kể cả rỗng, để không còn báo cáo cũ)
    skipped_report = output.with_name("ocr_skipped_pages.json")
    skipped_report.write_text(json.dumps(skipped_ocr, ensure_ascii=False, indent=1), encoding="utf-8")
    if skipped_ocr:
        by_file: dict[str, list[int]] = {}
        for item in skipped_ocr:
            by_file.setdefault(item["source"], []).append(item["page"])
        logger.warning(
            f"Đã bỏ {len(skipped_ocr)} trang OCR có độ tin cậy < {min_ocr_conf:g} (chi tiết: {skipped_report}):\n  - "
            + "\n  - ".join(f"{name}: {len(pg)} trang" for name, pg in by_file.items())
        )
    with open(output, "w", encoding="utf-8") as f:
        json.dump(all_chunks, f, ensure_ascii=False, indent=2)

    logger.info(f"\n🎉 Hoàn tất! Tổng cộng {len(all_chunks)} chunks → '{output_path}'")
    return all_chunks


# ============================================================
# Helper functions
# ============================================================

def _make_chunk_id(source_file: str, suffix: str) -> str:
    """Tạo chunk_id từ tên file nguồn và suffix.

    Ví dụ: "quyche_ctsv_2024.pdf" + "dieu5_khoan2"
           → "quyche_ctsv_2024_dieu5_khoan2"
    """
    # Bỏ extension, thay dấu cách/đặc biệt bằng underscore
    base = Path(source_file).stem
    base = re.sub(r"[^a-zA-Z0-9_]", "_", base)
    base = re.sub(r"_+", "_", base).strip("_")
    return f"{base}_{suffix}"


def _ensure_unique_ids(chunks: list[dict]) -> list[dict]:
    """Đảm bảo mọi chunk_id là unique. Nếu trùng, thêm suffix số."""
    seen: dict[str, int] = {}
    for chunk in chunks:
        cid = chunk["chunk_id"]
        if cid in seen:
            seen[cid] += 1
            chunk["chunk_id"] = f"{cid}_{seen[cid]}"
        else:
            seen[cid] = 0
    return chunks
