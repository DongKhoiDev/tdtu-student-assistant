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


# ============================================================
# 1. Trích xuất text từ PDF
# ============================================================

def parse_pdf(file_path: str) -> str:
    """Đọc file PDF và trích xuất toàn bộ văn bản.

    Dùng pypdf để extract text từ từng trang, sau đó nối lại và làm sạch.

    Args:
        file_path: Đường dẫn tới file PDF.

    Returns:
        Chuỗi text đã được clean, nối từ tất cả các trang.

    Raises:
        FileNotFoundError: Nếu file PDF không tồn tại.
        ValueError: Nếu PDF không chứa text (có thể là scan).
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Không tìm thấy file PDF: {file_path}")

    reader = PdfReader(file_path)
    pages_text: list[str] = []

    for i, page in enumerate(reader.pages):
        text = page.extract_text()
        if text:
            pages_text.append(text)
        else:
            logger.warning(f"Trang {i + 1} không trích xuất được text (có thể là scan/hình ảnh)")

    if not pages_text:
        raise ValueError(
            f"PDF '{file_path}' không chứa text trích xuất được. "
            "File có thể là dạng scan — cần OCR (PaddleOCR/pytesseract)."
        )

    # Nối text các trang và làm sạch
    full_text = "\n".join(pages_text)
    full_text = clean_pdf_text(full_text)

    logger.info(f"Đã trích xuất {len(reader.pages)} trang từ '{path.name}' ({len(full_text)} ký tự)")
    return full_text


def parse_pdf_by_page(file_path: str) -> list[dict]:
    """Đọc file PDF và trả về text theo từng trang (kèm metadata page number).

    Hữu ích khi cần giữ thông tin trang cho metadata chunk.

    Args:
        file_path: Đường dẫn tới file PDF.

    Returns:
        List[dict] với keys: page (1-indexed), text.
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Không tìm thấy file PDF: {file_path}")

    reader = PdfReader(file_path)
    pages: list[dict] = []

    for i, page in enumerate(reader.pages):
        text = page.extract_text()
        if text:
            text = clean_pdf_text(text)
            if len(text.strip()) > 10:  # Bỏ trang gần như trống
                pages.append({"page": i + 1, "text": text})

    logger.info(f"Đã trích xuất {len(pages)}/{len(reader.pages)} trang từ '{path.name}'")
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
) -> list[dict]:
    """Xử lý toàn bộ file PDF trong thư mục raw → export chunks.json.

    Args:
        raw_dir: Thư mục chứa file PDF gốc.
        output_path: Đường dẫn output file chunks.json.
        config_path: Đường dẫn file config.yaml.

    Returns:
        List tất cả chunks từ mọi file PDF.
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

    for pdf_file in pdf_files:
        logger.info(f"\n{'='*60}")
        logger.info(f"Đang xử lý: {pdf_file.name}")
        logger.info(f"{'='*60}")

        try:
            text = parse_pdf(str(pdf_file))
            chunks = smart_chunk(
                text=text,
                source_file=pdf_file.name,
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap,
            )
            all_chunks.extend(chunks)
            logger.info(f"✅ {pdf_file.name}: {len(chunks)} chunks")
        except Exception as e:
            logger.error(f"❌ Lỗi khi xử lý {pdf_file.name}: {e}")
            continue

    # Gán lại chunk_id unique nếu có trùng
    all_chunks = _ensure_unique_ids(all_chunks)

    # Export
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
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
